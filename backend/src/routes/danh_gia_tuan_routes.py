###D:\KLTN_511\KLTN\backend\src\routes\danh_gia_tuan_routes.py
from datetime import date
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from src.core.database import get_db
from src.dependencies.permission_dependency import require_any_permission
from src.models.user_model import User
from src.services.forecasting.danh_gia_tuan_service import DanhGiaTuanService

router = APIRouter(prefix='/du-bao', tags=['Đánh giá mô hình'])

@router.get('/danh-gia-theo-tuan')
def danh_gia_theo_tuan(
    tu_ngay: date = Query(...),
    so_tuan: int = Query(1, ge=1, le=8),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_any_permission(
        ('danh_gia_mo_hinh', 'XEM'), ('du_bao_nhu_cau', 'XEM')
    )),
):
    try:
        return DanhGiaTuanService.danh_gia(db, tu_ngay, so_tuan)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

@router.get('/danh-sach-tuan-qua-khu')
def danh_sach_tuan_qua_khu(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_any_permission(
        ('danh_gia_mo_hinh', 'XEM'), ('du_bao_nhu_cau', 'XEM')
    )),
):
    return DanhGiaTuanService.danh_sach_tuan(db)

@router.get('/doi-chieu-lich-su/{ma_lich_su}')
def doi_chieu_lich_su(
    ma_lich_su: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_any_permission(
        ('danh_gia_mo_hinh', 'XEM'), ('du_bao_nhu_cau', 'XEM')
    )),
):
    try:
        return DanhGiaTuanService.doi_chieu_lich_su(db, ma_lich_su)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
