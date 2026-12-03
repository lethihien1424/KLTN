# ####D:\KLTN\KLTN\backend\src\controllers\danh_sach_ban_hang_controller.py
# from sqlalchemy.orm import Session

# from src.schemas.danh_sach_ban_hang_schema import (
#     DanhSachBanHangResponse,
# )
# from src.services.danh_sach_ban_hang_service import (
#     DanhSachBanHangService,
# )


# class DanhSachBanHangController:
#     @staticmethod
#     def get_list(
#         db: Session,
#         search: str | None,
#         trang_thai: str | None,
#         page: int,
#         page_size: int,
#     ) -> DanhSachBanHangResponse:
#         return DanhSachBanHangService.get_list(
#             db=db,
#             search=search,
#             trang_thai=trang_thai,
#             page=page,
#             page_size=page_size,
#         )

####D:\KLTN\KLTN\backend\src\controllers\danh_sach_ban_hang_controller.py
from datetime import date
from sqlalchemy.orm import Session
from src.services.danh_sach_ban_hang_service import DanhSachBanHangService
from src.schemas.danh_sach_ban_hang_schema import DanhSachBanHangResponse

class DanhSachBanHangController:
    @staticmethod
    def get_list(db: Session, search: str | None, trang_thai: str | None, page: int,
                 page_size: int, tu_ngay: date | None = None, den_ngay: date | None = None) -> DanhSachBanHangResponse:
        return DanhSachBanHangService.get_list(db, search, trang_thai, page, page_size, tu_ngay, den_ngay)
