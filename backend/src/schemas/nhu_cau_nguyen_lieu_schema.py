from decimal import Decimal
from datetime import date
from typing import Literal

from pydantic import BaseModel, Field, field_serializer


class DemandReceipt(BaseModel):
    ma_phieu_nhan: str
    ma_phieu_nhap: str
    ngay_nhan: date
    so_luong_kg: Decimal
    don_gia: Decimal | None
    don_vi: str
    thanh_tien: Decimal | None


class DemandPlan(BaseModel):
    ma_ke_hoach: str
    nhu_cau_kg: Decimal
    dang_giu_kg: Decimal
    da_xuat_kg: Decimal
    da_huy: str


class DemandStockAllocation(BaseModel):
    nguon: str
    so_luong_kg: Decimal


class DemandPurchaseDocument(BaseModel):
    loai: Literal["DE_XUAT", "DON_MUA"]
    ma_chung_tu: str
    ma_de_xuat: str | None = None
    trang_thai: str
    ma_ncc: str | None
    ten_ncc: str | None
    don_gia: Decimal | None
    thanh_tien: Decimal | None
    da_chuyen_don: bool = False
    lan_nhan: list[DemandReceipt] = Field(default_factory=list)
    so_luong_de_xuat_kg: Decimal
    so_luong_dat_kg: Decimal
    so_luong_nhan_kg: Decimal
    dang_xu_ly_kg: Decimal
    cho_nhan_kg: Decimal
    phieu_nhan: list[str]

    @field_serializer("so_luong_de_xuat_kg", "so_luong_dat_kg", "so_luong_nhan_kg", "dang_xu_ly_kg", "cho_nhan_kg")
    def serialize_quantity(self, value: Decimal):
        return format(value, "f")


class NhuCauNguyenLieuItemResponse(BaseModel):
    ma_nguyen_lieu: str
    ten_nguyen_lieu: str
    nhu_cau_du_bao_kg: Decimal
    nhu_cau_con_lai_kg: Decimal
    so_luong_dang_xu_ly: Decimal
    ton_kho_kha_dung: Decimal
    so_luong_dang_ve: Decimal
    so_luong_thieu_kg: Decimal
    so_luong_can_mua_kg: Decimal
    trang_thai_mua_hang: Literal["DA_DAP_UNG", "DANG_XU_LY_MUA", "CHO_NHAN_HANG", "CAN_MUA_THEM"]
    da_mua_va_nhan_du: bool
    so_luong_da_de_xuat_kg: Decimal
    so_luong_da_dat_kg: Decimal
    so_luong_da_nhan_kg: Decimal
    so_luong_dang_giu_kg: Decimal
    so_luong_da_xuat_san_xuat_kg: Decimal
    chung_tu_mua_hang: list[DemandPurchaseDocument] = Field(default_factory=list)
    nhu_cau_goc_kg: str
    nhu_cau_da_chot_kg: Decimal
    ton_kho_kha_dung_toan_kho_kg: Decimal
    ton_phan_bo_nguon_khac_kg: Decimal
    ke_hoach_lien_quan: list[DemandPlan]
    phan_bo_ton_kho: list[DemandStockAllocation] = Field(default_factory=list)
    cach_tinh: str

    @field_serializer(
        "nhu_cau_du_bao_kg", "nhu_cau_con_lai_kg", "so_luong_dang_xu_ly", "ton_kho_kha_dung",
        "so_luong_dang_ve", "so_luong_thieu_kg",
        "so_luong_can_mua_kg",
        "so_luong_da_de_xuat_kg", "so_luong_da_dat_kg", "so_luong_da_nhan_kg",
        "so_luong_dang_giu_kg", "so_luong_da_xuat_san_xuat_kg",
        "nhu_cau_da_chot_kg", "ton_kho_kha_dung_toan_kho_kg", "ton_phan_bo_nguon_khac_kg",
    )
    def serialize_quantity(self, value: Decimal):
        return format(value, "f")


class NhuCauNguyenLieuResponse(BaseModel):
    ma_lich_su_du_bao: str
    chi_tiet: list[NhuCauNguyenLieuItemResponse]
    da_doi_chieu_ngay_san_xuat: bool = False
    canh_bao_tien_do: str = "Chưa có ngày cần sản xuất để đối chiếu. Hàng đang về chỉ dùng tính tổng lượng cần mua; chưa xác nhận đủ nguyên liệu đúng hạn."
