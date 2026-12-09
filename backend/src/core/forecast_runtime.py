"""Bound forecast work across requests without changing model calculations."""
from collections import deque
from asyncio import Semaphore
from concurrent.futures import Future, ProcessPoolExecutor
from contextlib import contextmanager, nullcontext
from functools import wraps
import gc
from multiprocessing import get_context
import sys
from threading import RLock

from starlette.concurrency import run_in_threadpool

from src.core.config import settings

_forecast_lock = RLock()


def release_forecast_memory():
    """Collect model cycles and return free glibc heap pages on Linux.

    Python/native allocators may keep a high RSS after objects are released.
    Trimming free pages never changes live model/results. Other platforms and
    C libraries without malloc_trim keep their normal allocator behavior.
    """
    gc.collect()
    if sys.platform == 'linux':
        import ctypes
        trim = getattr(ctypes.CDLL(None), 'malloc_trim', None)
        if trim is not None:
            trim.argtypes = [ctypes.c_size_t]
            trim.restype = ctypes.c_int
            trim(0)


class ForecastAdmissionMiddleware:
    """Queue model requests before authentication checks out a DB connection.

    Include response serialization in the slot; health/catalog/history requests
    bypass the queue and remain available while the model runs in a thread.
    """
    def __init__(self, app):
        self.app = app
        self.slot = Semaphore(1)

    async def __call__(self, scope, receive, send):
        model_request = scope['type'] == 'http' and (
            (scope.get('method') == 'POST' and scope.get('path', '').rstrip('/') == '/api/du-bao/nhu-cau')
            or (scope.get('method') == 'GET' and scope.get('path', '').rstrip('/') == '/api/du-bao/danh-gia-theo-tuan')
        )
        if model_request:
            async with self.slot:
                try:
                    return await self.app(scope, receive, send)
                finally:
                    await run_in_threadpool(release_forecast_memory)
        return await self.app(scope, receive, send)


def serialized_forecast(function):
    """Forecast and historical evaluation share one process-local execution slot."""
    @wraps(function)
    def wrapped(*args, **kwargs):
        with _forecast_lock:
            return function(*args, **kwargs)
    return wrapped


def _inline_future(compute, weekly, arguments):
    # Keep exception tracebacks outside the job iterator's suspended frame.
    # Consumers may clear traceback frames while handling a failed product.
    future = Future()
    try:
        future.set_result(compute(weekly, *arguments))
    except Exception as exc:
        future.set_exception(exc)
    finally:
        release_forecast_memory()
    return future


@contextmanager
def forecast_jobs(prepared, compute, *arguments):
    """One worker runs inline; larger hosts can explicitly opt into a bounded pool.

    Submit at most one job per worker and retain product order. Spawn prevents
    child processes inheriting API threads and open database connections.
    """
    workers = min(settings.FORECAST_MAX_WORKERS, len(prepared))
    manager = (ProcessPoolExecutor(max_workers=workers, mp_context=get_context("spawn"))
               if workers > 1 else nullcontext(None))
    with manager as pool:
        def iterate():
            if pool is None:
                for product, weekly in prepared:
                    yield product, weekly, _inline_future(compute, weekly, arguments)
                return
            source = iter(prepared)
            pending = deque()
            for product, weekly in source:
                pending.append((product, weekly, pool.submit(compute, weekly, *arguments)))
                if len(pending) == workers:
                    break
            while pending:
                yield pending.popleft()
                item = next(source, None)
                if item is not None:
                    product, weekly = item
                    pending.append((product, weekly, pool.submit(compute, weekly, *arguments)))
        yield iterate()
