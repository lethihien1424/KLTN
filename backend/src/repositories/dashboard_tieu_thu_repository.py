##D:\KLTN_511\KLTN\backend\src\repositories\dashboard_tieu_thu_repository.py
from sqlalchemy import Date, cast, func, select
from src.models.lich_su_tieu_thu_model import LichSuTieuThu as H
from src.models.san_pham_model import SanPham as P

# Tổng hợp theo ngay_ban; không lọc trạng thái đơn hàng hoặc sản xuất.
class DashboardTieuThuRepository:
    @staticmethod
    def products(db, start, end):
        sales = (select(H.ma_san_pham, func.sum(H.so_luong_ban).label("quantity"))
                 .where(cast(H.ngay_ban, Date) >= start, cast(H.ngay_ban, Date) < end)
                 .group_by(H.ma_san_pham).subquery())
        return db.execute(select(P.ma_san_pham, P.ten_san_pham, P.don_vi_do_luong,
                                 func.coalesce(sales.c.quantity, 0).label("quantity"))
                          .outerjoin(sales, sales.c.ma_san_pham == P.ma_san_pham)
                          .order_by(P.ma_san_pham)).all()

    @staticmethod
    def weeks(db):
        monday = cast(func.date_trunc("week", H.ngay_ban), Date)
        return db.execute(select(monday.label("monday")).where(H.ngay_ban.is_not(None))
                          .group_by(monday).order_by(monday.desc())).scalars().all()

    @staticmethod
    def catalog(db):
        return db.execute(select(P.ma_san_pham, P.ten_san_pham, P.don_vi_do_luong)
                          .order_by(P.ma_san_pham)).all()
