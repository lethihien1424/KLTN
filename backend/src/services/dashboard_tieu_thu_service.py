###D:\KLTN_511\KLTN\backend\src\services\dashboard_tieu_thu_service.py
from collections import defaultdict
from datetime import date, timedelta
from src.repositories.dashboard_tieu_thu_repository import DashboardTieuThuRepository as Repo


def resolve_period(period, selected_date=None, week_start=None, year=None, month=None):
    if period == "ngay":
        if selected_date is None:
            raise ValueError("Vui lòng chọn ngày.")
        start = selected_date
        end = start + timedelta(days=1)
    elif period == "tuan":
        if week_start is None or week_start.weekday() != 0:
            raise ValueError("Ngày bắt đầu tuần phải là thứ Hai.")
        start = week_start
        end = start + timedelta(days=7)
    elif period == "thang":
        if year is None or month is None:
            raise ValueError("Vui lòng chọn tháng và năm.")
        start = date(year, month, 1)
        end = date(year + 1, 1, 1) if month == 12 else date(year, month + 1, 1)
    elif period == "nam":
        if year is None:
            raise ValueError("Vui lòng chọn năm.")
        start, end = date(year, 1, 1), date(year + 1, 1, 1)
    else:
        raise ValueError("Loại kỳ không hợp lệ.")
    return start, end


class DashboardTieuThuService:
    @staticmethod
    def consumption(db, period_type, selected_date=None, week_start=None, year=None, month=None):
        start, end = resolve_period(period_type, selected_date, week_start, year, month)
        products = []
        totals = defaultdict(float)
        for row in Repo.products(db, start, end):
            unit = row.don_vi_do_luong or "Chưa khai báo"
            quantity = float(row.quantity or 0)
            products.append(dict(ma_san_pham=row.ma_san_pham, ten_san_pham=row.ten_san_pham,
                                 don_vi_tinh=unit, so_luong_ban=quantity))
            totals[unit] += quantity
        products.sort(key=lambda p: (-p["so_luong_ban"], p["ma_san_pham"]))
        return dict(period_type=period_type, start_date=start, end_date=end-timedelta(days=1),
                    products=products, totals_by_unit=dict(totals),
                    sold_product_count=sum(p["so_luong_ban"] > 0 for p in products))

    @staticmethod
    def weeks(db):
        result = []
        for start in Repo.weeks(db):
            end = start + timedelta(days=6)
            iso = start.isocalendar()
            result.append(dict(start_date=start, end_date=end,
                label=f"Tuần {iso.week:02d}/{iso.year}: {start:%d/%m/%Y} – {end:%d/%m/%Y}"))
        return result

    @staticmethod
    def catalog(db):
        products = [dict(ma_san_pham=p.ma_san_pham, ten_san_pham=p.ten_san_pham,
                         don_vi_tinh=p.don_vi_do_luong or "Chưa khai báo") for p in Repo.catalog(db)]
        return dict(products=products, total_products=len(products))
