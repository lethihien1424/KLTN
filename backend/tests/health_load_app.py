"""Docker-only load fixture. Never imported by the production Docker CMD.

Run with HEALTH_PROBE=1 and an isolated disposable PostgreSQL. Forecast inputs
and persistence boundaries are mocked; Prophet/backtesting/response middleware
and the application's connection pool run unchanged. No production credentials.
"""
import asyncio
import json
from datetime import timedelta
import os
from pathlib import Path
from threading import get_ident
import time
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

if os.environ.get('HEALTH_PROBE') != '1':
    raise RuntimeError('This fixture is only for an isolated HEALTH_PROBE container.')

from fastapi import Request
from fastapi.responses import PlainTextResponse
import numpy as np
import pandas as pd
from sqlalchemy import text
from src.main import app
from src.core.database import get_db, SessionLocal, engine
from src.dependencies.permission_dependency import _permission_context
from src.services.forecasting import du_bao_service as forecast_module
from src.services.forecasting.prophet_ngay_le import ProphetNgayLe
from src.repositories.ngay_le_repository import NgayLeRepository
from src.repositories.tieu_thu_repository import TieuThuRepository
from src.repositories.du_bao_repository import DuBaoRepository
from src.core import forecast_runtime

observed = {'loop_thread': None, 'compute': [], 'pool_holders': 0, 'thread_holders': 0,
            'max_loop_lag_seconds': 0.0, 'collections': []}
monitor = None


async def monitor_loop():
    while True:
        started = time.monotonic()
        await asyncio.sleep(.05)
        observed['max_loop_lag_seconds'] = max(observed['max_loop_lag_seconds'], time.monotonic()-started-.05)


class Observe:
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        global monitor
        if scope['type'] == 'http' and monitor is None:
            observed['loop_thread'] = get_ident()
            monitor = asyncio.create_task(monitor_loop())
        await self.app(scope, receive, send)


app.add_middleware(Observe)
products = [SimpleNamespace(ma_san_pham=f'SP{i}', ten_san_pham=f'Synthetic coffee {i}',
                            khoi_luong=1, don_vi_do_luong='kg')
            for i in range(int(os.environ.get('PROBE_PRODUCTS', '4')))]
dates = pd.date_range('2024-12-02', periods=104, freq='W-MON')
rng = np.random.default_rng(42)
histories = {}
for i, product in enumerate(products):
    values = np.rint(200 + i*20 + np.arange(104)*.8 + 35*np.sin(np.arange(104)*2*np.pi/52)
                     + rng.normal(0, 15, 104))
    histories[product.ma_san_pham] = [dict(ngay_ban=day.date(), so_luong=float(value),
                                            trang_thai_don_hang='DA_GIAO_HANG')
                                     for day, value in zip(dates, values)]
holidays = pd.DataFrame({'holiday': ['New Year']*3,
                         'ds': pd.to_datetime(['2024-12-30', '2025-12-29', '2026-12-28'])})


def test_db(request: Request):
    with SessionLocal() as real:
        if request.url.path.startswith('/api/du-bao/'):
            # Match the real request's checked-out authentication/history
            # connection while the CPU work is running. Only SELECT is issued.
            real.execute(text('SELECT 1'))
            yield MagicMock()
        else:
            yield real


app.dependency_overrides[get_db] = test_db
app.dependency_overrides[_permission_context] = lambda: (
    SimpleNamespace(ma_nguoi_dung='health-probe'),
    {('du_bao_nhu_cau', 'CHAY_DU_BAO'), ('du_bao_nhu_cau', 'XEM'), ('danh_gia_mo_hinh', 'XEM')})


def select_products(db, ma_san_pham=None):
    return [p for p in products if ma_san_pham is None or p.ma_san_pham in ma_san_pham]


def create_run(db, model):
    model.ma_lich_su_du_bao = 'HEALTH_PROBE'
    return model


patch.object(DuBaoRepository, 'lay_san_pham', side_effect=select_products).start()
patch.object(DuBaoRepository, 'tao_lich_su', side_effect=create_run).start()
patch.object(NgayLeRepository, 'get_tat_ca_ngay_le', return_value=[]).start()
patch.object(ProphetNgayLe, 'tao_dataframe_ngay_le', return_value=holidays).start()
patch.object(forecast_module.DuBaoService, '_ngay_du_lieu_cuoi',
             return_value=(dates[-1]+pd.Timedelta(days=6)).date()).start()
patch.object(TieuThuRepository, 'get_nhu_cau_qua_khu',
             side_effect=lambda *args, **kw: histories[kw.get('ma_san_pham', args[1] if len(args)>1 else '')]).start()
original_compute = forecast_module._compute_forecast_job
original_release = forecast_runtime.release_forecast_memory


def measured_release():
    started = time.monotonic()
    try:
        return original_release()
    finally:
        observed['collections'].append({'thread': get_ident(), 'wall_seconds': time.monotonic()-started})


forecast_runtime.release_forecast_memory = measured_release


def measured_compute(*args, **kw):
    started = time.monotonic()
    cpu_started = time.thread_time()
    try:
        return original_compute(*args, **kw)
    finally:
        event = {'pid': os.getpid(), 'thread': get_ident(), 'wall_seconds': time.monotonic()-started,
                 'cpu_seconds': time.thread_time()-cpu_started}
        observed['compute'].append(event)
        with Path('/tmp/health-compute.jsonl').open('a') as stream:
            stream.write(json.dumps(event)+'\n')


forecast_module._compute_forecast_job = measured_compute


@app.get('/probe/stats', include_in_schema=False)
async def stats():
    result = dict(observed)
    events = Path('/tmp/health-compute.jsonl')
    if events.exists():
        result['compute'] = [json.loads(line) for line in events.read_text().splitlines()]
    for filename in ['memory.current', 'memory.peak']:
        result[filename] = int(Path('/sys/fs/cgroup', filename).read_text())
    result['cpu.stat'] = Path('/sys/fs/cgroup/cpu.stat').read_text()
    result['pool_checked_out'] = engine.pool.checkedout()
    return result


@app.get('/probe/live', include_in_schema=False)
async def live_control():
    return PlainTextResponse('alive')


@app.post('/probe/hold-db', include_in_schema=False)
def hold_db(seconds: float = 8):
    with engine.connect() as connection:
        connection.execute(text('SELECT 1'))
        observed['pool_holders'] += 1
        try:
            time.sleep(seconds)
        finally:
            observed['pool_holders'] -= 1
    return {'held': seconds}


@app.post('/probe/hold-thread', include_in_schema=False)
def hold_thread(seconds: float = 8):
    observed['thread_holders'] += 1
    try:
        time.sleep(seconds)
    finally:
        observed['thread_holders'] -= 1
    return {'held': seconds}


@app.post('/probe/block-loop', include_in_schema=False)
async def block_loop(seconds: float = 2):
    # Negative control: liveness must time out when this real event loop stops.
    time.sleep(seconds)
    return {'blocked': seconds}
