#!/usr/bin/env python3
"""Basic scrape4ai usage example."""

import asyncio
from scrape4ai import AsyncCrawler, ContentExtractor


async def main():
    # Create crawler instance
    async with AsyncCrawler() as crawler:
        # Crawl a single URL
        result = await crawler.crawl("https://example.com")

        if result.error:
            print(f"Error: {result.error}")
            return

        print(f"Title: {result.title}")
        print(f"URL: {result.url}")
        print(f"Status: {result.status_code}")
        print(f"Words: {result.metadata.get('word_count', 0)}")
        print(f"Links: {len(result.links)}")
        print(f"\nContent preview:\n{result.content[:500]}")


if __name__ == "__main__":
    asyncio.run(main())
