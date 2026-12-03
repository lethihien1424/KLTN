####D:\KLTN\KLTN\backend\src\routes\import_routes.py

# from fastapi import (
#     APIRouter,
#     Depends,
#     File,
#     UploadFile,
#     Form,
# )
# from src.dependencies.permission_dependency import require_permission
# from src.services.bom_excel_service import BomExcelService, MAX_BYTES
# from src.services.stock_excel_service import StockExcelService
# from sqlalchemy.orm import Session

# from src.controllers.import_controller import (
#     ImportController,
# )
# from src.core.database import get_db
# from src.dependencies.auth_dependency import (
#     get_current_user,
# )
# from src.models.user_model import User
# from src.schemas.import_schema import (
#     ImportResponse,
# )


# router = APIRouter(
#     prefix="/imports",
#     tags=["Import"],
# )


# async def execute_import(
#     import_type: str,
#     file: UploadFile,
#     current_user: User,
#     db: Session,
# ) -> ImportResponse:
#     return await ImportController.import_file(
#         import_type=import_type,
#         file=file,
#         current_user=current_user,
#         db=db,
#     )


# @router.post(
#     "/users",
#     response_model=ImportResponse,
# )
# async def import_users(
#     file: UploadFile = File(...),
#     current_user: User = Depends(
#         get_current_user
#     ),
#     db: Session = Depends(get_db),
# ):
#     return await execute_import(
#         import_type="users",
#         file=file,
#         current_user=current_user,
#         db=db,
#     )


# @router.post(
#     "/san-pham",
#     response_model=ImportResponse,
# )
# async def import_san_pham(
#     file: UploadFile = File(...),
#     current_user: User = Depends(
#         get_current_user
#     ),
#     db: Session = Depends(get_db),
# ):
#     return await execute_import(
#         import_type="san_pham",
#         file=file,
#         current_user=current_user,
#         db=db,
#     )


# @router.post(
#     "/nguyen-lieu",
#     response_model=ImportResponse,
# )
# async def import_nguyen_lieu(
#     file: UploadFile = File(...),
#     current_user: User = Depends(
#         get_current_user
#     ),
#     db: Session = Depends(get_db),
# ):
#     return await execute_import(
#         import_type="nguyen_lieu",
#         file=file,
#         current_user=current_user,
#         db=db,
#     )


# @router.post(
#     "/nha-cung-cap",
#     response_model=ImportResponse,
# )
# async def import_nha_cung_cap(
#     file: UploadFile = File(...),
#     current_user: User = Depends(
#         get_current_user
#     ),
#     db: Session = Depends(get_db),
# ):
#     return await execute_import(
#         import_type="nha_cung_cap",
#         file=file,
#         current_user=current_user,
#         db=db,
#     )


# @router.post(
#     "/nguyen-lieu-nha-cung-cap",
#     response_model=ImportResponse,
# )
# async def import_nguyen_lieu_ncc(
#     file: UploadFile = File(...),
#     current_user: User = Depends(
#         get_current_user
#     ),
#     db: Session = Depends(get_db),
# ):
#     return await execute_import(
#         import_type="nguyen_lieu_nha_cung_cap",
#         file=file,
#         current_user=current_user,
#         db=db,
#     )


# @router.post(
#     "/ton-kho-nguyen-lieu",
#     dependencies=[Depends(require_permission("ton_kho_nguyen_lieu", "NHAP_FILE")),
#                   Depends(require_permission("ton_kho_nguyen_lieu", "SUA"))],
# )
# async def import_ton_kho_nguyen_lieu(
#     file: UploadFile = File(...),
#     confirmed: bool = Form(False),
#     current_user: User = Depends(
#         get_current_user
#     ),
#     db: Session = Depends(get_db),
# ):
#     return StockExcelService().import_file(db, await file.read(MAX_BYTES + 1), file.filename, confirmed)


# @router.post(
#     "/ngay-le",
#     response_model=ImportResponse,
# )
# async def import_ngay_le(
#     file: UploadFile = File(...),
#     current_user: User = Depends(
#         get_current_user
#     ),
#     db: Session = Depends(get_db),
# ):
#     return await execute_import(
#         import_type="ngay_le",
#         file=file,
#         current_user=current_user,
#         db=db,
#     )


# # =====================================================
# # IMPORT CHUONG TRINH KHUYEN MAI - MOI
# # =====================================================

# @router.post(
#     "/ctkm",
#     response_model=ImportResponse,
# )
# async def import_ctkm(
#     file: UploadFile = File(...),
#     current_user: User = Depends(
#         get_current_user
#     ),
#     db: Session = Depends(get_db),
# ):
#     return await execute_import(
#         import_type="ctkm",
#         file=file,
#         current_user=current_user,
#         db=db,
#     )


# @router.post(
#     "/cong-thuc",
# )
# async def import_cong_thuc(
#     file: UploadFile = File(...),
#     confirmed: bool = Form(False),
#     current_user: User = Depends(
#         require_permission("cong_thuc", "NHAP_FILE")
#     ),
#     db: Session = Depends(get_db),
# ):
#     return BomExcelService().import_file(db, await file.read(MAX_BYTES + 1), file.filename, confirmed)


# @router.post(
#     "/don-hang",
#     response_model=ImportResponse,
# )
# async def import_don_hang(
#     file: UploadFile = File(...),
#     current_user: User = Depends(
#         get_current_user
#     ),
#     db: Session = Depends(get_db),
# ):
#     return await execute_import(
#         import_type="don_hang",
#         file=file,
#         current_user=current_user,
#         db=db,
#     )

### D:\KLTN_final1\KLTN\backend\src\routes\import_routes.py
from datetime import date
from typing import Literal
from fastapi import APIRouter, Depends, File, UploadFile, Form, HTTPException, Query
from sqlalchemy.orm import Session
from src.dependencies.permission_dependency import require_permission
from src.services.bom_excel_service import BomExcelService, MAX_BYTES
from src.services.stock_excel_service import StockExcelService
from src.controllers.import_controller import ImportController
from src.core.database import get_db
from src.dependencies.auth_dependency import get_current_user
from src.models.user_model import User
from src.schemas.import_schema import ImportResponse
from src.services.data_processing.file_reader import MAX_FILE_SIZE
from src.services.data_processing.sales_template import build_sales_workbook, export_sales_workbook
from src.services.data_processing.import_error_report import build_error_report, excel_response

router = APIRouter(prefix="/imports", tags=["Import"])

async def execute_import(import_type, file, current_user, db):
    return await ImportController.import_file(import_type=import_type, file=file, current_user=current_user, db=db)

@router.post("/users", response_model=ImportResponse)
async def import_users(file: UploadFile = File(...), current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return await execute_import("users", file, current_user, db)

@router.post("/san-pham", response_model=ImportResponse)
async def import_san_pham(file: UploadFile = File(...), current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return await execute_import("san_pham", file, current_user, db)

@router.post("/nguyen-lieu", response_model=ImportResponse)
async def import_nguyen_lieu(file: UploadFile = File(...), current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return await execute_import("nguyen_lieu", file, current_user, db)

@router.post("/nha-cung-cap", response_model=ImportResponse)
async def import_nha_cung_cap(file: UploadFile = File(...), current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return await execute_import("nha_cung_cap", file, current_user, db)

@router.post("/nguyen-lieu-nha-cung-cap", response_model=ImportResponse)
async def import_nguyen_lieu_ncc(file: UploadFile = File(...), current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return await execute_import("nguyen_lieu_nha_cung_cap", file, current_user, db)

@router.post("/ngay-le", response_model=ImportResponse)
async def import_ngay_le(file: UploadFile = File(...), current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return await execute_import("ngay_le", file, current_user, db)

@router.post("/ton-kho-nguyen-lieu", dependencies=[Depends(require_permission("ton_kho_nguyen_lieu", "NHAP_FILE")), Depends(require_permission("ton_kho_nguyen_lieu", "SUA"))])
async def import_ton_kho_nguyen_lieu(file: UploadFile = File(...), confirmed: bool = Form(False), current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return StockExcelService().import_file(db, await file.read(MAX_BYTES + 1), file.filename, confirmed)

@router.post("/cong-thuc")
async def import_cong_thuc(file: UploadFile = File(...), confirmed: bool = Form(False), current_user: User = Depends(require_permission("cong_thuc", "NHAP_FILE")), db: Session = Depends(get_db)):
    return BomExcelService().import_file(db, await file.read(MAX_BYTES + 1), file.filename, confirmed)

@router.get("/don-hang/template")
def get_sales_template(current_user: User = Depends(require_permission("du_lieu_ban_hang", "NHAP_FILE"))):
    return excel_response(build_sales_workbook(), "Template_DonHang_Milano.xlsx")

@router.get("/don-hang/excel")
def export_sales_data(search: str | None = Query(None, max_length=100), trang_thai: Literal["CHO_GIAO_HANG", "DA_GIAO_HANG"] | None = None,
                      tu_ngay: date | None = Query(None), den_ngay: date | None = Query(None),
                      current_user: User = Depends(require_permission("du_lieu_ban_hang", "XUAT_EXCEL")), db: Session = Depends(get_db)):
    return excel_response(export_sales_workbook(db, search, trang_thai, tu_ngay, den_ngay), "DuLieuBanHang_Milano.xlsx")

@router.post("/don-hang", response_model=ImportResponse)
async def import_don_hang(file: UploadFile = File(...), current_user: User = Depends(require_permission("du_lieu_ban_hang", "NHAP_FILE")), db: Session = Depends(get_db)):
    content = await file.read(MAX_FILE_SIZE + 1)
    await file.seek(0)
    try:
        return await execute_import("don_hang", file, current_user, db)
    except HTTPException as exc:
        if exc.status_code not in (400, 409, 422):
            raise
        detail = exc.detail
        errors = detail.get("row_errors") if isinstance(detail, dict) else None
        if not errors:
            errors = [{"row": 1, "column": None, "message": str(detail)}]
        return excel_response(build_error_report(content if len(content) <= MAX_FILE_SIZE else b"", errors), "DonHang_loi.xlsx", exc.status_code)
