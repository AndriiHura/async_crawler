import asyncio
import logging

import aiohttp


logger = logging.getLogger(__name__)


class AsyncCrawler:
    def __init__(self, max_concurrent: int = 10, read_timeout: float = 10):
        if not isinstance(max_concurrent, int) or max_concurrent <= 0:
            logger.warning("Inappropriate value for max_concurrent. Set to default max_concurrent = 10")
            max_concurrent = 10

        self.max_concurrent = max_concurrent
        self.read_timeout = read_timeout
        self._session: aiohttp.ClientSession | None = None
        self._semaphore = asyncio.Semaphore(self.max_concurrent)

    async def fetch_url(self, url: str) -> str | None:
        if self._session is None or self._session.closed:
            timeout = aiohttp.ClientTimeout(sock_connect=10, sock_read=self.read_timeout)
            self._session = aiohttp.ClientSession(timeout=timeout)

        try:
            async with self._semaphore:
                logger.info("Starting download: %s", url)
                async with self._session.get(url) as response:
                    response.raise_for_status()
                    content = await response.text()
                logger.info("Download completed: %s", url)
            return content
        except (aiohttp.ClientError, asyncio.TimeoutError) as error:
            logger.warning("Failed to download %s (%s): %s", url, type(error).__name__, error)
            return None

    async def fetch_urls(self, urls: list[str]) -> dict[str, str | None]:
        results = await asyncio.gather(*(self.fetch_url(url) for url in urls))
        return dict(zip(urls, results))

    async def close(self) -> None:
        if self._session is not None:
            await self._session.close()
