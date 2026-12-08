
# # ### D:\KLTN_final1\KLTN\backend\src\services\forecasting\du_bao_service.py
# # import json
# # from concurrent.futures import ProcessPoolExecutor
# # import logging
# # from time import perf_counter

# # from datetime import date, datetime
# # from decimal import Decimal, ROUND_HALF_UP
# # from zoneinfo import ZoneInfo

# # import pandas as pd
# # from sqlalchemy import func, select
# # from sqlalchemy.orm import Session

# # from src.models.chi_tiet_lich_su_du_bao import ChiTietLichSuDuBao
# # from src.models.danh_gia_mo_hinh import DanhGiaMoHinh
# # from src.models.lich_su_du_bao import LichSuDuBao
# # from src.models.lich_su_tieu_thu_model import LichSuTieuThu

# # from src.repositories.du_bao_repository import DuBaoRepository
# # from src.repositories.danh_gia_mo_hinh_repository import (
# #     DanhGiaMoHinhRepository,
# # )
# # from src.repositories.ngay_le_repository import NgayLeRepository
# # from src.repositories.tieu_thu_repository import TieuThuRepository

# # from src.schemas.du_bao_schema import DuBaoRequest, DuBaoResponse

# # from src.services.forecasting.backtesting import Backtesting
# # from src.services.forecasting.chuan_bi_du_lieu import ChuanBiDuLieu
# # from src.services.forecasting.prophet_co_ban import ProphetCoBan
# # from src.services.forecasting.prophet_ngay_le import ProphetNgayLe


# # TIMEZONE = ZoneInfo("Asia/Ho_Chi_Minh")
# # LOGGER = logging.getLogger(__name__)

# # TRANG_THAI_DON_HOP_LE = ("DA_GIAO_HANG", "CHO_GIAO_HANG")

# # def _to_date(value) -> date:
# #     if isinstance(value, datetime):
# #         return value.date()
# #     return value


# # def _fmt_day(value) -> str:
# #     return pd.Timestamp(value).strftime("%d/%m/%Y")


# # def _fmt_short(value) -> str:
# #     return pd.Timestamp(value).strftime("%d/%m")


# # def _compute_forecast_job(weekly, holidays, horizon, so_tuan_dem, forecast_start):
# #     config = Backtesting.chon_cau_hinh(weekly, holidays)
# #     model = ProphetCoBan.huan_luyen(weekly, holidays, config, co_khoang=True)
# #     forecast, explanations = ProphetCoBan.du_bao_co_giai_thich(model, forecast_start, horizon)
# #     scores, folds = Backtesting.danh_gia_prophet(weekly, holidays, min(horizon,8), so_fold_toi_da=2, so_tuan_dem=so_tuan_dem)
# #     return scores, folds, config, forecast, explanations

# # class DuBaoService:

# #     @staticmethod
# #     def get_catalog(db: Session) -> list[dict]:
# #         return [
# #             {
# #                 "ma": product.ma_san_pham,
# #                 "ten": product.ten_san_pham,
# #             }
# #             for product in DuBaoRepository.lay_san_pham(db)
# #         ]

# #     @staticmethod
# #     def _round_quantity(value: float) -> int:
# #         return int(
# #             Decimal(str(max(0.0, float(value)))).quantize(
# #                 Decimal("1"),
# #                 rounding=ROUND_HALF_UP,
# #             )
# #         )

# #     @staticmethod
# #     def _weight_kg(product) -> Decimal:
# #         weight = Decimal(str(product.khoi_luong))
# #         unit = product.don_vi_do_luong.lower()

# #         if unit == "g":
# #             weight /= Decimal("1000")
# #         elif unit != "kg":
# #             raise ValueError(
# #                 f"{product.ma_san_pham}: "
# #                 "Đơn vị khối lượng phải là g hoặc kg."
# #             )

# #         if not weight.is_finite() or weight <= 0:
# #             raise ValueError(
# #                 f"{product.ma_san_pham}: Khối lượng không hợp lệ."
# #             )

# #         return weight

# #     # ------------------------------------------------------------
# #     # Dữ liệu: độ mới, khuyến mãi
# #     # ------------------------------------------------------------

# #     @staticmethod
# #     def _ngay_du_lieu_cuoi(
# #         db: Session,
# #         ngay_chay: date,
# #     ) -> date | None:
# #         value = db.scalar(
# #             select(func.max(LichSuTieuThu.ngay_ban)).where(
# #                 LichSuTieuThu.trang_thai_don_hang.in_(
# #                     TRANG_THAI_DON_HOP_LE
# #                 ),
# #                 LichSuTieuThu.ngay_ban.is_not(None),
# #                 LichSuTieuThu.ngay_ban < ngay_chay,
# #             )
# #         )

# #         return _to_date(value) if value is not None else None

# #     @staticmethod
# #     def du_bao_nhu_cau(
# #         db: Session,
# #         request: DuBaoRequest,
# #         nguoi_thuc_hien: str,
# #         ngay_chay: date | None = None,
# #     ) -> DuBaoResponse:

# #         if ngay_chay is None:
# #             ngay_chay = datetime.now(TIMEZONE).date()

# #         started_at = perf_counter()
# #         horizon = request.so_tuan_du_bao
# #         if not 1 <= horizon <= 52:
# #             raise ValueError("Số tuần dự báo phải từ 1 đến 52.")

# #         today = pd.Timestamp(ngay_chay).normalize()

# #         current_monday = (
# #             today - pd.Timedelta(days=today.weekday())
# #         )

# #         last_complete_monday = (
# #             current_monday - pd.Timedelta(weeks=1)
# #         )

# #         # Luôn bắt đầu từ thứ Hai tuần kế tiếp.
# #         forecast_start = current_monday + pd.Timedelta(weeks=1)

# #         forecast_dates = pd.date_range(
# #             start=forecast_start,
# #             periods=horizon,
# #             freq="W-MON",
# #         )

# #         all_products = DuBaoRepository.lay_san_pham(db)

# #         if not all_products:
# #             raise ValueError(
# #                 "Không có sản phẩm đang kinh doanh."
# #             )

# #         if request.ma_san_pham is None:
# #             products = all_products
# #         else:
# #             products = DuBaoRepository.lay_san_pham(
# #                 db=db,
# #                 ma_san_pham=request.ma_san_pham,
# #             )

# #         if not products:
# #             raise ValueError(
# #                 "Vui lòng chọn ít nhất một sản phẩm."
# #             )

# #         selected_ids = {
# #             product.ma_san_pham
# #             for product in products
# #         }

# #         all_ids = {
# #             product.ma_san_pham
# #             for product in all_products
# #         }

# #         if selected_ids == all_ids:
# #             kieu_du_bao = "TAT_CA_SAN_PHAM"
# #         elif len(products) == 1:
# #             kieu_du_bao = "MOT_SAN_PHAM"
# #         else:
# #             kieu_du_bao = "NHIEU_SAN_PHAM"

# #         last_data_date = DuBaoService._ngay_du_lieu_cuoi(db, current_monday.date())
# #         if last_data_date is None:
# #             raise ValueError("Chưa có dữ liệu của tuần đã kết thúc.")
# #         last_data_ts = pd.Timestamp(last_data_date)
# #         cutoff = min(last_complete_monday, last_data_ts - pd.Timedelta(days=last_data_ts.weekday()))
# #         so_tuan_dem = int((forecast_start-cutoff).days//7)-1
# #         holiday_rows = NgayLeRepository.get_tat_ca_ngay_le(db)
# #         holidays = ProphetNgayLe.tao_dataframe_ngay_le(holiday_rows)
# #         results, evaluations, train_start_dates, train_end_dates = [], [], [], []
# #         global_warnings = ["Các tuần trống trong lịch sử được coi là 0; cần bảo đảm dữ liệu đã nhập đầy đủ."]
# #         if cutoff < last_complete_monday:
# #             global_warnings.append("Dữ liệu bán hàng chưa cập nhật đến tuần hoàn chỉnh gần nhất.")
# #         prepared = []
# #         for product in products:
# #             try:
# #                 history = TieuThuRepository.get_nhu_cau_qua_khu(db=db, ma_san_pham=product.ma_san_pham, ngay_chay=ngay_chay)
# #                 weekly = ChuanBiDuLieu.tao_du_lieu_theo_tuan(history, ngay_chay, cutoff)
# #                 prepared.append((product, weekly))
# #             except ValueError as exc:
# #                 global_warnings.append(f"{product.ma_san_pham}: {exc}")
# #         if not prepared:
# #             raise ValueError("Không có sản phẩm đủ dữ liệu. " + " | ".join(global_warnings))
# #         with ProcessPoolExecutor(max_workers=min(4, len(prepared))) as pool:
# #             jobs = [(product, weekly, pool.submit(_compute_forecast_job, weekly, holidays, horizon, so_tuan_dem, forecast_start)) for product, weekly in prepared]
# #             for product, weekly, future in jobs:
# #                 code = product.ma_san_pham
# #                 try:
# #                     scores, folds, config, forecast, explanations = future.result()
# #                     weight = DuBaoService._weight_kg(product)
# #                     weeks = []
# #                     for index, row in forecast.iterrows():
# #                         start = pd.Timestamp(row['ds'])
# #                         qty = DuBaoService._round_quantity(row['yhat'])
# #                         lo = min(qty, DuBaoService._round_quantity(row['yhat_lower']))
# #                         hi = max(qty, DuBaoService._round_quantity(row['yhat_upper']))
# #                         kg = (weight*qty).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
# #                         if hi > 2147483647 or kg > Decimal('999999999999.99'):
# #                             raise ValueError('Kết quả vượt giới hạn lưu trữ.')
# #                         names = holidays.loc[holidays['ds']==start, 'holiday'].tolist()
# #                         weeks.append(dict(tu_ngay=start.date(), den_ngay=(start+pd.Timedelta(days=6)).date(),
# #                             so_luong_du_bao=qty, can_duoi=lo, can_tren=hi, so_luong_du_bao_kg=float(kg), ngay_le=names,
# #                             ky_truoc=None, loai_ky_truoc='CHUA_CO_DU_LIEU', cung_ky=None, yeu_to=[], giai_thich=explanations[index]))
# #                     results.append(dict(ma_san_pham=code, ten_san_pham=product.ten_san_pham, ket_qua=weeks,
# #                         tong_du_bao=sum(w['so_luong_du_bao'] for w in weeks), phan_loai='Bình thường',
# #                         dien_giai='', yeu_to=[], cau_hinh={**config,'cau_hinh_cac_fold':folds}, canh_bao=[]))
# #                     evaluations.extend(dict(s, ma_san_pham=code) for s in scores)
# #                     train_start_dates.append(weekly['ds'].min().date())
# #                     train_end_dates.append((cutoff+pd.Timedelta(days=6)).date())
# #                     if not scores:
# #                         global_warnings.append(f'{code}: Chưa đủ dữ liệu backtesting.')
# #                 except (ValueError, RuntimeError) as exc:
# #                     global_warnings.append(f'{code}: {exc}')
# #         if not results:
# #             raise ValueError('Không sản phẩm nào dự báo thành công. ' + ' | '.join(global_warnings))
# #         average = sum(r['tong_du_bao'] for r in results)/len(results)
# #         for r in results:
# #             if len(results)>1 and average>0:
# #                 r['phan_loai'] = 'Bán chạy' if r['tong_du_bao']>average*1.1 else 'Bán chậm' if r['tong_du_bao']<average*.9 else 'Bình thường'

# #         run_time = datetime.now(TIMEZONE)

# #         run = DuBaoRepository.tao_lich_su(
# #             db,
# #             LichSuDuBao(
# #                 ngay_bat_dau_huan_luyen=min(
# #                     train_start_dates
# #                 ),
# #                 ngay_ket_thuc_huan_luyen=max(
# #                     train_end_dates
# #                 ),
# #                 so_tuan_du_bao=horizon,
# #                 cau_hinh_mo_hinh="PROPHET",
# #                 thoi_gian_chay=run_time,
# #                 tham_so={},
# #                 trang_thai="THANH_CONG",
# #                 nguoi_thuc_hien=nguoi_thuc_hien,
# #             ),
# #         )

# #         response = DuBaoResponse(
# #             ma_lich_su_du_bao=run.ma_lich_su_du_bao,
# #             ngay_chay=ngay_chay,
# #             so_tuan_du_bao=horizon,
# #             thoi_gian_chay=run_time,
# #             tong_san_pham=len(results),
# #             ngay_bat_dau_huan_luyen=min(
# #                 train_start_dates
# #             ),
# #             ngay_ket_thuc_huan_luyen=max(
# #                 train_end_dates
# #             ),
# #             ngay_du_lieu_cuoi=last_data_ts.date(),
# #             danh_gia_mo_hinh=evaluations,
# #             ket_qua=results,
# #             so_sanh_mo_hinh=[],
# #             canh_bao=global_warnings,
# #             ghi_chu_danh_gia=(
# #                 "Prophet được đánh giá trên các tuần kiểm thử quá khứ (tối đa 8 tuần mỗi fold). "
# #                 "MAE, RMSE, WAPE và sMAPE càng thấp thì sai số càng nhỏ. "
# #                 "Dự báo tương lai được tạo bằng Prophet."
# #             ),
# #         )

# #         DuBaoRepository.cap_nhat_tham_so(
# #             run,
# #             {
# #                 "version": 7,
# #                 "tan_suat": "TUAN",
# #                 "kieu_du_bao": kieu_du_bao,
# #                 "so_san_pham": len(results),
# #                 "ma_san_pham_duoc_chon": sorted(selected_ids),
# #                 "ngay_du_lieu_cuoi": last_data_ts.date().isoformat(),
# #                 "xac_nhan_nhap_du_lieu": "CHUA_CO_METADATA_IMPORT",
# #                 "so_tuan_dem_backtesting": so_tuan_dem,
# #                 "tuan_doi_chieu": cutoff.date().isoformat(),
# #                 "ngay_bat_dau_du_bao": (
# #                     forecast_start.date().isoformat()
# #                 ),
# #                 "request": json.loads(
# #                     request.model_dump_json()
# #                 ),
# #                 "snapshot": json.loads(
# #                     response.model_dump_json()
# #                 ),
# #             },
# #         )

# #         for score in evaluations:
# #             DanhGiaMoHinhRepository.tao_danh_gia(
# #                 db,
# #                 DanhGiaMoHinh(
# #                     ma_lich_su_du_bao=(
# #                         run.ma_lich_su_du_bao
# #                     ),
# #                     **{
# #                         key: score[key]
# #                         for key in (
# #                             "ma_san_pham",
# #                             "mo_hinh",
# #                             "horizon",
# #                             "so_fold",
# #                             "so_diem_danh_gia",
# #                             "chu_ky",
# #                             "mae",
# #                             "rmse",
# #                             "wape",
# #                             "smape",
# #                         )
# #                     },
# #                 ),
# #             )

# #         for product in results:
# #             for week in product["ket_qua"]:
# #                 DuBaoRepository.tao_chi_tiet(
# #                     db,
# #                     ChiTietLichSuDuBao(
# #                         ma_lich_su_du_bao=(
# #                             run.ma_lich_su_du_bao
# #                         ),
# #                         ma_san_pham=(
# #                             product["ma_san_pham"]
# #                         ),
# #                         ma_nguyen_lieu=None,
# #                         tu_ngay=week["tu_ngay"],
# #                         den_ngay=week["den_ngay"],
# #                         so_luong_du_bao=(
# #                             week["so_luong_du_bao"]
# #                         ),
# #                         can_duoi=week["can_duoi"],
# #                         can_tren=week["can_tren"],
# #                         so_luong_du_bao_kg=Decimal(
# #                             str(week["so_luong_du_bao_kg"])
# #                         ),
# #                     ),
# #                 )

# #         # Flush để phát hiện lỗi ràng buộc trước commit.
# #         # Transaction rollback do tầng gọi quản lý nếu có lỗi.
# #         db.flush()
# #         db.commit()
# #         LOGGER.info(
# #             "Forecast %s products, %s weeks completed in %.3fs",
# #             len(results), horizon, perf_counter() - started_at,
# #         )

# #         return response
# import json
# from concurrent.futures import ProcessPoolExecutor
# import logging
# from time import perf_counter

# from datetime import date, datetime
# from decimal import Decimal, ROUND_HALF_UP
# from zoneinfo import ZoneInfo

# import pandas as pd
# from sqlalchemy import func, null, select
# from sqlalchemy.orm import Session

# from src.models.chi_tiet_lich_su_du_bao import ChiTietLichSuDuBao
# from src.models.danh_gia_mo_hinh import DanhGiaMoHinh
# from src.models.lich_su_du_bao import LichSuDuBao
# from src.models.lich_su_tieu_thu_model import LichSuTieuThu

# from src.repositories.du_bao_repository import DuBaoRepository
# from src.repositories.danh_gia_mo_hinh_repository import (
#     DanhGiaMoHinhRepository,
# )
# from src.repositories.ngay_le_repository import NgayLeRepository
# from src.repositories.tieu_thu_repository import TieuThuRepository

# from src.schemas.du_bao_schema import DuBaoRequest, DuBaoResponse

# from src.services.forecasting.backtesting import Backtesting
# from src.services.forecasting.chuan_bi_du_lieu import ChuanBiDuLieu
# from src.services.forecasting.prophet_co_ban import ProphetCoBan
# from src.services.forecasting.prophet_ngay_le import ProphetNgayLe


# TIMEZONE = ZoneInfo("Asia/Ho_Chi_Minh")
# LOGGER = logging.getLogger(__name__)

# TRANG_THAI_DON_HOP_LE = ("DA_GIAO_HANG", "CHO_GIAO_HANG")

# def _to_date(value) -> date:
#     if isinstance(value, datetime):
#         return value.date()
#     return value


# def _fmt_day(value) -> str:
#     return pd.Timestamp(value).strftime("%d/%m/%Y")


# def _fmt_short(value) -> str:
#     return pd.Timestamp(value).strftime("%d/%m")


# def _compute_forecast_job(weekly, holidays, horizon, so_tuan_dem, forecast_start):
#     config = Backtesting.chon_cau_hinh(weekly, holidays)
#     model = ProphetCoBan.huan_luyen(weekly, holidays, config)
#     forecast, explanations = ProphetCoBan.du_bao_co_giai_thich(model, forecast_start, horizon)
#     scores, folds = Backtesting.danh_gia_prophet(weekly, holidays, min(horizon,8), so_fold_toi_da=2, so_tuan_dem=so_tuan_dem)
#     return scores, folds, config, forecast, explanations

# class DuBaoService:

#     @staticmethod
#     def get_catalog(db: Session) -> list[dict]:
#         return [
#             {
#                 "ma": product.ma_san_pham,
#                 "ten": product.ten_san_pham,
#             }
#             for product in DuBaoRepository.lay_san_pham(db)
#         ]

#     @staticmethod
#     def _round_quantity(value: float) -> int:
#         return int(
#             Decimal(str(max(0.0, float(value)))).quantize(
#                 Decimal("1"),
#                 rounding=ROUND_HALF_UP,
#             )
#         )

#     @staticmethod
#     def _weight_kg(product) -> Decimal:
#         weight = Decimal(str(product.khoi_luong))
#         unit = product.don_vi_do_luong.lower()

#         if unit == "g":
#             weight /= Decimal("1000")
#         elif unit != "kg":
#             raise ValueError(
#                 f"{product.ma_san_pham}: "
#                 "Đơn vị khối lượng phải là g hoặc kg."
#             )

#         if not weight.is_finite() or weight <= 0:
#             raise ValueError(
#                 f"{product.ma_san_pham}: Khối lượng không hợp lệ."
#             )

#         return weight

#     # ------------------------------------------------------------
#     # Dữ liệu: độ mới, khuyến mãi
#     # ------------------------------------------------------------

#     @staticmethod
#     def _ngay_du_lieu_cuoi(
#         db: Session,
#         ngay_chay: date,
#     ) -> date | None:
#         value = db.scalar(
#             select(func.max(LichSuTieuThu.ngay_ban)).where(
#                 LichSuTieuThu.trang_thai_don_hang.in_(
#                     TRANG_THAI_DON_HOP_LE
#                 ),
#                 LichSuTieuThu.ngay_ban.is_not(None),
#                 LichSuTieuThu.ngay_ban < ngay_chay,
#             )
#         )

#         return _to_date(value) if value is not None else None

#     @staticmethod
#     def du_bao_nhu_cau(
#         db: Session,
#         request: DuBaoRequest,
#         nguoi_thuc_hien: str,
#         ngay_chay: date | None = None,
#     ) -> DuBaoResponse:

#         if ngay_chay is None:
#             ngay_chay = datetime.now(TIMEZONE).date()

#         started_at = perf_counter()
#         horizon = request.so_tuan_du_bao
#         if not 1 <= horizon <= 52:
#             raise ValueError("Số tuần dự báo phải từ 1 đến 52.")

#         today = pd.Timestamp(ngay_chay).normalize()

#         current_monday = (
#             today - pd.Timedelta(days=today.weekday())
#         )

#         last_complete_monday = (
#             current_monday - pd.Timedelta(weeks=1)
#         )

#         # Luôn bắt đầu từ thứ Hai tuần kế tiếp.
#         forecast_start = current_monday + pd.Timedelta(weeks=1)

#         # Kỳ trước có cùng số tuần, kết thúc vào Chủ nhật gần nhất.
#         previous_period_start = current_monday - pd.Timedelta(weeks=horizon)

#         all_products = DuBaoRepository.lay_san_pham(db)

#         if not all_products:
#             raise ValueError(
#                 "Không có sản phẩm đang kinh doanh."
#             )

#         if request.ma_san_pham is None:
#             products = all_products
#         else:
#             products = DuBaoRepository.lay_san_pham(
#                 db=db,
#                 ma_san_pham=request.ma_san_pham,
#             )

#         if not products:
#             raise ValueError(
#                 "Vui lòng chọn ít nhất một sản phẩm."
#             )

#         selected_ids = {
#             product.ma_san_pham
#             for product in products
#         }

#         all_ids = {
#             product.ma_san_pham
#             for product in all_products
#         }

#         if selected_ids == all_ids:
#             kieu_du_bao = "TAT_CA_SAN_PHAM"
#         elif len(products) == 1:
#             kieu_du_bao = "MOT_SAN_PHAM"
#         else:
#             kieu_du_bao = "NHIEU_SAN_PHAM"

#         last_data_date = DuBaoService._ngay_du_lieu_cuoi(db, current_monday.date())
#         if last_data_date is None:
#             raise ValueError("Chưa có dữ liệu của tuần đã kết thúc.")
#         last_data_ts = pd.Timestamp(last_data_date)
#         cutoff = min(last_complete_monday, last_data_ts - pd.Timedelta(days=last_data_ts.weekday()))
#         so_tuan_dem = int((forecast_start-cutoff).days//7)-1
#         holiday_rows = NgayLeRepository.get_tat_ca_ngay_le(db)
#         holidays = ProphetNgayLe.tao_dataframe_ngay_le(holiday_rows)
#         results, evaluations, train_start_dates, train_end_dates = [], [], [], []
#         global_warnings = ["Các tuần trống trong lịch sử được coi là 0; cần bảo đảm dữ liệu đã nhập đầy đủ."]
#         if cutoff < last_complete_monday:
#             global_warnings.append("Dữ liệu bán hàng chưa cập nhật đến tuần hoàn chỉnh gần nhất.")
#         prepared = []
#         for product in products:
#             try:
#                 history = TieuThuRepository.get_nhu_cau_qua_khu(db=db, ma_san_pham=product.ma_san_pham, ngay_chay=ngay_chay)
#                 weekly = ChuanBiDuLieu.tao_du_lieu_theo_tuan(history, ngay_chay, cutoff)
#                 prepared.append((product, weekly))
#             except ValueError as exc:
#                 global_warnings.append(f"{product.ma_san_pham}: {exc}")
#         if not prepared:
#             raise ValueError("Không có sản phẩm đủ dữ liệu. " + " | ".join(global_warnings))
#         with ProcessPoolExecutor(max_workers=min(4, len(prepared))) as pool:
#             jobs = [(product, weekly, pool.submit(_compute_forecast_job, weekly, holidays, horizon, so_tuan_dem, forecast_start)) for product, weekly in prepared]
#             for product, weekly, future in jobs:
#                 code = product.ma_san_pham
#                 try:
#                     scores, folds, config, forecast, explanations = future.result()
#                     weight = DuBaoService._weight_kg(product)
#                     actual_by_week = weekly.set_index("ds")["y"]
#                     weeks = []
#                     for index, row in forecast.iterrows():
#                         start = pd.Timestamp(row['ds'])
#                         qty = DuBaoService._round_quantity(row['yhat'])
#                         previous_date = previous_period_start + (start - forecast_start)
#                         previous_value = actual_by_week.get(previous_date)
#                         previous_qty = (
#                             DuBaoService._round_quantity(previous_value)
#                             if previous_value is not None
#                             else None
#                         )
#                         kg = (weight * qty).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
#                         if qty > 2147483647 or kg > Decimal('999999999999.99'):
#                             raise ValueError('Kết quả vượt giới hạn lưu trữ.')
#                         names = holidays.loc[holidays['ds'] == start, 'holiday'].tolist()
#                         weeks.append(dict(
#                             tu_ngay=start.date(),
#                             den_ngay=(start + pd.Timedelta(days=6)).date(),
#                             so_luong_du_bao=qty,
#                             so_luong_du_bao_kg=float(kg),
#                             ngay_le=names,
#                             ky_truoc=previous_qty,
#                             ky_truoc_tu_ngay=previous_date.date(),
#                             loai_ky_truoc=(
#                                 'THUC_TE' if previous_qty is not None else 'CHUA_CO_DU_LIEU'
#                             ),
#                             chenh_lech=qty - previous_qty if previous_qty is not None else None,
#                             cung_ky=None,
#                             yeu_to=[],
#                             giai_thich=explanations[index],
#                         ))
#                     total_forecast = sum(w['so_luong_du_bao'] for w in weeks)
#                     total_previous = (
#                         sum(w['ky_truoc'] for w in weeks)
#                         if all(w['ky_truoc'] is not None for w in weeks)
#                         else None
#                     )
#                     results.append(dict(
#                         ma_san_pham=code, ten_san_pham=product.ten_san_pham, ket_qua=weeks,
#                         tong_du_bao=total_forecast, tong_ky_truoc=total_previous,
#                         chenh_lech=total_forecast - total_previous if total_previous is not None else None,
#                         phan_loai='Bình thường', dien_giai='', yeu_to=[],
#                         cau_hinh={**config, 'cau_hinh_cac_fold': folds}, canh_bao=[],
#                     ))
#                     evaluations.extend(dict(s, ma_san_pham=code) for s in scores)
#                     train_start_dates.append(weekly['ds'].min().date())
#                     train_end_dates.append((cutoff+pd.Timedelta(days=6)).date())
#                     if not scores:
#                         global_warnings.append(f'{code}: Chưa đủ dữ liệu backtesting.')
#                 except (ValueError, RuntimeError) as exc:
#                     global_warnings.append(f'{code}: {exc}')
#         if not results:
#             raise ValueError('Không sản phẩm nào dự báo thành công. ' + ' | '.join(global_warnings))
#         average = sum(r['tong_du_bao'] for r in results)/len(results)
#         for r in results:
#             if len(results)>1 and average>0:
#                 r['phan_loai'] = 'Bán chạy' if r['tong_du_bao']>average*1.1 else 'Bán chậm' if r['tong_du_bao']<average*.9 else 'Bình thường'

#         run_time = datetime.now(TIMEZONE)

#         run = DuBaoRepository.tao_lich_su(
#             db,
#             LichSuDuBao(
#                 ngay_bat_dau_huan_luyen=min(
#                     train_start_dates
#                 ),
#                 ngay_ket_thuc_huan_luyen=max(
#                     train_end_dates
#                 ),
#                 so_tuan_du_bao=horizon,
#                 cau_hinh_mo_hinh="PROPHET",
#                 thoi_gian_chay=run_time,
#                 tham_so={},
#                 trang_thai="THANH_CONG",
#                 nguoi_thuc_hien=nguoi_thuc_hien,
#             ),
#         )

#         response = DuBaoResponse(
#             ma_lich_su_du_bao=run.ma_lich_su_du_bao,
#             ngay_chay=ngay_chay,
#             so_tuan_du_bao=horizon,
#             thoi_gian_chay=run_time,
#             tong_san_pham=len(results),
#             ngay_bat_dau_huan_luyen=min(
#                 train_start_dates
#             ),
#             ngay_ket_thuc_huan_luyen=max(
#                 train_end_dates
#             ),
#             ngay_du_lieu_cuoi=last_data_ts.date(),
#             danh_gia_mo_hinh=evaluations,
#             ket_qua=results,
#             so_sanh_mo_hinh=[],
#             canh_bao=global_warnings,
#             ghi_chu_danh_gia=(
#                 "Prophet được đánh giá trên các tuần kiểm thử quá khứ (tối đa 8 tuần mỗi fold). "
#                 "MAE, RMSE, WAPE và sMAPE càng thấp thì sai số càng nhỏ. "
#                 "Dự báo tương lai được tạo bằng Prophet."
#             ),
#         )

#         DuBaoRepository.cap_nhat_tham_so(
#             run,
#             {
#                 "version": 8,
#                 "tan_suat": "TUAN",
#                 "kieu_du_bao": kieu_du_bao,
#                 "so_san_pham": len(results),
#                 "ma_san_pham_duoc_chon": sorted(selected_ids),
#                 "ngay_du_lieu_cuoi": last_data_ts.date().isoformat(),
#                 "xac_nhan_nhap_du_lieu": "CHUA_CO_METADATA_IMPORT",
#                 "so_tuan_dem_backtesting": so_tuan_dem,
#                 "tuan_doi_chieu": cutoff.date().isoformat(),
#                 "ngay_bat_dau_du_bao": (
#                     forecast_start.date().isoformat()
#                 ),
#                 "request": json.loads(
#                     request.model_dump_json()
#                 ),
#                 "snapshot": json.loads(
#                     response.model_dump_json()
#                 ),
#             },
#         )

#         for score in evaluations:
#             DanhGiaMoHinhRepository.tao_danh_gia(
#                 db,
#                 DanhGiaMoHinh(
#                     ma_lich_su_du_bao=(
#                         run.ma_lich_su_du_bao
#                     ),
#                     **{
#                         key: score[key]
#                         for key in (
#                             "ma_san_pham",
#                             "mo_hinh",
#                             "horizon",
#                             "so_fold",
#                             "so_diem_danh_gia",
#                             "chu_ky",
#                             "mae",
#                             "rmse",
#                             "wape",
#                             "smape",
#                         )
#                     },
#                 ),
#             )

#         for product in results:
#             for week in product["ket_qua"]:
#                 DuBaoRepository.tao_chi_tiet(
#                     db,
#                     ChiTietLichSuDuBao(
#                         ma_lich_su_du_bao=(
#                             run.ma_lich_su_du_bao
#                         ),
#                         ma_san_pham=(
#                             product["ma_san_pham"]
#                         ),
#                         ma_nguyen_lieu=None,
#                         tu_ngay=week["tu_ngay"],
#                         den_ngay=week["den_ngay"],
#                         so_luong_du_bao=(
#                             week["so_luong_du_bao"]
#                         ),
#                         # Bỏ trống hai cột cũ, kể cả khi ORM có giá trị mặc định.
#                         can_duoi=null(),
#                         can_tren=null(),
#                         so_luong_du_bao_kg=Decimal(
#                             str(week["so_luong_du_bao_kg"])
#                         ),
#                     ),
#                 )

#         # Flush để phát hiện lỗi ràng buộc trước commit.
#         # Transaction rollback do tầng gọi quản lý nếu có lỗi.
#         db.flush()
#         db.commit()
#         LOGGER.info(
#             "Forecast %s products, %s weeks completed in %.3fs",
#             len(results), horizon, perf_counter() - started_at,
#         )

#         return response

import json
from concurrent.futures import ProcessPoolExecutor
import logging
from time import perf_counter

from datetime import date, datetime
from decimal import Decimal, ROUND_HALF_UP
from zoneinfo import ZoneInfo

import pandas as pd
from sqlalchemy import func, null, select
from sqlalchemy.orm import Session

from src.models.chi_tiet_lich_su_du_bao import ChiTietLichSuDuBao
from src.models.danh_gia_mo_hinh import DanhGiaMoHinh
from src.models.lich_su_du_bao import LichSuDuBao
from src.models.lich_su_tieu_thu_model import LichSuTieuThu

from src.repositories.du_bao_repository import DuBaoRepository
from src.repositories.danh_gia_mo_hinh_repository import (
    DanhGiaMoHinhRepository,
)
from src.repositories.ngay_le_repository import NgayLeRepository
from src.repositories.tieu_thu_repository import TieuThuRepository

from src.schemas.du_bao_schema import DuBaoRequest, DuBaoResponse

from src.services.forecasting.backtesting import Backtesting
from src.services.forecasting.chuan_bi_du_lieu import ChuanBiDuLieu
from src.services.forecasting.prophet_co_ban import ProphetCoBan
from src.services.forecasting.prophet_ngay_le import ProphetNgayLe
from src.services.forecasting.ky_du_bao import xac_dinh_ky, phan_bo_tuan


TIMEZONE = ZoneInfo("Asia/Ho_Chi_Minh")
LOGGER = logging.getLogger(__name__)

TRANG_THAI_DON_HOP_LE = ("DA_GIAO_HANG", "CHO_GIAO_HANG")

def _to_date(value) -> date:
    if isinstance(value, datetime):
        return value.date()
    return value


def _fmt_day(value) -> str:
    return pd.Timestamp(value).strftime("%d/%m/%Y")


def _fmt_short(value) -> str:
    return pd.Timestamp(value).strftime("%d/%m")


def _compute_forecast_job(weekly, holidays, horizon, so_tuan_dem, forecast_start):
    config = Backtesting.chon_cau_hinh(weekly, holidays)
    model = ProphetCoBan.huan_luyen(weekly, holidays, config, luu_toi_uu=True)
    forecast, explanations = ProphetCoBan.du_bao_co_giai_thich(model, forecast_start, horizon)
    scores, folds = Backtesting.danh_gia_prophet(weekly, holidays, min(horizon,8), so_fold_toi_da=2, so_tuan_dem=so_tuan_dem)
    return scores, folds, config, forecast, explanations

class DuBaoService:

    @staticmethod
    def get_catalog(db: Session) -> list[dict]:
        return [
            {
                "ma": product.ma_san_pham,
                "ten": product.ten_san_pham,
            }
            for product in DuBaoRepository.lay_san_pham(db)
        ]

    @staticmethod
    def _round_quantity(value: float) -> int:
        return int(
            Decimal(str(max(0.0, float(value)))).quantize(
                Decimal("1"),
                rounding=ROUND_HALF_UP,
            )
        )

    @staticmethod
    def _weight_kg(product) -> Decimal:
        weight = Decimal(str(product.khoi_luong))
        unit = product.don_vi_do_luong.lower()

        if unit == "g":
            weight /= Decimal("1000")
        elif unit != "kg":
            raise ValueError(
                f"{product.ma_san_pham}: "
                "Đơn vị khối lượng phải là g hoặc kg."
            )

        if not weight.is_finite() or weight <= 0:
            raise ValueError(
                f"{product.ma_san_pham}: Khối lượng không hợp lệ."
            )

        return weight

    # ------------------------------------------------------------
    # Dữ liệu: độ mới, khuyến mãi
    # ------------------------------------------------------------

    @staticmethod
    def _ngay_du_lieu_cuoi(
        db: Session,
        ngay_chay: date,
    ) -> date | None:
        value = db.scalar(
            select(func.max(LichSuTieuThu.ngay_ban)).where(
                LichSuTieuThu.trang_thai_don_hang.in_(
                    TRANG_THAI_DON_HOP_LE
                ),
                LichSuTieuThu.ngay_ban.is_not(None),
                LichSuTieuThu.ngay_ban < ngay_chay,
            )
        )

        return _to_date(value) if value is not None else None

    @staticmethod
    def du_bao_nhu_cau(
        db: Session,
        request: DuBaoRequest,
        nguoi_thuc_hien: str,
        ngay_chay: date | None = None,
    ) -> DuBaoResponse:

        if ngay_chay is None:
            ngay_chay = datetime.now(TIMEZONE).date()

        started_at = perf_counter()
        ky = xac_dinh_ky(ngay_chay, request.hinh_thuc, request.so_tuan_du_bao,
                         request.thang, request.nam, request.thang_den)
        horizon = ky.so_tuan

        today = pd.Timestamp(ngay_chay).normalize()

        current_monday = (
            today - pd.Timedelta(days=today.weekday())
        )

        last_complete_monday = (
            current_monday - pd.Timedelta(weeks=1)
        )

        # TUAN: thứ Hai tuần hiện tại. THANG/NAM: tuần bao phủ ngày đầu kỳ.
        # Không đưa bất kỳ dữ liệu của tuần đang diễn ra vào train.
        forecast_start = pd.Timestamp(ky.tuan_dau)

        # Kỳ trước có cùng số tuần, kết thúc vào Chủ nhật gần nhất.
        previous_period_start = current_monday - pd.Timedelta(weeks=horizon)

        all_products = DuBaoRepository.lay_san_pham(db)

        if not all_products:
            raise ValueError(
                "Không có sản phẩm đang kinh doanh."
            )

        if request.ma_san_pham is None:
            products = all_products
        else:
            products = DuBaoRepository.lay_san_pham(
                db=db,
                ma_san_pham=request.ma_san_pham,
            )

        if not products:
            raise ValueError(
                "Vui lòng chọn ít nhất một sản phẩm."
            )

        selected_ids = {
            product.ma_san_pham
            for product in products
        }

        all_ids = {
            product.ma_san_pham
            for product in all_products
        }

        if selected_ids == all_ids:
            kieu_du_bao = "TAT_CA_SAN_PHAM"
        elif len(products) == 1:
            kieu_du_bao = "MOT_SAN_PHAM"
        else:
            kieu_du_bao = "NHIEU_SAN_PHAM"

        last_data_date = DuBaoService._ngay_du_lieu_cuoi(db, current_monday.date())
        if last_data_date is None:
            raise ValueError("Chưa có dữ liệu của tuần đã kết thúc.")
        last_data_ts = pd.Timestamp(last_data_date)
        cutoff = min(last_complete_monday, last_data_ts - pd.Timedelta(days=last_data_ts.weekday()))
        so_tuan_dem = int((forecast_start-cutoff).days//7)-1
        holiday_rows = NgayLeRepository.get_tat_ca_ngay_le(db)
        holidays = ProphetNgayLe.tao_dataframe_ngay_le(holiday_rows)
        if not holidays.empty:
            holidays['holiday'] = holidays['holiday'].map(ProphetCoBan.ten_ngay_le_chuan)
            holidays = holidays.drop_duplicates().sort_values(['ds', 'holiday'])
        results, evaluations, train_start_dates, train_end_dates = [], [], [], []
        global_warnings = ["Các tuần trống trong lịch sử được coi là 0; cần bảo đảm dữ liệu đã nhập đầy đủ."]
        if forecast_start == current_monday:
            global_warnings.append("Tuần hiện tại được dự báo cho cả 7 ngày, không phải lượng còn lại của tuần. Cần đối chiếu nhu cầu đã phát sinh trước khi sử dụng để mua nguyên liệu.")
        if ky.hinh_thuc != 'TUAN':
            global_warnings.append("Tháng/năm tổng hợp nguyên tuần theo tháng chứa ngày Chủ nhật kết thúc tuần; không phải tổng chính xác theo ngày dương lịch.")
            global_warnings.append("Đối chiếu kỳ trước và nghiệp vụ mua nguyên liệu chỉ áp dụng trực tiếp cho kỳ tuần; kỳ tháng/năm dùng để tham khảo kế hoạch.")
        if so_tuan_dem + horizon > 8:
            global_warnings.append("Kỳ dài hạn chưa được kiểm thử trên toàn bộ chân trời dự báo này. Các chỉ số backtesting (nếu có) chỉ phản ánh tối đa 8 tuần kiểm thử với tuần đệm tương ứng.")
        if cutoff < last_complete_monday:
            global_warnings.append("Dữ liệu bán hàng chưa cập nhật đến tuần hoàn chỉnh gần nhất.")
        prepared = []
        for product in products:
            try:
                history = TieuThuRepository.get_nhu_cau_qua_khu(db=db, ma_san_pham=product.ma_san_pham, ngay_chay=ngay_chay)
                weekly = ChuanBiDuLieu.tao_du_lieu_theo_tuan(history, ngay_chay, cutoff)
                prepared.append((product, weekly))
            except ValueError as exc:
                global_warnings.append(f"{product.ma_san_pham}: {exc}")
        if not prepared:
            raise ValueError("Không có sản phẩm đủ dữ liệu. " + " | ".join(global_warnings))
        with ProcessPoolExecutor(max_workers=min(4, len(prepared))) as pool:
            jobs = [(product, weekly, pool.submit(_compute_forecast_job, weekly, holidays, horizon, so_tuan_dem, forecast_start)) for product, weekly in prepared]
            for product, weekly, future in jobs:
                code = product.ma_san_pham
                try:
                    scores, folds, config, forecast, explanations = future.result()
                    weight = DuBaoService._weight_kg(product)
                    actual_by_week = weekly.set_index("ds")["y"]
                    weeks = []
                    for index, row in forecast.iterrows():
                        start = pd.Timestamp(row['ds'])
                        qty = DuBaoService._round_quantity(row['yhat'])
                        previous_date = previous_period_start + (start - forecast_start)
                        previous_value = actual_by_week.get(previous_date) if ky.hinh_thuc == 'TUAN' else None
                        previous_qty = (
                            DuBaoService._round_quantity(previous_value)
                            if previous_value is not None
                            else None
                        )
                        kg = (weight * qty).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
                        if qty > 2147483647 or kg > Decimal('999999999999.99'):
                            raise ValueError('Kết quả vượt giới hạn lưu trữ.')
                        names = holidays.loc[holidays['ds'] == start, 'holiday'].tolist()
                        weeks.append(dict(
                            tu_ngay=start.date(),
                            den_ngay=(start + pd.Timedelta(days=6)).date(),
                            so_luong_du_bao=qty,
                            so_luong_du_bao_kg=float(kg),
                            ngay_le=names,
                            ky_truoc=previous_qty,
                            ky_truoc_tu_ngay=previous_date.date() if ky.hinh_thuc == 'TUAN' else None,
                            phan_bo_ky=phan_bo_tuan(ky, start.date(), qty, weight) if ky.hinh_thuc != 'TUAN' else [],
                            loai_ky_truoc=(
                                'THUC_TE' if previous_qty is not None else 'CHUA_CO_DU_LIEU'
                            ),
                            chenh_lech=qty - previous_qty if previous_qty is not None else None,
                            cung_ky=None,
                            yeu_to=[],
                            giai_thich=explanations[index],
                        ))
                    total_forecast = sum(w['so_luong_du_bao'] for w in weeks)
                    total_previous = (
                        sum(w['ky_truoc'] for w in weeks)
                        if all(w['ky_truoc'] is not None for w in weeks)
                        else None
                    )
                    results.append(dict(
                        ma_san_pham=code, ten_san_pham=product.ten_san_pham, ket_qua=weeks,
                        tong_du_bao=total_forecast,
                        tong_du_bao_trong_ky=(total_forecast if ky.hinh_thuc == 'TUAN' else sum(
                            a['so_luong_du_bao'] for w in weeks for a in w['phan_bo_ky'])),
                        tong_ky_truoc=total_previous,
                        chenh_lech=total_forecast - total_previous if total_previous is not None else None,
                        phan_loai='Bình thường', dien_giai='', yeu_to=[],
                        cau_hinh={**config, 'cau_hinh_cac_fold': folds}, canh_bao=[],
                    ))
                    evaluations.extend(dict(s, ma_san_pham=code) for s in scores)
                    train_start_dates.append(weekly['ds'].min().date())
                    train_end_dates.append((cutoff+pd.Timedelta(days=6)).date())
                    if not scores:
                        global_warnings.append(f'{code}: Chưa đủ dữ liệu backtesting.')
                except (ValueError, RuntimeError) as exc:
                    global_warnings.append(f'{code}: {exc}')
        if not results:
            raise ValueError('Không sản phẩm nào dự báo thành công. ' + ' | '.join(global_warnings))
        average = sum(r['tong_du_bao'] for r in results)/len(results)
        for r in results:
            if len(results)>1 and average>0:
                r['phan_loai'] = 'Bán chạy' if r['tong_du_bao']>average*1.1 else 'Bán chậm' if r['tong_du_bao']<average*.9 else 'Bình thường'

        run_time = datetime.now(TIMEZONE)

        run = DuBaoRepository.tao_lich_su(
            db,
            LichSuDuBao(
                ngay_bat_dau_huan_luyen=min(
                    train_start_dates
                ),
                ngay_ket_thuc_huan_luyen=max(
                    train_end_dates
                ),
                so_tuan_du_bao=horizon,
                cau_hinh_mo_hinh="PROPHET",
                thoi_gian_chay=run_time,
                tham_so={},
                trang_thai="THANH_CONG",
                nguoi_thuc_hien=nguoi_thuc_hien,
            ),
        )

        response = DuBaoResponse(
            ma_lich_su_du_bao=run.ma_lich_su_du_bao,
            ngay_chay=ngay_chay,
            so_tuan_du_bao=horizon,
            hinh_thuc=ky.hinh_thuc,
            ky_tu_ngay=ky.tu_ngay,
            ky_den_ngay=ky.den_ngay,
            thoi_gian_chay=run_time,
            tong_san_pham=len(results),
            ngay_bat_dau_huan_luyen=min(
                train_start_dates
            ),
            ngay_ket_thuc_huan_luyen=max(
                train_end_dates
            ),
            ngay_du_lieu_cuoi=last_data_ts.date(),
            danh_gia_mo_hinh=evaluations,
            ket_qua=results,
            so_sanh_mo_hinh=[],
            canh_bao=global_warnings,
            ghi_chu_danh_gia=(
                "Prophet được đánh giá trên các tuần kiểm thử quá khứ (tối đa 8 tuần mỗi fold). "
                "MAE, RMSE, WAPE và sMAPE càng thấp thì sai số càng nhỏ. "
                "Dự báo tương lai được tạo bằng Prophet."
            ),
        )

        DuBaoRepository.cap_nhat_tham_so(
            run,
            {
                "version": 10,
                "hinh_thuc": ky.hinh_thuc,
                "ky_tu_ngay": ky.tu_ngay.isoformat(),
                "ky_den_ngay": ky.den_ngay.isoformat(),
                "tan_suat": "TUAN",
                "kieu_du_bao": kieu_du_bao,
                "so_san_pham": len(results),
                "ma_san_pham_duoc_chon": sorted(selected_ids),
                "ngay_du_lieu_cuoi": last_data_ts.date().isoformat(),
                "xac_nhan_nhap_du_lieu": "CHUA_CO_METADATA_IMPORT",
                "so_tuan_dem_backtesting": so_tuan_dem,
                "tuan_doi_chieu": cutoff.date().isoformat(),
                "ngay_bat_dau_du_bao": (
                    forecast_start.date().isoformat()
                ),
                "request": json.loads(
                    request.model_dump_json()
                ),
                "snapshot": json.loads(
                    response.model_dump_json()
                ),
            },
        )

        for score in evaluations:
            DanhGiaMoHinhRepository.tao_danh_gia(
                db,
                DanhGiaMoHinh(
                    ma_lich_su_du_bao=(
                        run.ma_lich_su_du_bao
                    ),
                    **{
                        key: score[key]
                        for key in (
                            "ma_san_pham",
                            "mo_hinh",
                            "horizon",
                            "so_fold",
                            "so_diem_danh_gia",
                            "chu_ky",
                            "mae",
                            "rmse",
                            "wape",
                            "smape",
                        )
                    },
                ),
            )

        for product in results:
            for week in product["ket_qua"]:
                DuBaoRepository.tao_chi_tiet(
                    db,
                    ChiTietLichSuDuBao(
                        ma_lich_su_du_bao=(
                            run.ma_lich_su_du_bao
                        ),
                        ma_san_pham=(
                            product["ma_san_pham"]
                        ),
                        ma_nguyen_lieu=None,
                        tu_ngay=week["tu_ngay"],
                        den_ngay=week["den_ngay"],
                        so_luong_du_bao=(
                            week["so_luong_du_bao"]
                        ),
                        # Bỏ trống hai cột cũ, kể cả khi ORM có giá trị mặc định.
                        can_duoi=null(),
                        can_tren=null(),
                        so_luong_du_bao_kg=Decimal(
                            str(week["so_luong_du_bao_kg"])
                        ),
                    ),
                )

        # Flush để phát hiện lỗi ràng buộc trước commit.
        # Transaction rollback do tầng gọi quản lý nếu có lỗi.
        db.flush()
        db.commit()
        LOGGER.info(
            "Forecast %s products, %s weeks completed in %.3fs",
            len(results), horizon, perf_counter() - started_at,
        )

        return response
