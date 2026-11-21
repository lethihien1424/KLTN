### D:\KLTN_511\KLTN\backend\src\schemas\dashboard_tieu_thu_schema.py
from datetime import date
from typing import Literal
from pydantic import BaseModel

class ProductRow(BaseModel):
    ma_san_pham: str
    ten_san_pham: str
    don_vi_tinh: str
    so_luong_ban: float

class ConsumptionResponse(BaseModel):
    period_type: Literal["ngay", "tuan", "thang", "nam"]
    start_date: date
    end_date: date
    products: list[ProductRow]
    totals_by_unit: dict[str, float]
    sold_product_count: int

class WeekRow(BaseModel):
    start_date: date
    end_date: date
    label: str

class CatalogRow(BaseModel):
    ma_san_pham: str
    ten_san_pham: str
    don_vi_tinh: str

class CatalogResponse(BaseModel):
    products: list[CatalogRow]
    total_products: int
