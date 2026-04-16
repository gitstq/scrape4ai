"""Tests for AsyncCrawler."""

import pytest
from scrape4ai.crawler import AsyncCrawler, RobotsTxt, CrawlResult
from scrape4ai.config import CrawlConfig


class TestRobotsTxt:
    """Test Robots.txt parser."""

    def test_allow_all(self):
        """Test robots.txt that allows everything."""
        robots = RobotsTxt("")
        assert robots.is_allowed("*", "/any/path") is True

    def test_disallow_specific(self):
        """Test disallow specific paths."""
        content = "User-agent: *\nDisallow: /private/\nDisallow: /admin/"
        robots = RobotsTxt(content)
        assert robots.is_allowed("*", "/public/page") is True
        assert robots.is_allowed("*", "/private/secret") is False
        assert robots.is_allowed("*", "/admin/login") is False

    def test_wildcard_agent(self):
        """Test wildcard agent rules."""
        content = "User-agent: *\nDisallow: /tmp/\nUser-agent: BadBot\nDisallow: /"
        robots = RobotsTxt(content)
        assert robots.is_allowed("GoodBot", "/tmp/file") is False
        assert robots.is_allowed("GoodBot", "/allowed") is True
        assert robots.is_allowed("BadBot", "/anything") is False


class TestAsyncCrawler:
    """Test AsyncCrawler."""

    def test_config_defaults(self):
        """Test default configuration."""
        config = CrawlConfig()
        assert config.timeout == 30
        assert config.max_retries == 3
        assert config.max_concurrent == 5
        assert config.rate_limit == 0.5
        assert config.respect_robots_txt is True

    def test_config_headers(self):
        """Test header generation."""
        config = CrawlConfig(user_agent="TestBot/1.0")
        headers = config.to_headers()
        assert headers["User-Agent"] == "TestBot/1.0"
        assert "Accept" in headers

    def test_should_fetch_static_urls(self):
        """Test static URL filtering."""
        config = CrawlConfig(skip_static_urls=True)
        crawler = AsyncCrawler(config)
        assert crawler._should_fetch("https://example.com/style.css") is False
        assert crawler._should_fetch("https://example.com/app.js") is False
        assert crawler._should_fetch("https://example.com/page.html") is True

    def test_should_fetch_blocked_domains(self):
        """Test domain blocking."""
        config = CrawlConfig(blocked_domains=["ads.example.com"])
        crawler = AsyncCrawler(config)
        assert crawler._should_fetch("https://ads.example.com/banner.png") is False
        assert crawler._should_fetch("https://blog.example.com/page") is True

    def test_normalize_url(self):
        """Test URL normalization."""
        crawler = AsyncCrawler()
        assert crawler._normalize_url("https://example.com/page") == "https://example.com/page"
        assert crawler._normalize_url("  https://example.com/page  ") == "https://example.com/page"
        assert crawler._normalize_url("example.com/page") == "https://example.com/page"
        assert crawler._normalize_url("https://example.com/page#section") == "https://example.com/page"

    def test_crawl_result_dataclass(self):
        """Test CrawlResult structure."""
        result = CrawlResult(
            url="https://example.com",
            status_code=200,
            content="Hello",
            title="Test",
            links=["https://example.com/1"],
            error=None,
        )
        assert result.url == "https://example.com"
        assert result.status_code == 200
        assert result.content == "Hello"
        assert result.error is None

    def test_crawl_result_error(self):
        """Test CrawlResult with error."""
        result = CrawlResult(
            url="https://example.com",
            status_code=0,
            error="Connection refused",
        )
        assert result.error == "Connection refused"
        assert result.content == ""

    def test_config_from_env(self):
        """Test loading config from environment."""
        import os
        os.environ["SCRAPE4AI_TIMEOUT"] = "60"
        os.environ["SCRAPE4AI_MAX_CONCURRENT"] = "10"
        from scrape4ai.config import load_config_from_env
        env_config = load_config_from_env()
        assert env_config["timeout"] == 60
        assert env_config["max_concurrent"] == 10
        del os.environ["SCRAPE4AI_TIMEOUT"]
        del os.environ["SCRAPE4AI_MAX_CONCURRENT"]

    def test_reset(self):
        """Test crawler reset."""
        crawler = AsyncCrawler()
        crawler._visited.add("https://example.com")
        crawler._crawled_count = 5
        crawler.reset()
        assert len(crawler._visited) == 0
        assert crawler._crawled_count == 0


class TestCrawlConfig:
    """Test CrawlConfig dataclass."""

    def test_default_values(self):
        """Test default config values."""
        config = CrawlConfig()
        assert config.timeout == 30
        assert config.max_retries == 3
        assert config.rate_limit == 0.5
        assert config.user_agent.startswith("scrape4ai")

    def test_custom_values(self):
        """Test custom config values."""
        config = CrawlConfig(
            timeout=60,
            max_concurrent=20,
            proxy="http://proxy.example.com:8080",
        )
        assert config.timeout == 60
        assert config.max_concurrent == 20
        assert config.proxy == "http://proxy.example.com:8080"

    def test_allowed_domains(self):
        """Test domain allowlist."""
        config = CrawlConfig(allowed_domains=["example.com", "test.com"])
        crawler = AsyncCrawler(config)
        assert crawler._should_fetch("https://example.com/page") is True
        assert crawler._should_fetch("https://other.com/page") is False
