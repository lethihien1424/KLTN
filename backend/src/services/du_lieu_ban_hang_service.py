###D:\KLTN_final1\KLTN\backend\src\services\du_lieu_ban_hang_service.py
import logging
from decimal import Decimal

from fastapi import HTTPException
from pydantic import ValidationError
from sqlalchemy import func, select, text
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session

from src.models.ke_hoach_san_xuat_model import KeHoachSanXuat
from src.models.lich_su_tieu_thu_model import LichSuTieuThu
from src.repositories.du_lieu_ban_hang_repository import DuLieuBanHangRepository
from src.schemas.du_lieu_ban_hang_schema import (
    DanhMucBanHangResponse, DuLieuBanHangCreateRequest,
    DuLieuBanHangCreateResponse, SanPhamBanHangOption,
)

logger = logging.getLogger(__name__)


def lock_sales_writes(db: Session):
    # PostgreSQL: serialize the duplicate-order check and sales inserts.
    db.execute(text("LOCK TABLE lich_su_tieu_thu IN SHARE ROW EXCLUSIVE MODE"))


class DuLieuBanHangService:
    def __init__(self):
        self.repository = DuLieuBanHangRepository()

    def get_catalog(self, db: Session) -> DanhMucBanHangResponse:
        return DanhMucBanHangResponse(san_pham=[
            SanPhamBanHangOption(ma=row.ma_san_pham, ten=row.ten_san_pham,
                                don_gia=row.don_gia, don_vi_tien_te=row.don_vi_tien_te)
            for row in self.repository.get_products(db)
        ])

    @staticmethod
    def _response(db, model, product_name, total=None):
        if total is None:
            total = db.scalar(select(func.sum(LichSuTieuThu.so_luong_ban * LichSuTieuThu.don_gia))
                          .where(LichSuTieuThu.ma_don_hang == model.ma_don_hang))
        return DuLieuBanHangCreateResponse(
            ma=model.ma_lich_su, bang_luu="lich_su_tieu_thu",
            ma_don_hang=model.ma_don_hang, ma_san_pham=model.ma_san_pham,
            ten_san_pham=product_name, ngay_ban=model.ngay_ban,
            ngay_giao_hang=model.ngay_giao_hang, so_luong=model.so_luong_ban,
            don_gia=model.don_gia, thanh_tien=total if total is not None else Decimal("0"),
            trang_thai_don_hang=model.trang_thai_don_hang,
            trang_thai_san_xuat=model.trang_thai_san_xuat,
        )

    def create(self, db: Session, payload: DuLieuBanHangCreateRequest):
        return self._save(db, payload, ma=None)

    def create_order(self, db: Session, payloads: list[DuLieuBanHangCreateRequest]):
        if not payloads:
            raise HTTPException(422, "Đơn hàng phải có ít nhất một sản phẩm.")
        first = payloads[0]
        if any((p.ma_don_hang, p.ngay_ban, p.ngay_giao_hang, p.trang_thai_don_hang) !=
               (first.ma_don_hang, first.ngay_ban, first.ngay_giao_hang, first.trang_thai_don_hang) for p in payloads):
            raise HTTPException(422, "Các sản phẩm phải thuộc cùng đơn, ngày bán, ngày giao và trạng thái.")
        if len({p.ma_san_pham for p in payloads}) != len(payloads):
            raise HTTPException(422, "Không được lặp mã sản phẩm trong một đơn hàng.")
        try:
            lock_sales_writes(db)
            if self.repository.get_existing_order_ids(db, {first.ma_don_hang}):
                raise HTTPException(409, f"Mã đơn hàng '{first.ma_don_hang}' đã tồn tại.")
            for payload in payloads:
                self.save_in_transaction(db, payload, return_response=False)
            result = self.get_detail(db, first.ma_don_hang)
            db.commit()
            return result
        except HTTPException:
            db.rollback()
            raise
        except IntegrityError as exc:
            db.rollback()
            raise HTTPException(409, "Dữ liệu bị trùng hoặc vi phạm ràng buộc database.") from exc
        except Exception as exc:
            db.rollback()
            logger.exception("Không thể lưu đơn hàng.")
            raise HTTPException(500, "Không thể lưu đơn hàng lúc này.") from exc

    def update(self, db: Session, ma: str, payload: DuLieuBanHangCreateRequest):
        return self._save(db, payload, ma=ma)

    def _save(self, db, payload, ma):
        try:
            lock_sales_writes(db)
            if ma is None and self.repository.get_existing_order_ids(db, {payload.ma_don_hang}):
                raise HTTPException(409, f"Mã đơn hàng '{payload.ma_don_hang}' đã tồn tại.")
            response = self.save_in_transaction(db, payload, ma=ma)
            db.commit()
            return response
        except HTTPException:
            db.rollback()
            raise
        except ValidationError as exc:
            db.rollback()
            logger.exception("Dữ liệu trả về không hợp lệ.")
            raise HTTPException(500, "Không thể chuẩn hóa kết quả lưu đơn hàng.") from exc
        except IntegrityError as exc:
            db.rollback()
            code = getattr(exc.orig, "pgcode", None) or getattr(exc.orig, "sqlstate", None)
            raise HTTPException(409 if code == "23505" else 400,
                "Dữ liệu bị trùng mã hoặc vi phạm ràng buộc database." if code == "23505"
                else "Dữ liệu không đáp ứng ràng buộc database.") from exc
        except SQLAlchemyError as exc:
            db.rollback()
            logger.exception("Không thể lưu dữ liệu bán hàng.")
            raise HTTPException(500, "Không thể lưu đơn hàng lúc này.") from exc
        except Exception:
            db.rollback()
            raise

    def save_in_transaction(self, db: Session, payload: DuLieuBanHangCreateRequest,
                            ma: str | None = None, use_product_price: bool = False,
                            return_response: bool = True):
        # use_product_price retained for old callers; don_gia is now mandatory.
        model = None
        plan = None
        if ma is not None:
            model = self.repository.get_order(db, ma)
            if model is None:
                raise HTTPException(404, "Không tìm thấy đơn hàng.")
            if model.trang_thai_don_hang != "CHO_GIAO_HANG":
                raise HTTPException(409, "Đơn đã giao chỉ được xem.")
            if model.trang_thai_san_xuat != "CHO_SAN_XUAT":
                raise HTTPException(409, "Đơn đã đưa vào sản xuất, không được sửa.")
            if model.ma_ke_hoach_nguon is not None:
                plan = self.repository.get_plan(db, model.ma_ke_hoach_nguon)
                if plan is None:
                    raise HTTPException(409, "Không tìm thấy KHSX liên kết với đơn.")
            else:
                plan = self.repository.plan_for_pair(db, model.ma_don_hang, model.ma_san_pham)
            if plan is not None and plan.trang_thai_san_xuat != "CHO_SAN_XUAT":
                raise HTTPException(409, "Kế hoạch đã bắt đầu hoặc hoàn tất sản xuất.")
            # No direct delivery-status transition via editing a pending production plan.
            if payload.trang_thai_don_hang != model.trang_thai_don_hang:
                raise HTTPException(409, "Không đổi trạng thái giao hàng tại chức năng chỉnh sửa này.")
            # Fail closed until the project's booking/issue logic is verified.
            if any((
                payload.ma_don_hang != model.ma_don_hang,
                payload.ma_san_pham != model.ma_san_pham,
                payload.ngay_ban != model.ngay_ban,
                payload.ngay_giao_hang != model.ngay_giao_hang,
                payload.so_luong != model.so_luong_ban,
            )):
                raise HTTPException(409, "Chỉ được sửa đơn giá; các thông tin khác có thể ảnh hưởng sản xuất hoặc book nguyên liệu.")
        product = self.repository.get_product(db, payload.ma_san_pham)
        if product is None:
            raise HTTPException(400, "Mã sản phẩm không tồn tại.")
        if self.repository.order_exists(db, payload.ma_don_hang, payload.ma_san_pham, exclude_id=ma):
            raise HTTPException(409, "Mã đơn và sản phẩm đã tồn tại.")
        other_plan = self.repository.plan_for_pair(db, payload.ma_don_hang, payload.ma_san_pham)
        if other_plan is not None and (plan is None or other_plan.ma_ke_hoach != plan.ma_ke_hoach):
            raise HTTPException(409, "Mã đơn và sản phẩm đã tồn tại trong KHSX.")
        delivered = payload.trang_thai_don_hang == "DA_GIAO_HANG"
        if model is None:
            model = LichSuTieuThu()
            db.add(model)
        model.ma_don_hang = payload.ma_don_hang
        model.ma_san_pham = payload.ma_san_pham
        model.ngay_ban = payload.ngay_ban
        model.ngay_giao_hang = payload.ngay_giao_hang
        model.so_luong_ban = payload.so_luong
        model.don_gia = payload.don_gia
        model.trang_thai_don_hang = payload.trang_thai_don_hang
        model.trang_thai_san_xuat = "DA_SAN_XUAT" if delivered else "CHO_SAN_XUAT"
        if not delivered and plan is None:
            plan = KeHoachSanXuat()
            db.add(plan)
        if plan is not None:
            plan.ma_don_hang = payload.ma_don_hang
            plan.ma_san_pham = payload.ma_san_pham
            plan.ngay_ban = payload.ngay_ban
            plan.so_luong = payload.so_luong
            # plan.gia_goc = payload.don_gia  # KHSX still uses gia_goc in the supplied SQL.
            plan.trang_thai_san_xuat = model.trang_thai_san_xuat
            db.flush()
            model.ma_ke_hoach_nguon = plan.ma_ke_hoach
        db.flush()
        if return_response:
            return self._response(db, model, product.ten_san_pham)
        return None


    def get_detail(self, db: Session, order_id: str):
        rows = self.repository.get_order_rows(db, order_id)
        if not rows:
            raise HTTPException(404, "Không tìm thấy đơn hàng.")
        total = sum((row.so_luong_ban * row.don_gia for row in rows), Decimal("0"))
        return [self._response(db, row, self.repository.get_product(db, row.ma_san_pham).ten_san_pham, total) for row in rows]

    def delete(self, db: Session, order_id: str) -> None:
        try:
            lock_sales_writes(db)
            rows = self.repository.get_order_rows(db, order_id, lock=True)
            if not rows:
                raise HTTPException(404, "Không tìm thấy đơn hàng.")
            for row in rows:
                if (row.trang_thai_don_hang != "CHO_GIAO_HANG" or
                    row.trang_thai_san_xuat != "CHO_SAN_XUAT" or
                    row.ma_ke_hoach_nguon is not None or
                    self.repository.plan_for_pair(db, row.ma_don_hang, row.ma_san_pham) is not None):
                    raise HTTPException(409, "Không được xóa đơn đã giao, đã sản xuất hoặc đã liên kết kế hoạch sản xuất.")
            for row in rows:
                db.delete(row)
            db.commit()
        except HTTPException:
            db.rollback()
            raise
        except IntegrityError as exc:
            db.rollback()
            raise HTTPException(409, "Đơn hàng còn dữ liệu liên quan, không thể xóa.") from exc
        except Exception:
            db.rollback()
            logger.exception("Không thể xóa đơn hàng.")
            raise
