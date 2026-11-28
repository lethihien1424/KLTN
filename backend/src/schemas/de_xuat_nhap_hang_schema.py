from datetime import date, datetime
from decimal import Decimal
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, field_serializer, model_validator

from src.schemas.don_mua_schema import DonMuaDetailResponse
from src.schemas.ly_do_schema import StatusReasonFields


Code = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=20)]
Quantity = Annotated[Decimal, Field(gt=0, max_digits=14, decimal_places=2, allow_inf_nan=False)]
TrangThaiDeXuat = Literal["CHO_DUYET", "DA_DUYET", "TU_CHOI"]
RejectionReason = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]


class ChiTietDeXuatInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    ma_nguyen_lieu: Code
    ma_ncc: Code
    so_luong_de_xuat_kg: Quantity
    don_gia_du_kien: Annotated[Decimal, Field(ge=0, max_digits=18, decimal_places=2, allow_inf_nan=False)] | None = None


class DeXuatNhapHangCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    ghi_chu: str | None = None
    ma_lich_su_du_bao: Code | None = None
    chap_nhan_chua_xac_nhan: bool = False
    ly_do_chua_xac_nhan: str | None = Field(default=None, max_length=2000)
    chi_tiet: list[ChiTietDeXuatInput] = Field(min_length=1)

    @model_validator(mode="after")
    def validate_unique_pairs(self):
        pairs = [(row.ma_nguyen_lieu, row.ma_ncc) for row in self.chi_tiet]
        if len(pairs) != len(set(pairs)):
            raise ValueError("Không được trùng nguyên liệu và nhà cung cấp trong đề xuất.")
        return self


class DeXuatNhapHangSummaryResponse(BaseModel):
    ma_lich_su_du_bao: str | None = None
    yeu_cau_xac_nhan: bool = False
    ly_do_chua_xac_nhan: str | None = None
    ma_de_xuat: str
    ngay_de_xuat_nhap_hang: date
    ngay_tao_de_xuat: datetime
    ghi_chu: str | None
    trang_thai: TrangThaiDeXuat
    nguoi_tao: str | None
    nguoi_duyet: str | None
    thoi_gian_duyet: datetime | None
    ly_do_tu_choi: str | None
    ly_do_tu_choi_id: str | None = None
    ghi_chu_tu_choi: str | None = None


class DeXuatTuChoiRequest(StatusReasonFields):
    model_config = ConfigDict(extra="forbid")


class DeXuatGuiDuyetLaiRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    chap_nhan_chua_xac_nhan: bool = False
    ly_do_chua_xac_nhan: str | None = Field(default=None, max_length=2000)
    chi_tiet: list[ChiTietDeXuatInput] = Field(min_length=1)

class TaoDonMuaTuDeXuatRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    ngay_du_kien_giao: date


class TaoDonMuaTuDeXuatResponse(BaseModel):
    ma_de_xuat: str
    don_mua: list[DonMuaDetailResponse]


class KiemTraCungUngResponse(BaseModel):
    ma_de_xuat: str
    ma_nguyen_lieu_ncc: str
    ma_ncc: str
    ten_ncc: str
    trang_thai_cung_ung: str
    xac_nhan: dict | None
    so_luong_cung_ung_con_lai: Decimal | None
    so_luong_da_phan_bo_khac: Decimal
    kiem_tra_luc: datetime


class ChiTietDeXuatResponse(BaseModel):
    so_luong_toi_da_hien_tai_kg: Decimal | None = None
    kiem_tra_cung_ung: KiemTraCungUngResponse | None = None
    ma_xac_nhan: str | None = None
    trang_thai_cung_ung: str | None = None
    ma_chi_tiet: str
    ma_nguyen_lieu: str
    ten_nguyen_lieu: str
    ma_ncc: str
    ten_ncc: str
    so_luong_de_xuat_kg: Decimal
    don_gia_du_kien: Decimal

    @field_serializer("so_luong_de_xuat_kg", "don_gia_du_kien")
    def serialize_amount(self, value: Decimal):
        return format(value, ".2f")


class DonMuaLienKetResponse(BaseModel):
    ma_don_mua: str
    ma_ncc: str
    trang_thai: str


class DeXuatNhapHangDetailResponse(DeXuatNhapHangSummaryResponse):
    chi_tiet: list[ChiTietDeXuatResponse]
    don_mua: list[DonMuaLienKetResponse] = Field(default_factory=list)


class DeXuatPreviewRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    ma_lich_su_du_bao: Code | None = None
    nguyen_lieu: list[Code] = Field(default_factory=list, max_length=200)

    @model_validator(mode="after")
    def validate_source(self):
        if not self.ma_lich_su_du_bao and not self.nguyen_lieu:
            raise ValueError("Chọn nguyên liệu hoặc một lần dự báo.")
        if len(self.nguyen_lieu) != len(set(self.nguyen_lieu)):
            raise ValueError("Không được chọn trùng nguyên liệu.")
        return self
