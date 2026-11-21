# ###D:\KLTN_511\KLTN\backend\src\services\dashboard_service.py
# import calendar
# from datetime import date, timedelta
# from decimal import Decimal

# from fastapi import HTTPException

# from src.repositories.dashboard_repository import (
#     DashboardRepository,
# )


# class DashboardService:
#     PROPOSAL_STATUSES = (
#         "CHO_DUYET",
#         "DA_DUYET",
#         "TU_CHOI",
#     )

#     ORDER_STATUSES = (
#         "CHUA_DUYET",
#         "DA_DUYET",
#         "TU_CHOI",
#         "DA_NHAN_HANG",
#     )

#     def __init__(self):
#         self.repository = DashboardRepository()

#     @staticmethod
#     def _resolve_period_dates(
#         period_type: str,
#         year: int | None = None,
#         month: int | None = None,
#         week: int | None = None,
#         date_val: date | None = None,
#     ) -> tuple[date, date, str]:
#         today = date.today()

#         if period_type == "ngay":
#             target_date = date_val or today
#             start_date = target_date
#             end_date = target_date
#             period_label = f"Ngày {target_date:%d/%m/%Y}"

#         elif period_type == "nam":
#             target_year = year or today.year
#             start_date = date(target_year, 1, 1)
#             end_date = date(target_year, 12, 31)
#             period_label = f"Năm {target_year}"

#         elif period_type == "thang":
#             target_year = year or today.year
#             target_month = month or today.month

#             _, last_day = calendar.monthrange(
#                 target_year,
#                 target_month,
#             )

#             start_date = date(
#                 target_year,
#                 target_month,
#                 1,
#             )

#             end_date = date(
#                 target_year,
#                 target_month,
#                 last_day,
#             )

#             period_label = (
#                 f"Tháng {target_month:02d}/{target_year}"
#             )

#         elif period_type == "tuan":
#             target_year = year or today.isocalendar().year
#             target_week = week or today.isocalendar().week

#             try:
#                 start_date = date.fromisocalendar(
#                     target_year,
#                     target_week,
#                     1,
#                 )

#                 end_date = date.fromisocalendar(
#                     target_year,
#                     target_week,
#                     7,
#                 )

#             except ValueError as exc:
#                 raise HTTPException(
#                     status_code=422,
#                     detail=(
#                         f"Năm {target_year} không có "
#                         f"tuần ISO {target_week}."
#                     ),
#                 ) from exc

#             period_label = (
#                 f"Tuần {target_week:02d} "
#                 f"({start_date:%d/%m} - "
#                 f"{end_date:%d/%m/%Y})"
#             )

#         else:
#             target_year = year or today.year
#             _, last_day = calendar.monthrange(
#                 target_year,
#                 today.month,
#             )

#             start_date = date(
#                 target_year,
#                 today.month,
#                 1,
#             )

#             end_date = date(
#                 target_year,
#                 today.month,
#                 last_day,
#             )

#             period_label = (
#                 f"Tháng {today.month:02d}/{target_year}"
#             )

#         return start_date, end_date, period_label

#     def inventory_alerts(self, db):
#         results = []

#         for stock, material in self.repository.low_stock(db):
#             avail = stock.ton_kho_kha_dung
#             safety = stock.ton_kho_an_toan

#             shortage = max(
#                 Decimal("0"),
#                 safety - avail,
#             )

#             level = (
#                 "KHAN_CAP"
#                 if avail <= Decimal("0")
#                 else "CANH_BAO"
#             )

#             results.append(
#                 {
#                     "ma_nguyen_lieu": stock.ma_nguyen_lieu,
#                     "ten_nguyen_lieu": material.ten_nguyen_lieu,
#                     "don_vi_do_luong": material.don_vi_do_luong,
#                     "ngay_ghi_nhan": stock.ngay_ghi_nhan,
#                     "ton_kho_thuc_te": stock.ton_kho_thuc_te,
#                     "so_luong_book": stock.so_luong_book,
#                     "ton_kho_kha_dung": stock.ton_kho_kha_dung,
#                     "ton_kho_an_toan": stock.ton_kho_an_toan,
#                     "so_luong_thieu_an_toan": shortage,
#                     "muc_do_canh_bao": level,
#                 }
#             )

#         return results

#     def inventory_alerts_detailed(self, db):
#         all_stocks = self.repository.all_inventory_status(db)

#         alert_items = []
#         khan_cap = 0
#         canh_bao = 0
#         an_toan = 0

#         for stock, material in all_stocks:
#             avail = stock.ton_kho_kha_dung
#             safety = stock.ton_kho_an_toan

#             shortage = max(
#                 Decimal("0"),
#                 safety - avail,
#             )

#             if avail <= Decimal("0"):
#                 level = "KHAN_CAP"
#                 khan_cap += 1

#             elif avail < safety:
#                 level = "CANH_BAO"
#                 canh_bao += 1

#             else:
#                 level = "AN_TOAN"
#                 an_toan += 1

#             if level in ("KHAN_CAP", "CANH_BAO"):
#                 alert_items.append(
#                     {
#                         "ma_nguyen_lieu": stock.ma_nguyen_lieu,
#                         "ten_nguyen_lieu": material.ten_nguyen_lieu,
#                         "don_vi_do_luong": material.don_vi_do_luong,
#                         "ngay_ghi_nhan": stock.ngay_ghi_nhan,
#                         "ton_kho_thuc_te": stock.ton_kho_thuc_te,
#                         "so_luong_book": stock.so_luong_book,
#                         "ton_kho_kha_dung": stock.ton_kho_kha_dung,
#                         "ton_kho_an_toan": stock.ton_kho_an_toan,
#                         "so_luong_thieu_an_toan": shortage,
#                         "muc_do_canh_bao": level,
#                     }
#                 )

#         total = khan_cap + canh_bao + an_toan

#         ty_le_an_toan = (
#             round(an_toan / total * 100, 1)
#             if total > 0
#             else 100.0
#         )

#         return {
#             "tong_so_nguyen_lieu": total,
#             "duoi_ton_an_toan": khan_cap + canh_bao,
#             "khan_cap": khan_cap,
#             "canh_bao": canh_bao,
#             "an_toan": an_toan,
#             "ty_le_an_toan": ty_le_an_toan,
#             "items": alert_items,
#         }

#     def overview(self, db):
#         proposals = {
#             state: 0
#             for state in self.PROPOSAL_STATUSES
#         }

#         proposals.update(
#             self.repository.proposal_counts(db)
#         )

#         orders = {
#             state: 0
#             for state in self.ORDER_STATUSES
#         }

#         orders.update(
#             self.repository.order_counts(db)
#         )

#         values = self.repository.purchase_values(db)

#         supplier_count, with_performance = (
#             self.repository.active_supplier_counts(db)
#         )

#         return {
#             "nguyen_lieu": {
#                 "tong_so": (
#                     self.repository.active_material_count(db)
#                 ),
#                 "duoi_ton_an_toan": len(
#                     self.repository.low_stock(db)
#                 ),
#             },
#             "de_xuat_nhap_hang": proposals,
#             "don_mua": orders,
#             "mua_hang": {
#                 "gia_tri_da_duyet": (
#                     values.get("DA_DUYET")
#                     or Decimal("0.00")
#                 ),
#                 "gia_tri_da_nhan_hang": (
#                     values.get("DA_NHAN_HANG")
#                     or Decimal("0.00")
#                 ),
#             },
#             "nha_cung_cap": {
#                 "tong_so": supplier_count,
#                 "co_du_lieu_hieu_suat_thuc_te": (
#                     with_performance
#                 ),
#             },
#         }

#     def supplier_performance(self, db):
#         from src.services.delivery_kpi_service import DeliveryKpiService

#         results = []
#         for supplier in self.repository.active_supplier_performance(db):
#             score = supplier.diem_dieu_kien_thuong_mai
#             rank = "TRUNG_BINH"
#             if score is not None:
#                 if score >= Decimal("80"):
#                     rank = "XUAT_SAC"
#                 elif score >= Decimal("65"):
#                     rank = "TOT"
#                 elif score < Decimal("50"):
#                     rank = "YEU"
#             metrics = DeliveryKpiService.summarize(db, supplier.ma_ncc)
#             results.append({
#                 "ma_ncc": supplier.ma_ncc,
#                 "ten_ncc": supplier.ten_ncc,
#                 "diem_ncc": score,
#                 "xep_loai": rank,
#                 **{key: value for key, value in metrics.items() if key in (
#                     "ty_le_giao_dung_han_thuc_te", "ty_le_giao_du_thuc_te",
#                     "ty_le_chat_luong_dat_thuc_te", "thoi_gian_giao_tb_ngay",
#                     "so_don", "so_don_dang_giao", "so_phieu",
#                 )},
#             })
#         return results

#     # ==================== NGUYÊN LIỆU SỬ DỤNG ====================

#     def material_usage(self, db, period_type: str = "thang", year: int | None = None, month: int | None = None, week: int | None = None):
#         start_date, end_date, period_label = self._resolve_period_dates(period_type, year, month, week)
#         raw_materials = self.repository.get_material_usage_by_period(db, start_date, end_date)
#         total_qty = sum(float(item["so_luong"]) for item in raw_materials)
#         items = []
#         for item in raw_materials:
#             qty = float(item["so_luong"])
#             items.append({"ma_nguyen_lieu": item["ma_nguyen_lieu"], "ten_nguyen_lieu": item["ten_nguyen_lieu"], "don_vi_do_luong": item["don_vi_do_luong"], "so_luong_su_dung": round(qty, 2), "ty_le_phan_tram": round(qty / total_qty * 100, 2) if total_qty else 0.0})
#         descending = sorted(items, key=lambda item: item["so_luong_su_dung"], reverse=True)
#         ascending = sorted(items, key=lambda item: item["so_luong_su_dung"])
#         most_used = descending[0] if descending and descending[0]["so_luong_su_dung"] > 0 else None
#         least_used = ascending[0] if ascending else None
#         return {"period_type": period_type, "period_label": period_label, "start_date": start_date, "end_date": end_date, "top_used": descending[:10], "least_used": ascending[:10], "all_materials": descending, "summary": {"tong_luong_su_dung": round(total_qty, 2), "so_loai_nguyen_lieu": len(items), "nguyen_lieu_dung_nhieu_nhat": most_used, "nguyen_lieu_dung_it_nhat": least_used}}

#     def product_consumption(
#         self,
#         db,
#         period_type: str = "thang",
#         year: int | None = None,
#         month: int | None = None,
#         week: int | None = None,
#         from_date: date | None = None,
#         to_date: date | None = None,
#         date_val: date | None = None,
#     ):
#         if period_type == "ngay" and date_val:
#             start_date = date_val
#             end_date = date_val
#             period_label = f"Ngày {date_val:%d/%m/%Y}"
#         elif from_date and to_date:
#             if from_date > to_date:
#                 raise HTTPException(status_code=422, detail="Ngày bắt đầu không được lớn hơn ngày kết thúc.")
#             start_date, end_date = from_date, to_date
#             if start_date == end_date:
#                 period_type = "ngay"
#                 period_label = f"Ngày {start_date:%d/%m/%Y}"
#             else:
#                 period_label = f"{from_date:%d/%m/%Y} - {to_date:%d/%m/%Y}"
#                 period_type = "khoang"
#         else:
#             start_date, end_date, period_label = self._resolve_period_dates(
#                 period_type, year, month, week, date_val
#             )

#         raw_products = self.repository.get_product_consumption_by_period(db, start_date, end_date)
#         total_qty = sum(int(row.so_luong or 0) for row in raw_products)

#         units = [row.don_vi_do_luong for row in raw_products if row.don_vi_do_luong]
#         common_unit = units[0] if units else "kg"

#         items = []
#         for row in raw_products:
#             qty = int(row.so_luong or 0)
#             items.append({
#                 "ma_san_pham": row.ma_san_pham,
#                 "ten_san_pham": row.ten_san_pham,
#                 "don_vi_tinh": row.don_vi_do_luong or common_unit,
#                 "don_vi_do_luong": row.don_vi_do_luong or common_unit,
#                 "so_luong_ban": qty,
#                 "so_luong_tieu_thu": qty,
#                 "doanh_thu": 0.0,
#                 "so_don_hang": 0,
#                 "ty_le_phan_tram": round(qty / total_qty * 100, 2) if total_qty > 0 else 0.0,
#             })

#         sorted_desc = sorted(items, key=lambda item: item["so_luong_tieu_thu"], reverse=True)
#         sold_products = [item for item in sorted_desc if item["so_luong_tieu_thu"] > 0]
#         sorted_asc = sorted(sold_products, key=lambda item: item["so_luong_tieu_thu"])

#         best_seller = sorted_desc[0] if sold_products else None
#         worst_seller = sorted_asc[0] if sold_products else None

#         timeline_labels, timeline_values = self.repository.get_consumption_timeline(
#             db, period_type, start_date, end_date
#         )

#         order_usage = self.order_usage(
#             db, period_type, year, month, week, start_date, end_date
#         )

#         return {
#             "period_type": period_type,
#             "period_label": period_label,
#             "start_date": start_date,
#             "end_date": end_date,
#             "unit": common_unit,
#             "top_products": sorted_desc,
#             "least_products": sorted_asc[:10] if sorted_asc else [],
#             "all_products": sorted_desc,
#             "timeline_labels": timeline_labels,
#             "timeline_values": timeline_values,
#             "formulas": order_usage["formulas"],
#             "materials": order_usage["materials"],
#             "summary": {
#                 "tong_so_luong": total_qty,
#                 "don_vi": common_unit,
#                 "tong_doanh_thu": 0.0,
#                 "tong_don_hang": 0,
#                 "so_loai_san_pham": len(sold_products),
#                 "san_pham_ban_chay_nhat": best_seller,
#                 "san_pham_ban_it_nhat": worst_seller,
#             },
#         }

#     def order_usage(self, db, period_type: str, year: int | None, month: int | None, week: int | None, start_date: date | None = None, end_date: date | None = None):
#         if start_date is None or end_date is None:
#             start_date, end_date, _ = self._resolve_period_dates(
#                 period_type, year, month, week
#             )
#         raw_materials = self.repository.get_material_usage_by_period(
#             db, start_date, end_date
#         )
#         materials = [
#             {
#                 "ma_nguyen_lieu": item["ma_nguyen_lieu"],
#                 "ten_nguyen_lieu": item["ten_nguyen_lieu"],
#                 "don_vi_do_luong": item["don_vi_do_luong"],
#                 "so_luong_su_dung": round(float(item["so_luong"]), 2),
#                 "ty_le_phan_tram": 0.0,
#             }
#             for item in raw_materials
#         ]
#         formulas = []
#         for row in self.repository.get_order_formula_usage_by_period(
#             db, start_date, end_date
#         ):
#             sold = int(row.so_luong_san_pham_ban or 0)
#             yield_factor = float(row.he_so_thu_hoi or 0)
#             formulas.append(
#                 {
#                     "ma_cong_thuc": row.ma_cong_thuc,
#                     "ten_cong_thuc": row.ten_cong_thuc,
#                     "ten_san_pham": row.ten_san_pham,
#                     "so_luong_san_pham_ban": sold,
#                     "so_luong_cong_thuc_su_dung": round(
#                         sold / yield_factor if yield_factor > 0 else 0,
#                         2,
#                     ),
#                 }
#             )
#         formulas.sort(
#             key=lambda item: item["so_luong_cong_thuc_su_dung"],
#             reverse=True,
#         )
#         return {"formulas": formulas, "materials": materials}

#     def prophet_comparison(
#         self,
#         db,
#         from_date: date | None = None,
#         to_date: date | None = None,
#         ma_san_pham: str | None = None,
#     ):
#         today = date.today()

#         start = from_date or (
#             today - timedelta(days=60)
#         )

#         end = to_date or today

#         if start > end:
#             raise HTTPException(
#                 status_code=422,
#                 detail=(
#                     "Từ ngày phải nhỏ hơn hoặc bằng "
#                     "đến ngày."
#                 ),
#             )

#         periods, products = (
#             self.repository.get_prophet_comparison(
#                 db,
#                 start,
#                 end,
#                 ma_san_pham,
#             )
#         )

#         total_actual = sum(
#             item["thuc_te"]
#             for item in periods
#         )

#         total_prophet = sum(
#             item["du_bao_prophet"]
#             for item in periods
#         )

#         total_diff = total_actual - total_prophet

#         total_percentage = (
#             round(total_diff / total_actual * 100, 2)
#             if total_actual > 0
#             else 0.0
#         )

#         count = len(periods)

#         if count > 0:
#             mae = sum(
#                 abs(item["chenh_lech"])
#                 for item in periods
#             ) / count

#             # Giữ cách tính hiện tại để tương thích
#             # với dữ liệu dashboard đang sử dụng.
#             mape = (
#                 sum(
#                     abs(item["chenh_lech"])
#                     / max(item["thuc_te"], 1)
#                     for item in periods
#                 )
#                 / count
#                 * 100
#             )

#         else:
#             mae = 0.0
#             mape = 0.0

#         return {
#             "tu_ngay": start,
#             "den_ngay": end,
#             "ma_san_pham": ma_san_pham,
#             "periods": periods,
#             "products": products,
#             "summary": {
#                 "tong_thuc_te": total_actual,
#                 "tong_prophet": total_prophet,
#                 "tong_chenh_lech": total_diff,
#                 "phan_tram_lech_tong": total_percentage,
#                 "mae": round(mae, 2),
#                 "mape": round(mape, 2),
#             },
#         }

#     # ==================== TÀI KHOẢN ====================

#     def account_statistics(self, db):
#         return self.repository.get_account_statistics(db)

#     # ==================== ĐƠN HÀNG BÁN ====================

#     def order_stats(
#         self,
#         db,
#         period_type: str = "thang",
#         year: int | None = None,
#         month: int | None = None,
#         week: int | None = None,
#     ):
#         start_date, end_date, period_label = (
#             self._resolve_period_dates(
#                 period_type,
#                 year,
#                 month,
#                 week,
#             )
#         )

#         result = (
#             self.repository.get_order_stats_by_period(
#                 db,
#                 start_date,
#                 end_date,
#             )
#         )

#         return {
#             "period_type": period_type,
#             "period_label": period_label,
#             "start_date": start_date,
#             "end_date": end_date,
#             **result,
#         }

#     # ==================== CÔNG THỨC / BOM ====================

#     def formula_bom_stats(self, db):
#         return self.repository.get_formula_bom_stats(db)

#     # ==================== TỒN KHO VÀ LƯỢNG BOOK ====================

#     def inventory_stock_stats(self, db):
#         return self.repository.get_inventory_stock_stats(db)

#     # ==================== NGUYÊN LIỆU CUNG ỨNG ====================

#     def supplier_materials_stats(self, db):
#         return self.repository.get_supplier_materials_stats(db)

#     # ==================== GỢI Ý NHÀ CUNG CẤP ====================

#     def supplier_suggestion_stats(self, db):
#         return self.repository.get_supplier_suggestion_stats(db)

#     # ==================== NHU CẦU NGUYÊN LIỆU ====================

#     def material_demand_stats(self, db):
#         return self.repository.get_material_demand_stats(db)

#     # ==================== ĐƠN MUA NGUYÊN LIỆU ====================

#     def purchase_order_stats(self, db):
#         return self.repository.get_purchase_order_stats(db)

#     # ==================== CẤU HÌNH VÀ NHẬT KÝ ====================

#     def config_audit_stats(self, db):
#         return self.repository.get_config_audit_stats(db)


###D:\KLTN_511\KLTN\backend\src\services\dashboard_service.py
import calendar
from datetime import date, timedelta
from decimal import Decimal

from fastapi import HTTPException

from src.repositories.dashboard_repository import (
    DashboardRepository,
)


class DashboardService:
    PROPOSAL_STATUSES = (
        "CHO_DUYET",
        "DA_DUYET",
        "TU_CHOI",
    )

    ORDER_STATUSES = (
        "CHUA_DUYET",
        "DA_DUYET",
        "TU_CHOI",
        "DA_NHAN_HANG",
    )

    def __init__(self):
        self.repository = DashboardRepository()

    @staticmethod
    def _resolve_period_dates(
        period_type: str,
        year: int | None = None,
        month: int | None = None,
        week: int | None = None,
        date_val: date | None = None,
    ) -> tuple[date, date, str]:
        today = date.today()

        if period_type == "ngay":
            target_date = date_val or today
            start_date = target_date
            end_date = target_date
            period_label = f"Ngày {target_date:%d/%m/%Y}"

        elif period_type == "nam":
            target_year = year or today.year
            start_date = date(target_year, 1, 1)
            end_date = date(target_year, 12, 31)
            period_label = f"Năm {target_year}"

        elif period_type == "thang":
            target_year = year or today.year
            target_month = month or today.month

            _, last_day = calendar.monthrange(
                target_year,
                target_month,
            )

            start_date = date(
                target_year,
                target_month,
                1,
            )

            end_date = date(
                target_year,
                target_month,
                last_day,
            )

            period_label = (
                f"Tháng {target_month:02d}/{target_year}"
            )

        elif period_type == "tuan":
            target_year = year or today.isocalendar().year
            target_week = week or today.isocalendar().week

            try:
                start_date = date.fromisocalendar(
                    target_year,
                    target_week,
                    1,
                )

                end_date = date.fromisocalendar(
                    target_year,
                    target_week,
                    7,
                )

            except ValueError as exc:
                raise HTTPException(
                    status_code=422,
                    detail=(
                        f"Năm {target_year} không có "
                        f"tuần ISO {target_week}."
                    ),
                ) from exc

            period_label = (
                f"Tuần {target_week:02d} "
                f"({start_date:%d/%m} - "
                f"{end_date:%d/%m/%Y})"
            )

        else:
            target_year = year or today.year
            _, last_day = calendar.monthrange(
                target_year,
                today.month,
            )

            start_date = date(
                target_year,
                today.month,
                1,
            )

            end_date = date(
                target_year,
                today.month,
                last_day,
            )

            period_label = (
                f"Tháng {today.month:02d}/{target_year}"
            )

        return start_date, end_date, period_label

    def inventory_alerts(self, db):
        results = []

        for stock, material in self.repository.low_stock(db):
            avail = stock.ton_kho_kha_dung
            safety = stock.ton_kho_an_toan

            shortage = max(
                Decimal("0"),
                safety - avail,
            )

            level = (
                "KHAN_CAP"
                if avail <= Decimal("0")
                else "CANH_BAO"
            )

            results.append(
                {
                    "ma_nguyen_lieu": stock.ma_nguyen_lieu,
                    "ten_nguyen_lieu": material.ten_nguyen_lieu,
                    "don_vi_do_luong": material.don_vi_do_luong,
                    "ngay_ghi_nhan": stock.ngay_ghi_nhan,
                    "ton_kho_thuc_te": stock.ton_kho_thuc_te,
                    "so_luong_book": stock.so_luong_book,
                    "ton_kho_kha_dung": stock.ton_kho_kha_dung,
                    "ton_kho_an_toan": stock.ton_kho_an_toan,
                    "so_luong_thieu_an_toan": shortage,
                    "muc_do_canh_bao": level,
                }
            )

        return results

    def inventory_alerts_detailed(self, db):
        all_stocks = self.repository.all_inventory_status(db)

        alert_items = []
        khan_cap = 0
        canh_bao = 0
        an_toan = 0

        for stock, material in all_stocks:
            avail = stock.ton_kho_kha_dung
            safety = stock.ton_kho_an_toan

            shortage = max(
                Decimal("0"),
                safety - avail,
            )

            if avail <= Decimal("0"):
                level = "KHAN_CAP"
                khan_cap += 1

            elif avail < safety:
                level = "CANH_BAO"
                canh_bao += 1

            else:
                level = "AN_TOAN"
                an_toan += 1

            if level in ("KHAN_CAP", "CANH_BAO"):
                alert_items.append(
                    {
                        "ma_nguyen_lieu": stock.ma_nguyen_lieu,
                        "ten_nguyen_lieu": material.ten_nguyen_lieu,
                        "don_vi_do_luong": material.don_vi_do_luong,
                        "ngay_ghi_nhan": stock.ngay_ghi_nhan,
                        "ton_kho_thuc_te": stock.ton_kho_thuc_te,
                        "so_luong_book": stock.so_luong_book,
                        "ton_kho_kha_dung": stock.ton_kho_kha_dung,
                        "ton_kho_an_toan": stock.ton_kho_an_toan,
                        "so_luong_thieu_an_toan": shortage,
                        "muc_do_canh_bao": level,
                    }
                )

        total = khan_cap + canh_bao + an_toan

        ty_le_an_toan = (
            round(an_toan / total * 100, 1)
            if total > 0
            else 100.0
        )

        return {
            "tong_so_nguyen_lieu": total,
            "duoi_ton_an_toan": khan_cap + canh_bao,
            "khan_cap": khan_cap,
            "canh_bao": canh_bao,
            "an_toan": an_toan,
            "ty_le_an_toan": ty_le_an_toan,
            "items": alert_items,
        }

    def overview(self, db):
        proposals = {
            state: 0
            for state in self.PROPOSAL_STATUSES
        }

        proposals.update(
            self.repository.proposal_counts(db)
        )

        orders = {
            state: 0
            for state in self.ORDER_STATUSES
        }

        orders.update(
            self.repository.order_counts(db)
        )

        values = self.repository.purchase_values(db)

        supplier_count, with_performance = (
            self.repository.active_supplier_counts(db)
        )

        return {
            "nguyen_lieu": {
                "tong_so": (
                    self.repository.active_material_count(db)
                ),
                "duoi_ton_an_toan": len(
                    self.repository.low_stock(db)
                ),
            },
            "de_xuat_nhap_hang": proposals,
            "don_mua": orders,
            "mua_hang": {
                "gia_tri_da_duyet": (
                    values.get("DA_DUYET")
                    or Decimal("0.00")
                ),
                "gia_tri_da_nhan_hang": (
                    values.get("DA_NHAN_HANG")
                    or Decimal("0.00")
                ),
            },
            "nha_cung_cap": {
                "tong_so": supplier_count,
                "co_du_lieu_hieu_suat_thuc_te": (
                    with_performance
                ),
            },
        }

    def supplier_performance(self, db):
        from src.services.delivery_kpi_service import DeliveryKpiService

        results = []
        for supplier in self.repository.active_supplier_performance(db):
            score = supplier.diem_dieu_kien_thuong_mai
            rank = "TRUNG_BINH"
            if score is not None:
                if score >= Decimal("80"):
                    rank = "XUAT_SAC"
                elif score >= Decimal("65"):
                    rank = "TOT"
                elif score < Decimal("50"):
                    rank = "YEU"
            metrics = DeliveryKpiService.summarize(db, supplier.ma_ncc)
            results.append({
                "ma_ncc": supplier.ma_ncc,
                "ten_ncc": supplier.ten_ncc,
                "diem_ncc": score,
                "xep_loai": rank,
                **{key: value for key, value in metrics.items() if key in (
                    "ty_le_giao_dung_han_thuc_te", "ty_le_giao_du_thuc_te",
                    "ty_le_chat_luong_dat_thuc_te", "thoi_gian_giao_tb_ngay",
                    "so_don", "so_don_dang_giao", "so_phieu",
                )},
            })
        return results

    # ==================== NGUYÊN LIỆU SỬ DỤNG ====================

    def material_usage(self, db, period_type: str = "thang", year: int | None = None, month: int | None = None, week: int | None = None):
        start_date, end_date, period_label = self._resolve_period_dates(period_type, year, month, week)
        raw_materials = self.repository.get_material_usage_by_period(db, start_date, end_date)
        total_qty = sum(float(item["so_luong"]) for item in raw_materials)
        items = []
        for item in raw_materials:
            qty = float(item["so_luong"])
            items.append({"ma_nguyen_lieu": item["ma_nguyen_lieu"], "ten_nguyen_lieu": item["ten_nguyen_lieu"], "don_vi_do_luong": item["don_vi_do_luong"], "so_luong_su_dung": round(qty, 2), "ty_le_phan_tram": round(qty / total_qty * 100, 2) if total_qty else 0.0})
        descending = sorted(items, key=lambda item: item["so_luong_su_dung"], reverse=True)
        ascending = sorted(items, key=lambda item: item["so_luong_su_dung"])
        most_used = descending[0] if descending and descending[0]["so_luong_su_dung"] > 0 else None
        least_used = ascending[0] if ascending else None
        return {"period_type": period_type, "period_label": period_label, "start_date": start_date, "end_date": end_date, "top_used": descending[:10], "least_used": ascending[:10], "all_materials": descending, "summary": {"tong_luong_su_dung": round(total_qty, 2), "so_loai_nguyen_lieu": len(items), "nguyen_lieu_dung_nhieu_nhat": most_used, "nguyen_lieu_dung_it_nhat": least_used}}

    def product_consumption(
        self,
        db,
        period_type: str = "thang",
        year: int | None = None,
        month: int | None = None,
        week: int | None = None,
        from_date: date | None = None,
        to_date: date | None = None,
        date_val: date | None = None,
    ):
        if period_type == "ngay" and date_val:
            start_date = date_val
            end_date = date_val
            period_label = f"Ngày {date_val:%d/%m/%Y}"
        elif from_date and to_date:
            if from_date > to_date:
                raise HTTPException(status_code=422, detail="Ngày bắt đầu không được lớn hơn ngày kết thúc.")
            start_date, end_date = from_date, to_date
            if start_date == end_date:
                period_type = "ngay"
                period_label = f"Ngày {start_date:%d/%m/%Y}"
            else:
                period_label = f"{from_date:%d/%m/%Y} - {to_date:%d/%m/%Y}"
                period_type = "khoang"
        else:
            start_date, end_date, period_label = self._resolve_period_dates(
                period_type, year, month, week, date_val
            )

        raw_products = self.repository.get_product_consumption_by_period(db, start_date, end_date)
        total_qty = sum(int(row.so_luong or 0) for row in raw_products)

        units = [row.don_vi_do_luong for row in raw_products if row.don_vi_do_luong]
        common_unit = units[0] if units else "kg"

        items = []
        for row in raw_products:
            qty = int(row.so_luong or 0)
            items.append({
                "ma_san_pham": row.ma_san_pham,
                "ten_san_pham": row.ten_san_pham,
                "don_vi_tinh": row.don_vi_do_luong or common_unit,
                "don_vi_do_luong": row.don_vi_do_luong or common_unit,
                "so_luong_ban": qty,
                "so_luong_tieu_thu": qty,
                "doanh_thu": 0.0,
                "so_don_hang": 0,
                "ty_le_phan_tram": round(qty / total_qty * 100, 2) if total_qty > 0 else 0.0,
            })

        sorted_desc = sorted(items, key=lambda item: item["so_luong_tieu_thu"], reverse=True)
        sold_products = [item for item in sorted_desc if item["so_luong_tieu_thu"] > 0]
        sorted_asc = sorted(sold_products, key=lambda item: item["so_luong_tieu_thu"])

        best_seller = sorted_desc[0] if sold_products else None
        worst_seller = sorted_asc[0] if sold_products else None

        timeline_labels, timeline_values = self.repository.get_consumption_timeline(
            db, period_type, start_date, end_date
        )

        order_usage = self.order_usage(
            db, period_type, year, month, week, start_date, end_date
        )

        return {
            "period_type": period_type,
            "period_label": period_label,
            "start_date": start_date,
            "end_date": end_date,
            "unit": common_unit,
            "top_products": sorted_desc,
            "least_products": sorted_asc[:10] if sorted_asc else [],
            "all_products": sorted_desc,
            "timeline_labels": timeline_labels,
            "timeline_values": timeline_values,
            "formulas": order_usage["formulas"],
            "materials": order_usage["materials"],
            "summary": {
                "tong_so_luong": total_qty,
                "don_vi": common_unit,
                "tong_doanh_thu": 0.0,
                "tong_don_hang": 0,
                "so_loai_san_pham": len(sold_products),
                "san_pham_ban_chay_nhat": best_seller,
                "san_pham_ban_it_nhat": worst_seller,
            },
        }

    def order_usage(self, db, period_type: str, year: int | None, month: int | None, week: int | None, start_date: date | None = None, end_date: date | None = None):
        if start_date is None or end_date is None:
            start_date, end_date, _ = self._resolve_period_dates(
                period_type, year, month, week
            )
        raw_materials = self.repository.get_material_usage_by_period(
            db, start_date, end_date
        )
        materials = [
            {
                "ma_nguyen_lieu": item["ma_nguyen_lieu"],
                "ten_nguyen_lieu": item["ten_nguyen_lieu"],
                "don_vi_do_luong": item["don_vi_do_luong"],
                "so_luong_su_dung": round(float(item["so_luong"]), 2),
                "ty_le_phan_tram": 0.0,
            }
            for item in raw_materials
        ]
        formulas = []
        for row in self.repository.get_order_formula_usage_by_period(
            db, start_date, end_date
        ):
            sold = int(row.so_luong_san_pham_ban or 0)
            yield_factor = float(row.he_so_thu_hoi or 0)
            formulas.append(
                {
                    "ma_cong_thuc": row.ma_cong_thuc,
                    "ten_cong_thuc": row.ten_cong_thuc,
                    "ten_san_pham": row.ten_san_pham,
                    "so_luong_san_pham_ban": sold,
                    "so_luong_cong_thuc_su_dung": round(
                        sold / yield_factor if yield_factor > 0 else 0,
                        2,
                    ),
                }
            )
        formulas.sort(
            key=lambda item: item["so_luong_cong_thuc_su_dung"],
            reverse=True,
        )
        return {"formulas": formulas, "materials": materials}

    def prophet_comparison(
        self,
        db,
        from_date: date | None = None,
        to_date: date | None = None,
        ma_san_pham: str | None = None,
    ):
        today = date.today()

        start = from_date or (
            today - timedelta(days=60)
        )

        end = to_date or today

        if start > end:
            raise HTTPException(
                status_code=422,
                detail=(
                    "Từ ngày phải nhỏ hơn hoặc bằng "
                    "đến ngày."
                ),
            )

        periods, products = (
            self.repository.get_prophet_comparison(
                db,
                start,
                end,
                ma_san_pham,
            )
        )

        total_actual = sum(
            item["thuc_te"]
            for item in periods
        )

        total_prophet = sum(
            item["du_bao_prophet"]
            for item in periods
        )

        total_diff = total_actual - total_prophet

        total_percentage = (
            round(total_diff / total_actual * 100, 2)
            if total_actual > 0
            else 0.0
        )

        count = len(periods)

        if count > 0:
            mae = sum(
                abs(item["chenh_lech"])
                for item in periods
            ) / count

            # Giữ cách tính hiện tại để tương thích
            # với dữ liệu dashboard đang sử dụng.
            mape = (
                sum(
                    abs(item["chenh_lech"])
                    / max(item["thuc_te"], 1)
                    for item in periods
                )
                / count
                * 100
            )

        else:
            mae = 0.0
            mape = 0.0

        return {
            "tu_ngay": start,
            "den_ngay": end,
            "ma_san_pham": ma_san_pham,
            "periods": periods,
            "products": products,
            "summary": {
                "tong_thuc_te": total_actual,
                "tong_prophet": total_prophet,
                "tong_chenh_lech": total_diff,
                "phan_tram_lech_tong": total_percentage,
                "mae": round(mae, 2),
                "mape": round(mape, 2),
            },
        }

    # ==================== TÀI KHOẢN ====================

    def account_statistics(self, db, ngay: date | None = None):
        if ngay is not None and ngay.year > 9998:
            raise HTTPException(status_code=400, detail="Năm thống kê phải nhỏ hơn hoặc bằng 9998.")
        return self.repository.get_account_statistics(db, ngay)

    # ==================== ĐƠN HÀNG BÁN ====================

    def order_stats(
        self,
        db,
        period_type: str = "thang",
        year: int | None = None,
        month: int | None = None,
        week: int | None = None,
    ):
        start_date, end_date, period_label = (
            self._resolve_period_dates(
                period_type,
                year,
                month,
                week,
            )
        )

        result = (
            self.repository.get_order_stats_by_period(
                db,
                start_date,
                end_date,
            )
        )

        return {
            "period_type": period_type,
            "period_label": period_label,
            "start_date": start_date,
            "end_date": end_date,
            **result,
        }

    # ==================== CÔNG THỨC / BOM ====================

    def formula_bom_stats(self, db):
        return self.repository.get_formula_bom_stats(db)

    # ==================== TỒN KHO VÀ LƯỢNG BOOK ====================

    def inventory_stock_stats(self, db):
        return self.repository.get_inventory_stock_stats(db)

    # ==================== NGUYÊN LIỆU CUNG ỨNG ====================

    def supplier_materials_stats(self, db):
        return self.repository.get_supplier_materials_stats(db)

    # ==================== GỢI Ý NHÀ CUNG CẤP ====================

    def supplier_suggestion_stats(self, db):
        return self.repository.get_supplier_suggestion_stats(db)

    # ==================== NHU CẦU NGUYÊN LIỆU ====================

    def material_demand_stats(self, db):
        return self.repository.get_material_demand_stats(db)

    # ==================== ĐƠN MUA NGUYÊN LIỆU ====================

    def purchase_order_stats(self, db):
        return self.repository.get_purchase_order_stats(db)

    # ==================== CẤU HÌNH VÀ NHẬT KÝ ====================

    def config_audit_stats(self, db):
        return self.repository.get_config_audit_stats(db)
