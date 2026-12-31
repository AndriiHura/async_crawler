import asyncio
import json
import logging
from pathlib import Path
from time import perf_counter

from async_crawler import AsyncCrawler

logger = logging.getLogger(__name__)
URLS_FILE = Path(__file__).with_name("urls.json")
BOOKS_BASE_URL = "https://books.toscrape.com/catalogue/page-"
CATALOGUE_PAGE_COUNT = 50
TIMEOUT_URLS = [
    "https://httpbin.org/delay/3?check=1",
    "https://httpbin.org/delay/3?check=2",
]


def generate_book_urls(page_count: int, repeat_count: int = 0) -> list[str]:
    """Generate catalogue URLs and optional uniquely addressed repeats."""
    if not 0 <= page_count <= CATALOGUE_PAGE_COUNT:
        raise ValueError(f"page_count must be between 0 and {CATALOGUE_PAGE_COUNT}")
    if repeat_count < 0 or (page_count == 0 and repeat_count > 0):
        raise ValueError("repeat_count requires at least one page and cannot be negative")
    pages = [f"{BOOKS_BASE_URL}{page}.html" for page in range(1, page_count + 1)]
    repeated_pages = [
        f"{pages[(run - 1) % page_count]}?run={run}"
        for run in range(1, repeat_count + 1)
    ]
    return pages + repeated_pages


async def run_demo(urls: list[str], max_concurrent: int, read_timeout: float = 10) -> float:
    crawler = AsyncCrawler(max_concurrent=max_concurrent, read_timeout=read_timeout)
    start = perf_counter()

    try:
        results = await crawler.fetch_urls(urls)
    finally:
        await crawler.close()

    elapsed = perf_counter() - start

    logger.info("Concurrency limit: %s; read timeout: %s seconds", max_concurrent, read_timeout)
    for url, content in results.items():
        status = "success" if content is not None else "failed"
        logger.info("%s: %s", status, url)
    logger.info("Total time: %.2f seconds", elapsed)
    return elapsed


async def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    with URLS_FILE.open(encoding="utf-8") as file:
        test_urls = json.load(file)
    urls = generate_book_urls(page_count=CATALOGUE_PAGE_COUNT, repeat_count=80) + test_urls

    sequential = await run_demo(urls, max_concurrent=1)
    parallel = await run_demo(urls, max_concurrent=10)
    logger.info("Sequential: %.2fs; parallel: %.2fs", sequential, parallel)

    logger.info("Checking read timeouts")
    await run_demo(TIMEOUT_URLS, max_concurrent=2, read_timeout=2)


if __name__ == '__main__':
    asyncio.run(main())
