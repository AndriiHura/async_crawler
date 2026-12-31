import asyncio
import json
import logging
from pathlib import Path
from time import perf_counter

from async_crawler import AsyncCrawler


logger = logging.getLogger(__name__)
URLS_FILE = Path(__file__).with_name("urls.json")


def generate_book_urls(page_count: int, repeat_count: int = 0) -> list[str]:
    if not 0 <= page_count <= 50:
        raise ValueError("page_count must be between 0 and 50")
    if repeat_count < 0 or (page_count == 0 and repeat_count > 0):
        raise ValueError("repeat_count requires at least one page and cannot be negative")
    base_url = "https://books.toscrape.com/catalogue/page-"
    pages = [f"{base_url}{page}.html" for page in range(1, page_count + 1)]
    repeated_pages = [
        f"{pages[(run - 1) % page_count]}?run={run}"
        for run in range(1, repeat_count + 1)
    ]
    return pages + repeated_pages


async def run_demo(urls: list[str], max_concurrent: int) -> float:
    crawler = AsyncCrawler(max_concurrent=max_concurrent, read_timeout=1)
    start = perf_counter()

    try:
        results = await crawler.fetch_urls(urls)
    finally:
        await crawler.close()

    elapsed = perf_counter() - start

    logger.info("Concurrency limit: %s", max_concurrent)
    for url, content in results.items():
        status = "success" if content is not None else "failed"
        logger.info("%s: %s", status, url)
    logger.info("Total time: %.2f seconds", elapsed)
    return elapsed


async def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    with URLS_FILE.open(encoding="utf-8") as file:
        test_urls = json.load(file)
    urls = generate_book_urls(page_count=50, repeat_count=80) + test_urls

    sequential = await run_demo(urls, max_concurrent=1)
    parallel = await run_demo(urls, max_concurrent=10)
    logger.info("Sequential: %.2fs; parallel: %.2fs", sequential, parallel)


if __name__ == '__main__':
    asyncio.run(main())

