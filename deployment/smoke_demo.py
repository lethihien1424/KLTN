"""Exercise login, weekly Prophet, saved history and material demand over HTTP.

Pass DEMO_USERNAME/DEMO_PASSWORD in secret environment for a hosted demo.
Only --prepare-local-clone may set a random password, guarded by the exact
temporary database hostname; it never changes credentials in the source DB.
"""
import argparse
from decimal import Decimal
import json
import os
from pathlib import Path
import secrets
import sys
import time
from urllib.error import HTTPError
from urllib.request import Request, urlopen
from urllib.parse import urlencode


def run(args, report):
    username = os.environ.get("DEMO_USERNAME", "admin")
    password = os.environ.get("DEMO_PASSWORD")
    if args.prepare_local_clone:
        from src.core.database import engine
        from src.core.security import hash_password
        from sqlalchemy import text
        if engine.url.host != "milano-render-db-check" or args.base_url != "http://127.0.0.1:10000":
            raise ValueError("Password preparation is allowed only on the isolated local clone")
        password = secrets.token_urlsafe(24)
        with engine.begin() as c:
            updated = c.execute(text("UPDATE users SET mat_khau=:pw WHERE ma_nguoi_dung=:user"),
                                {"pw":hash_password(password),"user":username})
            if updated.rowcount != 1:
                raise ValueError("Demo account not found")
    if not password:
        raise ValueError("DEMO_PASSWORD secret environment variable is required")
    token = None

    def request(path, payload=None):
        headers = {"Accept":"application/json"}
        if token:
            headers["Authorization"] = "Bearer " + token
        data = None
        if payload is not None:
            headers["Content-Type"] = "application/json"
            data = json.dumps(payload).encode()
        started = time.perf_counter()
        try:
            with urlopen(Request(args.base_url.rstrip('/')+path,data=data,headers=headers),timeout=900) as r:
                body = json.load(r)
                step = dict(path=path,status=r.status,seconds=round(time.perf_counter()-started,3))
        except HTTPError as exc:
            # No raw request body, credentials or server diagnostic in reports.
            report["steps"].append(dict(path=path,status=exc.code,seconds=round(time.perf_counter()-started,3)))
            raise RuntimeError(f"HTTP {exc.code} from {path}") from None
        report["steps"].append(step)
        return body

    health = request("/api/v1/health")
    if health.get("database") != "connected":
        raise ValueError("Database health check did not pass")
    login = request("/api/auth/login", {"ma_nguoi_dung":username,"mat_khau":password})
    token = login["access_token"]
    catalog = request("/api/du-bao/san-pham")
    report["catalog_products"] = len(catalog)
    sales = request("/api/du-lieu-ban-hang?page=1&page_size=5")
    report["sales_response_keys"] = list(sales) if isinstance(sales,dict) else ["list"]
    report["sales_total"] = sales.get("total") if isinstance(sales,dict) else len(sales)
    if not report["sales_total"]:
        raise ValueError("Demo sales data is empty")
    forecast_payload = {"so_tuan_du_bao": args.weeks}
    if args.product:
        forecast_payload["ma_san_pham"] = args.product
    forecast = request("/api/du-bao/nhu-cau", forecast_payload)
    run_id = forecast["ma_lich_su_du_bao"]
    report["forecast"] = dict(id=run_id,weeks=args.weeks,products=forecast["tong_san_pham"],
        training_start=forecast.get("ngay_bat_dau_huan_luyen"),training_end=forecast.get("ngay_ket_thuc_huan_luyen"),
        warnings=forecast.get("canh_bao",[]),total_quantities={x["ma_san_pham"]:x["tong_du_bao"] for x in forecast["ket_qua"]})
    expected_products = set(args.product or [row["ma_san_pham"] for row in catalog])
    if set(report["forecast"]["total_quantities"]) != expected_products:
        raise ValueError("Some requested products did not forecast successfully")
    reopened = request("/api/du-bao/lich-su/"+run_id)
    if reopened["ket_qua"] != forecast["ket_qua"]:
        raise ValueError("Reopened forecast differs from saved forecast")
    request("/api/du-bao/lich-su")
    demand = request("/api/nhu-cau-nguyen-lieu/"+run_id)
    request("/api/nhu-cau-nguyen-lieu/"+run_id+"/chi-tiet")
    report["material_demand_keys"] = list(demand)
    if args.details_dir:
        args.details_dir.mkdir(parents=True,exist_ok=True)
        (args.details_dir/"forecast.json").write_text(json.dumps(forecast,ensure_ascii=False),encoding="utf-8")
        (args.details_dir/"demand.json").write_text(json.dumps(demand,ensure_ascii=False),encoding="utf-8")
    if args.create_proposal:
        needs = [row for row in demand["chi_tiet"] if Decimal(row["so_luong_can_mua_kg"]) > 0]
        if not needs:
            raise ValueError("This forecast needs no purchase; select a representative workload with a shortage")
        material = needs[0]
        suggestions = request("/api/goi-y-nha-cung-cap?"+urlencode({
            "ma_nguyen_lieu":material["ma_nguyen_lieu"],"ma_lich_su_du_bao":run_id,
            "so_luong_can_mua":material["so_luong_can_mua_kg"]}))
        if not suggestions["nha_cung_cap"]:
            raise ValueError("No supplier available for the demo purchase proposal")
        supplier = suggestions["nha_cung_cap"][0]
        proposal = request("/api/de-xuat-nhap-hang",{
            "ma_lich_su_du_bao":run_id,"ghi_chu":"Kiểm thử demo triển khai Render + Neon",
            "chap_nhan_chua_xac_nhan":True,
            "ly_do_chua_xac_nhan":"Dữ liệu demo: kiểm thử tạo đề xuất, chưa liên hệ nhà cung cấp.",
            "chi_tiet":[{"ma_nguyen_lieu":material["ma_nguyen_lieu"],"ma_ncc":supplier["ma_ncc"],
                         "so_luong_de_xuat_kg":material["so_luong_can_mua_kg"],"don_gia_du_kien":supplier["don_gia"]}]})
        proposal_id = proposal["ma_de_xuat"]
        request("/api/de-xuat-nhap-hang/"+proposal_id)
        after = request("/api/nhu-cau-nguyen-lieu/"+run_id)
        updated = next(row for row in after["chi_tiet"] if row["ma_nguyen_lieu"]==material["ma_nguyen_lieu"])
        if Decimal(updated["so_luong_da_de_xuat_kg"]) <= 0:
            raise ValueError("Created proposal did not appear in material demand")
        report["proposal"] = dict(id=proposal_id,forecast=run_id,material=material["ma_nguyen_lieu"],
            quantity=material["so_luong_can_mua_kg"],status=proposal.get("trang_thai"))
    report["passed"] = True


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--base-url",required=True)
    p.add_argument("--weeks",type=int,default=5,choices=range(1,9))
    p.add_argument("--product", action="append", help="Forecast a product code. Repeat for multiple codes.")
    p.add_argument("--prepare-local-clone",action="store_true")
    p.add_argument("--create-proposal",action="store_true",help="Create one demo proposal, without approving or ordering")
    p.add_argument("--report",type=Path,required=True)
    p.add_argument("--details-dir",type=Path)
    args = p.parse_args()
    report = dict(base_url=args.base_url,scope="local-clone" if args.prepare_local_clone else "hosted",
                  passed=False,steps=[])
    start = time.perf_counter()
    try:
        run(args,report)
    except Exception as exc:
        report["error"] = f"{type(exc).__name__}: {exc}" if isinstance(exc,(ValueError,RuntimeError)) else type(exc).__name__
    finally:
        report["total_seconds"] = round(time.perf_counter()-start,3)
        for name in ("memory.peak","memory.max","memory.events"):
            path = Path("/sys/fs/cgroup")/name
            if path.exists():
                report[name] = path.read_text().strip()
        args.report.parent.mkdir(parents=True,exist_ok=True)
        args.report.write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding="utf-8")
    print(json.dumps(report,ensure_ascii=False))
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
