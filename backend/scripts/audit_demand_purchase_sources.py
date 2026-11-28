"""Read-only audit of zero-purchase rows whose available stock is insufficient."""
import json
from decimal import Decimal

import src.models
from sqlalchemy import select, text
from sqlalchemy.orm import Session
from src.core.database import engine
from src.models.lich_su_du_bao import LichSuDuBao
from src.services.nhu_cau_nguyen_lieu_service import NhuCauNguyenLieuService


def run():
    service = NhuCauNguyenLieuService()
    report = {"forecasts": [], "errors": []}
    with Session(engine) as db:
        db.execute(text("SET TRANSACTION READ ONLY"))
        forecasts = list(db.scalars(select(LichSuDuBao).where(
            LichSuDuBao.trang_thai == "THANH_CONG",
        ).order_by(LichSuDuBao.thoi_gian_chay.desc())))
        for forecast in forecasts:
            code = forecast.ma_lich_su_du_bao
            try:
                rows = service.preview(db, code)["chi_tiet"]
            except Exception as error:
                report["errors"].append({"forecast": code, "error": str(getattr(error, "detail", error))})
                continue
            codes = [row["ma_nguyen_lieu"] for row in rows]
            old_pending = service.repository.pending_quantities(db, codes)
            old_incoming = service.incoming.quantities(db, codes)
            audit = {"forecast": code, "materials": len(rows), "previous_zero_short_stock": [], "current_zero_short_stock": []}
            for row in rows:
                material = row["ma_nguyen_lieu"]
                gap = row["nhu_cau_con_lai_kg"] - row["ton_kho_kha_dung"]
                old_coverage = old_pending.get(material, Decimal(0)) + old_incoming.get(material, Decimal(0))
                if gap > 0 and gap <= old_coverage:
                    audit["previous_zero_short_stock"].append({
                        "material": material, "available_kg": row["ton_kho_kha_dung"],
                        "remaining_kg": row["nhu_cau_con_lai_kg"], "new_purchase_kg": row["so_luong_can_mua_kg"],
                        "new_status": row["trang_thai_mua_hang"],
                    })
                if gap > 0 and row["so_luong_can_mua_kg"] == 0:
                    valid = row["so_luong_dang_xu_ly"] + row["so_luong_dang_ve"]
                    audit["current_zero_short_stock"].append({
                        "material": material, "gap_kg": gap, "linked_coverage_kg": valid,
                        "valid": valid >= gap, "status": row["trang_thai_mua_hang"],
                    })
            report["forecasts"].append(audit)
        db.rollback()
    print(json.dumps(report, ensure_ascii=False, default=str, indent=2))


if __name__ == "__main__":
    run()
