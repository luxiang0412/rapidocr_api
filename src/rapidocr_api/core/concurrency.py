"""Concurrency control using asyncio.Semaphore and ThreadPoolExecutor."""

import asyncio
from concurrent.futures import ThreadPoolExecutor
from contextlib import asynccontextmanager
from functools import partial
from typing import Any, Callable, TypeVar

from rapidocr_api.config import settings

T = TypeVar("T")


class ConcurrencyManager:
    """Manages concurrent OCR processing with semaphore and thread pool."""

    def __init__(self, max_concurrency: int | None = None):
        self._max_concurrency = max_concurrency or settings.max_concurrency
        self._semaphore: asyncio.Semaphore | None = None
        self._executor: ThreadPoolExecutor | None = None
        self._active_tasks: int = 0
        self._lock = asyncio.Lock()

    @property
    def max_concurrency(self) -> int:
        return self._max_concurrency

    @property
    def active_tasks(self) -> int:
        return self._active_tasks

    @property
    def available_slots(self) -> int:
        return self._max_concurrency - self._active_tasks

    def initialize(self) -> None:
        """Initialize semaphore and thread pool."""
        self._semaphore = asyncio.Semaphore(self._max_concurrency)
        self._executor = ThreadPoolExecutor(
            max_workers=self._max_concurrency,
            thread_name_prefix="ocr_worker",
        )

    def shutdown(self) -> None:
        """Shutdown the thread pool executor."""
        if self._executor:
            self._executor.shutdown(wait=True)
            self._executor = None

    @asynccontextmanager
    async def acquire(self, timeout: float | None = None):
        """Acquire a slot for processing with optional timeout."""
        if self._semaphore is None:
            raise RuntimeError("ConcurrencyManager not initialized")

        timeout = timeout or settings.request_timeout

        try:
            acquired = await asyncio.wait_for(
                self._semaphore.acquire(),
                timeout=timeout,
            )
            if acquired:
                async with self._lock:
                    self._active_tasks += 1
                try:
                    yield
                finally:
                    async with self._lock:
                        self._active_tasks -= 1
                    self._semaphore.release()
        except asyncio.TimeoutError:
            raise TimeoutError(
                f"Could not acquire processing slot within {timeout}s. "
                f"Server is at maximum capacity ({self._max_concurrency} concurrent requests)."
            )

    async def run_in_executor(
        self,
        func: Callable[..., T],
        *args: Any,
        **kwargs: Any,
    ) -> T:
        """Run a CPU-intensive function in the thread pool."""
        if self._executor is None:
            raise RuntimeError("ConcurrencyManager not initialized")

        loop = asyncio.get_event_loop()
        if kwargs:
            func = partial(func, **kwargs)
        return await loop.run_in_executor(self._executor, func, *args)

    def get_status(self) -> dict[str, Any]:
        """Get current concurrency status."""
        return {
            "max_concurrency": self._max_concurrency,
            "active_tasks": self._active_tasks,
            "available_slots": self.available_slots,
        }


# Global concurrency manager instance
concurrency_manager = ConcurrencyManager()
