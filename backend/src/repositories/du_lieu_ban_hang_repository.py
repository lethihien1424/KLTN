###D:\KLTN\KLTN\backend\src\repositories\du_lieu_ban_hang_repository.py
from sqlalchemy import select
from sqlalchemy.orm import Session
from src.models.ke_hoach_san_xuat_model import KeHoachSanXuat
from src.models.lich_su_tieu_thu_model import LichSuTieuThu
from src.models.san_pham_model import SanPham


class DuLieuBanHangRepository:
    @staticmethod
    def get_products(db: Session) -> list[SanPham]:
        # Include historical/inactive products for correcting older sales records.
        return db.scalars(select(SanPham).order_by(SanPham.ma_san_pham)).all()

    @staticmethod
    def get_product(db: Session, product_id: str) -> SanPham | None:
        return db.get(SanPham, product_id)

    @staticmethod
    def get_order(db: Session, ma: str) -> LichSuTieuThu | None:
        return db.scalar(select(LichSuTieuThu).where(LichSuTieuThu.ma_lich_su == ma).with_for_update())

    @staticmethod
    def get_plan(db: Session, ma: str) -> KeHoachSanXuat | None:
        return db.scalar(select(KeHoachSanXuat).where(KeHoachSanXuat.ma_ke_hoach == ma).with_for_update())

    @staticmethod
    def plan_for_pair(db: Session, order_id: str, product_id: str) -> KeHoachSanXuat | None:
        return db.scalars(select(KeHoachSanXuat).where(
            KeHoachSanXuat.ma_don_hang == order_id,
            KeHoachSanXuat.ma_san_pham == product_id,
        ).with_for_update()).first()

    @staticmethod
    def order_exists(db: Session, order_id: str, product_id: str,
                     exclude_id: str | None = None) -> bool:
        query = select(LichSuTieuThu.ma_lich_su).where(
            LichSuTieuThu.ma_don_hang == order_id,
            LichSuTieuThu.ma_san_pham == product_id,
        )
        if exclude_id is not None:
            query = query.where(LichSuTieuThu.ma_lich_su != exclude_id)
        return db.scalar(query.limit(1)) is not None

    @staticmethod
    def get_existing_order_ids(db: Session, order_ids: set[str]) -> set[str]:
        if not order_ids:
            return set()
        return set(db.scalars(select(LichSuTieuThu.ma_don_hang).where(
            LichSuTieuThu.ma_don_hang.in_(order_ids)).distinct()).all())

    @staticmethod
    def get_order_rows(db: Session, order_id: str, *, lock: bool = False):
        stmt = select(LichSuTieuThu).where(LichSuTieuThu.ma_don_hang == order_id).order_by(LichSuTieuThu.ma_lich_su)
        if lock:
            stmt = stmt.with_for_update()
        return list(db.scalars(stmt).all())
