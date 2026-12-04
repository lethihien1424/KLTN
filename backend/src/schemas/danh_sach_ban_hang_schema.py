# ###D:\KLTN_final1\KLTN\backend\src\schemas\danh_sach_ban_hang_schema.py
# from pydantic import BaseModel

# from src.schemas.du_lieu_ban_hang_schema import (
#     DuLieuBanHangCreateResponse,
# )


# class DongBanHangResponse(DuLieuBanHangCreateResponse):
#     pass


# class DanhSachBanHangResponse(BaseModel):
#     items: list[DongBanHangResponse]
#     total: int
#     page: int
#     page_size: int
from datetime import date
from decimal import Decimal
from pydantic import BaseModel, ConfigDict


class DongBanHangResponse(BaseModel):
    ma: str
    bang_luu: str
    ma_don_hang: str
    ma_san_pham: str
    ten_san_pham: str
    ngay_ban: date
    ngay_giao_hang: date | None = None
    so_luong: int
    don_gia: Decimal
    thanh_tien: Decimal
    trang_thai_don_hang: str
    trang_thai_san_xuat: str
    model_config = ConfigDict(from_attributes=True)


class DanhSachBanHangResponse(BaseModel):
    items: list[DongBanHangResponse]
    total: int
    page: int
    page_size: int
