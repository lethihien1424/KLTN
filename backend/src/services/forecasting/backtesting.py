
# import numpy as np
# import pandas as pd
# from src.services.forecasting.prophet_co_ban import ProphetCoBan
# from src.services.forecasting.danh_gia_sai_so import DanhGiaSaiSo

# class Backtesting:
#     MIN_TRAIN_WEEKS = 8

#     @staticmethod
#     def _validate(df, horizon, so_tuan_dem=1):
#         if not 1 <= horizon <= 8 or so_tuan_dem < 0:
#             raise ValueError('Kỳ kiểm thử phải từ 1 đến 8 tuần; tuần đệm không âm.')
#         data = df[['ds', 'y']].copy().sort_values('ds').reset_index(drop=True)
#         data['ds'] = pd.to_datetime(data['ds'])
#         data['y'] = pd.to_numeric(data['y'], errors='raise')
#         expected = pd.date_range(data['ds'].iloc[0], periods=len(data), freq='W-MON') if len(data) else []
#         if not len(data) or not data['ds'].equals(pd.Series(expected)) or not np.isfinite(data['y']).all() or (data['y'] < 0).any():
#             raise ValueError('Dữ liệu kiểm thử phải liên tục theo tuần, không âm.')
#         return data

#     @staticmethod
#     def _metrics(actual, predicted):
#         return DanhGiaSaiSo.tinh_tat_ca(actual, predicted)

#     @staticmethod
#     def chon_cau_hinh(df, holidays=None, horizon=1, so_tuan_dem=1, **kwargs):
#         # Cấu hình cố định, không chạy grid search lặp lại trong mỗi fold.
#         # Mùa vụ năm chỉ bật khi có ít nhất một năm quan sát.
#         dates = pd.to_datetime(df['ds'])
#         return dict(changepoint_prior_scale=0.05, seasonality_prior_scale=10.0,
#                     holidays_prior_scale=10.0, yearly_seasonality=bool(len(df)>=52 and (dates.max()-dates.min()).days>=364))

#     @staticmethod
#     def danh_gia_prophet(df, holidays, horizon, so_fold_toi_da=2, so_tuan_dem=1):
#         data = Backtesting._validate(df, horizon, so_tuan_dem)
#         actual, predicted, folds = [], [], []
#         origins = sorted(n for i in range(so_fold_toi_da) if (n := len(data)-horizon*(i+1)-so_tuan_dem)>=8)
#         for n in origins:
#             train = data.iloc[:n]
#             test = data.iloc[n+so_tuan_dem:n+so_tuan_dem+horizon]
#             if (train['y']>0).sum()<2:
#                 continue
#             config = Backtesting.chon_cau_hinh(train, holidays, horizon, so_tuan_dem)
#             model = ProphetCoBan.huan_luyen(train, holidays, config, co_khoang=False)
#             values = ProphetCoBan.du_bao_tai_ngay(model, test['ds'])['yhat'].to_numpy(dtype=float)
#             actual.extend(test['y'].tolist())
#             predicted.extend(np.maximum(values, 0).tolist())
#             folds.append(dict(fold=len(folds)+1, so_tuan_dem=so_tuan_dem, so_tuan_train=n,
#                 tu_ngay=test['ds'].iloc[0].date().isoformat(), den_ngay=(test['ds'].iloc[-1]+pd.Timedelta(days=6)).date().isoformat(), cau_hinh_prophet=config))
#         if not folds:
#             return [], []
#         metrics = Backtesting._metrics(actual, predicted)
#         return [dict(mo_hinh='PROPHET', horizon=horizon, so_fold=len(folds), so_diem_danh_gia=len(actual), chu_ky=None,
#                      **{k:round(v,4) if v is not None else None for k,v in metrics.items()})], folds

import numpy as np
import pandas as pd
from src.services.forecasting.prophet_co_ban import ProphetCoBan
from src.services.forecasting.danh_gia_sai_so import DanhGiaSaiSo

class Backtesting:
    MIN_TRAIN_WEEKS = 8

    @staticmethod
    def _validate(df, horizon, so_tuan_dem=1):
        if not 1 <= horizon <= 8 or so_tuan_dem < 0:
            raise ValueError('Kỳ kiểm thử phải từ 1 đến 8 tuần; tuần đệm không âm.')
        data = df[['ds', 'y']].copy().sort_values('ds').reset_index(drop=True)
        data['ds'] = pd.to_datetime(data['ds'])
        data['y'] = pd.to_numeric(data['y'], errors='raise')
        expected = pd.date_range(data['ds'].iloc[0], periods=len(data), freq='W-MON') if len(data) else []
        if not len(data) or not data['ds'].equals(pd.Series(expected)) or not np.isfinite(data['y']).all() or (data['y'] < 0).any():
            raise ValueError('Dữ liệu kiểm thử phải liên tục theo tuần, không âm.')
        return data

    @staticmethod
    def _metrics(actual, predicted):
        return DanhGiaSaiSo.tinh_tat_ca(actual, predicted)

    @staticmethod
    def chon_cau_hinh(df, holidays=None, horizon=1, so_tuan_dem=1, **kwargs):
        # Cấu hình cố định, không chạy grid search lặp lại trong mỗi fold.
        # Mùa vụ năm chỉ bật khi có ít nhất một năm quan sát.
        dates = pd.to_datetime(df['ds'])
        return dict(changepoint_prior_scale=0.05, seasonality_prior_scale=10.0,
                    holidays_prior_scale=10.0, yearly_seasonality=bool(len(df)>=52 and (dates.max()-dates.min()).days>=364))

    @staticmethod
    def danh_gia_prophet(df, holidays, horizon, so_fold_toi_da=2, so_tuan_dem=1):
        data = Backtesting._validate(df, horizon, so_tuan_dem)
        actual, predicted, folds = [], [], []
        origins = sorted(n for i in range(so_fold_toi_da) if (n := len(data)-horizon*(i+1)-so_tuan_dem)>=8)
        for n in origins:
            train = data.iloc[:n]
            test = data.iloc[n+so_tuan_dem:n+so_tuan_dem+horizon]
            if (train['y']>0).sum()<2:
                continue
            config = Backtesting.chon_cau_hinh(train, holidays, horizon, so_tuan_dem)
            model = ProphetCoBan.huan_luyen(train, holidays, config)
            values = ProphetCoBan.du_bao_tai_ngay(model, test['ds'])['yhat'].to_numpy(dtype=float)
            del model
            actual.extend(test['y'].tolist())
            predicted.extend(np.maximum(values, 0).tolist())
            folds.append(dict(fold=len(folds)+1, so_tuan_dem=so_tuan_dem, so_tuan_train=n,
                tu_ngay=test['ds'].iloc[0].date().isoformat(), den_ngay=(test['ds'].iloc[-1]+pd.Timedelta(days=6)).date().isoformat(), cau_hinh_prophet=config))
        if not folds:
            return [], []
        metrics = Backtesting._metrics(actual, predicted)
        return [dict(mo_hinh='PROPHET', horizon=horizon, so_fold=len(folds), so_diem_danh_gia=len(actual), chu_ky=None,
                     **{k:round(v,4) if v is not None else None for k,v in metrics.items()})], folds
