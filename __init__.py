"""scrape4ai - Lightweight zero-dependency AI web scraper."""

__version__ = "1.0.0"
__author__ = "gitstq"
__license__ = "MIT"

from .crawler import AsyncCrawler
from .extractor import ContentExtractor

__all__ = ["AsyncCrawler", "ContentExtractor", "__version__"]
