from src.schemas.ly_do_schema import StatusReasonFields
from decimal import Decimal
from datetime import datetime
import re
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, field_serializer, field_validator, model_validator


SupplierName = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=150)
]
SupplierStatus = Literal["DANG_HOAT_DONG", "NGUNG_HOAT_DONG"]
CommercialScore = Annotated[
    Decimal, Field(ge=0, le=100, max_digits=5, decimal_places=2, allow_inf_nan=False)
]


class SupplierContactFields(BaseModel):
    model_config = ConfigDict(extra="forbid")
    ten_ncc: SupplierName
    ma_so_thue: str | None = Field(default=None, max_length=14)
    nguoi_lien_he: str | None = Field(default=None, max_length=150)
    so_dien_thoai: str | None = Field(default=None, max_length=30)
    email: str | None = Field(default=None, max_length=254)
    dia_chi: str | None = Field(default=None, max_length=500)
    ghi_chu: str | None = Field(default=None, max_length=2000)

    @field_validator('ma_so_thue','nguoi_lien_he','so_dien_thoai','email','dia_chi','ghi_chu',mode='before')
    @classmethod
    def empty_to_none(cls,value):
        return value.strip() or None if isinstance(value,str) else value

    @field_validator('ma_so_thue')
    @classmethod
    def tax_number(cls,value):
        if value is not None:
            if not re.fullmatch(r'[0-9]{10}(?:-?[0-9]{3})?',value):
                raise ValueError('Mã số thuế phải gồm 10 hoặc 13 chữ số (chấp nhận dạng 10-3).')
            return value.replace('-','')
        return value

    @field_validator('email')
    @classmethod
    def email_format(cls,value):
        if value is not None:
            pattern=r"[A-Za-z0-9.!#$%&'*+/=?^_`{|}~-]+@(?:[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?\.)+[A-Za-z]{2,63}"
            local=value.split('@')[0]
            if not re.fullmatch(pattern,value) or len(local)>64 or local.startswith('.') or local.endswith('.') or '..' in local:
                raise ValueError('Email không đúng định dạng.')
        return value


class NhaCungCapCreate(SupplierContactFields):
    trang_thai: Literal['DANG_HOAT_DONG'] = 'DANG_HOAT_DONG'


class NhaCungCapUpdate(SupplierContactFields):
    pass


class NhaCungCapStatusUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    trang_thai: SupplierStatus
    trang_thai_hien_tai: SupplierStatus | None = None
    ly_do_id: Annotated[str, StringConstraints(strip_whitespace=True,min_length=1,max_length=40)] | None = None
    ghi_chu: str | None = Field(default=None,max_length=2000)

    @model_validator(mode='after')
    def stopping_requires_reason(self):
        if self.trang_thai=='NGUNG_HOAT_DONG' and not self.ly_do_id:
            raise ValueError('Vui lòng chọn lý do ngừng hoạt động.')
        return self


class NhaCungCapResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    ma_ncc: str
    ten_ncc: str
    trang_thai: str
    ma_so_thue: str | None = None
    nguoi_lien_he: str | None = None
    so_dien_thoai: str | None = None
    email: str | None = None
    dia_chi: str | None = None
    ghi_chu: str | None = None
    diem_dieu_kien_thuong_mai: Decimal | None
    ty_le_giao_dung_han_thuc_te: Decimal | None
    ty_le_giao_du_thuc_te: Decimal | None

    @field_serializer("diem_dieu_kien_thuong_mai")
    def serialize_score(self, value: Decimal | None):
        return None if value is None else format(value, ".2f")

    @field_serializer("ty_le_giao_dung_han_thuc_te", "ty_le_giao_du_thuc_te")
    def serialize_delivery_metric(self, value: Decimal | None):
        return None if value is None else format(value, ".2f")


class SupplierStatusHistory(BaseModel):
    ma_nhat_ky: str
    thoi_gian: datetime
    ma_nguoi_dung: str | None
    nguoi_thuc_hien: str | None
    trang_thai_cu: str | None
    trang_thai_moi: str
    ly_do_id: str | None
    ly_do: str | None
    ghi_chu: str | None


class NhaCungCapDetailResponse(NhaCungCapResponse):
    lich_su_trang_thai: list[SupplierStatusHistory]
    lan_ngung_gan_nhat: SupplierStatusHistory | None


class NhaCungCapScoreResponse(BaseModel):
    ma_ncc: str
    diem_dieu_kien_thuong_mai: Decimal | None
    ty_le_giao_dung_han_thuc_te: Decimal | None
    ty_le_giao_du_thuc_te: Decimal | None
    so_don_da_nhan: int

    @field_serializer("diem_dieu_kien_thuong_mai")
    def serialize_score(self, value: Decimal | None):
        return None if value is None else format(value, ".2f")

    @field_serializer("ty_le_giao_dung_han_thuc_te", "ty_le_giao_du_thuc_te")
    def serialize_delivery_metric(self, value: Decimal | None):
        return None if value is None else format(value, ".2f")


class NhaCungCapScoreBatchResponse(BaseModel):
    so_ncc_da_cap_nhat: int
    nha_cung_cap: list[NhaCungCapScoreResponse]


class NhaCungCapScoreConfirm(BaseModel):
    model_config = ConfigDict(extra="forbid")
    preview_token: Annotated[str, StringConstraints(min_length=1, max_length=4096)]
    ly_do: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=2000)]
    ly_do_id: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=40)] | None = None
    ghi_chu: Annotated[str, StringConstraints(strip_whitespace=True, max_length=2000)] | None = None
