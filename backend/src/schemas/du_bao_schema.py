# # ### D:\KLTN\KLTN\backend\src\schemas\du_bao_schema.py
# from datetime import date, datetime
# from typing import Any
# from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

# class DuBaoRequest(BaseModel):
#     model_config = ConfigDict(extra='forbid')
#     so_tuan_du_bao: int = Field(default=4, ge=1, le=52, strict=True)
#     ma_san_pham: list[str] | None = Field(default=None, min_length=1, max_length=20)

#     @field_validator('ma_san_pham')
#     @classmethod
#     def kiem_tra_san_pham(cls, value):
#         if value is not None:
#             value = [x.strip() for x in value]
#             if any(not x for x in value) or len(set(value)) != len(value):
#                 raise ValueError('Mã sản phẩm không được trống hoặc trùng.')
#         return value

# class ChiTietDuBaoResponse(BaseModel):
#     tu_ngay: date
#     den_ngay: date
#     so_luong_du_bao: int = Field(ge=0)
#     can_duoi: int = Field(ge=0)
#     can_tren: int = Field(ge=0)
#     so_luong_du_bao_kg: float | None = Field(default=None, ge=0)
#     ngay_le: list[str] = Field(default_factory=list)
#     # Trường tương thích snapshot lịch sử cũ, không tính mới.
#     ky_truoc: int | None = None
#     loai_ky_truoc: str | None = None
#     ky_truoc_tu_ngay: date | None = None
#     cung_ky: int | None = None
#     chenh_lech: int | None = None
#     ty_le_thay_doi: float | None = None
#     yeu_to: list[dict[str, Any]] = Field(default_factory=list)

#     @model_validator(mode='after')
#     def kiem_tra(self):
#         if self.den_ngay < self.tu_ngay or self.can_duoi > self.can_tren:
#             raise ValueError('Khoảng dự báo không hợp lệ.')
#         return self

# class DuBaoSanPhamResponse(BaseModel):
#     ma_san_pham: str
#     ten_san_pham: str | None = None
#     ket_qua: list[ChiTietDuBaoResponse]
#     tong_du_bao: int = 0
#     tong_ky_truoc: int | None = None
#     chenh_lech: int | None = None
#     ty_le_thay_doi: float | None = None
#     phan_loai: str = ''
#     dien_giai: str = ''
#     yeu_to: list[dict[str, Any]] = Field(default_factory=list)
#     cau_hinh: dict[str, Any] = Field(default_factory=dict)
#     canh_bao: list[str] = Field(default_factory=list)

# class DanhGiaMoHinhResponse(BaseModel):
#     ma_san_pham: str
#     mo_hinh: str = 'PROPHET'
#     horizon: int = Field(ge=1, le=8)
#     so_fold: int = Field(gt=0)
#     so_diem_danh_gia: int = Field(gt=0)
#     chu_ky: int | None = None
#     mae: float = Field(ge=0)
#     rmse: float = Field(ge=0)
#     wape: float | None = Field(default=None, ge=0)
#     smape: float = Field(ge=0)
#     chi_tiet: list[dict[str, Any]] = Field(default_factory=list)

# class DuBaoResponse(BaseModel):
#     ma_lich_su_du_bao: str
#     ngay_chay: date
#     so_tuan_du_bao: int = Field(ge=1, le=52)
#     thoi_gian_chay: datetime
#     tong_san_pham: int
#     ngay_bat_dau_huan_luyen: date | None = None
#     ngay_ket_thuc_huan_luyen: date | None = None
#     ngay_du_lieu_cuoi: date | None = None
#     danh_gia_mo_hinh: list[DanhGiaMoHinhResponse] = Field(default_factory=list)
#     ket_qua: list[DuBaoSanPhamResponse]
#     so_sanh_mo_hinh: list[dict[str, Any]] = Field(default_factory=list)
#     canh_bao: list[str] = Field(default_factory=list)
#     ghi_chu_danh_gia: str = ''

# class LichSuDuBaoResponse(BaseModel):
#     ma_lich_su_du_bao: str
#     thoi_gian_chay: datetime
#     ngay_bat_dau_huan_luyen: date | None = None
#     ngay_ket_thuc_huan_luyen: date | None = None
#     so_tuan_du_bao: int = Field(ge=1, le=52)
#     nguoi_thuc_hien: str | None = None
#     ho_ten_nguoi_thuc_hien: str | None = None
#     trang_thai: str
#     tong_san_pham: int = 0
#     kieu_du_bao: str = ''

###D:\KLTN_final1\KLTN\backend\src\schemas\du_bao_schema.py
from datetime import date, datetime
from typing import Any
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

class DuBaoRequest(BaseModel):
    model_config = ConfigDict(extra='forbid')
    so_tuan_du_bao: int = Field(default=4, ge=1, le=52, strict=True)
    ma_san_pham: list[str] | None = Field(default=None, min_length=1, max_length=20)

    @field_validator('ma_san_pham')
    @classmethod
    def kiem_tra_san_pham(cls, value):
        if value is not None:
            value = [x.strip() for x in value]
            if any(not x for x in value) or len(set(value)) != len(value):
                raise ValueError('Mã sản phẩm không được trống hoặc trùng.')
        return value

class ChiTietDuBaoResponse(BaseModel):
    tu_ngay: date
    den_ngay: date
    so_luong_du_bao: int = Field(ge=0)
    can_duoi: int = Field(ge=0)
    can_tren: int = Field(ge=0)
    so_luong_du_bao_kg: float | None = Field(default=None, ge=0)
    ngay_le: list[str] = Field(default_factory=list)
    giai_thich: dict[str, Any] | None = None
    # Trường tương thích snapshot lịch sử cũ, không tính mới.
    ky_truoc: int | None = None
    loai_ky_truoc: str | None = None
    ky_truoc_tu_ngay: date | None = None
    cung_ky: int | None = None
    chenh_lech: int | None = None
    ty_le_thay_doi: float | None = None
    yeu_to: list[dict[str, Any]] = Field(default_factory=list)

    @model_validator(mode='after')
    def kiem_tra(self):
        if self.den_ngay < self.tu_ngay or self.can_duoi > self.can_tren:
            raise ValueError('Khoảng dự báo không hợp lệ.')
        return self

class DuBaoSanPhamResponse(BaseModel):
    ma_san_pham: str
    ten_san_pham: str | None = None
    ket_qua: list[ChiTietDuBaoResponse]
    tong_du_bao: int = 0
    tong_ky_truoc: int | None = None
    chenh_lech: int | None = None
    ty_le_thay_doi: float | None = None
    phan_loai: str = ''
    dien_giai: str = ''
    yeu_to: list[dict[str, Any]] = Field(default_factory=list)
    cau_hinh: dict[str, Any] = Field(default_factory=dict)
    canh_bao: list[str] = Field(default_factory=list)

class DanhGiaMoHinhResponse(BaseModel):
    ma_san_pham: str
    mo_hinh: str = 'PROPHET'
    horizon: int = Field(ge=1, le=8)
    so_fold: int = Field(gt=0)
    so_diem_danh_gia: int = Field(gt=0)
    chu_ky: int | None = None
    mae: float = Field(ge=0)
    rmse: float = Field(ge=0)
    wape: float | None = Field(default=None, ge=0)
    smape: float = Field(ge=0)
    chi_tiet: list[dict[str, Any]] = Field(default_factory=list)

class DuBaoResponse(BaseModel):
    ma_lich_su_du_bao: str
    ngay_chay: date
    so_tuan_du_bao: int = Field(ge=1, le=52)
    thoi_gian_chay: datetime
    tong_san_pham: int
    ngay_bat_dau_huan_luyen: date | None = None
    ngay_ket_thuc_huan_luyen: date | None = None
    ngay_du_lieu_cuoi: date | None = None
    danh_gia_mo_hinh: list[DanhGiaMoHinhResponse] = Field(default_factory=list)
    ket_qua: list[DuBaoSanPhamResponse]
    so_sanh_mo_hinh: list[dict[str, Any]] = Field(default_factory=list)
    canh_bao: list[str] = Field(default_factory=list)
    ghi_chu_danh_gia: str = ''

class LichSuDuBaoResponse(BaseModel):
    ma_lich_su_du_bao: str
    thoi_gian_chay: datetime
    ngay_bat_dau_huan_luyen: date | None = None
    ngay_ket_thuc_huan_luyen: date | None = None
    so_tuan_du_bao: int = Field(ge=1, le=52)
    nguoi_thuc_hien: str | None = None
    ho_ten_nguoi_thuc_hien: str | None = None
    trang_thai: str
    tong_san_pham: int = 0
    kieu_du_bao: str = ''
