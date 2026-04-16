"""Configuration and defaults for scrape4ai."""

import os
from dataclasses import dataclass, field
from typing import List, Optional


@dataclass
class CrawlConfig:
    """Configuration for AsyncCrawler."""

    # Request settings
    timeout: int = 30
    max_retries: int = 3
    retry_delay: float = 1.0
    follow_redirects: bool = True
    max_redirects: int = 5
    user_agent: str = (
        "scrape4ai/1.0 (+https://github.com/gitstq/scrape4ai) "
        "(python/asyncio)"
    )

    # Concurrency
    max_concurrent: int = 5
    rate_limit: float = 0.5  # seconds between requests per host

    # Content extraction
    extract_images: bool = False
    extract_links: bool = True
    min_content_length: int = 100
    max_content_length: int = 500_000

    # Crawl scope
    allowed_domains: Optional[List[str]] = None
    blocked_domains: Optional[List[str]] = None
    respect_robots_txt: bool = True

    # Output
    encoding: str = "utf-8"
    detect_encoding: bool = True

    # Filters
    skip_media_urls: bool = True
    skip_static_urls: bool = True  # js, css, img

    # Proxy (optional)
    proxy: Optional[str] = None

    # Headers
    extra_headers: dict = field(default_factory=dict)

    # SSL
    verify_ssl: bool = True

    def __post_init__(self):
        if self.allowed_domains is None:
            self.allowed_domains = []
        if self.blocked_domains is None:
            self.blocked_domains = []

    def to_headers(self) -> dict:
        """Build request headers."""
        headers = {
            "User-Agent": self.user_agent,
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "en-US,en;q=0.9,zh-CN;q=0.8,zh;q=0.7",
            "Accept-Encoding": "gzip, deflate",
            "DNT": "1",
            "Connection": "keep-alive",
            "Upgrade-Insecure-Requests": "1",
        }
        headers.update(self.extra_headers)
        return headers


# Environment variable overrides
def load_config_from_env() -> dict:
    """Load configuration overrides from environment variables."""
    config = {}
    if os.environ.get("SCRAPE4AI_TIMEOUT"):
        config["timeout"] = int(os.environ["SCRAPE4AI_TIMEOUT"])
    if os.environ.get("SCRAPE4AI_MAX_CONCURRENT"):
        config["max_concurrent"] = int(os.environ["SCRAPE4AI_MAX_CONCURRENT"])
    if os.environ.get("SCRAPE4AI_RATE_LIMIT"):
        config["rate_limit"] = float(os.environ["SCRAPE4AI_RATE_LIMIT"])
    if os.environ.get("SCRAPE4AI_PROXY"):
        config["proxy"] = os.environ["SCRAPE4AI_PROXY"]
    if os.environ.get("SCRAPE4AI_USER_AGENT"):
        config["user_agent"] = os.environ["SCRAPE4AI_USER_AGENT"]
    if os.environ.get("SCRAPE4AI_ROBOTS_TXT"):
        config["respect_robots_txt"] = os.environ["SCRAPE4AI_ROBOTS_TXT"].lower() in ("1", "true", "yes")
    return config
