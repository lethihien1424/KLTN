"""HTTP regression against a disposable PostgreSQL clone, never business DB.

Run inside the backend image with --database <clone containing '_test_'>.
The caller prepares the clone. Fixtures modify only that database. An isolated
uvicorn on 8011 uses normal authentication, routes, services and persistence.
"""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import time
import urllib.error
import urllib.request
from decimal import Decimal as D

from sqlalchemy import create_engine, inspect, text

from src.core.database import engine as business_engine
from src.core.security import create_access_token


def fingerprint(engine):
    with engine.connect() as conn:
        result = {}
        for name in inspect(conn).get_table_names(schema="public"):
            table = engine.dialect.identifier_preparer.quote(name)
            result[name] = tuple(conn.execute(text(
                f"SELECT count(*), md5(coalesce(string_agg(row_to_json(t)::text, "
                f"chr(10) ORDER BY row_to_json(t)::text), '')) FROM public.{table} t"
            )).one())
        return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--database", required=True)
    parser.add_argument("--forecast", default="LSDB0019")
    parser.add_argument("--output", default="/tmp/demand-available-stock-verification.json")
    args = parser.parse_args()
    if "_test_" not in args.database or args.database == business_engine.url.database:
        raise RuntimeError("A separate disposable test database is required")
    before = fingerprint(business_engine)
    test_url = business_engine.url.set(database=args.database)
    test_engine = create_engine(test_url)
    environment = dict(os.environ, DATABASE_URL=test_url.render_as_string(hide_password=False))
    log_path = Path(args.output).with_suffix(".log")
    headers = {"Authorization": "Bearer " + create_access_token("admin", "ADMIN"),
               "Content-Type": "application/json"}
    base = "http://127.0.0.1:8011/api"
    results = []

    def call(path, payload=None, expected=200):
        request = urllib.request.Request(base + path, headers=headers,
            data=json.dumps(payload).encode() if payload is not None else None)
        try:
            response = urllib.request.urlopen(request, timeout=60)
        except urllib.error.HTTPError as exc:
            response = exc
        body = json.load(response)
        assert response.code == expected, (path, response.code, body)
        return body

    def execute(sql, **params):
        with test_engine.begin() as conn:
            conn.execute(text(sql), params)

    def stock(actual, held):
        execute("UPDATE ton_kho_nguyen_lieu SET ton_kho_thuc_te=:actual, so_luong_book=:held "
                "WHERE ma_nguyen_lieu='NL0001' AND ngay_ghi_nhan=(SELECT max(ngay_ghi_nhan) "
                "FROM ton_kho_nguyen_lieu WHERE ma_nguyen_lieu='NL0001')", actual=D(actual), held=D(held))

    def demand(available, purchase, name, forecast=None, incoming="0", processing="0"):
        data = call("/nhu-cau-nguyen-lieu/" + (forecast or args.forecast))
        line = next(row for row in data["chi_tiet"] if row["ma_nguyen_lieu"] == "NL0001")
        warehouse = call("/ton-kho-nguyen-lieu?latest_only=true&search=NL0001")[0]
        assert D(warehouse["ton_kho_kha_dung"]) == D(available)
        for key, expected in {"ton_kho_kha_dung": available, "so_luong_can_mua_kg": purchase,
                              "so_luong_dang_ve": incoming, "so_luong_dang_xu_ly": processing}.items():
            assert D(line[key]) == D(expected), (name, key, line[key], expected)
        results.append(dict(case=name, http_status=200, actual=warehouse["ton_kho_thuc_te"],
            held=warehouse["so_luong_book"], remaining=line["nhu_cau_con_lai_kg"],
            available=line["ton_kho_kha_dung"], incoming=line["so_luong_dang_ve"],
            processing=line["so_luong_dang_xu_ly"], purchase=line["so_luong_can_mua_kg"]))
        return line

    def preview():
        return call("/de-xuat-nhap-hang/xem-truoc", {
            "ma_lich_su_du_bao": args.forecast, "nguyen_lieu": ["NL0001"]})

    def proposal_payload(quantity):
        suggested = preview()["chi_tiet"][0]
        supplier = next(s for s in suggested["nha_cung_cap"] if s["ma_ncc"] == suggested["ma_ncc_de_xuat"])
        return {"ma_lich_su_du_bao": args.forecast, "ghi_chu": "Isolated stock availability regression",
            "chap_nhan_chua_xac_nhan": True, "ly_do_chua_xac_nhan": "Disposable test database only",
            "chi_tiet": [{"ma_nguyen_lieu": "NL0001", "ma_ncc": supplier["ma_ncc"],
                "so_luong_de_xuat_kg": quantity, "don_gia_du_kien": supplier["don_gia"]}]}

    with log_path.open("w") as logs:
        server = subprocess.Popen([sys.executable, "-m", "uvicorn", "src.main:app", "--host", "127.0.0.1",
                                   "--port", "8011"], env=environment, stdout=logs, stderr=logs)
        try:
            for _ in range(100):
                if server.poll() is not None:
                    raise RuntimeError("Isolated API failed to start; inspect test log")
                try:
                    call("/auth/me")
                    break
                except (urllib.error.URLError, ConnectionError):
                    time.sleep(.2)
            else:
                raise RuntimeError("Isolated API startup timed out")

            # Fixture values belong exclusively to this disposable clone.
            stock("615.98", "302.25")
            demand("313.73", "469.57", "Robusta: held stock counted once; old forecast does not consume free stock")
            suggested = preview()["chi_tiet"][0]
            assert D(suggested["so_luong_can_mua_kg"]) == D("469.57")
            payload = proposal_payload(suggested["so_luong_can_mua_kg"])
            saved = call("/de-xuat-nhap-hang", payload, expected=201)
            reread = call("/de-xuat-nhap-hang/" + saved["ma_de_xuat"])
            assert reread["ma_lich_su_du_bao"] == args.forecast
            assert D(reread["chi_tiet"][0]["so_luong_de_xuat_kg"]) == D("469.57")
            demand("313.73", "0", "Existing proposal covers same source", processing="469.57")
            error = call("/de-xuat-nhap-hang", payload, expected=409)
            results.append(dict(case="Default quantity persisted and duplicate rejected", create_http_status=201,
                duplicate_http_status=409, source=reread["ma_lich_su_du_bao"], quantity="469.57", error=error))
            execute("UPDATE de_xuat_nhap_hang SET trang_thai='TU_CHOI', nguoi_duyet='admin', "
                    "thoi_gian_duyet=CURRENT_TIMESTAMP, ly_do_tu_choi='Test fixture completed' "
                    "WHERE ma_de_xuat=:code", code=saved["ma_de_xuat"])

            stock("302.25", "302.25")
            demand("0", "783.30", "Zero free stock")
            stock("1200", "302.25")
            demand("897.75", "0", "Stock exceeds demand: show full available quantity")
            stock("615.98", "0")
            demand("615.98", "167.32", "No reservations")
            stock("615.98", "302.25")
            demand("313.73", "0", "Source-owned held quantity offsets demand only once", forecast="LSDB0011")

            # Proposal -> order transfers coverage rather than counting twice.
            pending = call("/de-xuat-nhap-hang", proposal_payload("100.00"), expected=201)
            demand("313.73", "369.57", "Pending proposal offsets once", processing="100")
            supplier = pending["chi_tiet"][0]["ma_ncc"]
            execute("INSERT INTO don_mua_nguyen_lieu (ma_don_mua,ma_ncc,ma_de_xuat,nguoi_tao,ngay_dat_hang,"
                    "ngay_du_kien_giao,trang_thai,nguoi_duyet,thoi_gian_duyet) VALUES "
                    "('DM_STOCK_TEST',:supplier,:proposal,'admin',"
                    "CURRENT_DATE,CURRENT_DATE,'DA_DUYET','admin',CURRENT_TIMESTAMP)",
                    supplier=supplier, proposal=pending["ma_de_xuat"])
            execute("INSERT INTO chi_tiet_don_mua (ma_chi_tiet_don_mua,ma_don_mua,ma_nguyen_lieu,"
                    "so_luong_mua,so_luong_thuc_nhan,don_gia_vnd_kg) VALUES "
                    "('CT_STOCK_TEST','DM_STOCK_TEST','NL0001',100,0,78000)")
            demand("313.73", "369.57", "Approved incoming order replaces proposal", incoming="100")
            execute("UPDATE chi_tiet_don_mua SET so_luong_thuc_nhan=40 WHERE ma_chi_tiet_don_mua='CT_STOCK_TEST'")
            stock("655.98", "302.25")
            demand("353.73", "369.57", "Partial receipt in physical stock; only outstanding order offsets", incoming="60")
            execute("UPDATE don_mua_nguyen_lieu SET trang_thai='TU_CHOI', ly_do_tu_choi='Test rejection' "
                    "WHERE ma_don_mua='DM_STOCK_TEST'")
            demand("353.73", "429.57", "Rejected order does not offset or reactivate transferred proposal")
            execute("UPDATE don_mua_nguyen_lieu SET trang_thai='DA_DUYET', ly_do_tu_choi=NULL "
                    "WHERE ma_don_mua='DM_STOCK_TEST'")
            execute("UPDATE de_xuat_nhap_hang SET ma_lich_su_du_bao='LSDB0011' WHERE ma_de_xuat=:code", code=pending["ma_de_xuat"])
            demand("353.73", "429.57", "Incoming linked to other source excluded")

            after = fingerprint(business_engine)
            assert before == after, "Business database changed during tests"
            report = dict(test_database=args.database, source=args.forecast, passed=True,
                business_tables_verified=len(before), business_data_unchanged=True, cases=results)
            Path(args.output).write_text(json.dumps(report, ensure_ascii=False, indent=2))
            print(json.dumps(report, ensure_ascii=False), flush=True)
        finally:
            server.terminate()
            server.wait(timeout=20)
            test_engine.dispose()


if __name__ == "__main__":
    main()
