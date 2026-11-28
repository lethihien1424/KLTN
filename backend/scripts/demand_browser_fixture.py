"""Only seed or inspect the explicitly guarded disposable browser database."""
import json
import sys
from datetime import timedelta
sys.path.insert(0, "/app")
from sqlalchemy import select, func, text
from sqlalchemy.orm import Session
import src.models
from src.core.database import engine
from src.core.permission_catalog import PERMISSION_CATALOG
from src.core.security import create_access_token
from src.models.rbac_model import Role
from src.models.user_model import User
from src.models.phan_quyen_model import NhomQuyen, NhomQuyenVaiTro, ChiTietNhomQuyen
from src.models.nguyen_lieu_model import NguyenLieu
from src.models.san_pham_model import SanPham
from src.models.cong_thuc_model import CongThuc
from src.models.chi_tiet_cong_thuc_model import ChiTietCongThuc
from src.models.lich_su_du_bao import LichSuDuBao
from src.models.chi_tiet_lich_su_du_bao import ChiTietLichSuDuBao
from src.models.ton_kho_nguyen_lieu_model import TonKhoNguyenLieu
from src.models.nha_cung_cap_model import NhaCungCap
from src.models.nguyen_lieu_nha_cung_cap_model import NguyenLieuNhaCungCap
from src.models.supply_confirmation import SupplyConfirmation
from src.models.delivery_receipt_model import DeliveryReceipt
from src.services.stock_accounting_service import local_today
from src.services.production_plan_service import ProductionPlanService, ForecastPlanInput
from src.services.de_xuat_nhap_hang_service import DeXuatNhapHangService
from src.services.don_mua_service import DonMuaService
from src.services.nhu_cau_nguyen_lieu_service import NhuCauNguyenLieuService
from src.schemas.de_xuat_nhap_hang_schema import DeXuatNhapHangCreate, TaoDonMuaTuDeXuatRequest
from src.schemas.don_mua_schema import DonMuaNhanHangRequest


def guard(db):
    name = db.scalar(text("SELECT current_database()"))
    if not name.startswith("milano_flow_browser_test_"):
        raise RuntimeError("Disposable browser database required")
    return name


def seed():
    with Session(engine) as db:
        name = guard(db)
        assert db.scalar(select(func.count()).select_from(User)) == 0
        today = local_today()
        db.info["audit_actor"] = {"ma_nguoi_dung": "U_BROWSER"}
        db.add(Role(ma_vai_tro="R_BROWSER", ten_vai_tro="Test")); db.flush()
        user = User(ma_nguoi_dung="U_BROWSER", mat_khau="unused", ho_ten="Kiểm thử nhu cầu", vai_tro="R_BROWSER", trang_thai="HOAT_DONG")
        db.add(user)
        db.add(NhomQuyen(ma="NQ_BROWSER", ten_quyen="Test")); db.flush()
        db.add(NhomQuyenVaiTro(ma_nhom_quyen="NQ_BROWSER", vai_tro="R_BROWSER"))
        for feature, details in PERMISSION_CATALOG.items():
            for action in details["thao_tac"]:
                db.add(ChiTietNhomQuyen(ma_nhom_quyen="NQ_BROWSER", chuc_nang=feature, thao_tac=action))
        for index in (1, 2):
            db.add(NhaCungCap(ma_ncc=f"SUP{index}", ten_ncc=f"NCC kiểm thử {index}", trang_thai="DANG_HOAT_DONG"))
        for code in ("DB_BROWSER", "DB_SECOND"):
            db.add(LichSuDuBao(ma_lich_su_du_bao=code, ngay_bat_dau_huan_luyen=today-timedelta(days=30), ngay_ket_thuc_huan_luyen=today-timedelta(days=1), so_tuan_du_bao=4, cau_hinh_mo_hinh="PROPHET", nguoi_thuc_hien="U_BROWSER"))
        db.flush()
        now = db.scalar(select(func.clock_timestamp()))
        for suffix, label, stock in [("E", "Đủ kho chưa giữ", 100), ("B", "Nguyên liệu cần mua", 20), ("P", "Đề xuất đang xử lý", 20), ("I", "Nguyên liệu chờ nhận", 20), ("R", "Nguyên liệu đã nhận", 20), ("Q", "Nguyên liệu đối soát làm tròn", 100.01)]:
            db.add(NguyenLieu(ma_nguyen_lieu="M_"+suffix, ten_nguyen_lieu=label, don_vi_do_luong="kg"))
            db.add(SanPham(ma_san_pham="P_"+suffix, ten_san_pham="Sản phẩm "+suffix, khoi_luong=1, don_vi_do_luong="kg", trang_thai="DANG_KINH_DOANH")); db.flush()
            db.add(CongThuc(ma_cong_thuc="B_"+suffix, ten_cong_thuc="BOM "+suffix, ma_san_pham="P_"+suffix, he_so_thu_hoi="0.9999" if suffix == "Q" else 1, ty_le_hao_hut="0.0001" if suffix == "Q" else 0)); db.flush()
            db.add(ChiTietCongThuc(ma_cong_thuc="B_"+suffix, ma_nguyen_lieu="M_"+suffix, ty_le_phoi_tron=1))
            db.add(TonKhoNguyenLieu(ma_nguyen_lieu="M_"+suffix, ngay_ghi_nhan=today, ton_kho_thuc_te=stock, so_luong_book=0, ton_kho_an_toan=0, ton_kho_toi_da=200, trang_thai="DANG_SU_DUNG"))
            db.add(ChiTietLichSuDuBao(ma_lich_su_du_bao="DB_BROWSER", ma_san_pham="P_"+suffix, tu_ngay=today, den_ngay=today+timedelta(days=6), so_luong_du_bao=100))
            if suffix == "B":
                db.add(ChiTietLichSuDuBao(ma_lich_su_du_bao="DB_SECOND", ma_san_pham="P_"+suffix, tu_ngay=today, den_ngay=today+timedelta(days=6), so_luong_du_bao=100))
            for index in (1, 2):
                mapping = f"MAP_{suffix}_{index}"
                db.add(NguyenLieuNhaCungCap(ma_nguyen_lieu_ncc=mapping, ma_ncc=f"SUP{index}", ma_nguyen_lieu="M_"+suffix, don_gia_nguyen_lieu=100000*index, so_luong_ton_kho=1000, lead_time_ngay=1, ty_le_chat_luong_dat=1, ty_le_giao_dung_han=1, ty_le_giao_du=1)); db.flush()
                db.add(SupplyConfirmation(ma_nguyen_lieu_ncc=mapping, ma_lich_su_du_bao="DB_BROWSER", so_luong_can_mua=1000, so_luong_xac_nhan=1000, ngay_xac_nhan=now-timedelta(hours=1), hieu_luc_den=now+timedelta(days=7), nguoi_xac_nhan="U_BROWSER", nguon_xac_nhan="TEST", ly_do="Dữ liệu thử sẽ được dọn"))
        db.commit()
        plans = {}
        for suffix in ("E", "B", "P", "I", "R", "Q"):
            plans[suffix] = ProductionPlanService().create(db, ForecastPlanInput(ma_lich_su_du_bao="DB_BROWSER", ma_san_pham="P_"+suffix, so_luong=100))["ma_ke_hoach"]
        proposals = DeXuatNhapHangService(); orders = DonMuaService()
        for suffix in ("P", "I", "R"):
            proposal = proposals.create(db, DeXuatNhapHangCreate(ma_lich_su_du_bao="DB_BROWSER", chi_tiet=[dict(ma_nguyen_lieu="M_"+suffix, ma_ncc="SUP1", so_luong_de_xuat_kg=80)]), user)
            if suffix == "P":
                continue
            proposals.approve(db, proposal["ma_de_xuat"], user)
            order = proposals.generate_orders(db, proposal["ma_de_xuat"], TaoDonMuaTuDeXuatRequest(ngay_du_kien_giao=today), user)["don_mua"][0]
            orders.approve(db, order["ma_don_mua"], user)
            if suffix == "R":
                for amount, complete in ((30, False), (50, True)):
                    from uuid import uuid4
                    orders.receive(db, order["ma_don_mua"], DonMuaNhanHangRequest(ngay_giao_thuc_te=today, request_id=uuid4().hex, hoan_tat=complete, chi_tiet=[dict(ma_chi_tiet_don_mua=order["chi_tiet"][0]["ma_chi_tiet_don_mua"], so_luong_thuc_nhan=amount)]))
        print(json.dumps(dict(database=name, today=str(today), access_token=create_access_token("U_BROWSER", "R_BROWSER"), plans=plans)))


def verify():
    with Session(engine) as db:
        name = guard(db)
        result = NhuCauNguyenLieuService().preview(db, "DB_BROWSER")
        rows = {r["ma_nguyen_lieu"]: r for r in result["chi_tiet"]}
        assert rows["M_E"]["trang_thai_mua_hang"] == "DA_DAP_UNG"
        assert rows["M_B"]["trang_thai_mua_hang"] == "DA_DAP_UNG"
        assert rows["M_B"]["so_luong_can_mua_kg"] == 0
        assert db.scalar(select(func.count()).select_from(DeliveryReceipt)) == 5
        print(json.dumps(dict(database=name, passed=True, demand=result), ensure_ascii=False, default=str))


if __name__ == "__main__":
    {"seed": seed, "verify": verify}[sys.argv[1]]()
