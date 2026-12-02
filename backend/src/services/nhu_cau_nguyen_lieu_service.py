from collections import defaultdict
from datetime import date
from decimal import Decimal, ROUND_HALF_UP, ROUND_CEILING

from fastapi import HTTPException

from src.repositories.nhu_cau_nguyen_lieu_repository import NhuCauNguyenLieuRepository
from src.services.quy_doi_bom_service import QuyDoiBomService
from src.services.demand_coverage_service import DemandCoverageService


ZERO = Decimal("0")
TWO_PLACES = Decimal("0.01")


def round_quantity(value):
    return value.quantize(TWO_PLACES, rounding=ROUND_HALF_UP)


def purchase_evidence(proposal_rows, order_rows, receipt_rows, exclude_order=None, suppliers=None):
    suppliers = suppliers or {}
    evidence = defaultdict(list)
    transferred = {(order.ma_de_xuat, order.ma_ncc) for _, order, _ in order_rows}
    for line, proposal in proposal_rows:
        processing = (proposal.trang_thai in ("CHO_DUYET", "DA_DUYET")
                      and (proposal.ma_de_xuat, line.ma_ncc) not in transferred)
        evidence[line.ma_nguyen_lieu].append(dict(
            loai="DE_XUAT", ma_chung_tu=proposal.ma_de_xuat, trang_thai=proposal.trang_thai,
            ma_ncc=line.ma_ncc, ten_ncc=suppliers.get(line.ma_ncc),
            don_gia=line.don_gia_du_kien,
            thanh_tien=line.so_luong_de_xuat_kg * line.don_gia_du_kien if line.don_gia_du_kien is not None else None,
            da_chuyen_don=(proposal.ma_de_xuat, line.ma_ncc) in transferred,
            so_luong_de_xuat_kg=line.so_luong_de_xuat_kg, so_luong_dat_kg=ZERO,
            so_luong_nhan_kg=ZERO, dang_xu_ly_kg=line.so_luong_de_xuat_kg if processing else ZERO,
            cho_nhan_kg=ZERO, phieu_nhan=[], lan_nhan=[],
        ))
    for line, order, proposal in order_rows:
        if order.ma_don_mua == exclude_order:
            continue
        received = ZERO
        receipt_codes = []
        receipt_details = []
        for receipt_line, receipt in receipt_rows:
            if (receipt.ma_don_mua != order.ma_don_mua
                    or receipt_line.ma_chi_tiet_don_mua != line.ma_chi_tiet_don_mua
                    or receipt_line.ma_nguyen_lieu != line.ma_nguyen_lieu):
                continue
            unit = receipt_line.don_vi.strip().lower()
            if unit not in ("g", "kg"):
                continue
            received += receipt_line.so_luong_nhap_kho / (Decimal("1000") if unit == "g" else Decimal("1"))
            receipt_codes.append(receipt.ma_phieu_nhap)
            receipt_details.append(dict(ma_phieu_nhan=receipt.ma_phieu_nhan, ma_phieu_nhap=receipt.ma_phieu_nhap,
                ngay_nhan=receipt.ngay_giao_thuc_te, so_luong_kg=receipt_line.so_luong_nhap_kho / (Decimal("1000") if unit == "g" else Decimal("1")),
                don_gia=receipt_line.don_gia_mua, don_vi=receipt_line.don_vi,
                thanh_tien=receipt_line.so_luong_nhap_kho * receipt_line.don_gia_mua if receipt_line.don_gia_mua is not None else None))
        outstanding = max(ZERO, line.so_luong_mua - line.so_luong_thuc_nhan)
        evidence[line.ma_nguyen_lieu].append(dict(
            loai="DON_MUA", ma_chung_tu=order.ma_don_mua, ma_de_xuat=proposal.ma_de_xuat if proposal else None,
            trang_thai=order.trang_thai, so_luong_de_xuat_kg=ZERO,
            ma_ncc=order.ma_ncc, ten_ncc=suppliers.get(order.ma_ncc),
            don_gia=line.don_gia_vnd_kg, thanh_tien=line.so_luong_mua * line.don_gia_vnd_kg,
            da_chuyen_don=False,
            so_luong_dat_kg=line.so_luong_mua, so_luong_nhan_kg=received,
            dang_xu_ly_kg=outstanding if order.trang_thai == "CHUA_DUYET" else ZERO,
            cho_nhan_kg=outstanding if order.trang_thai == "DA_DUYET" else ZERO,
            phieu_nhan=receipt_codes, lan_nhan=receipt_details,
        ))
    return evidence


class HangDangVeService:
    """Current commitment rule; date filtering can be added when demand dates exist."""

    COMMITTED_STATUSES = ("DA_DUYET",)

    def __init__(self, repository):
        self.repository = repository

    def quantities(self, db, material_codes):
        return self.repository.incoming_quantities(db, material_codes, self.COMMITTED_STATUSES)


class NhuCauNguyenLieuService:
    def __init__(self):
        self.repository = NhuCauNguyenLieuRepository()
        self.converter = QuyDoiBomService()
        self.incoming = HangDangVeService(self.repository)

    def preview(self, db, forecast_code=None, exclude_proposal=None, exclude_order=None):
        if forecast_code and self.repository.forecast(db, forecast_code) is None:
            raise HTTPException(404, "Không tìm thấy lịch sử dự báo.")
        forecast_details = self.repository.forecast_details(db, forecast_code) if forecast_code else []
        if forecast_code and not forecast_details:
            raise HTTPException(422, "Lịch sử dự báo chưa có chi tiết.")

        forecast_by_product = defaultdict(lambda: ZERO)
        for row in forecast_details:
            if row.so_luong_du_bao is None or row.so_luong_du_bao < 0:
                raise HTTPException(422, f"Thiếu dữ liệu dự báo cho sản phẩm {row.ma_san_pham}.")
            forecast_by_product[row.ma_san_pham] += Decimal(str(row.so_luong_du_bao))
        boms = self.repository.active_boms(db, list(forecast_by_product))
        bom_details = self.repository.bom_details(db, [row.ma_cong_thuc for row in boms])
        products = self.repository.products(db, list(forecast_by_product))
        forecast_demand = self.converter.calculate(forecast_by_product, boms, bom_details, products)
        coverage = DemandCoverageService(self.repository, self.converter)
        sources = coverage.sources(db, forecast_code, max((row.den_ngay for row in forecast_details), default=date.max))
        all_codes = sorted({code for source in sources.values() for code in source["demand"]})
        materials = self.repository.materials(db, all_codes)
        inventories = self.repository.latest_inventories(db, all_codes)
        missing_inventory = [code for code in all_codes if code not in inventories]
        if missing_inventory:
            raise HTTPException(422, "Thiếu snapshot tồn kho cho nguyên liệu: " + ", ".join(missing_inventory))
        coverage.allocate_stock(sources, inventories, materials, selected=forecast_code)
        selected_sources = [sources[forecast_code]] if forecast_code else list(sources.values())
        demand = defaultdict(lambda: ZERO)
        held = defaultdict(lambda: ZERO)
        issued = defaultdict(lambda: ZERO)
        allocated = defaultdict(lambda: ZERO)
        plan_trace = defaultdict(list)
        raw_demand = defaultdict(lambda: ZERO)
        for source in selected_sources:
            for code, amount in source["demand"].items():
                demand[code] += amount
                raw_demand[code] += source["raw"][code]
                held[code] += source["held"][code]
                issued[code] += source["issued"][code]
                allocated[code] += source["available"][code]
                plan_trace[code].extend(source["plan_trace"][code])
        codes = sorted(demand)
        documents = purchase_evidence(*self.repository.purchase_documents(
            db, codes, forecast_code, exclude_proposal), exclude_order=exclude_order,
            suppliers=self.repository.suppliers(db))

        result = []
        for code in codes:
            inventory = inventories[code]
            material = materials.get(code)
            if material is None:
                raise HTTPException(422, f"Nguyên liệu {code} trong BOM không tồn tại.")
            unit = (getattr(material, "don_vi_do_luong", "kg") or "").strip().lower()
            if unit not in ("kg", "g"):
                raise HTTPException(422, f"Nguyên liệu {code} phải có đơn vị kg hoặc g để tính nhu cầu theo BOM.")
            scale = Decimal("1000") if unit == "g" else Decimal("1")
            available = allocated[code]
            # Purchase order quantities already use kg; inventory uses the master unit.
            evidence = documents[code]
            inbound = sum((row["cho_nhan_kg"] for row in evidence), ZERO)
            processing = sum((row["dang_xu_ly_kg"] for row in evidence), ZERO)
            remaining_demand = max(ZERO, demand[code] - held[code] - issued[code])
            shortage = remaining_demand - available - inbound - processing
            shortage_positive = max(ZERO, shortage)
            # Demand is settled once, in the stock master's precision. Do not
            # ceil a sub-cent residue after subtracting two-decimal documents.
            # Orders store kg to two places. Only an actual deficit remaining
            # after settling stock precision may be rounded up to that precision.
            purchase = shortage_positive.quantize(TWO_PLACES, rounding=ROUND_CEILING)
            status = ("CAN_MUA_THEM" if purchase > ZERO else
                      "DA_DAP_UNG" if available >= remaining_demand else
                      "CHO_NHAN_HANG" if available + inbound >= remaining_demand else "DANG_XU_LY_MUA")
            ordered = sum((row["so_luong_dat_kg"] for row in evidence), ZERO)
            received = sum((row["so_luong_nhan_kg"] for row in evidence), ZERO)
            received_in_full = (bool(forecast_code) and ordered > ZERO and received >= ordered
                                and purchase == ZERO and inbound == ZERO and processing == ZERO
                                and all(row["so_luong_nhan_kg"] >= row["so_luong_dat_kg"]
                                        for row in evidence if row["loai"] == "DON_MUA"))
            result.append({
                "ma_nguyen_lieu": code,
                "ten_nguyen_lieu": material.ten_nguyen_lieu,
                "nhu_cau_du_bao_kg": round_quantity(forecast_demand.get(code, ZERO)),
                "nhu_cau_con_lai_kg": remaining_demand,
                "so_luong_dang_xu_ly": round_quantity(processing),
                "ton_kho_kha_dung": available,
                "so_luong_dang_ve": round_quantity(inbound),
                "so_luong_thieu_kg": shortage,
                "so_luong_can_mua_kg": round_quantity(purchase),
                "trang_thai_mua_hang": status,
                "da_mua_va_nhan_du": received_in_full,
                "so_luong_da_de_xuat_kg": round_quantity(sum((row["so_luong_de_xuat_kg"] for row in evidence), ZERO)),
                "so_luong_da_dat_kg": round_quantity(ordered),
                "so_luong_da_nhan_kg": round_quantity(received),
                "so_luong_dang_giu_kg": held[code],
                "so_luong_da_xuat_san_xuat_kg": issued[code],
                "chung_tu_mua_hang": evidence,
                "nhu_cau_goc_kg": str(raw_demand[code]),
                "nhu_cau_da_chot_kg": demand[code],
                "ton_kho_kha_dung_toan_kho_kg": inventory.ton_kho_kha_dung / scale,
                "ton_phan_bo_nguon_khac_kg": sum((source["available"].get(code, ZERO) for key, source in sources.items() if forecast_code and key != forecast_code), ZERO),
                "ke_hoach_lien_quan": plan_trace[code],
                "phan_bo_ton_kho": [dict(nguon=key, so_luong_kg=source["available"].get(code, ZERO)) for key, source in sources.items() if source["available"].get(code, ZERO) > ZERO],
                "cach_tinh": "Chốt nhu cầu một lần theo 0,01 đơn vị lưu kho (kg hoặc g), làm tròn HALF_UP. Kế hoạch của dự báo thay phần dự báo tương ứng. Với nguồn dự báo đã chọn, dùng tồn khả dụng của snapshot mới nhất như màn Tồn kho: tồn thực tế trừ lượng đã giữ; không phân bổ giả định cho dự báo khác và không trừ giữ lần hai. Giữ/xuất chỉ bù kế hoạch sở hữu. Chỉ trừ hàng chờ nhận và chứng từ đang xử lý đúng nguồn; hàng đã nhận nằm trong tồn, không trừ lại. Với nhu cầu tổng hợp, tồn tự do được phân bổ một lần theo ngày nguồn, rồi mã nguồn.",
            })
        return {"ma_lich_su_du_bao": forecast_code, "chi_tiet": result}
