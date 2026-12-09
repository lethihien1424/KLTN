"""Synthetic container memory probe. No database reads/writes or real credentials.

Run from /app in the backend image, mounting this script read-only. Set
MEMORY_PROBE_BASELINE=1 only with the pre-change source mounted at /app/src.
Cgroup current/peak includes Python, workers, Stan and charged file cache.
"""
import gc
import hashlib
import json
import os
from pathlib import Path
import sys
from threading import Event, Thread

os.environ.update(DATABASE_URL='sqlite:///:memory:', DB_PASSWORD='test', JWT_SECRET_KEY='test',
                  SMTP_HOST='', SMTP_USERNAME='', SMTP_PASSWORD='', SMTP_FROM_EMAIL='')
sys.path.insert(0, str(Path.cwd()))


def memory():
    root = Path('/sys/fs/cgroup')
    return {name: round(int((root / filename).read_text()) / 1024**2, 2)
            for name, filename in [('current_mib', 'memory.current'), ('peak_mib', 'memory.peak')]
            if (root / filename).exists()}


def pipeline(prepared, holidays, horizon):
    """Run the service, response validation and snapshot with fake DB boundaries."""
    from contextlib import ExitStack
    from decimal import Decimal
    from types import SimpleNamespace
    from unittest.mock import MagicMock, patch
    from src.services.forecasting.du_bao_service import DuBaoService, DuBaoRepository
    from src.services.forecasting.du_bao_service import NgayLeRepository, TieuThuRepository
    from src.services.forecasting.prophet_ngay_le import ProphetNgayLe
    from src.schemas.du_bao_schema import DuBaoRequest
    products = [SimpleNamespace(ma_san_pham=code, ten_san_pham='Synthetic '+code,
                                khoi_luong=Decimal('1'), don_vi_do_luong='kg') for code, _ in prepared]
    history = {code: [dict(ngay_ban=row.ds.date(), so_luong=row.y, trang_thai_don_hang='DA_GIAO_HANG')
                      for row in weekly.itertuples()] for code, weekly in prepared}
    last = prepared[0][1]['ds'].iloc[-1]
    run = SimpleNamespace(ma_lich_su_du_bao='SYNTHETIC_ONLY', tham_so={})
    db = MagicMock()
    with ExitStack() as stack:
        stack.enter_context(patch.object(DuBaoRepository, 'lay_san_pham', return_value=products))
        stack.enter_context(patch.object(DuBaoRepository, 'tao_lich_su', return_value=run))
        stack.enter_context(patch.object(NgayLeRepository, 'get_tat_ca_ngay_le', return_value=[]))
        stack.enter_context(patch.object(ProphetNgayLe, 'tao_dataframe_ngay_le', return_value=holidays))
        stack.enter_context(patch.object(TieuThuRepository, 'get_nhu_cau_qua_khu',
                                        side_effect=lambda **kw: history[kw['ma_san_pham']]))
        stack.enter_context(patch.object(DuBaoService, '_ngay_du_lieu_cuoi', return_value=(last+pd_delta(days=6)).date()))
        request = DuBaoRequest(so_tuan_du_bao=min(horizon, 52))
        response = DuBaoService.du_bao_nhu_cau(db, request, 'synthetic', (last+pd_delta(weeks=1)).date())
        # Real serializer + snapshot allocation, without network or SQL writes.
        raw = response.model_dump_json()
        return len(raw.encode()), len(run.tham_so['snapshot']['ket_qua'])


def pd_delta(**kwargs):
    import pandas as pd
    return pd.Timedelta(**kwargs)


def main():
    baseline = os.environ.get('MEMORY_PROBE_BASELINE') == '1'
    import src.main
    import numpy as np
    import pandas as pd
    from src.services.forecasting.du_bao_service import _compute_forecast_job
    from src.services.note_presentation import project_payload
    schema_hash = hashlib.sha256(json.dumps(src.main.app.openapi(), sort_keys=True).encode()).hexdigest()
    print(json.dumps({'stage': 'import', 'baseline': baseline, 'openapi_sha256': schema_hash,
                      'prophet_loaded': 'prophet' in sys.modules, **memory()}), flush=True)
    stop = Event()
    samples = []
    def sample():
        while not stop.wait(.02):
            samples.append(memory().get('current_mib', 0))
    sampler = Thread(target=sample, daemon=True)
    sampler.start()
    try:
        dates = pd.date_range('2024-12-02', periods=104, freq='W-MON')
        holidays = pd.DataFrame({'holiday': ['New Year', 'New Year', 'New Year'],
                                'ds': pd.to_datetime(['2024-12-30', '2025-12-29', '2026-12-28'])})
        prepared = [(str(i), pd.DataFrame({'ds': dates, 'y': 200 + i*20 + np.arange(104)*.8 + 35*np.sin(np.arange(104)*2*np.pi/52)}))
                    for i in range(int(os.environ.get('MEMORY_PROBE_PRODUCTS', '4')))]
        if os.environ.get('MEMORY_PROBE_NOISE') == '1':
            rng = np.random.default_rng(42)
            for _, weekly in prepared:
                weekly['y'] = np.rint(weekly['y'] + rng.normal(0, 15, len(weekly)))
        horizons = [int(x) for x in os.environ.get('MEMORY_PROBE_HORIZONS', '8,54,8').split(',')]
        for run, horizon in enumerate(horizons, 1):
            if os.environ.get('MEMORY_PROBE_PIPELINE') == '1':
                size, count = pipeline(prepared, holidays, horizon)
                print(json.dumps({'stage': 'pipeline', 'run': run, 'products': count, 'horizon': min(horizon, 52),
                                  'json_bytes': size, **memory()}), flush=True)
                gc.collect()
                print(json.dumps({'stage': 'released', 'run': run, **memory()}), flush=True)
                continue
            args = (holidays, horizon, 0, dates[-1] + pd.Timedelta(weeks=1))
            if baseline:
                from concurrent.futures import ProcessPoolExecutor
                with ProcessPoolExecutor(max_workers=min(4, len(prepared))) as pool:
                    pending = [pool.submit(_compute_forecast_job, weekly, *args) for _, weekly in prepared]
                    results = [future.result() for future in pending]
                del pending
            else:
                from src.core.forecast_runtime import forecast_jobs
                with forecast_jobs(prepared, _compute_forecast_job, *args) as jobs:
                    results = [future.result() for _, _, future in jobs]
            # Exercise the full JSON explanation projection and serialization.
            payload = [{'scores': scores, 'folds': folds, 'config': config,
                        'forecast': forecast.to_json(date_format='iso'), 'explanations': explanations}
                       for scores, folds, config, forecast, explanations in results]
            raw = json.dumps(project_payload(payload), ensure_ascii=False, sort_keys=True)
            fingerprints = [hashlib.sha256(json.dumps({'scores': s, 'folds': f, 'config': c,
                            'yhat': df['yhat'].tolist(), 'explanations': ex}, sort_keys=True).encode()).hexdigest()
                            for s, f, c, df, ex in results]
            print(json.dumps({'stage': 'forecast', 'run': run, 'products': len(prepared), 'horizon': horizon,
                              'json_bytes': len(raw.encode()), 'fingerprints': fingerprints, **memory()}), flush=True)
            del results, payload, raw
            gc.collect()
            print(json.dumps({'stage': 'released', 'run': run, **memory()}), flush=True)
    finally:
        stop.set()
        sampler.join()
        print(json.dumps({'stage': 'summary', 'sampled_peak_mib': max(samples, default=0), **memory()}), flush=True)


if __name__ == '__main__':
    main()
