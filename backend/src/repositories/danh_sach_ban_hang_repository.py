####D:\KLTN\KLTN\backend\src\repositories\danh_sach_ban_hang_repository.py
from datetime import date
from sqlalchemy import Numeric, String, cast, func, literal, or_, select
from sqlalchemy.orm import Session, aliased
from src.models.lich_su_tieu_thu_model import LichSuTieuThu
from src.models.san_pham_model import SanPham


class DanhSachBanHangRepository:
    @staticmethod
    def get_list(db: Session, search: str | None, trang_thai: str | None,
                 page: int, page_size: int, tu_ngay: date | None = None,
                 den_ngay: date | None = None) -> tuple[list[dict], int]:
        sale = LichSuTieuThu
        filters = []
        if search and search.strip():
            keyword = search.strip().lower()
            filters.append(or_(
                func.lower(sale.ma_don_hang).contains(keyword, autoescape=True),
                func.lower(sale.ma_san_pham).contains(keyword, autoescape=True),
                func.lower(SanPham.ten_san_pham).contains(keyword, autoescape=True),
            ))
        if trang_thai:
            filters.append(sale.trang_thai_don_hang == trang_thai)
        if tu_ngay is not None:
            filters.append(sale.ngay_ban >= tu_ngay)
        if den_ngay is not None:
            filters.append(sale.ngay_ban <= den_ngay)
        base = select(sale.ma_lich_su).join(SanPham, SanPham.ma_san_pham == sale.ma_san_pham).where(*filters)
        total = db.scalar(select(func.count()).select_from(base.subquery())) or 0
        if not total:
            return [], 0
        rows = (select(
            sale.ma_lich_su.label("ma"), literal("lich_su_tieu_thu", type_=String(30)).label("bang_luu"),
            sale.ma_don_hang, sale.ma_san_pham, SanPham.ten_san_pham,
            sale.ngay_ban, sale.ngay_giao_hang, sale.so_luong_ban.label("so_luong"),
            sale.don_gia, sale.trang_thai_don_hang, sale.trang_thai_san_xuat,
        ).select_from(sale).join(SanPham, SanPham.ma_san_pham == sale.ma_san_pham)
          .where(*filters).order_by(sale.ngay_ban.desc(), sale.ma_don_hang, sale.ma_san_pham, sale.ma_lich_su)
          .offset((page - 1) * page_size).limit(page_size).cte("sales_page"))
        other = aliased(LichSuTieuThu)
        totals = (select(other.ma_don_hang.label("order_id"),
            cast(func.sum(other.so_luong_ban * other.don_gia), Numeric(30, 2)).label("thanh_tien"))
            .where(other.ma_don_hang.in_(select(rows.c.ma_don_hang)))
            .group_by(other.ma_don_hang).subquery())
        statement = (select(rows, totals.c.thanh_tien)
            .join(totals, totals.c.order_id == rows.c.ma_don_hang)
            .order_by(rows.c.ngay_ban.desc(), rows.c.ma_don_hang, rows.c.ma_san_pham, rows.c.ma))
        return [dict(row) for row in db.execute(statement).mappings().all()], total
