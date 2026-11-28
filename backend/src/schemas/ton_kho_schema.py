## D:\KLTN\KLTN\backend\src\schemas\ton_kho_schema.py
from datetime import date
from decimal import Decimal
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, field_serializer


Code = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=20)]
Status = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=30)]
Quantity = Annotated[Decimal, Field(ge=0, max_digits=14, decimal_places=2, allow_inf_nan=False)]


class TonKhoValues(BaseModel):
    model_config = ConfigDict(extra="forbid")

    ton_kho_thuc_te: Quantity
    so_luong_book: Quantity | None = None
    # Accepted only for older clients/import scripts; never persisted from a request.
    ton_kho_an_toan: Decimal | None = Field(default=None, exclude=True, deprecated=True)
    ton_kho_toi_da: Decimal | None = Field(default=None, exclude=True, deprecated=True)
    trang_thai: Status
    ly_do_id: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=40)]
    ghi_chu: str | None = Field(default=None, max_length=2000)

class TonKhoCreate(TonKhoValues):
    ma_nguyen_lieu: Code
    ngay_ghi_nhan: date


class TonKhoUpdate(TonKhoValues):
    pass


class TonKhoResponse(BaseModel):
    ma_nguyen_lieu: str
    ten_nguyen_lieu: str
    don_vi_do_luong: str
    ngay_ghi_nhan: date
    ton_kho_thuc_te: Decimal
    hang_dang_ve: Decimal
    so_luong_book: Decimal
    ton_kho_kha_dung: Decimal
    trang_thai: str

    @field_serializer(
        "ton_kho_thuc_te", "hang_dang_ve", "so_luong_book", "ton_kho_kha_dung",
    )
    def serialize_quantity(self, value: Decimal):
        return format(value, ".2f")
