# ###D:\KLTN_511\KLTN\backend\src\services\forecasting\danh_gia_tuan_service.py
# """Đánh giá tại một tuần lịch sử: không đưa tuần kiểm thử vào dữ liệu train."""
# from datetime import date, datetime
# from zoneinfo import ZoneInfo

# import numpy as np
# import pandas as pd
# from sqlalchemy.orm import Session

# from src.repositories.du_bao_repository import DuBaoRepository
# from src.repositories.tieu_thu_repository import TieuThuRepository
# from src.repositories.ngay_le_repository import NgayLeRepository
# from src.services.forecasting.chuan_bi_du_lieu import ChuanBiDuLieu
# from src.services.forecasting.backtesting import Backtesting
# from src.services.forecasting.prophet_co_ban import ProphetCoBan
# from src.services.forecasting.prophet_ngay_le import ProphetNgayLe
# from src.services.forecasting.seasonal_naive import SeasonalNaive
# from src.services.forecasting.du_bao_service import DuBaoService, MIN_TUAN_KHUYEN_MAI


# class DanhGiaTuanService:
#     @staticmethod
#     def danh_gia(db: Session, tu_ngay: date, so_tuan: int = 1) -> dict:
#         if not 1 <= so_tuan <= 8:
#             raise ValueError('Chỉ được kiểm thử từ 1 đến 8 tuần.')
#         start = pd.Timestamp(tu_ngay).normalize()
#         if start.weekday() != 0:
#             raise ValueError('Tuần kiểm thử phải bắt đầu vào thứ Hai.')
#         today = pd.Timestamp(datetime.now(ZoneInfo('Asia/Ho_Chi_Minh')).date())
#         current_monday = today - pd.Timedelta(days=today.weekday())
#         test_dates = pd.date_range(start, periods=so_tuan, freq='W-MON')
#         if test_dates[-1] >= current_monday:
#             raise ValueError('Chỉ được kiểm thử các tuần đã kết thúc.')
#         train_cutoff = start - pd.Timedelta(weeks=1)
#         test_cutoff = test_dates[-1]
#         holiday_rows = NgayLeRepository.get_tat_ca_ngay_le(db)
#         holidays = ProphetNgayLe.tao_dataframe_ngay_le(holiday_rows)
#         products = DuBaoRepository.lay_san_pham(db)
#         promo_map = DuBaoService._lay_khuyen_mai(db, {p.ma_san_pham for p in products})
#         rows = []
#         metrics = []
#         warnings = []
#         warnings.append('Các tuần không có bản ghi được tổng hợp thành 0. Chỉ đánh giá khi đã xác nhận dữ liệu bán hàng của toàn bộ giai đoạn kiểm thử được nhập đầy đủ.')
#         for product in products:
#             code = product.ma_san_pham
#             try:
#                 # Query up to today, but cut off explicitly at the historical test end.
#                 raw = TieuThuRepository.get_nhu_cau_qua_khu(
#                     db, code, datetime.now(ZoneInfo('Asia/Ho_Chi_Minh')).date()
#                 )
#                 weekly = ChuanBiDuLieu.tao_du_lieu_theo_tuan(
#                     raw, ngay_chay=current_monday.date(), tuan_cuoi=test_cutoff
#                 )
#                 train = weekly.loc[weekly['ds'] <= train_cutoff].copy()
#                 test = weekly.loc[weekly['ds'].isin(test_dates)].copy()
#                 if len(train) < 52 or len(test) != so_tuan:
#                     raise ValueError('Cần tối thiểu 52 tuần huấn luyện và đủ tuần kiểm thử.')
#                 if int((train['y'] > 0).sum()) < 2:
#                     raise ValueError('Không đủ tuần phát sinh doanh số để học.')
#                 promos = promo_map.get(code, [])
#                 weekly['km'] = weekly['ds'].map(
#                     lambda d: DuBaoService._khuyen_mai_tuan(promos, d)[2]
#                 ).astype(float)
#                 train = weekly.loc[weekly['ds'] <= train_cutoff].copy()
#                 test = weekly.loc[weekly['ds'].isin(test_dates)].copy()
#                 promo_weeks = int((train['km'] > 0).sum())
#                 use_promo = promo_weeks >= MIN_TUAN_KHUYEN_MAI and (
#                     len(train) - promo_weeks >= MIN_TUAN_KHUYEN_MAI
#                 )
#                 # Hyperparameter selection only sees historical training rows.
#                 config = Backtesting.chon_cau_hinh(
#                     train, holidays, horizon=so_tuan,
#                     dung_khuyen_mai=use_promo, so_tuan_dem=0,
#                 )
#                 model = ProphetCoBan.huan_luyen(
#                     train, holidays=holidays, cau_hinh=config, co_khoang=False
#                 )
#                 promo_future = pd.Series(
#                     test['km'].to_numpy(dtype=float), index=pd.DatetimeIndex(test['ds'])
#                 ) if ProphetCoBan.co_hoi_quy_km(model) else None
#                 predicted = ProphetCoBan.du_bao_tai_ngay(
#                     model, test['ds'], khuyen_mai=promo_future
#                 )['yhat'].to_numpy(dtype=float)
#                 predicted = np.maximum(predicted, 0.0)
#                 # Seasonal Naive uses the same origin and same test dates.
#                 naive = SeasonalNaive.du_bao(train, so_tuan, chu_ky=52)
#                 actual = test['y'].to_numpy(dtype=float)
#                 # Evaluate unrounded model values; display forecast as integer quantity.
#                 for name, arr in [('PROPHET', predicted), ('SEASONAL_NAIVE', naive)]:
#                     scores = Backtesting._metrics(actual, arr)
#                     metrics.append({
#                         'ma_san_pham': code, 'ten_san_pham': product.ten_san_pham,
#                         'mo_hinh': name, 'so_diem_danh_gia': so_tuan,
#                         **{k: round(v, 4) if v is not None else None
#                            for k, v in scores.items()},
#                     })
#                 for i, day in enumerate(test_dates):
#                     p = DuBaoService._round_quantity(predicted[i])
#                     n = DuBaoService._round_quantity(naive[i])
#                     a = float(actual[i])
#                     rows.append({
#                         'ma_san_pham': code, 'ten_san_pham': product.ten_san_pham,
#                         'tu_ngay': day.date().isoformat(),
#                         'den_ngay': (day + pd.Timedelta(days=6)).date().isoformat(),
#                         'thuc_te': a, 'prophet': p, 'seasonal_naive': n,
#                         'sai_lech_prophet': p - a,
#                         'sai_lech_seasonal_naive': n - a,
#                     })
#             except (ValueError, RuntimeError, KeyError, TypeError) as exc:
#                 warnings.append(f'{code}: {exc}')
#         if not rows:
#             raise ValueError('Không có sản phẩm đủ dữ liệu để kiểm thử. ' + ' | '.join(warnings))
#         return {
#             'tu_ngay': start.date().isoformat(), 'so_tuan': so_tuan,
#             'ngay_ket_thuc_huan_luyen': (train_cutoff + pd.Timedelta(days=6)).date().isoformat(),
#             'chi_tiet': rows, 'chi_so': metrics, 'canh_bao': warnings,
#             'ghi_chu': 'Chỉ số được tính trên dự báo chưa làm tròn; bảng số lượng làm tròn đến sản phẩm nguyên. Kết quả này là một lần kiểm thử lịch sử, không phải kết quả backtesting nhiều fold.',
#         }

#     @staticmethod
#     def danh_sach_tuan(db: Session) -> list[dict]:
#         """Các tuần có bản ghi bán hàng, không tự tạo tuần từ lịch."""
#         from sqlalchemy import select, func
#         from src.models.lich_su_tieu_thu_model import LichSuTieuThu
#         from datetime import timedelta
#         today = datetime.now(ZoneInfo('Asia/Ho_Chi_Minh')).date()
#         current_monday = today - timedelta(days=today.weekday())
#         dates = db.scalars(select(LichSuTieuThu.ngay_ban).where(
#             LichSuTieuThu.ngay_ban.is_not(None),
#             LichSuTieuThu.ngay_ban < current_monday,
#             LichSuTieuThu.trang_thai_don_hang.in_(['DA_GIAO_HANG', 'CHO_GIAO_HANG']),
#         ).distinct().order_by(LichSuTieuThu.ngay_ban)).all()
#         starts = sorted({d - timedelta(days=d.weekday()) for d in dates})
#         return [dict(tuan=i + 1, tu_ngay=d.isoformat(),
#                      den_ngay=(d + timedelta(days=6)).isoformat())
#                 for i, d in enumerate(starts)]

#     @staticmethod
#     def doi_chieu_lich_su(db: Session, ma_lich_su: str) -> dict:
#         """Đối chiếu dự báo ĐÃ LƯU, tuyệt đối không fit lại Prophet để thay thế snapshot."""
#         from datetime import timedelta
#         from src.services.forecasting.danh_gia_sai_so import DanhGiaSaiSo
#         run = DuBaoRepository.lay_lich_su_theo_ma(db, ma_lich_su)
#         if run is None:
#             raise ValueError('Không tìm thấy lịch sử dự báo.')
#         details = DuBaoRepository.lay_chi_tiet_da_luu(db, ma_lich_su)
#         if not details:
#             raise ValueError('Lần chạy chưa lưu chi tiết dự báo.')
#         today = datetime.now(ZoneInfo('Asia/Ho_Chi_Minh')).date()
#         current_monday = today - timedelta(days=today.weekday())
#         by_product = {}
#         for detail in details:
#             by_product.setdefault(detail.ma_san_pham, []).append(detail)
#         names = DuBaoRepository.lay_ten_san_pham(db)
#         rows, metrics, warnings = [], [], []
#         warnings.append('Chỉ đối chiếu tuần đã kết thúc. Chưa có metadata xác nhận nhập đủ dữ liệu, cần kiểm tra dữ liệu bán hàng trước khi kết luận.')
#         for code, entries in by_product.items():
#             raw = TieuThuRepository.get_nhu_cau_qua_khu(db, code, today)
#             actual_by_monday = {}
#             for r in raw:
#                 d = pd.Timestamp(r['ngay_ban']).date()
#                 monday = d - timedelta(days=d.weekday())
#                 actual_by_monday[monday] = actual_by_monday.get(monday, 0.0) + float(r['so_luong'])
#             actual, prophet = [], []
#             for item in sorted(entries, key=lambda x: x.tu_ngay):
#                 week = item.tu_ngay
#                 complete = week < current_monday
#                 # No sales rows != verified zero demand.
#                 a = actual_by_monday.get(week) if complete else None
#                 p = int(item.so_luong_du_bao)
#                 if a is not None:
#                     actual.append(a)
#                     prophet.append(p)
#                 rows.append(dict(ma_san_pham=code, ten_san_pham=names.get(code, code),
#                     tu_ngay=week.isoformat(), den_ngay=item.den_ngay.isoformat(),
#                     thuc_te=a, prophet=p, seasonal_naive=None,
#                     sai_lech_prophet=p-a if a is not None else None,
#                     sai_lech_seasonal_naive=None,
#                     trang_thai='DA_DOI_CHIEU' if a is not None else 'CHUA_DU_DU_LIEU'))
#             if actual:
#                 score = DanhGiaSaiSo.tinh_tat_ca(actual, prophet)
#                 metrics.append(dict(ma_san_pham=code, ten_san_pham=names.get(code, code),
#                     mo_hinh='PROPHET', so_diem_danh_gia=len(actual), **score))
#         warnings.append('Lịch sử cũ chỉ lưu dự báo Prophet. Không tạo số Seasonal Naive giả; cần lưu dự báo đối chứng tại thời điểm chạy để đối chiếu chính xác.')
#         return dict(tu_ngay=min(d.tu_ngay for d in details).isoformat(),
#             so_tuan=run.so_tuan_du_bao,
#             ngay_ket_thuc_huan_luyen=run.ngay_ket_thuc_huan_luyen.isoformat(),
#             chi_tiet=rows, chi_so=metrics, canh_bao=warnings,
#             ghi_chu='Đối chiếu dự báo Prophet đã lưu với doanh số phát sinh sau đó. MAE/RMSE/WAPE/sMAPE chỉ tính trên các tuần có dữ liệu thực tế quan sát được.')
### D:\KLTN_final1\KLTN\backend\src\services\forecasting\danh_gia_tuan_service.py
"""Đánh giá tại một tuần lịch sử: không đưa tuần kiểm thử vào dữ liệu train."""
from datetime import date, datetime
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd
from sqlalchemy.orm import Session

from src.repositories.du_bao_repository import DuBaoRepository
from src.repositories.tieu_thu_repository import TieuThuRepository
from src.repositories.ngay_le_repository import NgayLeRepository
from src.services.forecasting.chuan_bi_du_lieu import ChuanBiDuLieu
from src.services.forecasting.backtesting import Backtesting
from src.services.forecasting.prophet_co_ban import ProphetCoBan
from src.services.forecasting.prophet_ngay_le import ProphetNgayLe
from src.services.forecasting.du_bao_service import DuBaoService
from src.core.forecast_runtime import serialized_forecast, model_worker


def _evaluate_model(train, holidays, config, dates):
    """Pure model calculation in the child; all DB work stays in the API."""
    model = ProphetCoBan.huan_luyen(train, holidays=holidays, cau_hinh=config)
    try:
        return np.maximum(ProphetCoBan.du_bao_tai_ngay(model, dates)['yhat'].to_numpy(dtype=float), 0.0)
    finally:
        del model


class DanhGiaTuanService:
    @staticmethod
    @serialized_forecast
    def danh_gia(db: Session, tu_ngay: date, so_tuan: int = 1) -> dict:
        with model_worker() as worker:
            return DanhGiaTuanService._danh_gia(db, tu_ngay, so_tuan, worker)

    @staticmethod
    def _danh_gia(db: Session, tu_ngay: date, so_tuan: int, worker) -> dict:
        if not 1 <= so_tuan <= 8:
            raise ValueError('Chỉ được kiểm thử từ 1 đến 8 tuần.')
        start = pd.Timestamp(tu_ngay).normalize()
        if start.weekday() != 0:
            raise ValueError('Tuần kiểm thử phải bắt đầu vào thứ Hai.')
        today = pd.Timestamp(datetime.now(ZoneInfo('Asia/Ho_Chi_Minh')).date())
        current_monday = today - pd.Timedelta(days=today.weekday())
        test_dates = pd.date_range(start, periods=so_tuan, freq='W-MON')
        if test_dates[-1] >= current_monday:
            raise ValueError('Chỉ được kiểm thử các tuần đã kết thúc.')
        train_cutoff = start - pd.Timedelta(weeks=1)
        test_cutoff = test_dates[-1]
        holiday_rows = NgayLeRepository.get_tat_ca_ngay_le(db)
        holidays = ProphetNgayLe.tao_dataframe_ngay_le(holiday_rows)
        products = DuBaoRepository.lay_san_pham(db)
        rows = []
        metrics = []
        warnings = []
        warnings.append('Các tuần không có bản ghi được tổng hợp thành 0. Chỉ đánh giá khi đã xác nhận dữ liệu bán hàng của toàn bộ giai đoạn kiểm thử được nhập đầy đủ.')
        for product in products:
            code = product.ma_san_pham
            try:
                # Query up to today, but cut off explicitly at the historical test end.
                raw = TieuThuRepository.get_nhu_cau_qua_khu(
                    db, code, datetime.now(ZoneInfo('Asia/Ho_Chi_Minh')).date()
                )
                weekly = ChuanBiDuLieu.tao_du_lieu_theo_tuan(
                    raw, ngay_chay=current_monday.date(), tuan_cuoi=test_cutoff
                )
                train = weekly.loc[weekly['ds'] <= train_cutoff].copy()
                test = weekly.loc[weekly['ds'].isin(test_dates)].copy()
                if len(train) < 8 or len(test) != so_tuan:
                    raise ValueError('Cần tối thiểu 8 tuần huấn luyện và đủ tuần kiểm thử.')
                if int((train['y'] > 0).sum()) < 2:
                    raise ValueError('Không đủ tuần phát sinh doanh số để học.')
                config = Backtesting.chon_cau_hinh(train, holidays, horizon=so_tuan, so_tuan_dem=0)
                predicted = worker.submit(_evaluate_model, train, holidays, config, test['ds']).result()
                actual = test['y'].to_numpy(dtype=float)
                # Evaluate unrounded model values; display forecast as integer quantity.
                for name, arr in [('PROPHET', predicted)]:
                    scores = Backtesting._metrics(actual, arr)
                    metrics.append({
                        'ma_san_pham': code, 'ten_san_pham': product.ten_san_pham,
                        'mo_hinh': name, 'so_diem_danh_gia': so_tuan,
                        **{k: round(v, 4) if v is not None else None
                           for k, v in scores.items()},
                    })
                for i, day in enumerate(test_dates):
                    p = DuBaoService._round_quantity(predicted[i])
                    a = float(actual[i])
                    rows.append({
                        'ma_san_pham': code, 'ten_san_pham': product.ten_san_pham,
                        'tu_ngay': day.date().isoformat(),
                        'den_ngay': (day + pd.Timedelta(days=6)).date().isoformat(),
                        'thuc_te': a, 'prophet': p,
                        'sai_lech_prophet': p - a,
                    })
            except (ValueError, RuntimeError, KeyError, TypeError) as exc:
                warnings.append(f'{code}: {exc}')
        if not rows:
            raise ValueError('Không có sản phẩm đủ dữ liệu để kiểm thử. ' + ' | '.join(warnings))
        return {
            'tu_ngay': start.date().isoformat(), 'so_tuan': so_tuan,
            'ngay_ket_thuc_huan_luyen': (train_cutoff + pd.Timedelta(days=6)).date().isoformat(),
            'chi_tiet': rows, 'chi_so': metrics, 'canh_bao': warnings,
            'ghi_chu': 'Chỉ số được tính trên dự báo chưa làm tròn; bảng số lượng làm tròn đến sản phẩm nguyên. Kết quả này là một lần kiểm thử lịch sử, không phải kết quả backtesting nhiều fold.',
        }

    @staticmethod
    def danh_sach_tuan(db: Session) -> list[dict]:
        """Các tuần có bản ghi bán hàng, không tự tạo tuần từ lịch."""
        from sqlalchemy import select, func
        from src.models.lich_su_tieu_thu_model import LichSuTieuThu
        from datetime import timedelta
        today = datetime.now(ZoneInfo('Asia/Ho_Chi_Minh')).date()
        current_monday = today - timedelta(days=today.weekday())
        dates = db.scalars(select(LichSuTieuThu.ngay_ban).where(
            LichSuTieuThu.ngay_ban.is_not(None),
            LichSuTieuThu.ngay_ban < current_monday,
            LichSuTieuThu.trang_thai_don_hang.in_(['DA_GIAO_HANG', 'CHO_GIAO_HANG']),
        ).distinct().order_by(LichSuTieuThu.ngay_ban)).all()
        starts = sorted({d - timedelta(days=d.weekday()) for d in dates})
        return [dict(tuan=i + 1, tu_ngay=d.isoformat(),
                     den_ngay=(d + timedelta(days=6)).isoformat())
                for i, d in enumerate(starts)]

    @staticmethod
    def doi_chieu_lich_su(db: Session, ma_lich_su: str) -> dict:
        """Đối chiếu dự báo ĐÃ LƯU, tuyệt đối không fit lại Prophet để thay thế snapshot."""
        from datetime import timedelta
        from src.services.forecasting.danh_gia_sai_so import DanhGiaSaiSo
        run = DuBaoRepository.lay_lich_su_theo_ma(db, ma_lich_su)
        if run is None:
            raise ValueError('Không tìm thấy lịch sử dự báo.')
        details = DuBaoRepository.lay_chi_tiet_da_luu(db, ma_lich_su)
        if not details:
            raise ValueError('Lần chạy chưa lưu chi tiết dự báo.')
        today = datetime.now(ZoneInfo('Asia/Ho_Chi_Minh')).date()
        current_monday = today - timedelta(days=today.weekday())
        by_product = {}
        for detail in details:
            by_product.setdefault(detail.ma_san_pham, []).append(detail)
        names = DuBaoRepository.lay_ten_san_pham(db)
        rows, metrics, warnings = [], [], []
        warnings.append('Chỉ đối chiếu tuần đã kết thúc. Chưa có metadata xác nhận nhập đủ dữ liệu, cần kiểm tra dữ liệu bán hàng trước khi kết luận.')
        for code, entries in by_product.items():
            raw = TieuThuRepository.get_nhu_cau_qua_khu(db, code, today)
            actual_by_monday = {}
            for r in raw:
                d = pd.Timestamp(r['ngay_ban']).date()
                monday = d - timedelta(days=d.weekday())
                actual_by_monday[monday] = actual_by_monday.get(monday, 0.0) + float(r['so_luong'])
            actual, prophet = [], []
            for item in sorted(entries, key=lambda x: x.tu_ngay):
                week = item.tu_ngay
                complete = week < current_monday
                # No sales rows != verified zero demand.
                a = actual_by_monday.get(week) if complete else None
                p = int(item.so_luong_du_bao)
                if a is not None:
                    actual.append(a)
                    prophet.append(p)
                rows.append(dict(ma_san_pham=code, ten_san_pham=names.get(code, code),
                    tu_ngay=week.isoformat(), den_ngay=item.den_ngay.isoformat(),
                    thuc_te=a, prophet=p,
                    sai_lech_prophet=p-a if a is not None else None,
                    trang_thai='DA_DOI_CHIEU' if a is not None else 'CHUA_DU_DU_LIEU'))
            if actual:
                score = DanhGiaSaiSo.tinh_tat_ca(actual, prophet)
                metrics.append(dict(ma_san_pham=code, ten_san_pham=names.get(code, code),
                    mo_hinh='PROPHET', so_diem_danh_gia=len(actual), **score))
        return dict(tu_ngay=min(d.tu_ngay for d in details).isoformat(),
            so_tuan=run.so_tuan_du_bao,
            ngay_ket_thuc_huan_luyen=run.ngay_ket_thuc_huan_luyen.isoformat(),
            chi_tiet=rows, chi_so=metrics, canh_bao=warnings,
            ghi_chu='Đối chiếu dự báo Prophet đã lưu với doanh số phát sinh sau đó. MAE/RMSE/WAPE/sMAPE chỉ tính trên các tuần có dữ liệu thực tế quan sát được.')
