import asyncio
import unittest
from unittest.mock import AsyncMock, MagicMock, patch

import aiohttp

from async_crawler import AsyncCrawler


class TestAsyncCrawler(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.crawler = AsyncCrawler(max_concurrent=2)
        self.addAsyncCleanup(self.crawler.close)

    async def test_success_and_session_reuse(self):
        response = MagicMock()
        response.text = AsyncMock(return_value="Hello!")
        request = MagicMock()
        request.__aenter__ = AsyncMock(return_value=response)
        request.__aexit__ = AsyncMock(return_value=None)
        session = MagicMock(closed=False)
        session.get.return_value = request
        session.close = AsyncMock()

        with patch("async_crawler.aiohttp.ClientSession", return_value=session) as factory:
            self.assertEqual(await self.crawler.fetch_url("https://example.com/1"), "Hello!")
            self.assertEqual(await self.crawler.fetch_url("https://example.com/2"), "Hello!")
            factory.assert_called_once()
            self.assertEqual(session.get.call_count, 2)
            await self.crawler.close()
            session.close.assert_awaited_once()

        # The real session reports closed after closing; mirror that for cleanup.
        session.closed = True

    async def test_http_error_returns_none(self):
        response = MagicMock()
        response.raise_for_status.side_effect = aiohttp.ClientResponseError(
            MagicMock(real_url="https://example.com/missing"), (), status=404
        )
        request = MagicMock()
        request.__aenter__ = AsyncMock(return_value=response)
        request.__aexit__ = AsyncMock(return_value=None)
        session = MagicMock(closed=False)
        session.get.return_value = request
        session.close = AsyncMock()
        self.crawler._session = session

        self.assertIsNone(await self.crawler.fetch_url("https://example.com/missing"))

    async def test_connection_error_and_timeout_return_none(self):
        session = MagicMock(closed=False)
        session.close = AsyncMock()
        self.crawler._session = session

        for error in (aiohttp.ClientConnectionError("offline"), asyncio.TimeoutError()):
            with self.subTest(error=type(error).__name__):
                session.get.side_effect = error
                self.assertIsNone(await self.crawler.fetch_url("https://example.com"))

    async def test_concurrency_limit(self):
        active = 0
        peak = 0
        two_started = asyncio.Event()
        release = asyncio.Event()

        class FakeRequest:
            async def __aenter__(self):
                nonlocal active, peak
                active += 1
                peak = max(peak, active)
                if active == 2:
                    two_started.set()
                await release.wait()
                return self

            async def __aexit__(self, *args):
                nonlocal active
                active -= 1

            def raise_for_status(self):
                pass

            async def text(self):
                return "page"

        session = MagicMock(closed=False)
        session.get.side_effect = lambda url: FakeRequest()
        session.close = AsyncMock()
        self.crawler._session = session
        urls = [f"https://example.com/{i}" for i in range(5)]
        task = asyncio.create_task(self.crawler.fetch_urls(urls))
        try:
            await asyncio.wait_for(two_started.wait(), timeout=1)
            self.assertEqual(session.get.call_count, 2)
        finally:
            release.set()
            results = await task

        self.assertEqual(peak, 2)
        self.assertEqual(results, {url: "page" for url in urls})


if __name__ == "__main__":
    unittest.main()
