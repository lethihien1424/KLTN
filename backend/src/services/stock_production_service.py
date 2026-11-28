from decimal import Decimal
from fastapi import HTTPException
from pydantic import BaseModel, ConfigDict, Field, model_validator
from sqlalchemy import select

from src.models.ke_hoach_san_xuat_model import KeHoachSanXuat
from src.models.stock_movement_model import StockReservation, StockOperation
from src.repositories.nhu_cau_nguyen_lieu_repository import NhuCauNguyenLieuRepository
from src.schemas.ton_kho_schema import Quantity
from src.services.stock_accounting_service import StockAccountingService
from src.services.ton_kho_service import TonKhoService
from src.services.production_plan_service import ProductionPlanService


class IssueLine(BaseModel):
    model_config = ConfigDict(extra="forbid")
    ma_nguyen_lieu: str = Field(min_length=1, max_length=20)
    so_luong: Quantity


class IssueRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    request_id: str = Field(min_length=16, max_length=64)
    chi_tiet: list[IssueLine] = Field(min_length=1, max_length=1000)
    ghi_chu: str | None = Field(default=None, max_length=2000)

    @model_validator(mode="after")
    def unique_materials(self):
        if len({line.ma_nguyen_lieu for line in self.chi_tiet}) != len(self.chi_tiet):
            raise ValueError("Trùng nguyên liệu trong phiếu xuất.")
        if not any(line.so_luong > 0 for line in self.chi_tiet):
            raise ValueError("Phiếu xuất phải có số lượng lớn hơn 0.")
        return self


class ReserveRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    chi_tiet: list[IssueLine] = Field(min_length=1, max_length=1000)

    @model_validator(mode="after")
    def unique_materials(self):
        if len({line.ma_nguyen_lieu for line in self.chi_tiet}) != len(self.chi_tiet):
            raise ValueError("Trùng nguyên liệu giữ cho kế hoạch.")
        return self


class StockProductionService:
    accounting = StockAccountingService()
    demand = NhuCauNguyenLieuRepository()

    @staticmethod
    def plan(db, code):
        plan = db.scalar(select(KeHoachSanXuat).where(KeHoachSanXuat.ma_ke_hoach == code)
                         .with_for_update().execution_options(populate_existing=True))
        if plan is None:
            raise HTTPException(404, "Không tìm thấy kế hoạch sản xuất.")
        return plan

    @staticmethod
    def reservations(db, code):
        return list(db.scalars(select(StockReservation).where(StockReservation.ma_ke_hoach == code)
                              .order_by(StockReservation.ma_nguyen_lieu).with_for_update()
                              .execution_options(populate_existing=True)))

    def reserve(self, db, code, payload=None):
        with TonKhoService._write(db):
            plan = self.plan(db, code)
            if plan.trang_thai_san_xuat != "CHO_SAN_XUAT" or plan.so_luong <= 0:
                raise HTTPException(409, "Chỉ giữ nguyên liệu cho kế hoạch đang chờ sản xuất có số lượng hợp lệ.")
            reservations = self.reservations(db, code)
            if any(row.da_huy == "Y" for row in reservations):
                raise HTTPException(409, "Kế hoạch đã hủy giữ. Không khôi phục các giao dịch giữ/xuất cũ.")
            if any(row.so_luong_ke_hoach != plan.so_luong for row in reservations):
                raise HTTPException(409, "Số lượng kế hoạch khác với bản đã giữ. Cần đối soát trước khi giữ thêm.")
            planning = ProductionPlanService()
            requirements = planning.requirements(db, plan, reservations, lock=True)
            rows = {row.ma_nguyen_lieu: row for row in reservations}
            created_rows = []
            reserved_any = False
            requested = {line.ma_nguyen_lieu: line.so_luong for line in payload.chi_tiet} if payload else None
            if requested is not None and not set(requested).issubset({row["ma_nguyen_lieu"] for row in requirements}):
                raise HTTPException(422, "Chỉ giữ nguyên liệu thuộc BOM đã chốt của kế hoạch.")
            for requirement in sorted(requirements, key=lambda row: row["ma_nguyen_lieu"]):
                material = requirement["ma_nguyen_lieu"]
                stock, master = self.accounting.lock(db, material, required=False)
                unit = master.don_vi_do_luong.strip().lower()
                if unit not in ("kg", "g") or master.trang_thai != "DANG_SU_DUNG":
                    raise HTTPException(422, f"{master.ten_nguyen_lieu}: nguyên liệu cần đang sử dụng và có đơn vị kg/g.")
                row = rows.get(material)
                if row is None:
                    row = StockReservation(ma_ke_hoach=code, so_luong_ke_hoach=plan.so_luong, **requirement)
                    created_rows.append(row)
                shortage = max(Decimal("0"), requirement["so_luong_can"] - row.so_luong_giu)
                available = max(Decimal("0"), stock.ton_kho_thuc_te - stock.so_luong_book) if stock else Decimal("0")
                quantity = requested.get(material, Decimal("0")) if requested is not None else min(shortage, available)
                if quantity > shortage or quantity > available:
                    raise HTTPException(409, f"{master.ten_nguyen_lieu}: lượng giữ thêm vượt phần kế hoạch còn thiếu hoặc tồn khả dụng. Vui lòng tải lại.")
                if quantity:
                    reserved_any = True
                    held = stock.so_luong_book
                    stock.so_luong_book += quantity
                    row.so_luong_giu += quantity
                    self.accounting.record(db, stock, stock.ton_kho_thuc_te, held, "GIU", code, "Giữ thêm phần kế hoạch còn thiếu theo BOM đã chốt")
            # An unsuccessful first hold must not freeze an editable sales-order plan.
            if reserved_any:
                db.add_all(created_rows)
            db.flush()
            result = planning.describe(db, plan)
        missing = [f'{row["ten_nguyen_lieu"]}: {row["so_luong_thieu_thuc_te"]} {row["don_vi_do_luong"]}'
                   for row in result["chi_tiet"] if row["so_luong_thieu_thuc_te"] > 0]
        result["message"] = ("Đã ghi nhận giữ nguyên liệu. Thiếu thực tế: " + "; ".join(missing) if missing else
            "Đã ghi nhận giữ nguyên liệu. Kho đủ cho phần chưa giữ." if any(row["so_luong_chua_giu"] > 0 for row in result["chi_tiet"]) else
            "Đã giữ đủ nguyên liệu cho kế hoạch.")
        return result

    def issue(self, db, code, payload):
        with TonKhoService._write(db):
            plan = self.plan(db, code)
            fingerprint = payload.model_dump(mode="json")
            existing = db.get(StockOperation, payload.request_id)
            if existing:
                if existing.ma_ke_hoach != code or existing.payload != fingerprint:
                    raise HTTPException(409, "Mã yêu cầu đã dùng với nội dung khác.")
                return {"message": "Phiếu xuất này đã được ghi nhận.", "request_id": payload.request_id}
            if plan.trang_thai_san_xuat != "CHO_SAN_XUAT":
                raise HTTPException(409, "Kế hoạch không còn chờ sản xuất.")
            reservations = self.reservations(db, code)
            requested = {line.ma_nguyen_lieu: line.so_luong for line in payload.chi_tiet}
            if set(requested) != {row.ma_nguyen_lieu for row in reservations}:
                raise HTTPException(422, "Phải cung cấp đầy đủ từng nguyên liệu đã giữ của kế hoạch (có thể xuất 0).")
            if any(row.da_huy == "Y" for row in reservations):
                raise HTTPException(409, "Kế hoạch đã hủy giữ nguyên liệu.")
            for row in reservations:
                stock, _ = self.accounting.lock(db, row.ma_nguyen_lieu)
                quantity = requested[row.ma_nguyen_lieu]
                if quantity > row.so_luong_giu - row.so_luong_xuat:
                    raise HTTPException(409, "Số thực xuất vượt phần còn giữ của kế hoạch.")
                if quantity > stock.ton_kho_thuc_te or quantity > stock.so_luong_book:
                    raise HTTPException(409, "Không đủ tồn thực tế hoặc dữ liệu đã giữ cần đối soát.")
                if quantity:
                    before, held = stock.ton_kho_thuc_te, stock.so_luong_book
                    stock.ton_kho_thuc_te -= quantity
                    stock.so_luong_book -= quantity
                    row.so_luong_xuat += quantity
                    self.accounting.record(db, stock, before, held, "XUAT", code, "Xuất nguyên liệu sản xuất", payload.ghi_chu)
            db.add(StockOperation(id=payload.request_id, ma_ke_hoach=code, payload=fingerprint))
            db.flush()
        return {"message": "Đã xuất nguyên liệu.", "request_id": payload.request_id}

    def cancel(self, db, code):
        with TonKhoService._write(db):
            self.plan(db, code)
            reservations = self.reservations(db, code)
            if not reservations:
                raise HTTPException(409, "Kế hoạch chưa giữ nguyên liệu.")
            for row in reservations:
                if row.da_huy == "Y":
                    continue
                stock, _ = self.accounting.lock(db, row.ma_nguyen_lieu)
                remaining = row.so_luong_giu - row.so_luong_xuat
                if remaining > stock.so_luong_book:
                    raise HTTPException(409, "Số đã giữ cần đối soát trước khi giải phóng.")
                held = stock.so_luong_book
                stock.so_luong_book -= remaining
                row.da_huy = "Y"
                if remaining:
                    self.accounting.record(db, stock, stock.ton_kho_thuc_te, held, "HUY_GIU", code, "Hủy phần nguyên liệu chưa xuất")
        return {"message": "Đã giải phóng phần nguyên liệu chưa xuất; phần đã xuất được giữ trong lịch sử."}
