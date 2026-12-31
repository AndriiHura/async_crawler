import asyncio
import logging

import aiohttp


logger = logging.getLogger(__name__)


class AsyncCrawler:
    def __init__(self, max_concurrent: int = 10):
        self.max_concurrent = max_concurrent
        self._session: aiohttp.ClientSession | None = None

    async def fetch_url(self, url: str) -> str | None:
        if self._session is None or self._session.closed:
            timeout = aiohttp.ClientTimeout(sock_connect=10, sock_read=10)
            self._session = aiohttp.ClientSession(timeout=timeout)

        logger.info("Starting download: %s", url)
        try:
            async with self._session.get(url) as response:
                response.raise_for_status()
                content = await response.text()
            logger.info("Download completed: %s", url)
            return content
        except (aiohttp.ClientError, asyncio.TimeoutError) as error:
            logger.warning("Failed to download %s (%s): %s", url, type(error).__name__, error)
            return None

    async def fetch_urls(self, url: list[str]) -> dict[str, list[str]]:
        pass

    async def close(self) -> None:
        if self._session is not None:
            await self._session.close()
