"""Resource guards and response compatibility; no configured database access."""
import asyncio
from concurrent.futures import ThreadPoolExecutor
import copy
from datetime import date, datetime, timezone
from decimal import Decimal
import json
import os
from pathlib import Path
import subprocess
import sys
from threading import Event, Lock
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
os.environ.update(DATABASE_URL='sqlite:///:memory:', DB_PASSWORD='test', JWT_SECRET_KEY='test',
                  SMTP_HOST='', SMTP_USERNAME='', SMTP_PASSWORD='', SMTP_FROM_EMAIL='')

from src.core.config import settings
from src.core.forecast_runtime import ForecastAdmissionMiddleware, forecast_jobs, serialized_forecast
from src.services.note_presentation import BusinessPresentationMiddleware, project_payload
from src.schemas.du_bao_schema import DuBaoResponse
from src.services.forecasting.snapshot import forecast_snapshot


def add_values(value, increment):
    return value + increment


def fail_one(value):
    if value == 1:
        raise ValueError('bad history')
    return value


def process_id(value):
    return os.getpid()


class ForecastRuntimeTests(unittest.TestCase):
    def test_admission_queues_before_app_and_health_bypasses(self):
        async def scenario():
            entered, release = asyncio.Event(), asyncio.Event()
            visited = []
            async def app(scope, receive, send):
                visited.append(scope['path'])
                if scope['path'] == '/api/du-bao/nhu-cau':
                    entered.set()
                    await release.wait()
            middleware = ForecastAdmissionMiddleware(app)
            def call(path, method='GET'):
                return middleware({'type': 'http', 'path': path, 'method': method}, None, None)
            first = asyncio.create_task(call('/api/du-bao/nhu-cau', 'POST'))
            await entered.wait()
            second = asyncio.create_task(call('/api/du-bao/danh-gia-theo-tuan'))
            await call('/api/v1/health')
            self.assertEqual(visited, ['/api/du-bao/nhu-cau', '/api/v1/health'])
            release.set()
            await asyncio.gather(first, second)
            self.assertEqual(visited[-1], '/api/du-bao/danh-gia-theo-tuan')
        asyncio.run(scenario())

    def test_single_worker_submits_lazily_and_keeps_order(self):
        seen = []
        class Prepared:
            def __len__(self):
                return 2
            def __iter__(self):
                for item in [('a', 1), ('b', 2)]:
                    seen.append(item[1])
                    yield item
        with patch.object(settings, 'FORECAST_MAX_WORKERS', 1):
            with forecast_jobs(Prepared(), add_values, 10) as jobs:
                self.assertEqual(seen, [])
                first = next(jobs)
                self.assertEqual((first[0], first[2].result()), ('a', 11))
                self.assertEqual(seen, [1])
                self.assertEqual(next(jobs)[2].result(), 12)

    def test_one_model_process_is_reused_and_never_runs_in_api_process(self):
        with patch.object(settings, 'FORECAST_MAX_WORKERS', 1):
            with forecast_jobs([('a', 1), ('b', 2)], process_id) as jobs:
                pids = [future.result() for _, _, future in jobs]
        self.assertNotEqual(pids[0], os.getpid())
        self.assertEqual(pids[0], pids[1])

    def test_error_is_delivered_per_product_and_next_job_survives(self):
        with patch.object(settings, 'FORECAST_MAX_WORKERS', 1):
            with forecast_jobs([('a', 1), ('b', 2)], fail_one) as jobs:
                with self.assertRaisesRegex(ValueError, 'bad history'):
                    next(jobs)[2].result()
                self.assertEqual(next(jobs)[2].result(), 2)

    def test_opt_in_multiple_workers_preserves_results(self):
        with patch.object(settings, 'FORECAST_MAX_WORKERS', 2):
            with forecast_jobs([(str(i), i) for i in range(5)], add_values, 4) as jobs:
                self.assertEqual([future.result() for _, _, future in jobs], [4, 5, 6, 7, 8])

    def test_requests_share_slot_and_release_on_exception(self):
        entered, release, second_started = Event(), Event(), Event()
        counter_lock = Lock()
        active = maximum = 0
        @serialized_forecast
        def operation(first=False):
            nonlocal active, maximum
            with counter_lock:
                active += 1
                maximum = max(maximum, active)
            try:
                if first:
                    entered.set()
                    if not release.wait(5):
                        raise RuntimeError('test timeout')
                    raise ValueError('expected')
                return 42
            finally:
                with counter_lock:
                    active -= 1
        def second():
            second_started.set()
            return operation()
        with ThreadPoolExecutor(2) as pool:
            first = pool.submit(operation, True)
            self.assertTrue(entered.wait(5))
            other = pool.submit(second)
            self.assertTrue(second_started.wait(5))
            release.set()
            with self.assertRaises(ValueError):
                first.result()
            self.assertEqual(other.result(), 42)
        self.assertEqual(maximum, 1)

    def test_app_import_does_not_load_prophet(self):
        result = subprocess.run([sys.executable, '-c',
            "import src.main, sys; assert 'prophet' not in sys.modules; print('ok')"],
            cwd=Path(__file__).resolve().parents[1], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)


class PresentationTests(unittest.TestCase):
    def test_snapshot_json_mode_matches_existing_json_roundtrip(self):
        response = DuBaoResponse(
            ma_lich_su_du_bao='TEST', ngay_chay=date(2026, 12, 7), so_tuan_du_bao=1,
            thoi_gian_chay=datetime(2026, 12, 7, tzinfo=timezone.utc), tong_san_pham=1,
            danh_gia_mo_hinh=[dict(ma_san_pham='SP', horizon=1, so_fold=1, so_diem_danh_gia=1,
                                   mae=float('inf'), rmse=0, smape=0)],
            ket_qua=[dict(ma_san_pham='SP', ket_qua=[dict(tu_ngay=date(2026, 12, 7),
                den_ngay=date(2026, 12, 13), so_luong_du_bao=17,
                giai_thich={'raw': 17.123456789, 'training': {'history': [1, 2.5, None],
                    'date': date(2026, 12, 1), 'text': 'Cà phê', 'decimal': Decimal('1.20'),
                    'missing': float('nan'), 'non_finite': float('inf'),
                    'optimizer_trace': {'records': [{'k': .123456789123, 'beta': [0.0, -1.2]}]}}})])])
        self.assertEqual(forecast_snapshot(response), json.loads(response.model_dump_json()))
        self.assertEqual(response.ket_qua[0].ket_qua[0].giai_thich['training']['decimal'], Decimal('1.20'))

    def test_snapshot_reuses_native_training_history_across_weeks(self):
        history = [{'date': '2026-12-01', 'y': 17.25}]
        response = DuBaoResponse(ma_lich_su_du_bao='TEST', ngay_chay=date(2026, 12, 7),
            so_tuan_du_bao=2, thoi_gian_chay=datetime(2026, 12, 7), tong_san_pham=1,
            ket_qua=[dict(ma_san_pham='SP', ket_qua=[dict(tu_ngay=date(2026, 12, 7),
                den_ngay=date(2026, 12, 13), so_luong_du_bao=17,
                giai_thich={'training': {'history': history}}) for _ in range(2)])])
        saved = forecast_snapshot(response)
        self.assertEqual(saved, json.loads(response.model_dump_json()))
        self.assertIs(saved['ket_qua'][0]['ket_qua'][0]['giai_thich']['training']['history'], history)
        self.assertIs(saved['ket_qua'][0]['ket_qua'][1]['giai_thich']['training']['history'], history)

    def test_unchanged_large_branches_are_reused(self):
        value = {'ket_qua': [{'id': i, 'giai_thich': {'raw': i, 'history': list(range(20))}} for i in range(100)]}
        self.assertIs(project_payload(value), value)

    def test_projection_preserves_inputs_and_unmodified_branches(self):
        value = {'items': [{'ghi_chu': 'Ghi chú; MO_PHONG', 'id': 'TEST_ONLY'}, {'id': 'keep'}],
                 'internal_metadata': 'MO_PHONG'}
        before = copy.deepcopy(value)
        projected = project_payload(value)
        self.assertEqual(value, before)
        self.assertNotIn('internal_metadata', projected)
        self.assertTrue(projected['du_lieu_mo_phong'])
        self.assertEqual(projected['items'][0]['ghi_chu'], 'Ghi chú')
        self.assertEqual(projected['items'][0]['id'], 'TEST_ONLY')
        self.assertIs(projected['items'][1], value['items'][1])

    def test_validation_errors_and_structured_notes(self):
        value = {'detail': [{'loc': ['body', 'ghi_chu'], 'input': 'Note; TEST_ONLY'}],
                 'mo_ta': json.dumps({'ghi_chu': 'Saved; TEST_ONLY'})}
        result = project_payload(value)
        self.assertEqual(result['detail'][0]['input'], 'Note')
        self.assertEqual(json.loads(result['mo_ta']), {'ghi_chu': 'Saved'})

    def test_chunked_json_and_binary_download(self):
        async def exercise(content_type, chunks):
            async def app(scope, receive, send):
                await send({'type': 'http.response.start', 'status': 200,
                            'headers': [(b'content-type', content_type)]})
                for i, body in enumerate(chunks):
                    await send({'type': 'http.response.body', 'body': body, 'more_body': i < len(chunks)-1})
            sent = []
            async def send(message):
                sent.append(message)
            await BusinessPresentationMiddleware(app)({'type': 'http'}, None, send)
            return sent
        messages = asyncio.run(exercise(b'application/json', [b'{"ghi_chu":"Note;', b' TEST_ONLY"}']))
        self.assertEqual(json.loads(messages[1]['body']), {'ghi_chu': 'Note'})
        self.assertIn((b'content-length', str(len(messages[1]['body'])).encode()), messages[0]['headers'])
        messages = asyncio.run(exercise(b'application/octet-stream', [b'abc', b'xyz']))
        self.assertEqual([m['body'] for m in messages[1:]], [b'abc', b'xyz'])


if __name__ == '__main__':
    unittest.main()
