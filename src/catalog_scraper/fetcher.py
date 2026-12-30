"""Async HTTP fetcher with concurrency limits, retries, and polite delays."""

from __future__ import annotations

import asyncio
import logging
import random
import time
from typing import Self

import httpx

from catalog_scraper.config import HttpConfig

logger = logging.getLogger(__name__)

RETRY_STATUSES = {429, 500, 502, 503, 504}


class FetchError(RuntimeError):
    """Raised when a URL cannot be retrieved after retries."""


class RateLimiter:
    """Ensure a minimum delay between the start of consecutive requests."""

    def __init__(self, delay_seconds: float) -> None:
        self.delay_seconds = delay_seconds
        self._lock = asyncio.Lock()
        self._last_started = 0.0

    async def wait(self) -> None:
        if self.delay_seconds <= 0:
            return
        async with self._lock:
            now = time.monotonic()
            remaining = self.delay_seconds - (now - self._last_started)
            if remaining > 0:
                await asyncio.sleep(remaining)
            self._last_started = time.monotonic()


class Fetcher:
    """Polite async HTTP client used by the catalog crawler."""

    def __init__(
        self,
        config: HttpConfig,
        client: httpx.AsyncClient | None = None,
    ) -> None:
        self.config = config
        self._owns_client = client is None
        timeout = httpx.Timeout(config.timeout_seconds)
        self._client = client or httpx.AsyncClient(
            headers={"User-Agent": config.user_agent, "Accept": "text/html,application/xhtml+xml"},
            timeout=timeout,
            follow_redirects=True,
        )
        self._semaphore = asyncio.Semaphore(config.concurrency)
        self._rate_limiter = RateLimiter(config.delay_seconds)

    async def __aenter__(self) -> Self:
        return self

    async def __aexit__(self, *exc: object) -> None:
        await self.aclose()

    async def aclose(self) -> None:
        if self._owns_client:
            await self._client.aclose()

    async def get_text(self, url: str) -> str:
        async with self._semaphore:
            await self._rate_limiter.wait()
            return await self._get_with_retries(url)

    async def _get_with_retries(self, url: str) -> str:
        attempts = self.config.max_retries + 1
        last_error: Exception | None = None

        for attempt in range(1, attempts + 1):
            try:
                response = await self._client.get(url)
                if response.status_code in RETRY_STATUSES:
                    raise httpx.HTTPStatusError(
                        f"Retryable status {response.status_code} for {url}",
                        request=response.request,
                        response=response,
                    )
                response.raise_for_status()
                logger.debug("GET %s -> %s", url, response.status_code)
                return response.text
            except (httpx.TimeoutException, httpx.NetworkError, httpx.HTTPStatusError) as exc:
                last_error = exc
                retryable = _is_retryable(exc)
                if not retryable or attempt >= attempts:
                    break
                delay = _retry_delay(self.config.backoff_base, attempt, exc)
                logger.warning(
                    "Request failed (%s/%s) %s: %s; retrying in %.2fs",
                    attempt,
                    attempts,
                    url,
                    exc,
                    delay,
                )
                await asyncio.sleep(delay)

        raise FetchError(f"Failed to fetch {url}: {last_error}") from last_error


def _is_retryable(exc: Exception) -> bool:
    if isinstance(exc, (httpx.TimeoutException, httpx.NetworkError)):
        return True
    if isinstance(exc, httpx.HTTPStatusError) and exc.response is not None:
        return exc.response.status_code in RETRY_STATUSES
    return False


def _retry_delay(backoff_base: float, attempt: int, exc: Exception) -> float:
    retry_after = _retry_after_seconds(exc)
    if retry_after is not None:
        return retry_after
    jitter = random.uniform(0, 0.1 * backoff_base) if backoff_base else 0.0
    return backoff_base * (2 ** (attempt - 1)) + jitter


def _retry_after_seconds(exc: Exception) -> float | None:
    if not isinstance(exc, httpx.HTTPStatusError) or exc.response is None:
        return None
    header = exc.response.headers.get("Retry-After")
    if not header:
        return None
    try:
        return max(float(header), 0.0)
    except ValueError:
        return None
