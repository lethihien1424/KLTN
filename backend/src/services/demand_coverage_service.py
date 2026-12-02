"""Demand quantities at stock precision and coverage from actual free stock.

Forecast plans replace the corresponding forecast quantity. Independent customer
plans share the free-stock budget in the aggregate view. A selected forecast
uses current warehouse availability; previewing other forecasts does not reserve
stock. Reservations/issued quantities belong exclusively to their plan.
No stock or document is written by this calculation.
"""
from collections import defaultdict
from decimal import Decimal, ROUND_HALF_UP
from src.services.production_plan_service import ProductionPlanService

ZERO = Decimal("0")


def stock_quantity(kg, material):
    scale = Decimal("1000") if material.don_vi_do_luong.strip().lower() == "g" else Decimal("1")
    return (kg * scale).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP) / scale


class DemandCoverageService:
    def __init__(self, repository, converter):
        self.repository = repository
        self.converter = converter

    def sources(self, db, selected, through):
        plans = self.repository.production_plans(db, through)
        if selected:
            # Only persisted reservations reduce warehouse availability. Other
            # forecasts must not consume free stock through a read-only preview.
            plans = [p for p in plans if p.ma_lich_su_du_bao == selected]
        source_codes = {p.ma_lich_su_du_bao for p in plans if p.ma_lich_su_du_bao}
        if not selected:
            source_codes.update(self.repository.executing_forecasts(db))
        if selected:
            source_codes.add(selected)
        sources = {}
        for code in sorted(source_codes):
            run = self.repository.forecast(db, code)
            details = self.repository.forecast_details(db, code)
            qty = defaultdict(lambda: ZERO)
            for line in details:
                qty[line.ma_san_pham] += Decimal(str(line.so_luong_du_bao))
            sources[code] = dict(quantities=qty, plans=[], priority=(run.thoi_gian_chay.date(), code))
        for plan in plans:
            key = plan.ma_lich_su_du_bao or "PLAN:" + plan.ma_ke_hoach
            if key not in sources:
                sources[key] = dict(quantities=defaultdict(lambda: ZERO), plans=[], priority=(plan.ngay_ban, key))
            sources[key]["plans"].append(plan)
        for source in sources.values():
            raw = defaultdict(lambda: ZERO)
            held = defaultdict(lambda: ZERO)
            issued = defaultdict(lambda: ZERO)
            plan_trace = defaultdict(list)
            residual = dict(source["quantities"])
            for plan in source["plans"]:
                residual[plan.ma_san_pham] = max(ZERO, residual.get(plan.ma_san_pham, ZERO) - Decimal(plan.so_luong))
                requirements = ProductionPlanService().requirements(db, plan)
                materials = self.repository.materials(db, [r["ma_nguyen_lieu"] for r in requirements])
                for line in requirements:
                    code = line["ma_nguyen_lieu"]
                    scale = Decimal("1000") if materials[code].don_vi_do_luong.strip().lower() == "g" else Decimal("1")
                    raw[code] += line["so_luong_can"] / scale
                    used = line["so_luong_xuat"] / scale
                    hold = max(ZERO, (line["so_luong_giu"] - line["so_luong_xuat"]) / scale) if line["da_huy"] == "N" else ZERO
                    held[code] += hold
                    issued[code] += used
                    plan_trace[code].append(dict(ma_ke_hoach=plan.ma_ke_hoach, nhu_cau_kg=line["so_luong_can"] / scale,
                        dang_giu_kg=hold, da_xuat_kg=used, da_huy=line["da_huy"]))
            residual = {code: amount for code, amount in residual.items() if amount > ZERO}
            boms = self.repository.active_boms(db, list(residual))
            lines = self.repository.bom_details(db, [r.ma_cong_thuc for r in boms])
            for code, kg in self.converter.calculate(residual, boms, lines, self.repository.products(db, list(residual))).items():
                raw[code] += kg
            materials = self.repository.materials(db, list(raw))
            source.update(demand={code: stock_quantity(kg, materials[code]) for code, kg in raw.items()},
                          raw=dict(raw), held=held, issued=issued, plan_trace=plan_trace)
        return sources

    @staticmethod
    def allocate_stock(sources, inventories, materials, selected=None):
        pool = {code: max(ZERO, row.ton_kho_kha_dung) / (Decimal("1000") if materials[code].don_vi_do_luong.strip().lower() == "g" else Decimal("1"))
                for code, row in inventories.items()}
        if selected:
            # This is warehouse availability, not a demand-capped allocation.
            # The computed inventory column already subtracts all held stock.
            sources[selected]["available"] = {
                code: pool.get(code, ZERO) for code in sources[selected]["demand"]
            }
            return
        for key in sorted(sources, key=lambda code: sources[code]["priority"]):
            source = sources[key]
            source["available"] = {}
            for code, demand in source["demand"].items():
                remaining = max(ZERO, demand - source["held"][code] - source["issued"][code])
                quantity = min(remaining, pool.get(code, ZERO))
                source["available"][code] = quantity
                pool[code] = pool.get(code, ZERO) - quantity
