"""Read-only source trace; writes JSON to stdout, never modifies business data."""
import json
import sys
from decimal import Decimal
from collections import defaultdict
from datetime import date
import src.models
from sqlalchemy import select, text
from sqlalchemy.orm import Session
from src.core.database import engine
from src.models.ke_hoach_san_xuat_model import KeHoachSanXuat
from src.models.stock_movement_model import StockReservation, StockMovement
from src.models.nha_cung_cap_model import NhaCungCap
from src.services.nhu_cau_nguyen_lieu_service import NhuCauNguyenLieuService


def record(row):
    return {column.key: getattr(row, column.key) for column in row.__mapper__.column_attrs}


def run(code):
    service = NhuCauNguyenLieuService()
    with Session(engine) as db:
        db.execute(text("SET TRANSACTION READ ONLY"))
        details = service.repository.forecast_details(db, code)
        products = service.repository.products(db, [r.ma_san_pham for r in details])
        boms = service.repository.active_boms(db, list(products))
        lines = service.repository.bom_details(db, [r.ma_cong_thuc for r in boms])
        quantities = defaultdict(lambda: Decimal("0"))
        for row in details:
            quantities[row.ma_san_pham] += Decimal(str(row.so_luong_du_bao))
        raw = service.converter.calculate(quantities, boms, lines, products)
        codes = list(raw)
        proposals, orders, receipts = service.repository.purchase_documents(db, codes, code)
        plans = service.repository.production_plans(db, max((r.den_ngay for r in details), default=date.max))
        planned = defaultdict(lambda: Decimal("0"))
        for plan in plans:
            planned[plan.ma_san_pham] += Decimal(plan.so_luong)
        old_target = {product: max(quantities[product], planned[product]) for product in set(quantities) | set(planned)}
        old_boms = service.repository.active_boms(db, list(old_target))
        old_raw = service.converter.calculate(old_target, old_boms, service.repository.bom_details(db, [r.ma_cong_thuc for r in old_boms]), service.repository.products(db, list(old_target)))
        materials = service.repository.materials(db, list(old_raw))
        inventories = service.repository.latest_inventories(db, list(old_raw))
        covered = defaultdict(lambda: Decimal("0"))
        for allocation in service.repository.production_allocations(db, [p.ma_ke_hoach for p in plans]):
            scale = Decimal("1000") if materials[allocation.ma_nguyen_lieu].don_vi_do_luong.strip().lower() == "g" else Decimal("1")
            covered[allocation.ma_nguyen_lieu] += (allocation.so_luong_giu if allocation.da_huy == "N" else allocation.so_luong_xuat) / scale
        pending = service.repository.pending_quantities(db, list(old_raw))
        incoming = service.incoming.quantities(db, list(old_raw))
        old_formula = {}
        for material, kg in old_raw.items():
            scale = Decimal("1000") if materials[material].don_vi_do_luong.strip().lower() == "g" else Decimal("1")
            remaining = max(Decimal("0"), kg - covered[material])
            gap = remaining - inventories[material].ton_kho_kha_dung / scale - pending.get(material, Decimal("0")) - incoming.get(material, Decimal("0"))
            old_formula[material] = dict(raw_remaining_kg=remaining, raw_gap_kg=gap)
        report = dict(forecast=code, raw_forecast_kg=raw,
            old_formula_recalculation=old_formula,
            forecast_details=[record(r) for r in details], products=[record(r) for r in products.values()],
            boms=[record(r) for r in boms], bom_lines=[record(r) for r in lines],
            plans=[record(r) for r in db.scalars(select(KeHoachSanXuat).order_by(KeHoachSanXuat.ma_ke_hoach))],
            reservations=[record(r) for r in db.scalars(select(StockReservation).where(StockReservation.ma_nguyen_lieu.in_(codes)))],
            inventories=[record(r) for r in service.repository.latest_inventories(db, codes).values()],
            proposals=[dict(line=record(line), document=record(doc)) for line, doc in proposals],
            orders=[dict(line=record(line), document=record(doc)) for line, doc, _ in orders],
            receipts=[dict(line=record(line), document=record(doc)) for line, doc in receipts],
            movements=[record(r) for r in db.scalars(select(StockMovement).where(StockMovement.ma_nguyen_lieu.in_(codes)))],
            suppliers={r.ma_ncc: r.ten_ncc for r in db.scalars(select(NhaCungCap))},
            preview=service.preview(db, code))
        db.rollback()
    print(json.dumps(report, ensure_ascii=False, default=str, indent=2))


if __name__ == "__main__":
    run(sys.argv[1] if len(sys.argv) > 1 else "LSDB0011")
