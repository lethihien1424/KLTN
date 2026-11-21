"""Verify Product Consumption Dashboard API and compare with direct DB queries."""
import sys
import json
import urllib.request
from datetime import date
from decimal import Decimal

from sqlalchemy import select, func, and_, desc
from src.core.database import SessionLocal
from src.core.security import create_access_token
from src.models.lich_su_tieu_thu_model import LichSuTieuThu
from src.models.san_pham_model import SanPham


def get_api(path, token):
    req = urllib.request.Request(f"http://localhost:8000{path}", headers={"Authorization": f"Bearer {token}"})
    with urllib.request.urlopen(req) as response:
        return json.loads(response.read().decode("utf-8"))


def run_checks():
    db = SessionLocal()
    token = create_access_token("admin", "ADMIN")

    print("=" * 60)
    print("1. TEST CASE: ONE DAY WITH DATA (2026-09-25)")
    print("=" * 60)
    target_day = date(2026, 9, 25)
    
    # Direct DB Query
    db_day_rows = db.execute(
        select(
            SanPham.ma_san_pham,
            SanPham.ten_san_pham,
            SanPham.don_vi_do_luong,
            func.coalesce(func.sum(LichSuTieuThu.so_luong_ban), 0).label("so_luong")
        )
        .outerjoin(
            LichSuTieuThu,
            and_(
                LichSuTieuThu.ma_san_pham == SanPham.ma_san_pham,
                LichSuTieuThu.ngay_ban.is_not(None),
                func.cast(LichSuTieuThu.ngay_ban, date) == target_day,
            )
        )
        .group_by(SanPham.ma_san_pham, SanPham.ten_san_pham, SanPham.don_vi_do_luong)
        .order_by(desc("so_luong"), SanPham.ma_san_pham.asc())
    ).all()
    
    db_day_sold = [r for r in db_day_rows if r.so_luong > 0]
    db_day_total = sum(int(r.so_luong) for r in db_day_rows)
    print(f"DB Direct: Total Qty = {db_day_total}")
    for r in db_day_sold:
        print(f"  - {r.ma_san_pham} ({r.ten_san_pham}): {r.so_luong} {r.don_vi_do_luong}")

    # API Call
    api_day = get_api("/api/dashboard/san-pham-tieu-thu?period_type=ngay&date=2026-09-25", token)
    print(f"API Result: Total Qty = {api_day['summary']['tong_so_luong']}, Unit = {api_day['unit']}")
    print(f"Period Label: {api_day['period_label']}")
    print(f"Top Product: {api_day['summary']['san_pham_ban_chay_nhat']}")
    print(f"Timeline Labels: {api_day['timeline_labels']}")
    print(f"Timeline Values: {api_day['timeline_values']}")
    assert api_day['summary']['tong_so_luong'] == db_day_total, "Total qty mismatch on Day!"
    print(">>> DAY TEST: MATCH CONFIRMED!")

    print("\n" + "=" * 60)
    print("2. TEST CASE: ONE MONTH WITH DATA (09/2026)")
    print("=" * 60)
    m_start = date(2026, 9, 1)
    m_end = date(2026, 9, 30)
    
    # Direct DB Query
    db_month_rows = db.execute(
        select(
            SanPham.ma_san_pham,
            SanPham.ten_san_pham,
            SanPham.don_vi_do_luong,
            func.coalesce(func.sum(LichSuTieuThu.so_luong_ban), 0).label("so_luong")
        )
        .outerjoin(
            LichSuTieuThu,
            and_(
                LichSuTieuThu.ma_san_pham == SanPham.ma_san_pham,
                LichSuTieuThu.ngay_ban.is_not(None),
                func.cast(LichSuTieuThu.ngay_ban, date) >= m_start,
                func.cast(LichSuTieuThu.ngay_ban, date) <= m_end,
            )
        )
        .group_by(SanPham.ma_san_pham, SanPham.ten_san_pham, SanPham.don_vi_do_luong)
        .order_by(desc("so_luong"), SanPham.ma_san_pham.asc())
    ).all()
    
    db_month_sold = [r for r in db_month_rows if r.so_luong > 0]
    db_month_total = sum(int(r.so_luong) for r in db_month_rows)
    print(f"DB Direct: Total Qty = {db_month_total}")
    for r in db_month_sold[:5]:
        print(f"  - Top: {r.ma_san_pham} ({r.ten_san_pham}): {r.so_luong} {r.don_vi_do_luong}")

    # API Call
    api_month = get_api("/api/dashboard/san-pham-tieu-thu?period_type=thang&year=2026&month=9", token)
    print(f"API Result: Total Qty = {api_month['summary']['tong_so_luong']}, Unit = {api_month['unit']}")
    print(f"Period Label: {api_month['period_label']}")
    print(f"Best seller: {api_month['summary']['san_pham_ban_chay_nhat']['ten_san_pham']} ({api_month['summary']['san_pham_ban_chay_nhat']['so_luong_ban']} {api_month['unit']})")
    print(f"Timeline points count (days in Sep): {len(api_month['timeline_labels'])}")
    print(f"Timeline sum: {sum(api_month['timeline_values'])}")
    assert api_month['summary']['tong_so_luong'] == db_month_total, "Total qty mismatch on Month!"
    assert sum(api_month['timeline_values']) == db_month_total, "Timeline sum mismatch on Month!"
    print(">>> MONTH TEST: MATCH CONFIRMED!")

    print("\n" + "=" * 60)
    print("3. TEST CASE: ONE YEAR WITH DATA (2026)")
    print("=" * 60)
    y_start = date(2026, 1, 1)
    y_end = date(2026, 12, 31)
    
    # Direct DB Query
    db_year_rows = db.execute(
        select(
            SanPham.ma_san_pham,
            SanPham.ten_san_pham,
            SanPham.don_vi_do_luong,
            func.coalesce(func.sum(LichSuTieuThu.so_luong_ban), 0).label("so_luong")
        )
        .outerjoin(
            LichSuTieuThu,
            and_(
                LichSuTieuThu.ma_san_pham == SanPham.ma_san_pham,
                LichSuTieuThu.ngay_ban.is_not(None),
                func.cast(LichSuTieuThu.ngay_ban, date) >= y_start,
                func.cast(LichSuTieuThu.ngay_ban, date) <= y_end,
            )
        )
        .group_by(SanPham.ma_san_pham, SanPham.ten_san_pham, SanPham.don_vi_do_luong)
        .order_by(desc("so_luong"), SanPham.ma_san_pham.asc())
    ).all()
    
    db_year_sold = [r for r in db_year_rows if r.so_luong > 0]
    db_year_total = sum(int(r.so_luong) for r in db_year_rows)
    print(f"DB Direct: Total Qty = {db_year_total}")
    for r in db_year_sold[:5]:
        print(f"  - Top: {r.ma_san_pham} ({r.ten_san_pham}): {r.so_luong} {r.don_vi_do_luong}")

    # API Call
    api_year = get_api("/api/dashboard/san-pham-tieu-thu?period_type=nam&year=2026", token)
    print(f"API Result: Total Qty = {api_year['summary']['tong_so_luong']}, Unit = {api_year['unit']}")
    print(f"Period Label: {api_year['period_label']}")
    print(f"Best seller: {api_year['summary']['san_pham_ban_chay_nhat']['ten_san_pham']} ({api_year['summary']['san_pham_ban_chay_nhat']['so_luong_ban']} {api_year['unit']})")
    print(f"Timeline points count (12 months): {len(api_year['timeline_labels'])}")
    print(f"Timeline sum: {sum(api_year['timeline_values'])}")
    assert api_year['summary']['tong_so_luong'] == db_year_total, "Total qty mismatch on Year!"
    assert sum(api_year['timeline_values']) == db_year_total, "Timeline sum mismatch on Year!"
    print(">>> YEAR TEST: MATCH CONFIRMED!")

    print("\n" + "=" * 60)
    print("4. TEST CASE: NO DATA (2030-01-01 / Year 2030)")
    print("=" * 60)
    api_empty_day = get_api("/api/dashboard/san-pham-tieu-thu?period_type=ngay&date=2030-01-01", token)
    print(f"Empty Day: Total Qty = {api_empty_day['summary']['tong_so_luong']}")
    print(f"Empty Day: Best seller = {api_empty_day['summary']['san_pham_ban_chay_nhat']}")
    print(f"Empty Day: Products count = {len(api_empty_day['all_products'])}")
    assert api_empty_day['summary']['tong_so_luong'] == 0
    assert api_empty_day['summary']['san_pham_ban_chay_nhat'] is None

    api_empty_year = get_api("/api/dashboard/san-pham-tieu-thu?period_type=nam&year=2030", token)
    print(f"Empty Year: Total Qty = {api_empty_year['summary']['tong_so_luong']}")
    print(f"Empty Year: Best seller = {api_empty_year['summary']['san_pham_ban_chay_nhat']}")
    print(f"Empty Year: Timeline values = {api_empty_year['timeline_values']}")
    assert api_empty_year['summary']['tong_so_luong'] == 0
    assert api_empty_year['summary']['san_pham_ban_chay_nhat'] is None
    assert all(v == 0 for v in api_empty_year['timeline_values'])
    print(">>> EMPTY PERIOD TEST: SUCCESSFUL (No error, returns 0s and empty states cleanly)!")

    print("\n" + "=" * 60)
    print("ALL VERIFICATIONS PASSED SUCCESSFULLY!")
    print("=" * 60)

    db.close()


if __name__ == "__main__":
    run_checks()
