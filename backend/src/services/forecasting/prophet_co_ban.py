# # ### D:\KLTN_final1\KLTN\backend\src\services\forecasting\prophet_co_ban.py
# # import logging
# # import re
# # import unicodedata

# # import numpy as np
# # import pandas as pd
# # from prophet import Prophet

# # logging.getLogger("cmdstanpy").setLevel(logging.WARNING)
# # logging.getLogger("prophet").setLevel(logging.WARNING)

# # TEN_MUA_VU_NAM = "nam"


# # class ProphetCoBan:
# #     @staticmethod
# #     def ten_ngay_le_chuan(value: str) -> str:
# #         name = " ".join(unicodedata.normalize("NFC", str(value)).split())
# #         name = re.sub(r"\s*[-–(]?\s*(?:19|20)\d{2}\)?$", "", name).strip()
# #         # Lunar New Year names include the traditional year designation.
# #         if re.fullmatch(r"Tết Nguyên đán(?:\s+(?:Giáp|Ất|Bính|Đinh|Mậu|Kỷ|Canh|Tân|Nhâm|Quý)\s+(?:Tý|Tí|Sửu|Dần|Mão|Mẹo|Thìn|Tỵ|Tị|Ngọ|Mùi|Thân|Dậu|Tuất|Hợi))?", name, re.IGNORECASE):
# #             return "Tết Nguyên đán"
# #         return {"giáng sinh": "Giáng sinh", "tết trung thu": "Tết Trung thu", "tết dương lịch": "Tết Dương lịch"}.get(name.casefold(), name)

# #     @staticmethod
# #     def tao_mo_hinh(
# #         holidays: pd.DataFrame | None = None,
# #         cau_hinh: dict | None = None,
# #         co_khoang: bool = True,
# #     ) -> Prophet:
# #         config = cau_hinh or {}
# #         changepoint = float(config.get("changepoint_prior_scale", 0.05))
# #         seasonality = float(config.get("seasonality_prior_scale", 10.0))
# #         holiday_prior = float(config.get("holidays_prior_scale", 10.0))
# #         if not all(np.isfinite(x) and x > 0 for x in (
# #             changepoint, seasonality, holiday_prior
# #         )):
# #             raise ValueError("Các prior_scale phải là số hữu hạn và lớn hơn 0.")

# #         holiday_df = None
# #         if holidays is not None and not holidays.empty:
# #             holiday_df = holidays[["holiday", "ds"]].copy()
# #             holiday_df["ds"] = pd.to_datetime(holiday_df["ds"], errors="raise")
# #             if holiday_df["ds"].isna().any():
# #                 raise ValueError("Ngày lễ không hợp lệ.")
# #             if (holiday_df["ds"].dt.weekday != 0).any():
# #                 raise ValueError("Ngày lễ phải được quy về thứ Hai của tuần.")
# #             # Same recurring holiday must share one learned coefficient across years.
# #             holiday_df["holiday"] = holiday_df["holiday"].map(ProphetCoBan.ten_ngay_le_chuan)
# #             holiday_df = holiday_df.drop_duplicates().sort_values(["ds", "holiday"])

# #         model = Prophet(
# #             growth="linear",
# #             daily_seasonality=False,
# #             weekly_seasonality=False,
# #             yearly_seasonality=False,
# #             seasonality_mode="additive",
# #             changepoint_prior_scale=changepoint,
# #             seasonality_prior_scale=seasonality,
# #             holidays_prior_scale=holiday_prior,
# #             holidays=holiday_df,
# #             interval_width=0.80,
# #             uncertainty_samples=1000 if co_khoang else 0,
# #         )
# #         if bool(config.get("yearly_seasonality", False)):
# #             model.add_seasonality(
# #                 name=TEN_MUA_VU_NAM,
# #                 period=365.25,
# #                 fourier_order=5,
# #                 prior_scale=seasonality,
# #             )
# #         return model

# #     @staticmethod
# #     def huan_luyen(
# #         df: pd.DataFrame,
# #         holidays: pd.DataFrame | None = None,
# #         cau_hinh: dict | None = None,
# #         co_khoang: bool = True,
# #     ) -> Prophet:
# #         if not {"ds", "y"}.issubset(df.columns):
# #             raise ValueError("Dữ liệu Prophet phải có ds và y.")

# #         config = dict(cau_hinh or {})
# #         train = df[["ds", "y"]].copy()
# #         train["ds"] = pd.to_datetime(train["ds"], errors="raise")
# #         train["y"] = pd.to_numeric(train["y"], errors="raise")
# #         train = train.sort_values("ds").reset_index(drop=True)
# #         if train["ds"].isna().any() or train["ds"].duplicated().any():
# #             raise ValueError("Ngày huấn luyện không hợp lệ hoặc trùng.")
# #         if (train["ds"].dt.weekday != 0).any():
# #             raise ValueError("Ngày huấn luyện phải là thứ Hai của tuần.")
# #         if train["ds"].dt.tz is not None:
# #             raise ValueError("Ngày huấn luyện không được chứa múi giờ.")
# #         values = train["y"].to_numpy(dtype=float)
# #         if not np.isfinite(values).all() or (values < 0).any():
# #             raise ValueError("Số lượng bán phải là số hữu hạn không âm.")
# #         if len(train) < 8:
# #             raise ValueError("Cần tối thiểu 8 tuần dữ liệu để huấn luyện.")
# #         if int((values > 0).sum()) < 2:
# #             raise ValueError("Cần tối thiểu hai tuần có nhu cầu phát sinh.")

# #         # Giữ điều kiện mùa vụ năm của phiên bản hiện tại:
# #         # chỉ thử khi có đủ độ dài lịch sử, cấu hình quyết định bật/tắt.
# #         config["yearly_seasonality"] = (
# #             bool(config.get("yearly_seasonality", False))
# #             and len(train) >= 52
# #             and (train["ds"].max() - train["ds"].min()).days >= 364
# #         )
# #         model = ProphetCoBan.tao_mo_hinh(
# #             holidays=holidays,
# #             cau_hinh=config,
# #             co_khoang=co_khoang,
# #         )
# #         model.fit(train[["ds", "y"]])
# #         return model

# #     @staticmethod
# #     def co_mua_vu_nam(model: Prophet) -> bool:
# #         return TEN_MUA_VU_NAM in model.seasonalities

# #     @staticmethod
# #     def _tao_tuong_lai(model: Prophet, dates) -> pd.DataFrame:
# #         future = pd.DataFrame({"ds": pd.to_datetime(list(dates), errors="raise")})
# #         if future["ds"].isna().any() or future["ds"].duplicated().any():
# #             raise ValueError("Ngày dự báo không hợp lệ hoặc trùng.")
# #         if (future["ds"].dt.weekday != 0).any():
# #             raise ValueError("Ngày dự báo phải là thứ Hai của tuần.")
# #         return future

# #     @staticmethod
# #     def du_bao_tai_ngay(model: Prophet, ngay) -> pd.DataFrame:
# #         dates = list(ngay)
# #         if not dates:
# #             return pd.DataFrame()
# #         future = ProphetCoBan._tao_tuong_lai(model, dates)
# #         return model.predict(future).reset_index(drop=True)

# #     @staticmethod
# #     def du_bao(
# #         model: Prophet,
# #         ngay_bat_dau_du_bao,
# #         so_tuan_du_bao: int,
# #     ) -> pd.DataFrame:
# #         if (
# #             isinstance(so_tuan_du_bao, bool)
# #             or not isinstance(so_tuan_du_bao, int)
# #             or not 1 <= so_tuan_du_bao <= 52
# #         ):
# #             raise ValueError("Số tuần dự báo phải là số nguyên từ 1 đến 52.")

# #         start = pd.Timestamp(ngay_bat_dau_du_bao).normalize()
# #         if pd.isna(start) or start.weekday() != 0:
# #             raise ValueError("Ngày bắt đầu dự báo phải là thứ Hai.")
# #         dates = pd.date_range(start=start, periods=so_tuan_du_bao, freq="W-MON")
# #         result = ProphetCoBan.du_bao_tai_ngay(model, dates)
# #         for col in ("yhat", "yhat_lower", "yhat_upper"):
# #             if col not in result.columns:
# #                 raise ValueError(f"Prophet không trả về cột {col}.")
# #             if not np.isfinite(result[col].to_numpy(dtype=float)).all():
# #                 raise ValueError(f"Kết quả Prophet tại cột {col} không hợp lệ.")
# #         return result

# #     @staticmethod
# #     def thanh_phan(row) -> dict[str, float]:
# #         def get(name: str) -> float:
# #             value = row.get(name, 0.0)
# #             return 0.0 if pd.isna(value) else float(value)

# #         return {
# #             "xu_huong": get("trend"),
# #             "ngay_le": get("holidays"),
# #             "mua_vu_nam": get(TEN_MUA_VU_NAM),
# #         }

# #     @staticmethod
# #     def du_bao_co_giai_thich(model: Prophet, start, horizon: int):
# #         """Use Prophet's own fitted parameters, features and predictive samples.

# #         This is a reporting adapter, not a new forecasting algorithm.
# #         The same predictive samples are used for bounds and their explanation.
# #         """
# #         if model.growth != 'linear' or model.seasonality_mode != 'additive':
# #             raise ValueError('Giải thích hiện hỗ trợ Prophet tuyến tính, mô hình cộng.')
# #         if not 1 <= horizon <= 52:
# #             raise ValueError('Số tuần dự báo phải từ 1 đến 52.')
# #         future = ProphetCoBan._tao_tuong_lai(model, pd.date_range(start=start, periods=horizon, freq='W-MON'))
# #         sample_setting = model.uncertainty_samples
# #         # Avoid generating a second, different set of random intervals.
# #         model.uncertainty_samples = 0
# #         try:
# #             forecast = model.predict(future).reset_index(drop=True)
# #         finally:
# #             model.uncertainty_samples = sample_setting
# #         draws = model.predictive_samples(future)
# #         samples = draws['yhat']
# #         trend_samples = draws['trend']
# #         if trend_samples.shape != samples.shape or not np.isfinite(trend_samples).all():
# #             raise ValueError('Mẫu xu hướng Prophet không hợp lệ.')
# #         if not np.isfinite(samples).all() or samples.shape[1] == 0:
# #             raise ValueError('Mẫu mô phỏng Prophet không hợp lệ.')
# #         lower_p = 50 * (1 - model.interval_width)
# #         upper_p = 100 - lower_p
# #         forecast['yhat_lower'] = np.percentile(samples, lower_p, axis=1)
# #         forecast['yhat_upper'] = np.percentile(samples, upper_p, axis=1)

# #         prepared = model.setup_dataframe(future.copy())
# #         features, _, masks, _ = model.make_all_seasonality_features(prepared)
# #         beta = np.mean(model.params['beta'], axis=0) * float(model.y_scale)
# #         k = float(np.mean(model.params['k']))
# #         m = float(np.mean(model.params['m']))
# #         delta = np.mean(model.params['delta'], axis=0)
# #         cps = np.asarray(model.changepoints_t, dtype=float)
# #         gamma = -cps * delta
# #         # Actual fitted trend at historical Mondays; no uncertainty simulation needed.
# #         historical = model.setup_dataframe(model.history[["ds"]].copy())
# #         hist_trend = model.predict_trend(historical)
# #         # Use Prophet's seasonal component calculation, not a hand-made curve.
# #         chart_dates = pd.date_range(start=future["ds"].min() - pd.Timedelta(weeks=26), periods=horizon + 52, freq="W-MON")
# #         chart_frame = model.setup_dataframe(pd.DataFrame({"ds": chart_dates}))
# #         chart_season = model.predict_seasonal_components(chart_frame)
# #         chart_values = np.zeros(len(chart_frame))
# #         for name in model.seasonalities:
# #             chart_values += chart_season[name].to_numpy(dtype=float)
# #         # Holiday examples from historical fitted values, not counterfactual observations.
# #         historical_components = model.predict_seasonal_components(historical)
# #         historical_y = model.history["y"].to_numpy(dtype=float)
# #         historical_baseline = hist_trend.copy()
# #         for name in model.seasonalities:
# #             historical_baseline += historical_components[name].to_numpy(dtype=float)
# #         hist_features, _, hist_masks, _ = model.make_all_seasonality_features(historical)
# #         # Compare the same fitted trend at consecutive Mondays, including the
# #         # first forecast week (whose preceding Monday may not be in training).
# #         previous_frame = model.setup_dataframe(pd.DataFrame({
# #             "ds": future["ds"] - pd.Timedelta(weeks=1)
# #         }))
# #         previous_trend = model.predict_trend(previous_frame)
# #         historical_holiday = historical_components.get("holidays", pd.Series(0.0, index=historical.index)).to_numpy(dtype=float)
# #         # Actual observation-noise scale learned by Prophet, converted to packages.
# #         sigma_g = float(np.mean(model.params["sigma_obs"])) * float(model.y_scale)
# #         explanations = []
# #         for i, row in forecast.iterrows():
# #             t = float(prepared.iloc[i]['t'])
# #             active = cps <= t
# #             floor = float(prepared.iloc[i]['floor'])
# #             changes = [dict(date=pd.Timestamp(d).date().isoformat(), s=float(cps[j]),
# #                             delta=float(delta[j]), gamma=float(gamma[j]), active=bool(active[j]))
# #                        for j, d in enumerate(model.changepoints)]
# #             # Prophet produces sin then cos columns for each Fourier harmonic.
# #             seasonal = []
# #             for name, settings in model.seasonalities.items():
# #                 indices = np.flatnonzero(masks[name].to_numpy())
# #                 terms = []
# #                 for j in range(0, len(indices), 2):
# #                     si, ci = indices[j:j+2]
# #                     sv, cv = float(features.iloc[i, si]), float(features.iloc[i, ci])
# #                     terms.append(dict(n=j//2+1, sin=sv, cos=cv,
# #                                       b_sin=float(beta[si]), a_cos=float(beta[ci]),
# #                                       contribution=float(beta[si]*sv+beta[ci]*cv)))
# #                 seasonal.append(dict(name=name, period=float(settings['period']),
# #                                      order=int(settings['fourier_order']), value=float(row[name]), terms=terms))
# #             holiday_terms = []
# #             if 'holidays' in masks.columns:
# #                 for j in np.flatnonzero(masks['holidays'].to_numpy()):
# #                     name, _, offset = str(features.columns[j]).partition('_delim_')
# #                     indicator = float(features.iloc[i,j])
# #                     column = features.columns[j]
# #                     observed = []
# #                     if column in hist_features.columns:
# #                         for idx in np.flatnonzero(hist_features[column].to_numpy() != 0):
# #                             observed.append(dict(date=pd.Timestamp(historical.iloc[idx]["ds"]).date().isoformat(),
# #                                 actual=float(historical_y[idx]), baseline=float(historical_baseline[idx]),
# #                                 difference=float(historical_y[idx]-historical_baseline[idx]),
# #                                 holiday_total=float(historical_holiday[idx]),
# #                                 fitted=float(historical_baseline[idx]+historical_holiday[idx]),
# #                                 residual=float(historical_y[idx]-historical_baseline[idx]-historical_holiday[idx])))
# #                     holiday_terms.append(dict(name=name, offset=offset, coefficient=float(beta[j]),
# #                                               indicator=indicator, contribution=float(beta[j]*indicator), observations=observed))
# #             sample_order = np.argsort(samples[i], kind="stable")
# #             ordered = samples[i, sample_order]
# #             quantiles = []
# #             for p, bound in [(lower_p, row['yhat_lower']), (upper_p, row['yhat_upper'])]:
# #                 pos = (len(ordered)-1)*p/100
# #                 left, right = int(np.floor(pos)), int(np.ceil(pos))
# #                 quantiles.append(dict(percent=float(p), position=float(pos+1), left_rank=left+1,
# #                                       right_rank=right+1, left_value=float(ordered[left]),
# #                                       right_value=float(ordered[right]), fraction=float(pos-left), value=float(bound)))
# #             raw = float(row['yhat'])
# #             trend = float(row['trend'])
# #             season = sum(x['value'] for x in seasonal)
# #             holiday = float(row.get('holidays', 0))
# #             if not np.isclose(raw, trend+season+holiday, rtol=1e-8, atol=1e-6):
# #                 raise ValueError('Có thành phần dự báo chưa được hỗ trợ giải thích.')
# #             if not np.isclose(trend, ((k+float(delta[active].sum()))*t+m+float(gamma[active].sum()))*model.y_scale+floor, rtol=1e-8, atol=1e-6):
# #                 raise ValueError('Không đối chiếu được thành phần xu hướng.')
# #             if any(not np.isclose(x['value'], sum(z['contribution'] for z in x['terms']), rtol=1e-8, atol=1e-6) for x in seasonal):
# #                 raise ValueError('Không đối chiếu được thành phần mùa vụ.')
# #             if not np.isclose(holiday, sum(z['contribution'] for z in holiday_terms), rtol=1e-8, atol=1e-6):
# #                 raise ValueError('Không đối chiếu được thành phần ngày lễ.')
# #             explanations.append(dict(raw=raw, trend=trend, season=season, holiday=holiday,
# #                 trend_detail=dict(k=k,m=m,t=t, start=pd.Timestamp(model.start).date().isoformat(),
# #                     time_scale_days=float(model.t_scale / pd.Timedelta(days=1)), y_scale=float(model.y_scale), floor=floor,
# #                     k_effective=k+float(delta[active].sum()), m_effective=m+float(gamma[active].sum()), changes=changes),
# #                 seasonal=seasonal, holidays=holiday_terms,
# #                 explanation_version=3,
# #                 previous_trend=dict(date=pd.Timestamp(previous_frame.iloc[i]["ds"]).date().isoformat(),
# #                     value=float(previous_trend[i]), change=trend-float(previous_trend[i])),
# #                 trend_chart=[dict(date=pd.Timestamp(historical.iloc[j]["ds"]).date().isoformat(),
# #                     actual=float(historical_y[j]), value=float(hist_trend[j])) for j in range(max(0,len(historical)-12),len(historical))]
# #                     + [dict(date=pd.Timestamp(r["ds"]).date().isoformat(), value=float(r["trend"])) for _,r in forecast.iloc[:i+1].iterrows()],
# #                 season_chart=[dict(date=pd.Timestamp(chart_frame.iloc[j]["ds"]).date().isoformat(), value=float(chart_values[j])) for j in range(i,i+53)],
# #                 interval=dict(width=float(model.interval_width), count=len(ordered), quantiles=quantiles,
# #                               sigma_g=sigma_g,
# #                               # Store a compact, truthful excerpt of the SAME sorted samples.
# #                               sample_excerpt=[dict(rank=j+1, value=float(ordered[j]),
# #                                   simulated_trend=float(trend_samples[i, sample_order[j]]),
# #                                   noise=float(ordered[j]-trend_samples[i, sample_order[j]]-season-holiday)) for j in sorted(set(
# #                                   [0, len(ordered)//2, len(ordered)-1] + [r-1 for q in quantiles for r in (q['left_rank'],q['right_rank'])]
# #                               ))],
# #                               sample_min=float(ordered[0]), sample_max=float(ordered[-1]))))
# #         return forecast, explanations

# import logging
# import re
# import unicodedata

# import numpy as np
# import pandas as pd
# from prophet import Prophet

# logging.getLogger("cmdstanpy").setLevel(logging.WARNING)
# logging.getLogger("prophet").setLevel(logging.WARNING)

# TEN_MUA_VU_NAM = "nam"


# class ProphetCoBan:
#     @staticmethod
#     def ten_ngay_le_chuan(value: str) -> str:
#         name = " ".join(unicodedata.normalize("NFC", str(value)).split())
#         name = re.sub(r"\s*[-–(]?\s*(?:19|20)\d{2}\)?$", "", name).strip()
#         # Lunar New Year names include the traditional year designation.
#         if re.fullmatch(r"Tết Nguyên đán(?:\s+(?:Giáp|Ất|Bính|Đinh|Mậu|Kỷ|Canh|Tân|Nhâm|Quý)\s+(?:Tý|Tí|Sửu|Dần|Mão|Mẹo|Thìn|Tỵ|Tị|Ngọ|Mùi|Thân|Dậu|Tuất|Hợi))?", name, re.IGNORECASE):
#             return "Tết Nguyên đán"
#         return {"giáng sinh": "Giáng sinh", "tết trung thu": "Tết Trung thu", "tết dương lịch": "Tết Dương lịch"}.get(name.casefold(), name)

#     @staticmethod
#     def tao_mo_hinh(
#         holidays: pd.DataFrame | None = None,
#         cau_hinh: dict | None = None,
#     ) -> Prophet:
#         config = cau_hinh or {}
#         changepoint = float(config.get("changepoint_prior_scale", 0.05))
#         seasonality = float(config.get("seasonality_prior_scale", 10.0))
#         holiday_prior = float(config.get("holidays_prior_scale", 10.0))
#         if not all(np.isfinite(x) and x > 0 for x in (
#             changepoint, seasonality, holiday_prior
#         )):
#             raise ValueError("Các prior_scale phải là số hữu hạn và lớn hơn 0.")

#         holiday_df = None
#         if holidays is not None and not holidays.empty:
#             holiday_df = holidays[["holiday", "ds"]].copy()
#             holiday_df["ds"] = pd.to_datetime(holiday_df["ds"], errors="raise")
#             if holiday_df["ds"].isna().any():
#                 raise ValueError("Ngày lễ không hợp lệ.")
#             if (holiday_df["ds"].dt.weekday != 0).any():
#                 raise ValueError("Ngày lễ phải được quy về thứ Hai của tuần.")
#             # Same recurring holiday must share one learned coefficient across years.
#             holiday_df["holiday"] = holiday_df["holiday"].map(ProphetCoBan.ten_ngay_le_chuan)
#             holiday_df = holiday_df.drop_duplicates().sort_values(["ds", "holiday"])

#         model = Prophet(
#             growth="linear",
#             daily_seasonality=False,
#             weekly_seasonality=False,
#             yearly_seasonality=False,
#             seasonality_mode="additive",
#             changepoint_prior_scale=changepoint,
#             seasonality_prior_scale=seasonality,
#             holidays_prior_scale=holiday_prior,
#             holidays=holiday_df,
#             uncertainty_samples=0,
#         )
#         if bool(config.get("yearly_seasonality", False)):
#             model.add_seasonality(
#                 name=TEN_MUA_VU_NAM,
#                 period=365.25,
#                 fourier_order=5,
#                 prior_scale=seasonality,
#             )
#         return model

#     @staticmethod
#     def huan_luyen(
#         df: pd.DataFrame,
#         holidays: pd.DataFrame | None = None,
#         cau_hinh: dict | None = None,
#     ) -> Prophet:
#         if not {"ds", "y"}.issubset(df.columns):
#             raise ValueError("Dữ liệu Prophet phải có ds và y.")

#         config = dict(cau_hinh or {})
#         train = df[["ds", "y"]].copy()
#         train["ds"] = pd.to_datetime(train["ds"], errors="raise")
#         train["y"] = pd.to_numeric(train["y"], errors="raise")
#         train = train.sort_values("ds").reset_index(drop=True)
#         if train["ds"].isna().any() or train["ds"].duplicated().any():
#             raise ValueError("Ngày huấn luyện không hợp lệ hoặc trùng.")
#         if (train["ds"].dt.weekday != 0).any():
#             raise ValueError("Ngày huấn luyện phải là thứ Hai của tuần.")
#         if train["ds"].dt.tz is not None:
#             raise ValueError("Ngày huấn luyện không được chứa múi giờ.")
#         values = train["y"].to_numpy(dtype=float)
#         if not np.isfinite(values).all() or (values < 0).any():
#             raise ValueError("Số lượng bán phải là số hữu hạn không âm.")
#         if len(train) < 8:
#             raise ValueError("Cần tối thiểu 8 tuần dữ liệu để huấn luyện.")
#         if int((values > 0).sum()) < 2:
#             raise ValueError("Cần tối thiểu hai tuần có nhu cầu phát sinh.")

#         # Giữ điều kiện mùa vụ năm của phiên bản hiện tại:
#         # chỉ thử khi có đủ độ dài lịch sử, cấu hình quyết định bật/tắt.
#         config["yearly_seasonality"] = (
#             bool(config.get("yearly_seasonality", False))
#             and len(train) >= 52
#             and (train["ds"].max() - train["ds"].min()).days >= 364
#         )
#         model = ProphetCoBan.tao_mo_hinh(
#             holidays=holidays,
#             cau_hinh=config,
#         )
#         model.fit(train[["ds", "y"]])
#         return model

#     @staticmethod
#     def co_mua_vu_nam(model: Prophet) -> bool:
#         return TEN_MUA_VU_NAM in model.seasonalities

#     @staticmethod
#     def _tao_tuong_lai(model: Prophet, dates) -> pd.DataFrame:
#         future = pd.DataFrame({"ds": pd.to_datetime(list(dates), errors="raise")})
#         if future["ds"].isna().any() or future["ds"].duplicated().any():
#             raise ValueError("Ngày dự báo không hợp lệ hoặc trùng.")
#         if (future["ds"].dt.weekday != 0).any():
#             raise ValueError("Ngày dự báo phải là thứ Hai của tuần.")
#         return future

#     @staticmethod
#     def du_bao_tai_ngay(model: Prophet, ngay) -> pd.DataFrame:
#         dates = list(ngay)
#         if not dates:
#             return pd.DataFrame()
#         future = ProphetCoBan._tao_tuong_lai(model, dates)
#         return model.predict(future).reset_index(drop=True)

#     @staticmethod
#     def du_bao(
#         model: Prophet,
#         ngay_bat_dau_du_bao,
#         so_tuan_du_bao: int,
#     ) -> pd.DataFrame:
#         if (
#             isinstance(so_tuan_du_bao, bool)
#             or not isinstance(so_tuan_du_bao, int)
#             or not 1 <= so_tuan_du_bao <= 52
#         ):
#             raise ValueError("Số tuần dự báo phải là số nguyên từ 1 đến 52.")

#         start = pd.Timestamp(ngay_bat_dau_du_bao).normalize()
#         if pd.isna(start) or start.weekday() != 0:
#             raise ValueError("Ngày bắt đầu dự báo phải là thứ Hai.")
#         dates = pd.date_range(start=start, periods=so_tuan_du_bao, freq="W-MON")
#         result = ProphetCoBan.du_bao_tai_ngay(model, dates)
#         if "yhat" not in result or not np.isfinite(result["yhat"].to_numpy(dtype=float)).all():
#             raise ValueError("Kết quả dự báo Prophet không hợp lệ.")
#         return result

#     @staticmethod
#     def thanh_phan(row) -> dict[str, float]:
#         def get(name: str) -> float:
#             value = row.get(name, 0.0)
#             return 0.0 if pd.isna(value) else float(value)

#         return {
#             "xu_huong": get("trend"),
#             "ngay_le": get("holidays"),
#             "mua_vu_nam": get(TEN_MUA_VU_NAM),
#         }

#     @staticmethod
#     def du_bao_co_giai_thich(model: Prophet, start, horizon: int):
#         """Diễn giải dự báo điểm bằng các thành phần đã học của Prophet."""
#         if model.growth != 'linear' or model.seasonality_mode != 'additive':
#             raise ValueError('Giải thích hiện hỗ trợ Prophet tuyến tính, mô hình cộng.')
#         forecast = ProphetCoBan.du_bao(model, start, horizon)
#         future = forecast[["ds"]].copy()

#         prepared = model.setup_dataframe(future.copy())
#         features, _, masks, _ = model.make_all_seasonality_features(prepared)
#         beta = np.mean(model.params['beta'], axis=0) * float(model.y_scale)
#         k = float(np.mean(model.params['k']))
#         m = float(np.mean(model.params['m']))
#         delta = np.mean(model.params['delta'], axis=0)
#         cps = np.asarray(model.changepoints_t, dtype=float)
#         gamma = -cps * delta
#         # Actual fitted trend at historical Mondays; no uncertainty simulation needed.
#         historical = model.setup_dataframe(model.history[["ds"]].copy())
#         hist_trend = model.predict_trend(historical)
#         # Use Prophet's seasonal component calculation, not a hand-made curve.
#         chart_dates = pd.date_range(start=future["ds"].min() - pd.Timedelta(weeks=26), periods=horizon + 52, freq="W-MON")
#         chart_frame = model.setup_dataframe(pd.DataFrame({"ds": chart_dates}))
#         chart_season = model.predict_seasonal_components(chart_frame)
#         chart_values = np.zeros(len(chart_frame))
#         for name in model.seasonalities:
#             chart_values += chart_season[name].to_numpy(dtype=float)
#         # Holiday examples from historical fitted values, not counterfactual observations.
#         historical_components = model.predict_seasonal_components(historical)
#         historical_y = model.history["y"].to_numpy(dtype=float)
#         historical_baseline = hist_trend.copy()
#         for name in model.seasonalities:
#             historical_baseline += historical_components[name].to_numpy(dtype=float)
#         hist_features, _, _, _ = model.make_all_seasonality_features(historical)
#         # Compare the same fitted trend at consecutive Mondays, including the
#         # first forecast week (whose preceding Monday may not be in training).
#         previous_frame = model.setup_dataframe(pd.DataFrame({
#             "ds": future["ds"] - pd.Timedelta(weeks=1)
#         }))
#         previous_trend = model.predict_trend(previous_frame)
#         historical_holiday = historical_components.get("holidays", pd.Series(0.0, index=historical.index)).to_numpy(dtype=float)
#         explanations = []
#         for i, row in forecast.iterrows():
#             t = float(prepared.iloc[i]['t'])
#             active = cps <= t
#             floor = float(prepared.iloc[i]['floor'])
#             changes = [dict(date=pd.Timestamp(d).date().isoformat(), s=float(cps[j]),
#                             delta=float(delta[j]), gamma=float(gamma[j]), active=bool(active[j]))
#                        for j, d in enumerate(model.changepoints)]
#             # Prophet produces sin then cos columns for each Fourier harmonic.
#             seasonal = []
#             for name, settings in model.seasonalities.items():
#                 indices = np.flatnonzero(masks[name].to_numpy())
#                 terms = []
#                 for j in range(0, len(indices), 2):
#                     si, ci = indices[j:j+2]
#                     sv, cv = float(features.iloc[i, si]), float(features.iloc[i, ci])
#                     terms.append(dict(n=j//2+1, sin=sv, cos=cv,
#                                       b_sin=float(beta[si]), a_cos=float(beta[ci]),
#                                       contribution=float(beta[si]*sv+beta[ci]*cv)))
#                 seasonal.append(dict(name=name, period=float(settings['period']),
#                                      order=int(settings['fourier_order']), value=float(row[name]), terms=terms))
#             holiday_terms = []
#             if 'holidays' in masks.columns:
#                 for j in np.flatnonzero(masks['holidays'].to_numpy()):
#                     name, _, offset = str(features.columns[j]).partition('_delim_')
#                     indicator = float(features.iloc[i,j])
#                     column = features.columns[j]
#                     observed = []
#                     if column in hist_features.columns:
#                         for idx in np.flatnonzero(hist_features[column].to_numpy() != 0):
#                             observed.append(dict(date=pd.Timestamp(historical.iloc[idx]["ds"]).date().isoformat(),
#                                 actual=float(historical_y[idx]), baseline=float(historical_baseline[idx]),
#                                 difference=float(historical_y[idx]-historical_baseline[idx]),
#                                 holiday_total=float(historical_holiday[idx]),
#                                 fitted=float(historical_baseline[idx]+historical_holiday[idx]),
#                                 residual=float(historical_y[idx]-historical_baseline[idx]-historical_holiday[idx])))
#                     holiday_terms.append(dict(name=name, offset=offset, coefficient=float(beta[j]),
#                                               indicator=indicator, contribution=float(beta[j]*indicator), observations=observed))
#             raw = float(row['yhat'])
#             trend = float(row['trend'])
#             season = sum(x['value'] for x in seasonal)
#             holiday = float(row.get('holidays', 0))
#             if not np.isclose(raw, trend+season+holiday, rtol=1e-8, atol=1e-6):
#                 raise ValueError('Có thành phần dự báo chưa được hỗ trợ giải thích.')
#             if not np.isclose(trend, ((k+float(delta[active].sum()))*t+m+float(gamma[active].sum()))*model.y_scale+floor, rtol=1e-8, atol=1e-6):
#                 raise ValueError('Không đối chiếu được thành phần xu hướng.')
#             if any(not np.isclose(x['value'], sum(z['contribution'] for z in x['terms']), rtol=1e-8, atol=1e-6) for x in seasonal):
#                 raise ValueError('Không đối chiếu được thành phần mùa vụ.')
#             if not np.isclose(holiday, sum(z['contribution'] for z in holiday_terms), rtol=1e-8, atol=1e-6):
#                 raise ValueError('Không đối chiếu được thành phần ngày lễ.')
#             explanations.append(dict(raw=raw, trend=trend, season=season, holiday=holiday,
#                 trend_detail=dict(k=k,m=m,t=t, start=pd.Timestamp(model.start).date().isoformat(),
#                     time_scale_days=float(model.t_scale / pd.Timedelta(days=1)), y_scale=float(model.y_scale), floor=floor,
#                     k_effective=k+float(delta[active].sum()), m_effective=m+float(gamma[active].sum()), changes=changes),
#                 seasonal=seasonal, holidays=holiday_terms,
#                 explanation_version=3,
#                 previous_trend=dict(date=pd.Timestamp(previous_frame.iloc[i]["ds"]).date().isoformat(),
#                     value=float(previous_trend[i]), change=trend-float(previous_trend[i])),
#                 trend_chart=[dict(date=pd.Timestamp(historical.iloc[j]["ds"]).date().isoformat(),
#                     actual=float(historical_y[j]), value=float(hist_trend[j])) for j in range(max(0,len(historical)-12),len(historical))]
#                     + [dict(date=pd.Timestamp(r["ds"]).date().isoformat(), value=float(r["trend"])) for _,r in forecast.iloc[:i+1].iterrows()],
#                 season_chart=[dict(date=pd.Timestamp(chart_frame.iloc[j]["ds"]).date().isoformat(), value=float(chart_values[j])) for j in range(i,i+53)]))
#         return forecast, explanations

import logging
import inspect
from src.services.forecasting.optimizer_trace import build_optimizer_trace
import re
import unicodedata

import numpy as np
import pandas as pd
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from prophet import Prophet
from src.services.forecasting.ky_du_bao import MAX_TUAN_GOC

logging.getLogger("cmdstanpy").setLevel(logging.WARNING)
logging.getLogger("prophet").setLevel(logging.WARNING)

TEN_MUA_VU_NAM = "nam"


class ProphetCoBan:
    @staticmethod
    def ten_ngay_le_chuan(value: str) -> str:
        name = " ".join(unicodedata.normalize("NFC", str(value)).split())
        name = re.sub(r"\s*[-–(]?\s*(?:19|20)\d{2}\)?$", "", name).strip()
        # Lunar New Year names include the traditional year designation.
        if re.fullmatch(r"Tết Nguyên đán(?:\s+(?:Giáp|Ất|Bính|Đinh|Mậu|Kỷ|Canh|Tân|Nhâm|Quý)\s+(?:Tý|Tí|Sửu|Dần|Mão|Mẹo|Thìn|Tỵ|Tị|Ngọ|Mùi|Thân|Dậu|Tuất|Hợi))?", name, re.IGNORECASE):
            return "Tết Nguyên đán"
        return {"giáng sinh": "Giáng sinh", "tết trung thu": "Tết Trung thu", "tết dương lịch": "Tết Dương lịch"}.get(name.casefold(), name)

    @staticmethod
    def tao_mo_hinh(
        holidays: pd.DataFrame | None = None,
        cau_hinh: dict | None = None,
    ) -> "Prophet":
        # Loading the API/catalog/history must not load Stan and plotting modules.
        from prophet import Prophet
        config = cau_hinh or {}
        changepoint = float(config.get("changepoint_prior_scale", 0.05))
        seasonality = float(config.get("seasonality_prior_scale", 10.0))
        holiday_prior = float(config.get("holidays_prior_scale", 10.0))
        if not all(np.isfinite(x) and x > 0 for x in (
            changepoint, seasonality, holiday_prior
        )):
            raise ValueError("Các prior_scale phải là số hữu hạn và lớn hơn 0.")

        holiday_df = None
        if holidays is not None and not holidays.empty:
            holiday_df = holidays[["holiday", "ds"]].copy()
            holiday_df["ds"] = pd.to_datetime(holiday_df["ds"], errors="raise")
            if holiday_df["ds"].isna().any():
                raise ValueError("Ngày lễ không hợp lệ.")
            if (holiday_df["ds"].dt.weekday != 0).any():
                raise ValueError("Ngày lễ phải được quy về thứ Hai của tuần.")
            # Same recurring holiday must share one learned coefficient across years.
            holiday_df["holiday"] = holiday_df["holiday"].map(ProphetCoBan.ten_ngay_le_chuan)
            holiday_df = holiday_df.drop_duplicates().sort_values(["ds", "holiday"])

        model = Prophet(
            growth="linear",
            daily_seasonality=False,
            weekly_seasonality=False,
            yearly_seasonality=False,
            seasonality_mode="additive",
            changepoint_prior_scale=changepoint,
            seasonality_prior_scale=seasonality,
            holidays_prior_scale=holiday_prior,
            holidays=holiday_df,
            uncertainty_samples=0,
        )
        if bool(config.get("yearly_seasonality", False)):
            model.add_seasonality(
                name=TEN_MUA_VU_NAM,
                period=365.25,
                fourier_order=5,
                prior_scale=seasonality,
            )
        return model

    @staticmethod
    def huan_luyen(
        df: pd.DataFrame,
        holidays: pd.DataFrame | None = None,
        cau_hinh: dict | None = None,
        *,
        luu_toi_uu: bool = False,
    ) -> "Prophet":
        if not {"ds", "y"}.issubset(df.columns):
            raise ValueError("Dữ liệu Prophet phải có ds và y.")

        config = dict(cau_hinh or {})
        train = df[["ds", "y"]].copy()
        train["ds"] = pd.to_datetime(train["ds"], errors="raise")
        train["y"] = pd.to_numeric(train["y"], errors="raise")
        train = train.sort_values("ds").reset_index(drop=True)
        if train["ds"].isna().any() or train["ds"].duplicated().any():
            raise ValueError("Ngày huấn luyện không hợp lệ hoặc trùng.")
        if (train["ds"].dt.weekday != 0).any():
            raise ValueError("Ngày huấn luyện phải là thứ Hai của tuần.")
        if train["ds"].dt.tz is not None:
            raise ValueError("Ngày huấn luyện không được chứa múi giờ.")
        values = train["y"].to_numpy(dtype=float)
        if not np.isfinite(values).all() or (values < 0).any():
            raise ValueError("Số lượng bán phải là số hữu hạn không âm.")
        if len(train) < 8:
            raise ValueError("Cần tối thiểu 8 tuần dữ liệu để huấn luyện.")
        if int((values > 0).sum()) < 2:
            raise ValueError("Cần tối thiểu hai tuần có nhu cầu phát sinh.")

        # Giữ điều kiện mùa vụ năm của phiên bản hiện tại:
        # chỉ thử khi có đủ độ dài lịch sử, cấu hình quyết định bật/tắt.
        config["yearly_seasonality"] = (
            bool(config.get("yearly_seasonality", False))
            and len(train) >= 52
            and (train["ds"].max() - train["ds"].min()).days >= 364
        )
        model = ProphetCoBan.tao_mo_hinh(
            holidays=holidays,
            cau_hinh=config,
        )
        # Only request additional output; do not change seed, algorithm, priors,
        # tolerance, precision or the initialization of the official fit.
        options = {}
        if luu_toi_uu and model.mcmc_samples == 0:
            try:
                parameters = inspect.signature(model.stan_backend.model.optimize).parameters
                if 'save_iterations' in parameters:
                    options['save_iterations'] = True
                    if 'refresh' in parameters:
                        options['refresh'] = 1
            except (AttributeError, TypeError, ValueError):
                pass
        model.fit(train[["ds", "y"]], **options)
        return model

    @staticmethod
    def co_mua_vu_nam(model: "Prophet") -> bool:
        return TEN_MUA_VU_NAM in model.seasonalities

    @staticmethod
    def _tao_tuong_lai(model: "Prophet", dates) -> pd.DataFrame:
        future = pd.DataFrame({"ds": pd.to_datetime(list(dates), errors="raise")})
        if future["ds"].isna().any() or future["ds"].duplicated().any():
            raise ValueError("Ngày dự báo không hợp lệ hoặc trùng.")
        if (future["ds"].dt.weekday != 0).any():
            raise ValueError("Ngày dự báo phải là thứ Hai của tuần.")
        return future

    @staticmethod
    def du_bao_tai_ngay(model: "Prophet", ngay) -> pd.DataFrame:
        dates = list(ngay)
        if not dates:
            return pd.DataFrame()
        future = ProphetCoBan._tao_tuong_lai(model, dates)
        return model.predict(future).reset_index(drop=True)

    @staticmethod
    def du_bao(
        model: "Prophet",
        ngay_bat_dau_du_bao,
        so_tuan_du_bao: int,
    ) -> pd.DataFrame:
        if (
            isinstance(so_tuan_du_bao, bool)
            or not isinstance(so_tuan_du_bao, int)
            or not 1 <= so_tuan_du_bao <= MAX_TUAN_GOC
        ):
            raise ValueError("Số tuần gốc dự báo phải là số nguyên từ 1 đến 54.")

        start = pd.Timestamp(ngay_bat_dau_du_bao).normalize()
        if pd.isna(start) or start.weekday() != 0:
            raise ValueError("Ngày bắt đầu dự báo phải là thứ Hai.")
        dates = pd.date_range(start=start, periods=so_tuan_du_bao, freq="W-MON")
        result = ProphetCoBan.du_bao_tai_ngay(model, dates)
        if "yhat" not in result or not np.isfinite(result["yhat"].to_numpy(dtype=float)).all():
            raise ValueError("Kết quả dự báo Prophet không hợp lệ.")
        return result

    @staticmethod
    def thanh_phan(row) -> dict[str, float]:
        def get(name: str) -> float:
            value = row.get(name, 0.0)
            return 0.0 if pd.isna(value) else float(value)

        return {
            "xu_huong": get("trend"),
            "ngay_le": get("holidays"),
            "mua_vu_nam": get(TEN_MUA_VU_NAM),
        }

    @staticmethod
    def du_bao_co_giai_thich(model: "Prophet", start, horizon: int):
        """Diễn giải dự báo điểm bằng các thành phần đã học của Prophet."""
        if model.growth != 'linear' or model.seasonality_mode != 'additive':
            raise ValueError('Giải thích hiện hỗ trợ Prophet tuyến tính, mô hình cộng.')
        forecast = ProphetCoBan.du_bao(model, start, horizon)
        future = forecast[["ds"]].copy()

        prepared = model.setup_dataframe(future.copy())
        features, _, masks, _ = model.make_all_seasonality_features(prepared)
        beta_raw = np.mean(model.params['beta'], axis=0)
        beta = beta_raw * float(model.y_scale)
        k = float(np.mean(model.params['k']))
        m = float(np.mean(model.params['m']))
        delta = np.mean(model.params['delta'], axis=0)
        cps = np.asarray(model.changepoints_t, dtype=float)
        gamma = -cps * delta
        # Actual fitted trend at historical Mondays; no uncertainty simulation needed.
        historical = model.setup_dataframe(model.history[["ds"]].copy())
        hist_trend = model.predict_trend(historical)
        # Use Prophet's seasonal component calculation, not a hand-made curve.
        chart_dates = pd.date_range(start=future["ds"].min() - pd.Timedelta(weeks=26), periods=horizon + 52, freq="W-MON")
        chart_frame = model.setup_dataframe(pd.DataFrame({"ds": chart_dates}))
        chart_season = model.predict_seasonal_components(chart_frame)
        chart_values = np.zeros(len(chart_frame))
        for name in model.seasonalities:
            chart_values += chart_season[name].to_numpy(dtype=float)
        # Holiday examples from historical fitted values, not counterfactual observations.
        historical_components = model.predict_seasonal_components(historical)
        historical_y = model.history["y"].to_numpy(dtype=float)
        # Read the fitted model only; no second fit or change to optimization.
        hist_season = np.zeros(len(historical), dtype=float)
        for name in model.seasonalities:
            hist_season += historical_components[name].to_numpy(dtype=float)
        hist_holiday = historical_components.get("holidays", pd.Series(0.0, index=historical.index)).to_numpy(dtype=float)
        hist_fitted = hist_trend + historical_components["additive_terms"].to_numpy(dtype=float)
        history_input = [dict(date=pd.Timestamp(historical.iloc[j]['ds']).date().isoformat(),
                              y=float(historical_y[j]), t=float(model.history.iloc[j]['t']),
                              y_scaled=float(model.history.iloc[j]['y_scaled']), trend=float(hist_trend[j]),
                              fitted=float(hist_fitted[j]), season=float(hist_season[j]),
                              holiday=float(hist_holiday[j]), residual=float(historical_y[j]-hist_fitted[j]),
                              floor=float(historical.iloc[j]['floor']))
                         for j in range(len(historical))]
        # Persist actual training rows and fitted trend for the explanation UI.
        training_summary = dict(count=len(history_input), zero_weeks=int(np.sum(historical_y == 0)),
                                start=history_input[0]['date'], end=history_input[-1]['date'],
                                examples=history_input[:3] + history_input[-3:],
                                history=history_input,
                                changepoint_range=float(model.changepoint_range),
                                n_changepoints=int(model.n_changepoints),
                                changepoint_prior_scale=float(model.changepoint_prior_scale),
                                seasonality_prior_scale=float(model.seasonality_prior_scale),
                                holidays_prior_scale=float(model.holidays_prior_scale),
                                mcmc_samples=int(model.mcmc_samples),
                                scaling=str(getattr(model, 'scaling', 'absmax')))
        # Compact trace: store one copy per product, not one per forecast week.
        optimizer_trace = build_optimizer_trace(model)
        historical_baseline = hist_trend.copy()
        for name in model.seasonalities:
            historical_baseline += historical_components[name].to_numpy(dtype=float)
        hist_features, _, _, _ = model.make_all_seasonality_features(historical)
        # Compare the same fitted trend at consecutive Mondays, including the
        # first forecast week (whose preceding Monday may not be in training).
        previous_frame = model.setup_dataframe(pd.DataFrame({
            "ds": future["ds"] - pd.Timedelta(weeks=1)
        }))
        previous_trend = model.predict_trend(previous_frame)
        historical_holiday = historical_components.get("holidays", pd.Series(0.0, index=historical.index)).to_numpy(dtype=float)
        explanations = []
        for i, row in forecast.iterrows():
            t = float(prepared.iloc[i]['t'])
            active = cps <= t
            floor = float(prepared.iloc[i]['floor'])
            changes = [dict(date=pd.Timestamp(d).date().isoformat(), s=float(cps[j]),
                            delta=float(delta[j]), gamma=float(gamma[j]), active=bool(active[j]))
                       for j, d in enumerate(model.changepoints)]
            # Prophet produces sin then cos columns for each Fourier harmonic.
            seasonal = []
            for name, settings in model.seasonalities.items():
                indices = np.flatnonzero(masks[name].to_numpy())
                terms = []
                for j in range(0, len(indices), 2):
                    si, ci = indices[j:j+2]
                    sv, cv = float(features.iloc[i, si]), float(features.iloc[i, ci])
                    terms.append(dict(n=j//2+1, sin=sv, cos=cv,
                                      b_sin=float(beta[si]), a_cos=float(beta[ci]),
                                      beta_sin=float(beta_raw[si]), beta_cos=float(beta_raw[ci]),
                                      contribution=float(beta[si]*sv+beta[ci]*cv)))
                # Prophet's Fourier clock: days since 1970-01-01, not trend t in [0,1].
                fourier_days = float((pd.Timestamp(row['ds']) - pd.Timestamp('1970-01-01')) / pd.Timedelta(days=1))
                seasonal.append(dict(name=name, period=float(settings['period']),
                                     fourier_days=fourier_days,
                                     order=int(settings['fourier_order']), value=float(row[name]), terms=terms))
            holiday_terms = []
            if 'holidays' in masks.columns:
                for j in np.flatnonzero(masks['holidays'].to_numpy()):
                    name, _, offset = str(features.columns[j]).partition('_delim_')
                    indicator = float(features.iloc[i,j])
                    column = features.columns[j]
                    observed = []
                    if column in hist_features.columns:
                        for idx in np.flatnonzero(hist_features[column].to_numpy() != 0):
                            observed.append(dict(date=pd.Timestamp(historical.iloc[idx]["ds"]).date().isoformat(),
                                actual=float(historical_y[idx]), baseline=float(historical_baseline[idx]),
                                difference=float(historical_y[idx]-historical_baseline[idx]),
                                holiday_total=float(historical_holiday[idx]),
                                fitted=float(historical_baseline[idx]+historical_holiday[idx]),
                                residual=float(historical_y[idx]-historical_baseline[idx]-historical_holiday[idx])))
                    holiday_terms.append(dict(name=name, offset=offset, coefficient=float(beta[j]),
                                              beta=float(beta_raw[j]), y_scale=float(model.y_scale),
                                              indicator=indicator, contribution=float(beta[j]*indicator), observations=observed))
            raw = float(row['yhat'])
            trend = float(row['trend'])
            season = sum(x['value'] for x in seasonal)
            holiday = float(row.get('holidays', 0))
            if not np.isclose(raw, trend+season+holiday, rtol=1e-8, atol=1e-6):
                raise ValueError('Có thành phần dự báo chưa được hỗ trợ giải thích.')
            if not np.isclose(trend, ((k+float(delta[active].sum()))*t+m+float(gamma[active].sum()))*model.y_scale+floor, rtol=1e-8, atol=1e-6):
                raise ValueError('Không đối chiếu được thành phần xu hướng.')
            if any(not np.isclose(x['value'], sum(z['contribution'] for z in x['terms']), rtol=1e-8, atol=1e-6) for x in seasonal):
                raise ValueError('Không đối chiếu được thành phần mùa vụ.')
            if not np.isclose(holiday, sum(z['contribution'] for z in holiday_terms), rtol=1e-8, atol=1e-6):
                raise ValueError('Không đối chiếu được thành phần ngày lễ.')
            explanations.append(dict(raw=raw, trend=trend, season=season, holiday=holiday,
                trend_detail=dict(k=k,m=m,t=t, start=pd.Timestamp(model.start).date().isoformat(),
                    time_scale_days=float(model.t_scale / pd.Timedelta(days=1)), y_scale=float(model.y_scale), floor=floor,
                    k_effective=k+float(delta[active].sum()), m_effective=m+float(gamma[active].sum()), changes=changes),
                seasonal=seasonal, holidays=holiday_terms,
                explanation_version=7,
                training=({**training_summary, "optimizer_trace": optimizer_trace} if i == 0 else training_summary),
                previous_trend=dict(date=pd.Timestamp(previous_frame.iloc[i]["ds"]).date().isoformat(),
                    value=float(previous_trend[i]), change=trend-float(previous_trend[i])),
                trend_chart=[dict(date=pd.Timestamp(historical.iloc[j]["ds"]).date().isoformat(),
                    actual=float(historical_y[j]), value=float(hist_trend[j])) for j in range(max(0,len(historical)-12),len(historical))]
                    + [dict(date=pd.Timestamp(r["ds"]).date().isoformat(), value=float(r["trend"])) for _,r in forecast.iloc[:i+1].iterrows()],
                season_chart=[dict(date=pd.Timestamp(chart_frame.iloc[j]["ds"]).date().isoformat(), value=float(chart_values[j])) for j in range(i,i+53)]))
        return forecast, explanations
