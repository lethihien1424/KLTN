"""Seed/check only a disposable database with the project's real SQL schema."""
from datetime import timedelta
import json
import sys
sys.path.insert(0, "/app")

from sqlalchemy import func, select, text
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
from src.models.ke_hoach_san_xuat_model import KeHoachSanXuat
from src.models.ton_kho_nguyen_lieu_model import TonKhoNguyenLieu
from src.models.nha_cung_cap_model import NhaCungCap
from src.models.nguyen_lieu_nha_cung_cap_model import NguyenLieuNhaCungCap
from src.models.supply_confirmation import SupplyConfirmation
from src.models.don_mua_nguyen_lieu import DonMuaNguyenLieu
from src.models.chi_tiet_don_mua import ChiTietDonMua
from src.models.delivery_receipt_model import DeliveryReceipt, DeliveryReceiptLine
from src.models.stock_movement_model import StockMovement
from src.models.stock_movement_model import StockReservation
from src.models.ly_do_model import LyDo, LyDoChucNang
from src.services.stock_accounting_service import local_today


def guard(db):
    name = db.scalar(text("SELECT current_database()"))
    if not name.startswith("milano_flow_browser_test_"):
        raise RuntimeError("This fixture only operates on its disposable test database")
    return name


def seed():
    with Session(engine) as db:
        name = guard(db)
        assert db.scalar(select(func.count()).select_from(User)) == 0, "Test DB must be empty"
        today = local_today()
        db.add(Role(ma_vai_tro="FLOW_BROWSER", ten_vai_tro="Isolated browser checks")); db.flush()
        db.add(User(ma_nguoi_dung="U_FLOW_BROWSER", mat_khau="unused-test-account", ho_ten="Kiểm thử mua nguyên liệu",
                    vai_tro="FLOW_BROWSER", trang_thai="HOAT_DONG")); db.flush()
        db.add(NhomQuyen(ma="NQ_FLOW_BROWSER", ten_quyen="Isolated browser checks")); db.flush()
        db.add(NhomQuyenVaiTro(ma_nhom_quyen="NQ_FLOW_BROWSER", vai_tro="FLOW_BROWSER"))
        db.add(LyDo(id="FLOW_REASON", ma_ly_do="FLOW_REASON", ten_ly_do="Kiểm kê thử nghiệm")); db.flush()
        db.add(LyDoChucNang(id="FLOW_REASON_STOCK", ly_do_id="FLOW_REASON", chuc_nang="DIEU_CHINH_TON_KHO"))
        db.add(NguyenLieu(ma_nguyen_lieu="NL_NEW", ten_nguyen_lieu="Nguyên liệu ghi nhận mới", don_vi_do_luong="kg"))
        for feature, details in PERMISSION_CATALOG.items():
            for action in details["thao_tac"]:
                db.add(ChiTietNhomQuyen(ma_nhom_quyen="NQ_FLOW_BROWSER", chuc_nang=feature, thao_tac=action))
        db.add(NhaCungCap(ma_ncc="NCC_BROWSER", ten_ncc="NCC kiểm thử tách biệt", trang_thai="DANG_HOAT_DONG"))
        db.add(LichSuDuBao(ma_lich_su_du_bao="DB_BROWSER", ngay_bat_dau_huan_luyen=today-timedelta(days=30),
            ngay_ket_thuc_huan_luyen=today-timedelta(days=1), so_tuan_du_bao=4, cau_hinh_mo_hinh="PROPHET",
            trang_thai="THANH_CONG", nguoi_thuc_hien="U_FLOW_BROWSER")); db.flush()
        now = db.scalar(select(func.clock_timestamp()))
        for suffix, label, stock, maximum in [
            ("BUY", "Nguyên liệu cần mua", 20, 20),
            ("ENOUGH", "Nguyên liệu đủ kho", 100, 200),
            ("LATE", "Nguyên liệu chờ hàng sau kỳ", 20, 200),
            ("FULL", "Nguyên liệu ngưỡng cũ thấp", 20, 20),
            ("ZERO", "Nguyên liệu hết tồn", 0, 0),
        ]:
            material, product, bom = "NL_"+suffix, "SP_"+suffix, "BOM_"+suffix
            db.add(NguyenLieu(ma_nguyen_lieu=material, ten_nguyen_lieu=label, don_vi_do_luong="kg"))
            db.add(SanPham(ma_san_pham=product, ten_san_pham="Sản phẩm "+suffix, khoi_luong=1,
                don_vi_do_luong="kg", trang_thai="DANG_KINH_DOANH")); db.flush()
            db.add(CongThuc(ma_cong_thuc=bom, ten_cong_thuc="BOM "+suffix, ma_san_pham=product,
                he_so_thu_hoi=1, ty_le_hao_hut=0)); db.flush()
            db.add(ChiTietCongThuc(ma_cong_thuc=bom, ma_nguyen_lieu=material, ty_le_phoi_tron=1))
            db.add(ChiTietLichSuDuBao(ma_lich_su_du_bao="DB_BROWSER", ma_san_pham=product,
                tu_ngay=today, den_ngay=today+timedelta(days=27), so_luong_du_bao=100))
            db.add(KeHoachSanXuat(ma_ke_hoach="KH_"+suffix, ma_don_hang="DH_"+suffix,
                ngay_ban=today, ma_san_pham=product, so_luong=100))
            db.add(TonKhoNguyenLieu(ma_nguyen_lieu=material, ngay_ghi_nhan=today,
                ton_kho_thuc_te=stock, so_luong_book=0, ton_kho_an_toan=maximum,
                ton_kho_toi_da=maximum, trang_thai="DANG_SU_DUNG"))
            db.add(NguyenLieuNhaCungCap(ma_nguyen_lieu_ncc="MAP_"+suffix, ma_ncc="NCC_BROWSER",
                ma_nguyen_lieu=material, don_gia_nguyen_lieu=100000, so_luong_ton_kho=1000,
                lead_time_ngay=1, ty_le_chat_luong_dat=1, ty_le_giao_dung_han=1, ty_le_giao_du=1)); db.flush()
            db.add(SupplyConfirmation(ma_nguyen_lieu_ncc="MAP_"+suffix, ma_lich_su_du_bao="DB_BROWSER",
                so_luong_can_mua=1000, so_luong_xac_nhan=1000, ngay_xac_nhan=now-timedelta(hours=1),
                hieu_luc_den=now+timedelta(days=7), nguoi_xac_nhan="U_FLOW_BROWSER", nguon_xac_nhan="TEST",
                ly_do="Dữ liệu kiểm thử sẽ được dọn"))
        db.flush()
        late = DonMuaNguyenLieu(ma_ncc="NCC_BROWSER", nguoi_tao="U_FLOW_BROWSER", ngay_dat_hang=today,
            ngay_du_kien_giao=today+timedelta(days=30), tong_tien=8000000, trang_thai="DA_DUYET",
            nguoi_duyet="U_FLOW_BROWSER", thoi_gian_duyet=now)
        db.add(late); db.flush()
        db.add(ChiTietDonMua(ma_don_mua=late.ma_don_mua, ma_nguyen_lieu="NL_LATE", so_luong_mua=80, don_gia_vnd_kg=100000))
        db.commit()
        print(json.dumps({"database": name, "access_token": create_access_token("U_FLOW_BROWSER", "FLOW_BROWSER"),
            "today": str(today), "late_delivery": str(today+timedelta(days=30)), "forecast_end": str(today+timedelta(days=27))}))


def verify():
    with Session(engine) as db:
        name = guard(db)
        rows = [dict(row) for row in db.execute(text("SELECT column_name,data_type FROM information_schema.columns WHERE table_schema='public' AND table_name='ke_hoach_san_xuat' ORDER BY ordinal_position")).mappings()]
        date_columns = [row["column_name"] for row in rows if row["data_type"] == "date"]
        assert date_columns == ["ngay_don_hang"], "Inspect changed schema before drawing timing conclusions"
        stocks = {r.ma_nguyen_lieu: str(r.ton_kho_thuc_te) for r in db.scalars(select(TonKhoNguyenLieu))}
        receipts = db.scalars(select(DeliveryReceipt)).all()
        movements = db.scalars(select(StockMovement).where(StockMovement.loai == "NHAP")).all()
        assert stocks["NL_BUY"] == "60.00", stocks
        assert stocks["NL_NEW"] == "7.00", stocks
        main = db.get(TonKhoNguyenLieu, ("NL_BUY", local_today()))
        assert main.ton_kho_an_toan == main.ton_kho_toi_da == 20
        assert main.so_luong_book == 0
        hold = db.get(StockReservation, ("KH_BUY", "NL_BUY"))
        assert hold.so_luong_giu == 100 and hold.so_luong_xuat == 40 and hold.da_huy == "Y"
        assert db.scalar(select(func.count()).select_from(StockMovement).where(StockMovement.loai == "XUAT")) == 1
        assert len(receipts) == 2 and len(movements) == 2
        assert sum(r.so_luong for r in movements) == 80
        assert db.scalar(select(func.sum(DeliveryReceiptLine.so_luong_nhap_kho))) == 80
        assert len(db.scalars(select(DonMuaNguyenLieu).where(DonMuaNguyenLieu.ma_de_xuat.is_not(None))).all()) == 1
        assert db.scalar(text("SELECT count(*) FROM pg_constraint WHERE NOT convalidated")) == 0
        print(json.dumps({"database": name, "passed": True, "stocks": stocks, "receipts": len(receipts),
            "incoming_movements": len(movements), "total_received_kg": "80.00", "production_plan_columns": rows,
            "production_need_date_exists": False, "legacy_metadata_unchanged": True,
            "reserved_kg": "100.00", "issued_kg": "40.00", "released_kg": "60.00"}, ensure_ascii=False))


if __name__ == "__main__":
    {"seed": seed, "verify": verify}[sys.argv[1]]()
