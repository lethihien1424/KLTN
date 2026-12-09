##D:\KLTN\KLTN\backend\src\routes\du_bao_routes.py
from fastapi import APIRouter, Depends, Response
from sqlalchemy.orm import Session

from src.core.database import get_db
from src.dependencies.permission_dependency import (
    require_any_permission,
    require_permission,
)

from src.models.user_model import User
from src.controllers.du_bao_controller import DuBaoController
from src.schemas.du_bao_schema import (
    DuBaoRequest,
    DuBaoResponse,
    LichSuDuBaoResponse,
)
from src.services.forecasting.du_bao_service import (
    DuBaoService,
)
from src.services.lich_su_du_bao_service import (
    LichSuDuBaoService,
)


router = APIRouter(prefix='/du-bao', tags=['Dự báo'])


@router.get("/san-pham")
def get_products(
    db: Session = Depends(get_db),
    current_user: User = Depends(
        require_permission("du_bao_nhu_cau", "XEM")
    ),
):
    return DuBaoService.get_catalog(db)


@router.post(
    "/nhu-cau",
    response_model=DuBaoResponse,
)
def forecast(
    request: DuBaoRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(
        require_permission(
            "du_bao_nhu_cau",
            "CHAY_DU_BAO",
        )
    ),
):
    result = DuBaoController.du_bao_nhu_cau(
        db=db,
        request=request,
        current_user=current_user,
    )
    # The service already validates DuBaoResponse. Render the same JSON here,
    # in this synchronous endpoint's worker, instead of serializing a potentially
    # large explanation tree on FastAPI's event loop after the endpoint returns.
    return Response(content=result.model_dump_json(), media_type='application/json')


# ===== CODE CỦA HIỀN - TẠM THỜI COMMENT =====
#
# @router.post('/nhu-cau', response_model=DuBaoResponse, dependencies=[Depends(require_permission('DU_BAO_RUN'))])
# def du_bao_nhu_cau(
#     request: DuBaoRequest,
#     db: Session = Depends(get_db),
#     current_user: User = Depends(require_permission("DU_BAO_RUN")),
# ):
#     return DuBaoController.du_bao_nhu_cau(
#         db=db,
#         request=request,
#         current_user=current_user,
#     )


@router.get(
    "/lich-su",
    response_model=list[LichSuDuBaoResponse],
)
def history(
    db: Session = Depends(get_db),
    current_user: User = Depends(
        require_any_permission(
            ("du_bao_nhu_cau", "XEM"),
            ("lich_su_du_bao", "XEM"),
        )
    ),
):
    return LichSuDuBaoService.lay_danh_sach(db)


# ===== CODE CỦA HIỀN - TẠM THỜI COMMENT =====
#
# @router.get('/lich-su', response_model=list[LichSuDuBaoResponse], dependencies=[Depends(require_permission('DU_BAO_VIEW'))])
# def lay_lich_su_du_bao(
#     db: Session = Depends(get_db),
#     current_user: User = Depends(require_permission("DU_BAO_VIEW")),
# ):
#     return LichSuDuBaoService.lay_danh_sach(db)


@router.get(
    "/moi-nhat",
    response_model=DuBaoResponse | None,
)
def latest(
    db: Session = Depends(get_db),
    current_user: User = Depends(
        require_permission("du_bao_nhu_cau", "XEM")
    ),
):
    return LichSuDuBaoService.lay_moi_nhat(db)


# ===== CODE CỦA HIỀN - TẠM THỜI COMMENT =====
#
# @router.get('/moi-nhat', response_model=DuBaoResponse | None, dependencies=[Depends(require_permission('DU_BAO_VIEW'))])
# def lay_du_bao_moi_nhat(
#     db: Session = Depends(get_db),
#     current_user: User = Depends(require_permission("DU_BAO_VIEW")),
# ):
#     return LichSuDuBaoService.lay_moi_nhat(db)


@router.get(
    "/lich-su/{ma_lich_su_du_bao}",
    response_model=DuBaoResponse,
)
def detail(
    ma_lich_su_du_bao: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(
        require_any_permission(
            ("du_bao_nhu_cau", "XEM"),
            ("lich_su_du_bao", "XEM"),
        )
    ),
):
    return LichSuDuBaoService.lay_chi_tiet(
        db,
        ma_lich_su_du_bao,
    )


# ===== CODE CỦA HIỀN - TẠM THỜI COMMENT =====
#
# @router.get('/lich-su/{ma_lich_su_du_bao}', response_model=DuBaoResponse, dependencies=[Depends(require_permission('DU_BAO_VIEW'))])
# def lay_chi_tiet_du_bao(
#     ma_lich_su_du_bao: str,
#     db: Session = Depends(get_db),
#     current_user: User = Depends(require_permission("DU_BAO_VIEW")),
# ):
#     return LichSuDuBaoService.lay_chi_tiet(
#         db,
#         ma_lich_su_du_bao,
#     )
