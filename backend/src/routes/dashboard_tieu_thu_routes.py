## D:\KLTN_511\KLTN\backend\src\routes\dashboard_tieu_thu_routes.py
from datetime import date
from typing import Literal
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from src.core.database import get_db
from src.dependencies.permission_dependency import require_any_permission, require_permission
from src.controllers.dashboard_tieu_thu_controller import DashboardTieuThuController as Controller
from src.schemas.dashboard_tieu_thu_schema import ConsumptionResponse, WeekRow, CatalogResponse

router = APIRouter(prefix="/dashboard-tieu-thu", tags=["Dashboard tiêu thụ"])
sales_access = require_any_permission(("du_lieu_ban_hang", "XEM"), ("du_bao_nhu_cau", "XEM"))

@router.get("/san-pham", response_model=ConsumptionResponse, dependencies=[Depends(sales_access)])
def consumption(
    period_type: Literal["ngay", "tuan", "thang", "nam"] = Query("thang"),
    selected_date: date | None = Query(None, alias="date", le=date(9998, 12, 31)),
    week_start: date | None = Query(None, le=date(9998, 12, 31)),
    year: int | None = Query(None, ge=1900, le=9998),
    month: int | None = Query(None, ge=1, le=12),
    db: Session = Depends(get_db),
):
    try:
        return Controller.consumption(db, period_type, selected_date, week_start, year, month)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

@router.get("/tuan", response_model=list[WeekRow], dependencies=[Depends(sales_access)])
def weeks(db: Session = Depends(get_db)):
    return Controller.weeks(db)

# Đây là dữ liệu danh mục; không truy vấn lịch sử bán hàng.
@router.get("/danh-muc-san-pham", response_model=CatalogResponse,
            dependencies=[Depends(require_permission("nguyen_lieu", "XEM"))])
def catalog(db: Session = Depends(get_db)):
    return Controller.catalog(db)
