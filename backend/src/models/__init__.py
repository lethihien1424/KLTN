###D:\KLTN\KLTN\backend\src\models\__init__.py
from src.models.user_model import User
# from src.models.rbac_model import Role, Permission, RolePermission
from src.models.nhat_ky_hoat_dong_model import (
    NhatKyHoatDong,
)

from src.models.san_pham_model import SanPham

from src.models.nguyen_lieu_model import NguyenLieu

from src.models.ton_kho_nguyen_lieu_model import (
    TonKhoNguyenLieu,
)

from src.models.nha_cung_cap_model import (
    NhaCungCap,
)

from src.models.nguyen_lieu_nha_cung_cap_model import (
    NguyenLieuNhaCungCap,
)

from src.models.ngay_le_model import NgayLe

from src.models.cong_thuc_model import CongThuc

from src.models.chi_tiet_cong_thuc_model import (
    ChiTietCongThuc,
)

from src.models.lich_su_tieu_thu_model import (
    LichSuTieuThu,
)

from src.models.ke_hoach_san_xuat_model import (
    KeHoachSanXuat,
)

from src.models.lich_su_du_bao import (
    LichSuDuBao,
)

from src.models.chi_tiet_lich_su_du_bao import (
    ChiTietLichSuDuBao,
)

from src.models.danh_gia_mo_hinh import (
    DanhGiaMoHinh,
)

from src.models.password_reset_model import (
    PasswordResetRequest,
)

from src.models.phan_quyen_model import (
    NhomQuyen,
    NhomQuyenVaiTro,
    ChiTietNhomQuyen,
)


# from src.models.ctkm_model import (
#     ChuongTrinhKhuyenMai,
#     ChiTietCTKM,
# )
from src.models.ly_do_model import LyDo, LyDoChucNang
__all__ = [
    # "Role", "Permission", "RolePermission",
    "User",
    "NhatKyHoatDong",
    "SanPham",
    "NguyenLieu",
    "TonKhoNguyenLieu",
    "NhaCungCap",
    "NguyenLieuNhaCungCap",
    "NgayLe",
    "CongThuc",
    "ChiTietCongThuc",
    "LichSuTieuThu",
    "KeHoachSanXuat",
    "LichSuDuBao",
    "ChiTietLichSuDuBao",
    "DanhGiaMoHinh",
    "PasswordResetRequest",
    "NhomQuyen",
    "NhomQuyenVaiTro",
    "ChiTietNhomQuyen",
    # "ChuongTrinhKhuyenMai",
    # "ChiTietCTKM",
    "LyDo",
    "LyDoChucNang",
]



from src.models.stock_movement_model import StockMovement, StockReservation
from src.models.delivery_receipt_model import DeliveryReceipt, DeliveryReceiptLine
from src.models.don_mua_nguyen_lieu import DonMuaNguyenLieu
from src.models.chi_tiet_don_mua import ChiTietDonMua
from src.models.purchase_excel_import import PurchaseExcelImport
from src.models.supply_confirmation import SupplyConfirmation
from src.models.note_provenance_model import NoteProvenance
# Transactional projection for new writes; legacy rows are projected on reads.
import src.services.note_provenance
