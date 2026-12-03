####D:\KLTN_final1\KLTN\backend\src\services\danh_sach_ban_hang_service.py
from datetime import date
from fastapi import HTTPException
from sqlalchemy.orm import Session
from src.repositories.danh_sach_ban_hang_repository import DanhSachBanHangRepository
from src.schemas.danh_sach_ban_hang_schema import DanhSachBanHangResponse, DongBanHangResponse


class DanhSachBanHangService:
    @staticmethod
    def get_list(db: Session, search: str | None, trang_thai: str | None,
                 page: int, page_size: int, tu_ngay: date | None = None, den_ngay: date | None = None) -> DanhSachBanHangResponse:
        if tu_ngay and den_ngay and tu_ngay > den_ngay:
            raise HTTPException(422, "Từ ngày không được sau đến ngày.")
        items, total = DanhSachBanHangRepository.get_list(db=db, search=search,
            trang_thai=trang_thai, page=page, page_size=page_size, tu_ngay=tu_ngay, den_ngay=den_ngay)
        return DanhSachBanHangResponse(items=[DongBanHangResponse.model_validate(item) for item in items],
                                      total=total, page=page, page_size=page_size)
