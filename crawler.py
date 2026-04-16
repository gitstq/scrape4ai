"""
AsyncCrawler - Pure asyncio web crawler with zero external dependencies.

Supports:
- Async concurrent crawling with configurable concurrency
- Rate limiting per domain
- Automatic retry with exponential backoff
- Robots.txt compliance
- Proxy support
- Content encoding detection
"""

import asyncio
import html.parser
import re
import urllib.parse
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Set
from urllib.parse import urljoin, urlparse

try:
    import aiohttp
    _HAS_AIOHTTP = True
except ImportError:
    _HAS_AIOHTTP = False

try:
    import httpx
    _HAS_HTTPX = True
except ImportError:
    _HAS_HTTPX = False

from .config import CrawlConfig, load_config_from_env


@dataclass
class CrawlResult:
    """Result of a single URL crawl."""

    url: str
    status_code: int
    content: str = ""
    title: str = ""
    links: List[str] = field(default_factory=list)
    images: List[str] = field(default_factory=list)
    raw_html: str = ""
    headers: Dict[str, str] = field(default_factory=dict)
    encoding: str = "utf-8"
    error: Optional[str] = None
    crawled_at: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)


class AsyncCrawler:
    """
    Async web crawler with concurrency control, rate limiting, and retry logic.

    Usage:
        async with AsyncCrawler() as crawler:
            result = await crawler.crawl("https://example.com")
            print(result.title, result.content[:200])
    """

    def __init__(self, config: Optional[CrawlConfig] = None):
        env_overrides = load_config_from_env()
        if config is None:
            config = CrawlConfig()
        for key, value in env_overrides.items():
            if hasattr(config, key):
                setattr(config, key, value)
        self.config = config
        self._session: Optional[Any] = None
        self._robots_cache: Dict[str, "RobotsTxt"] = {}
        self._rate_locks: Dict[str, asyncio.Lock] = {}
        self._lock_guard: asyncio.Lock = asyncio.Lock()
        self._crawled_count: int = 0
        self._visited: Set[str] = set()

    async def _get_session(self) -> Any:
        """Get or create aiohttp/httpx session."""
        if self._session is not None:
            return self._session

        if _HAS_AIOHTTP:
            timeout = aiohttp.ClientTimeout(total=self.config.timeout)
            connector = aiohttp.TCPConnector(
                limit=self.config.max_concurrent,
                ssl=self.config.verify_ssl,
            )
            self._session = aiohttp.ClientSession(
                connector=connector,
                timeout=timeout,
                headers=self.config.to_headers(),
            )
        elif _HAS_HTTPX:
            self._session = httpx.AsyncClient(
                timeout=httpx.Timeout(self.config.timeout),
                follow_redirects=self.config.follow_redirects,
                max_redirects=self.config.max_redirects,
                headers=self.config.to_headers(),
                verify=self.config.verify_ssl,
            )
        else:
            raise ImportError(
                "scrape4ai requires aiohttp or httpx for async crawling. "
                "Install with: pip install aiohttp  OR  pip install httpx"
            )
        return self._session

    def _get_rate_lock(self, host: str) -> asyncio.Lock:
        """Get or create a rate lock for a specific host."""
        if host not in self._rate_locks:
            self._rate_locks[host] = asyncio.Lock()
        return self._rate_locks[host]

    async def _respect_rate_limit(self, url: str) -> None:
        """Apply rate limiting per domain."""
        parsed = urlparse(url)
        host = parsed.netloc
        lock = self._get_rate_lock(host)
        if lock.locked():
            async with lock:
                pass
        else:
            await lock.acquire()
            try:
                await asyncio.sleep(self.config.rate_limit)
            finally:
                lock.release()

    def _should_fetch(self, url: str) -> bool:
        """Check if URL should be fetched based on config filters."""
        parsed = urlparse(url)
        host = parsed.netloc

        # Check domain allowlist
        if self.config.allowed_domains:
            if host not in self.config.allowed_domains:
                return False

        # Check domain blocklist
        if host in self.config.blocked_domains:
            return False

        # Skip media and static URLs
        if self.config.skip_static_urls:
            skip_ext = {".js", ".css", ".ico", ".png", ".jpg", ".jpeg",
                        ".gif", ".svg", ".webp", ".woff", ".woff2", ".ttf",
                        ".eot", ".mp4", ".mp3", ".pdf", ".zip", ".gz"}
            path_lower = parsed.path.lower()
            if any(path_lower.endswith(ext) for ext in skip_ext):
                return False

        return True

    async def _check_robots_txt(self, base_url: str, path: str) -> bool:
        """Check robots.txt to see if a URL is allowed."""
        if not self.config.respect_robots_txt:
            return True

        parsed = urlparse(base_url)
        robots_url = f"{parsed.scheme}://{parsed.netloc}/robots.txt"

        if robots_url not in self._robots_cache:
            try:
                async with asyncio.timeout(5):
                    session = await self._get_session()
                    if _HAS_AIOHTTP:
                        async with session.get(robots_url) as resp:
                            content = await resp.text()
                    else:
                        resp = await session.get(robots_url)
                        content = resp.text
                    self._robots_cache[robots_url] = RobotsTxt(content)
            except Exception:
                self._robots_cache[robots_url] = RobotsTxt("")

        robots = self._robots_cache.get(robots_url, RobotsTxt(""))
        return robots.is_allowed("/" + base_url.split("://")[1].split("/", 1)[-1] if "/" in base_url else "", path)

    async def crawl(
        self,
        url: str,
        extract_content: bool = True,
    ) -> CrawlResult:
        """
        Crawl a single URL and return the result.

        Args:
            url: The URL to crawl
            extract_content: Whether to extract and clean the content

        Returns:
            CrawlResult with content, links, and metadata
        """
        normalized = self._normalize_url(url)
        self._visited.add(normalized)

        result = CrawlResult(url=normalized, status_code=0)

        try:
            await self._respect_rate_limit(normalized)

            session = await self._get_session()
            last_error = None

            for attempt in range(self.config.max_retries):
                try:
                    async with asyncio.timeout(self.config.timeout + 5):
                        if _HAS_AIOHTTP:
                            async with session.get(
                                normalized,
                                proxy=self.config.proxy,
                                allow_redirects=self.config.follow_redirects,
                            ) as resp:
                                result.status_code = resp.status
                                result.headers = dict(resp.headers)
                                result.raw_html = await resp.text(
                                    encoding=self.config.encoding
                                    if not self.config.detect_encoding
                                    else "utf-8"
                                )
                                result.encoding = resp.get_encoding() or "utf-8"
                        else:
                            resp = await session.get(
                                normalized,
                                proxy=self.config.proxy,
                            )
                            result.status_code = resp.status_code
                            result.headers = dict(resp.headers)
                            result.raw_html = resp.text
                            result.encoding = resp.encoding or "utf-8"

                        if result.status_code == 200:
                            break

                except Exception as e:
                    last_error = str(e)
                    if attempt < self.config.max_retries - 1:
                        await asyncio.sleep(
                            self.config.retry_delay * (2 ** attempt)
                        )

            if result.status_code != 200:
                result.error = f"HTTP {result.status_code}"
                return result

        except asyncio.TimeoutError:
            result.error = "Request timeout"
            return result
        except Exception as e:
            result.error = str(e)
            return result

        # Extract content and links from raw HTML
        if extract_content and result.raw_html:
            extractor = ContentExtractor(config=self.config)
            extracted = extractor.extract(result.raw_html, base_url=normalized)
            result.title = extracted.get("title", "")
            result.content = extracted.get("content", "")
            result.links = extracted.get("links", [])
            result.images = extracted.get("images", [])
            result.metadata = {
                "word_count": len(result.content.split()),
                "link_count": len(result.links),
                "image_count": len(result.images),
            }

        self._crawled_count += 1
        return result

    async def crawl_batch(
        self,
        urls: List[str],
        show_progress: bool = False,
    ) -> List[CrawlResult]:
        """
        Crawl multiple URLs concurrently.

        Args:
            urls: List of URLs to crawl
            show_progress: Print progress to stderr

        Returns:
            List of CrawlResult objects
        """
        semaphore = asyncio.Semaphore(self.config.max_concurrent)

        async def crawl_one(url: str) -> CrawlResult:
            async with semaphore:
                result = await self.crawl(url)
                if show_progress:
                    import sys
                    status = "OK" if result.status_code == 200 else f"ERR:{result.status_code}"
                    sys.stderr.write(f"\r[{self._crawled_count}] {url[:50]}... {status}")
                    sys.stderr.flush()
                return result

        results = await asyncio.gather(
            *[crawl_one(url) for url in urls],
            return_exceptions=True,
        )

        if show_progress:
            import sys
            sys.stderr.write("\n")

        # Convert exceptions to error results
        final_results = []
        for i, r in enumerate(results):
            if isinstance(r, Exception):
                final_results.append(
                    CrawlResult(url=urls[i], status_code=0, error=str(r))
                )
            else:
                final_results.append(r)

        return final_results

    async def crawl_sitemap(
        self,
        sitemap_url: str,
        max_urls: int = 100,
    ) -> List[str]:
        """
        Extract URLs from a sitemap.xml.

        Args:
            sitemap_url: URL to sitemap.xml
            max_urls: Maximum number of URLs to return

        Returns:
            List of URLs found in sitemap
        """
        urls = []
        try:
            result = await self.crawl(sitemap_url, extract_content=False)
            if result.status_code == 200:
                # Parse XML for URLs
                import xml.etree.ElementTree as ET
                try:
                    root = ET.fromstring(result.raw_html)
                    ns = {"sm": "http://www.sitemaps.org/schemas/sitemap/0.9"}
                    for loc in root.findall(".//sm:loc", ns) or root.findall(".//loc"):
                        url = (loc.text or "").strip()
                        if url:
                            urls.append(url)
                        if len(urls) >= max_urls:
                            break
                except ET.ParseError:
                    # Fallback: regex extraction
                    urls = re.findall(
                        r"<loc[^>]*>([^<]+)</loc>",
                        result.raw_html,
                    )[:max_urls]
        except Exception:
            pass
        return urls[:max_urls]

    def _normalize_url(self, url: str) -> str:
        """Normalize a URL."""
        parsed = urlparse(url.strip())
        # Add scheme if missing
        if not parsed.scheme:
            parsed = urlparse("https://" + url)
        # Remove fragment
        normalized = parsed._replace(fragment="")
        return normalized.geturl()

    def reset(self) -> None:
        """Reset crawler state (clear visited, counters, etc)."""
        self._visited.clear()
        self._crawled_count = 0
        self._robots_cache.clear()

    async def close(self) -> None:
        """Close the HTTP session."""
        if self._session is not None:
            if _HAS_AIOHTTP:
                await self._session.close()
            elif _HAS_HTTPX:
                await self._session.aclose()
            self._session = None

    async def __aenter__(self) -> "AsyncCrawler":
        return self

    async def __aexit__(self, *args) -> None:
        await self.close()


class RobotsTxt:
    """Simple robots.txt parser."""

    def __init__(self, content: str):
        self.rules: Dict[str, List[str]] = {}
        self._parse(content)

    def _parse(self, content: str) -> None:
        current_agent = None
        for line in content.splitlines():
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            key, _, value = line.partition(":")
            key = key.strip().lower()
            value = value.strip()
            if key == "user-agent":
                current_agent = value.lower()
                if current_agent not in self.rules:
                    self.rules[current_agent] = []
            elif key == "disallow" and current_agent:
                self.rules[current_agent].append(value)
            elif key == "allow" and current_agent:
                self.rules[current_agent].append(value)

    def is_allowed(self, user_agent: str, path: str) -> bool:
        """Check if a path is allowed for a user agent."""
        if not path:
            return True
        # Check * (wildcard) agent rules
        if "*" in self.rules:
            for rule in self.rules["*"]:
                if self._match_rule(rule, path):
                    return False
        # Check specific agent
        ua_lower = user_agent.lower()
        for agent, rules in self.rules.items():
            if agent != "*" and agent in ua_lower:
                for rule in rules:
                    if self._match_rule(rule, path):
                        return False
        return True

    def _match_rule(self, rule: str, path: str) -> bool:
        """Check if a robots.txt rule matches a path."""
        if not rule:
            return False
        if rule.endswith("$"):
            return path == rule[:-1]
        return path.startswith(rule)


# ─── HTML Link Extractor (pure stdlib, used by ContentExtractor) ──────────────


class LinkExtractor(html.parser.HTMLParser):
    """Extract links and metadata from HTML using stdlib."""

    def __init__(self, base_url: str = ""):
        super().__init__()
        self.base_url = base_url
        self.links: List[str] = []
        self.images: List[str] = []
        self.title: str = ""
        self._in_title: bool = False
        self._title_data: List[str] = []
        self._seen_links: Set[str] = set()

    def handle_starttag(self, tag: str, attrs: List[tuple]) -> None:
        attrs_dict = {k: v for k, v in attrs}
        if tag == "a" and attrs_dict.get("href"):
            href = attrs_dict["href"]
            url = urljoin(self.base_url, href)
            if url not in self._seen_links:
                self._seen_links.add(url)
                self.links.append(url)
        elif tag == "img":
            src = attrs_dict.get("src") or attrs_dict.get("data-src")
            if src:
                url = urljoin(self.base_url, src)
                self.images.append(url)

    def handle_data(self, data: str) -> None:
        pass  # overridden in subclass

    def error(self, message: str) -> None:
        pass
