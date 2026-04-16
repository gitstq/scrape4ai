# scrape4ai

> Lightweight zero-dependency AI web scraper — fast content extraction for LLM, RAG pipelines, and data workflows.

[English](./README_en.md) | [繁體中文](./README_zh_TW.md) | [简体中文](./README.md)

---

## 🎉 Introduction

**scrape4ai** is a lightweight web scraping tool designed specifically for AI applications. Built with pure Python asyncio, it requires zero external dependencies (core modules use only Python stdlib), making it truly plug-and-play.

The scraped content is clean, structured, and immediately usable for LLM inference, RAG knowledge bases, and data analysis pipelines.

**Inspiration:** Based on the product philosophy of [crawl4ai](https://github.com/unclecode/crawl4ai) (LLM-friendly web crawler), but with a completely different technical approach — pure Python stdlib + asyncio, no browser kernel required. Focused on maximum lightweight design and ease of use.

---

## ✨ Key Features

- 🪶 **Zero External Dependencies**: Core uses only Python standard library (asyncio, html.parser, urllib). No Playwright, Selenium, or browser automation needed.
- ⚡ **Async Concurrency**: Built on asyncio, supports configurable concurrent requests
- 📄 **LLM-Ready Output**: Automatically converts HTML to clean Markdown with headings, tables, and code blocks preserved
- 🔗 **Smart Link Extraction**: Extracts and normalizes all page links, converts relative URLs to absolute
- 🚫 **Tracking Parameter Removal**: Auto-strips UTM, fbclid, gclid tracking parameters
- 🛡️ **Robots.txt Compliance**: Respects robots.txt by default, configurable
- 🔄 **Auto Retry**: Exponential backoff retry mechanism with configurable attempts
- 🌐 **Proxy Support**: HTTP and SOCKS proxy support
- ⏱️ **Per-Domain Rate Limiting**: Configurable delay between requests per domain to avoid blocking
- ⚙️ **CLI + API Dual Interface**: Both command-line tool and Python API available
- 📊 **Sitemap Support**: Extract all URLs from sitemap.xml in one command
- 🇨🇳 **Chinese Encoding Optimization**: Auto-detects and fixes GBK/UTF-8 encoding issues

---

## 🚀 Quick Start

### Requirements

- Python 3.8+
- Recommended: `aiohttp` for best async performance

### Installation

```bash
# Recommended: with aiohttp for best performance
pip install scrape4ai aiohttp

# From source
git clone https://github.com/gitstq/scrape4ai.git
cd scrape4ai
pip install -e .

# Windows users (Chinese mirrors)
pip install scrape4ai aiohttp -i https://mirrors.aliyun.com/pypi/simple/
```

### Python API

```python
import asyncio
from scrape4ai import AsyncCrawler

async def main():
    async with AsyncCrawler() as crawler:
        result = await crawler.crawl("https://example.com")

        print(f"Title: {result.title}")
        print(f"Status: {result.status_code}")
        print(f"Word count: {result.metadata.get('word_count', 0)}")
        print(f"Links found: {len(result.links)}")
        print("\nContent preview:")
        print(result.content[:500])

asyncio.run(main())
```

### CLI Usage

```bash
# Scrape a single URL (outputs Markdown)
scrape4ai crawl https://example.com

# Output as JSON
scrape4ai crawl https://example.com --format json

# Show response headers
scrape4ai crawl https://example.com --show-headers

# Batch crawl (one URL per line in file)
scrape4ai batch urls.txt --output results/

# Extract URLs from sitemap
scrape4ai sitemap https://example.com/sitemap.xml

# Check installation
scrape4ai doctor
```

### Batch Crawling

```python
import asyncio
from scrape4ai import AsyncCrawler
from scrape4ai.config import CrawlConfig

async def main():
    urls = [
        "https://example.com",
        "https://httpbin.org/html",
        "https://www.python.org/",
    ]

    config = CrawlConfig(
        max_concurrent=5,   # Max concurrent requests
        rate_limit=1.0,     # Seconds between requests per host
        timeout=20,         # Request timeout in seconds
    )

    async with AsyncCrawler(config) as crawler:
        results = await crawler.crawl_batch(urls, show_progress=True)

        for result in results:
            if result.status_code == 200:
                print(f"[OK] {result.title or result.url}")
            else:
                print(f"[ERR] {result.url} -> {result.error}")

asyncio.run(main())
```

---

## 📖 Usage Guide

### Configuration Options

```python
from scrape4ai.config import CrawlConfig

config = CrawlConfig(
    timeout=30,                    # Request timeout (seconds)
    max_retries=3,                 # Max retry attempts
    max_concurrent=5,              # Max concurrent requests
    rate_limit=0.5,                # Seconds between requests per host
    extract_images=True,           # Extract image URLs
    respect_robots_txt=True,       # Respect robots.txt
    user_agent="MyBot/1.0",        # Custom User-Agent
    proxy="http://proxy:8080",     # HTTP proxy
    verify_ssl=True,               # Verify SSL certificates
    blocked_domains=["ads.example.com"],  # Blocked domains
    extra_headers={"X-Custom": "value"},  # Custom headers
)
```

### Environment Variables

```bash
export SCRAPE4AI_TIMEOUT=60
export SCRAPE4AI_MAX_CONCURRENT=10
export SCRAPE4AI_RATE_LIMIT=1.0
export SCRAPE4AI_PROXY=http://proxy:8080
export SCRAPE4AI_USER_AGENT="MyBot/1.0"
export SCRAPE4AI_ROBOTS_TXT=false
```

### CrawlResult Fields

| Field | Type | Description |
|-------|------|-------------|
| `url` | str | Actual crawled URL |
| `status_code` | int | HTTP status code |
| `title` | str | Page title |
| `content` | str | Cleaned Markdown content |
| `raw_html` | str | Raw HTML response |
| `links` | List[str] | All extracted external links |
| `images` | List[str] | All extracted image URLs |
| `error` | str | Error message (if any) |
| `metadata` | dict | Additional info (word count, etc.) |

---

## 💡 Design Philosophy

### Why scrape4ai?

Existing web scrapers fall into two categories:

1. **Heavy Browser Automation** (Playwright/Selenium/Puppeteer)
   - Pros: Handles JS rendering, any page logic
   - Cons: Heavy dependency (GB+), slow startup, high resource usage, poor Python async support

2. **Lightweight HTTP Scrapers** (requests/httpx)
   - Pros: Lightweight, fast, easy to use
   - Cons: No content extraction built-in, requires manual HTML parsing

**scrape4ai's position:** Fills the gap — as lightweight as requests, but with built-in content extraction, directly outputting LLM-Ready Markdown.

### Tech Stack

- **asyncio**: Native async I/O for high concurrency
- **Standard library first**: Only introduces aiohttp/httpx when needed
- **HTMLParser**: Pure stdlib HTML parsing, no BeautifulSoup dependency
- **Dataclass**: Clean configuration management
- **CLI + API dual interface**: Covers both scripting and programmatic use

### Architecture

```
scrape4ai/
├── __init__.py        # Public API
├── __version__.py     # Version info
├── config.py          # Configuration (CrawlConfig dataclass)
├── crawler.py          # Async crawler engine
│   ├── AsyncCrawler   # Core crawler class
│   ├── CrawlResult    # Result data class
│   └── RobotsTxt      # Robots.txt parser
├── extractor.py        # HTML → Markdown extractor
│   ├── ContentExtractor  # Main extractor
│   └── MarkdownBuilder   # HTML→Markdown state machine
└── cli.py              # Command-line tool
```

### Roadmap

- [ ] JavaScript rendering mode (optional Playwright backend)
- [ ] Incremental crawling (resume from checkpoint)
- [ ] Storage backends (MongoDB/PostgreSQL)
- [ ] More output formats (JSON-Lines, Ndjson)
- [ ] Deep crawl mode (auto-discover and crawl sub-pages)
- [ ] Content deduplication (Simhash/MinHash)
- [ ] Smarter table extraction
- [ ] Performance benchmark suite

---

## 📦 Deployment

### Build Package

```bash
pip install build
python -m build
```

### Docker

```dockerfile
FROM python:3.12-slim
WORKDIR /app
RUN pip install scrape4ai[aiohttp]
COPY urls.txt /app/
RUN scrape4ai batch urls.txt --output /app/results
CMD ["sleep", "infinity"]
```

---

## 🤝 Contributing

Issues and Pull Requests are welcome!

```bash
git clone https://github.com/gitstq/scrape4ai.git
cd scrape4ai
pip install -e ".[dev]"
pytest tests/ -v
```

Commits follow [Conventional Commits](https://www.conventionalcommits.org/).

---

## 📄 License

MIT License — see [LICENSE](./LICENSE).
