from collections import defaultdict
from decimal import Decimal, ROUND_HALF_UP

from fastapi import HTTPException
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from src.models.ke_hoach_san_xuat_model import KeHoachSanXuat
from src.models.lich_su_du_bao import LichSuDuBao
from src.models.san_pham_model import SanPham
from src.models.stock_movement_model import StockReservation
from src.models.cong_thuc_model import CongThuc
from src.models.chi_tiet_cong_thuc_model import ChiTietCongThuc
from src.repositories.nhu_cau_nguyen_lieu_repository import NhuCauNguyenLieuRepository
from src.services.quy_doi_bom_service import QuyDoiBomService
from src.services.stock_accounting_service import local_today


class ForecastPlanInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    ma_lich_su_du_bao: str = Field(min_length=1, max_length=20)
    ma_san_pham: str = Field(min_length=1, max_length=20)
    so_luong: int = Field(gt=0, le=2147483647, strict=True)


def required_quantity(row):
    return row.so_luong_can if row.so_luong_can is not None else row.so_luong_giu


class ProductionPlanService:
    repository = NhuCauNguyenLieuRepository()

    @staticmethod
    def product_block_reason(product):
        if product is None:
            return "Không tìm thấy sản phẩm."
        if product.trang_thai == "NGUNG_BAN":
            return f"{product.ten_san_pham}: sản phẩm đã ngừng kinh doanh, không thể lập kế hoạch sản xuất."
        if product.trang_thai != "DANG_KINH_DOANH":
            return f"{product.ten_san_pham}: trạng thái kinh doanh không hợp lệ. Vui lòng kiểm tra tại Quản lý sản phẩm."
        return None

    def requirements(self, db, plan, reservations=None, lock=False):
        if reservations is None:
            reservations = list(db.scalars(select(StockReservation).where(StockReservation.ma_ke_hoach == plan.ma_ke_hoach)))
        if reservations:
            return [{"ma_nguyen_lieu": row.ma_nguyen_lieu, "ma_cong_thuc": row.ma_cong_thuc,
                     "so_luong_can": required_quantity(row), "so_luong_giu": row.so_luong_giu,
                     "so_luong_xuat": row.so_luong_xuat, "da_huy": row.da_huy} for row in reservations]
        if lock:
            product = db.scalar(select(SanPham).where(SanPham.ma_san_pham == plan.ma_san_pham).with_for_update(read=True).execution_options(populate_existing=True))
            boms = list(db.scalars(select(CongThuc).where(CongThuc.ma_san_pham == plan.ma_san_pham,
                CongThuc.trang_thai == "DANG_SU_DUNG").order_by(CongThuc.ma_cong_thuc).with_for_update(read=True).execution_options(populate_existing=True)))
            lines = list(db.scalars(select(ChiTietCongThuc).where(ChiTietCongThuc.ma_cong_thuc.in_([bom.ma_cong_thuc for bom in boms]))
                .order_by(ChiTietCongThuc.ma_cong_thuc, ChiTietCongThuc.ma_nguyen_lieu).with_for_update(read=True).execution_options(populate_existing=True)))
            products = {plan.ma_san_pham: product}
        else:
            boms = self.repository.active_boms(db, [plan.ma_san_pham])
            lines = self.repository.bom_details(db, [bom.ma_cong_thuc for bom in boms])
            products = self.repository.products(db, [plan.ma_san_pham])
        quantities = QuyDoiBomService.calculate({plan.ma_san_pham: Decimal(plan.so_luong)}, boms, lines,
            products)
        materials = self.repository.materials(db, list(quantities))
        result = []
        for code, kg in sorted(quantities.items()):
            material = materials.get(code)
            if material is None or material.don_vi_do_luong.strip().lower() not in ("kg", "g"):
                raise HTTPException(422, "Nguyên liệu trong BOM phải có đơn vị kg hoặc g.")
            if material.trang_thai != "DANG_SU_DUNG":
                raise HTTPException(422, f"{material.ten_nguyen_lieu}: nguyên liệu đã ngừng sử dụng.")
            scale = 1000 if material.don_vi_do_luong.strip().lower() == "g" else 1
            quantity = (kg * scale).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
            if quantity > Decimal("999999999999.99"):
                raise HTTPException(422, "Số lượng nguyên liệu của kế hoạch vượt giới hạn lưu trữ.")
            result.append({"ma_nguyen_lieu": code, "ma_cong_thuc": boms[0].ma_cong_thuc,
                "so_luong_can": quantity, "so_luong_giu": Decimal("0"), "so_luong_xuat": Decimal("0"), "da_huy": "N"})
        return result

    def describe(self, db, plan, requirements=None):
        product = db.get(SanPham, plan.ma_san_pham)
        result = {"ma_ke_hoach": plan.ma_ke_hoach, "ma_san_pham": plan.ma_san_pham,
            "ten_san_pham": product.ten_san_pham, "so_luong": plan.so_luong, "trang_thai": plan.trang_thai_san_xuat,
            "ma_don_hang": plan.ma_don_hang, "ma_lich_su_du_bao": plan.ma_lich_su_du_bao, "chi_tiet": [], "loi_bom": None}
        try:
            requirements = requirements if requirements is not None else self.requirements(db, plan)
        except HTTPException as exc:
            result["loi_bom"] = exc.detail
            return result
        materials = self.repository.materials(db, [row["ma_nguyen_lieu"] for row in requirements])
        stocks = self.repository.latest_inventories(db, list(materials))
        for row in requirements:
            material = materials[row["ma_nguyen_lieu"]]
            stock = stocks.get(material.ma_nguyen_lieu)
            remaining = max(Decimal("0"), row["so_luong_can"] - (row["so_luong_xuat"] if row["da_huy"] == "Y" else row["so_luong_giu"]))
            available = max(Decimal("0"), stock.ton_kho_thuc_te - stock.so_luong_book) if stock else Decimal("0")
            result["chi_tiet"].append({**row, "ten_nguyen_lieu": material.ten_nguyen_lieu,
                "don_vi_do_luong": material.don_vi_do_luong, "so_luong_con_thieu": remaining,
                "so_luong_chua_giu": remaining,
                "so_luong_thieu_thuc_te": max(Decimal("0"), remaining - available),
                "ton_kha_dung": available, "co_the_giu": min(remaining, available) if row["da_huy"] != "Y" else Decimal("0")})
        return result

    def list(self, db):
        return [self.describe(db, plan) for plan in db.scalars(select(KeHoachSanXuat).order_by(
            KeHoachSanXuat.ngay_ban.desc(), KeHoachSanXuat.ma_ke_hoach.desc()))]

    def forecasts(self, db):
        existing = {(plan.ma_lich_su_du_bao, plan.ma_san_pham): plan.ma_ke_hoach
                    for plan in db.scalars(select(KeHoachSanXuat).where(KeHoachSanXuat.ma_lich_su_du_bao.is_not(None)))}
        result = []
        for run in db.scalars(select(LichSuDuBao).where(LichSuDuBao.trang_thai == "THANH_CONG").order_by(LichSuDuBao.thoi_gian_chay.desc(), LichSuDuBao.ma_lich_su_du_bao.desc())):
            quantities = defaultdict(int)
            for row in self.repository.forecast_details(db, run.ma_lich_su_du_bao):
                quantities[row.ma_san_pham] += row.so_luong_du_bao
            products = self.repository.products(db, list(quantities))
            result.append({"ma_lich_su_du_bao": run.ma_lich_su_du_bao, "thoi_gian_chay": run.thoi_gian_chay,
                "san_pham": [{"ma_san_pham": code, "ten_san_pham": products[code].ten_san_pham,
                    "trang_thai": products[code].trang_thai,
                    "co_the_lap_ke_hoach": self.product_block_reason(products[code]) is None and (run.ma_lich_su_du_bao, code) not in existing,
                    "ly_do_khong_the_lap": self.product_block_reason(products[code]) or ("Đã có kế hoạch cho sản phẩm trong lần dự báo này." if (run.ma_lich_su_du_bao, code) in existing else None),
                    "so_luong_du_bao": qty, "ma_ke_hoach": existing.get((run.ma_lich_su_du_bao, code))}
                    for code, qty in sorted(quantities.items()) if qty > 0]})
        return result

    def create(self, db, payload):
        try:
            run = db.scalar(select(LichSuDuBao).where(LichSuDuBao.ma_lich_su_du_bao == payload.ma_lich_su_du_bao).with_for_update())
            if run is None or run.trang_thai != "THANH_CONG":
                raise HTTPException(422, "Chọn một lần dự báo đã chạy thành công.")
            if not any(row.ma_san_pham == payload.ma_san_pham and row.so_luong_du_bao > 0 for row in self.repository.forecast_details(db, run.ma_lich_su_du_bao)):
                raise HTTPException(422, "Sản phẩm không có trong kết quả dự báo đã chọn.")
            product = db.scalar(select(SanPham).where(SanPham.ma_san_pham == payload.ma_san_pham).with_for_update(read=True).execution_options(populate_existing=True))
            blocked = self.product_block_reason(product)
            if blocked:
                raise HTTPException(422, blocked)
            if db.scalar(select(KeHoachSanXuat.ma_ke_hoach).where(KeHoachSanXuat.ma_lich_su_du_bao == run.ma_lich_su_du_bao,
                    KeHoachSanXuat.ma_san_pham == payload.ma_san_pham)):
                raise HTTPException(409, "Đã có kế hoạch cho sản phẩm trong lần dự báo này. Vui lòng dùng kế hoạch hiện có.")
            plan = KeHoachSanXuat(ma_don_hang=None, ma_lich_su_du_bao=run.ma_lich_su_du_bao,
                ma_san_pham=payload.ma_san_pham, so_luong=payload.so_luong, ngay_ban=local_today(), trang_thai_san_xuat="CHO_SAN_XUAT")
            requirements = self.requirements(db, plan, [], lock=True)
            db.add(plan); db.flush()
            for row in requirements:
                db.add(StockReservation(ma_ke_hoach=plan.ma_ke_hoach, so_luong_ke_hoach=plan.so_luong, **row))
            db.flush()
            result = self.describe(db, plan)
            db.commit()
            return result
        except IntegrityError as exc:
            db.rollback()
            raise HTTPException(409, "Kế hoạch cho sản phẩm và lần dự báo đã tồn tại hoặc dữ liệu nguồn đã thay đổi.") from exc
        except Exception:
            db.rollback()
            raise
