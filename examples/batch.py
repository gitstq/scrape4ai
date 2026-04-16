#!/usr/bin/env python3
"""Batch crawling example with scrape4ai."""

import asyncio
import json
from pathlib import Path
from scrape4ai import AsyncCrawler
from scrape4ai.config import CrawlConfig


async def main():
    # URLs to crawl
    urls = [
        "https://example.com",
        "https://httpbin.org/html",
        "https://www.python.org/",
    ]

    # Configure crawler for batch operation
    config = CrawlConfig(
        max_concurrent=5,
        rate_limit=1.0,  # 1 second between requests per host
        timeout=20,
        max_retries=2,
    )

    async with AsyncCrawler(config) as crawler:
        # Crawl all URLs concurrently
        print(f"Crawling {len(urls)} URLs...")
        results = await crawler.crawl_batch(urls, show_progress=True)

        # Process results
        output_dir = Path("scrape4ai_output")
        output_dir.mkdir(exist_ok=True)

        success = 0
        for i, result in enumerate(results):
            if result.status_code == 200:
                success += 1
                # Save content
                out_file = output_dir / f"result_{i}.json"
                out_file.write_text(
                    json.dumps({
                        "url": result.url,
                        "title": result.title,
                        "content": result.content[:1000],  # First 1000 chars
                        "links": result.links[:20],
                        "word_count": result.metadata.get("word_count", 0),
                    }, ensure_ascii=False, indent=2),
                    encoding="utf-8"
                )
                print(f"  [OK] {result.url} -> {result.title or 'No title'}")
            else:
                print(f"  [ERR] {result.url} -> {result.error}")

        print(f"\nSuccess: {success}/{len(results)}")
        print(f"Results saved to: {output_dir}")


if __name__ == "__main__":
    asyncio.run(main())
