from decimal import Decimal
from fastapi import HTTPException
from sqlalchemy import select
from src.models.stock_movement_model import StockMovement, StockReservation
from src.models.ke_hoach_san_xuat_model import KeHoachSanXuat
from src.models.san_pham_model import SanPham
from src.models.user_model import User
from src.models.chi_tiet_don_mua import ChiTietDonMua
from src.models.don_mua_nguyen_lieu import DonMuaNguyenLieu
from src.models.nha_cung_cap_model import NhaCungCap
from src.services.ton_kho_service import TonKhoService
from src.services.note_provenance import expose_note_source, source_notes
from src.services.historical_issue_reader import historical_movement_codes


def movement_data(row, name, provenance=(), codes=None):
    return expose_note_source({
        **{col.name: getattr(row, col.name) for col in StockMovement.__table__.columns},
        "ten_nguoi_thuc_hien": name,
        "ma_lien_quan": (codes or {}).get("ma_lien_quan"),
        "ma_don_ban_lien_quan": (codes or {}).get("ma_don_ban_lien_quan"),
    }, provenance)


def reservation_history(db, code):
    if db.get(KeHoachSanXuat, code) is None:
        raise HTTPException(404, "Không tìm thấy kế hoạch sản xuất.")
    rows = db.execute(select(StockMovement, User.ho_ten).outerjoin(
        User, StockMovement.nguoi_thuc_hien == User.ma_nguoi_dung
    ).where(StockMovement.tham_chieu == code, StockMovement.loai.in_(("GIU", "HUY_GIU")))
        .order_by(StockMovement.thoi_gian.desc(), StockMovement.id)).all()
    provenance = source_notes(db, 'giao_dich_ton_kho', [row.id for row, _ in rows])
    return [movement_data(row, name, provenance.get(row.id, ()), {"ma_lien_quan": code})
            for row, name in rows]


def stock_status(row):
    return "CON_TON" if row["ton_kho_kha_dung"] > 0 else "HET_TON"


def filtered_stocks(db, search="", muc_ton="", ngay_ghi_nhan=None):
    rows = TonKhoService().list(db, latest_only=True, search=search, ngay_ghi_nhan=ngay_ghi_nhan)
    return [row for row in rows if not muc_ton or stock_status(row) == muc_ton]


def stock_detail(db, code):
    service = TonKhoService()
    material = service.repository.material(db, code)
    rows = service.repository.history(db, code)
    if material is None or not rows:
        raise HTTPException(404, "Không tìm thấy tồn kho nguyên liệu.")
    stock = service._responses(db, [rows[0]])[0]
    purchase_scale = Decimal("1000") if material.don_vi_do_luong.strip().lower() == "g" else Decimal("1")
    movements = db.execute(select(StockMovement, User.ho_ten).outerjoin(
        User, StockMovement.nguoi_thuc_hien == User.ma_nguoi_dung
    ).where(StockMovement.ma_nguyen_lieu == code).order_by(StockMovement.thoi_gian.desc(), StockMovement.id)).all()
    orders = db.execute(select(ChiTietDonMua, DonMuaNguyenLieu, NhaCungCap.ten_ncc)
                        .join(DonMuaNguyenLieu, ChiTietDonMua.ma_don_mua == DonMuaNguyenLieu.ma_don_mua)
                        .join(NhaCungCap, DonMuaNguyenLieu.ma_ncc == NhaCungCap.ma_ncc)
                        .where(ChiTietDonMua.ma_nguyen_lieu == code)
                        .order_by(DonMuaNguyenLieu.ngay_dat_hang.desc())).all()
    hold_details = db.execute(select(StockReservation, KeHoachSanXuat, SanPham.ten_san_pham)
        .join(KeHoachSanXuat, StockReservation.ma_ke_hoach == KeHoachSanXuat.ma_ke_hoach)
        .join(SanPham, KeHoachSanXuat.ma_san_pham == SanPham.ma_san_pham)
        .where(StockReservation.ma_nguyen_lieu == code).order_by(KeHoachSanXuat.ma_ke_hoach)).all()
    holds = [row for row, _, _ in hold_details]
    sourced = sum((row.so_luong_giu - row.so_luong_xuat for row in holds if row.da_huy != "Y"), Decimal("0"))
    provenance = source_notes(db, 'giao_dich_ton_kho', [row.id for row, _ in movements])
    codes = historical_movement_codes(db, code)
    # Only references validated against business records may reach the UI.
    purchase_codes = {order.ma_don_mua for _, order, _ in orders}
    plan_codes = set(db.scalars(select(KeHoachSanXuat.ma_ke_hoach).where(
        KeHoachSanXuat.ma_ke_hoach.in_(select(StockMovement.tham_chieu).where(
            StockMovement.ma_nguyen_lieu == code, StockMovement.loai == "XUAT")))))
    for row, _ in movements:
        if row.loai == "NHAP" and row.tham_chieu in purchase_codes:
            codes[row.id] = {"ma_lien_quan": row.tham_chieu}
        elif row.loai == "XUAT" and row.id not in codes and row.tham_chieu in plan_codes:
            codes[row.id] = {"ma_lien_quan": row.tham_chieu}
    return {
        "ton_kho": stock,
        "ngay_cap_nhat_gan_nhat": movements[0][0].thoi_gian if movements else stock["ngay_ghi_nhan"],
        "hang_dang_ve": stock["hang_dang_ve"],
        "da_giu_chua_co_nguon": stock["so_luong_book"] - sourced,
        "giu_theo_ke_hoach": [{**{key: getattr(row, key) for key in (
            "ma_ke_hoach", "ma_cong_thuc", "so_luong_giu", "so_luong_xuat", "da_huy")},
            "ma_san_pham": plan.ma_san_pham, "ten_san_pham": name, "so_luong_san_xuat": plan.so_luong,
            "ma_don_hang": plan.ma_don_hang, "ma_lich_su_du_bao": plan.ma_lich_su_du_bao,
            "so_luong_can": row.so_luong_can if row.so_luong_can is not None else row.so_luong_giu,
            "so_luong_con_thieu": max(Decimal("0"), (row.so_luong_can if row.so_luong_can is not None else row.so_luong_giu)
                - (row.so_luong_xuat if row.da_huy == "Y" else row.so_luong_giu))}
            for row, plan, name in hold_details],
        "giao_dich": [movement_data(row, name, provenance.get(row.id, ()), codes.get(row.id))
                      for row, name in movements],
        "don_mua": [{"ma_don_mua": order.ma_don_mua, "ten_ncc": supplier,
                     "so_luong_mua": line.so_luong_mua * purchase_scale, "so_luong_thuc_nhan": line.so_luong_thuc_nhan * purchase_scale,
                     "con_cho_giao": max(line.so_luong_mua - line.so_luong_thuc_nhan, Decimal("0")) * purchase_scale if order.trang_thai == "DA_DUYET" else Decimal("0"),
                     "ngay_du_kien_giao": order.ngay_du_kien_giao, "trang_thai": order.trang_thai}
                    for line, order, supplier in orders],
    }


def production_plans(db):
    from src.services.production_plan_service import ProductionPlanService
    return ProductionPlanService().list(db)
