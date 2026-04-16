#!/usr/bin/env python3
"""
scrape4ai CLI - Command-line interface for the web scraper.

Usage:
    scrape4ai crawl <url> [options]
    scrape4ai batch <file> [options]
    scrape4ai sitemap <url> [options]
    scrape4ai doctor

Examples:
    # Crawl a single URL
    scrape4ai crawl https://example.com

    # Crawl with custom concurrency
    scrape4ai crawl https://example.com --max-concurrent 10

    # Batch crawl from a file (one URL per line)
    scrape4ai batch urls.txt --output results/

    # Crawl all URLs from a sitemap
    scrape4ai sitemap https://example.com/sitemap.xml

    # Check installation
    scrape4ai doctor
"""

import argparse
import asyncio
import json
import os
import sys
from pathlib import Path
from typing import List, Optional

from . import __version__
from .crawler import AsyncCrawler
from .config import CrawlConfig
from .extractor import ContentExtractor


def _get_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="scrape4ai",
        description="Lightweight zero-dependency AI web scraper.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    # ── crawl ──────────────────────────────────────────────────────────
    crawl = sub.add_parser("crawl", help="Crawl a single URL")
    crawl.add_argument("url", help="URL to crawl")
    crawl.add_argument("-o", "--output", help="Output file (default: stdout)")
    crawl.add_argument("--format", choices=["md", "json", "txt", "html"],
                       default="md", help="Output format (default: md)")
    crawl.add_argument("--no-links", action="store_true", help="Don't extract links")
    crawl.add_argument("--no-images", action="store_true", help="Don't extract images")
    crawl.add_argument("--timeout", type=int, default=30, help="Request timeout (seconds)")
    crawl.add_argument("--max-retries", type=int, default=3, help="Max retry attempts")
    crawl.add_argument("--user-agent", default=None, help="Custom User-Agent string")
    crawl.add_argument("--proxy", default=None, help="HTTP proxy URL")
    crawl.add_argument("--show-headers", action="store_true", help="Show response headers")
    crawl.add_argument("--raw", action="store_true", help="Output raw HTML")
    crawl.add_argument("--verbose", "-v", action="store_true", help="Verbose output")
    crawl.set_defaults(func=cmd_crawl)

    # ── batch ─────────────────────────────────────────────────────────
    batch = sub.add_parser("batch", help="Batch crawl multiple URLs")
    batch.add_argument("file", help="File with URLs (one per line)")
    batch.add_argument("-o", "--output", default="scrape4ai_output",
                       help="Output directory (default: scrape4ai_output)")
    batch.add_argument("--format", choices=["md", "json"], default="md",
                       help="Output format (default: md)")
    batch.add_argument("--max-concurrent", type=int, default=5,
                       help="Max concurrent requests (default: 5)")
    batch.add_argument("--max-urls", type=int, default=1000,
                       help="Max URLs to process (default: 1000)")
    batch.add_argument("--rate-limit", type=float, default=0.5,
                       help="Seconds between requests per host (default: 0.5)")
    batch.add_argument("--timeout", type=int, default=30, help="Request timeout")
    batch.add_argument("--progress", action="store_true", help="Show progress bar")
    batch.set_defaults(func=cmd_batch)

    # ── sitemap ───────────────────────────────────────────────────────
    sitemap = sub.add_parser("sitemap", help="Extract URLs from sitemap.xml")
    sitemap.add_argument("url", help="URL to sitemap.xml")
    sitemap.add_argument("-o", "--output", help="Output file (default: stdout)")
    sitemap.add_argument("--max-urls", type=int, default=100,
                         help="Max URLs to extract (default: 100)")
    sitemap.set_defaults(func=cmd_sitemap)

    # ── doctor ────────────────────────────────────────────────────────
    doctor = sub.add_parser("doctor", help="Check installation and dependencies")
    doctor.set_defaults(func=cmd_doctor)

    return parser


def _load_urls_from_file(filepath: str) -> List[str]:
    """Load URLs from a file (one per line)."""
    urls = []
    path = Path(filepath)
    if not path.exists():
        raise FileNotFoundError(f"File not found: {filepath}")
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        line = line.strip()
        if line and not line.startswith("#"):
            urls.append(line)
    return urls


def _format_output(result, fmt: str, verbose: bool = False) -> str:
    """Format a CrawlResult for output."""
    if fmt == "json":
        output = {
            "url": result.url,
            "status_code": result.status_code,
            "title": result.title,
            "content": result.content,
            "links": result.links,
            "images": result.images,
            "summary": result.metadata.get("summary", ""),
            "word_count": result.metadata.get("word_count", 0),
            "error": result.error,
        }
        return json.dumps(output, ensure_ascii=False, indent=2)
    elif fmt == "html":
        return result.raw_html
    elif fmt == "txt":
        return result.content
    else:  # md
        lines = []
        if result.title:
            lines.append(f"# {result.title}\n")
        lines.append(f"**URL:** {result.url}\n")
        if result.status_code:
            lines.append(f"**Status:** {result.status_code}\n")
        if result.error:
            lines.append(f"**Error:** {result.error}\n")
        if result.metadata.get("word_count"):
            lines.append(f"**Words:** {result.metadata['word_count']}\n")
        if verbose:
            if result.links:
                lines.append(f"\n## Links ({len(result.links)})\n")
                for link in result.links[:50]:
                    lines.append(f"- {link}")
            if result.images:
                lines.append(f"\n## Images ({len(result.images)})\n")
                for img in result.images[:20]:
                    lines.append(f"- {img}")
        lines.append("\n## Content\n\n")
        lines.append(result.content or "")
        return "\n".join(lines)


async def cmd_crawl(args) -> int:
    """Handle the 'crawl' command."""
    config = CrawlConfig(
        timeout=args.timeout,
        max_retries=args.max_retries,
        extract_links=not args.no_links,
        extract_images=not args.no_images,
        proxy=args.proxy,
    )
    if args.user_agent:
        config.user_agent = args.user_agent

    async with AsyncCrawler(config) as crawler:
        result = await crawler.crawl(args.url, extract_content=not args.raw)

        if args.show_headers and result.headers:
            print("=== Response Headers ===")
            for k, v in result.headers.items():
                print(f"  {k}: {v}")
            print()

        output = _format_output(result, args.format, verbose=args.verbose)

        if args.output:
            Path(args.output).write_text(output, encoding="utf-8")
            if args.verbose:
                print(f"Output written to: {args.output}")
        else:
            print(output)

        if result.error and not args.output:
            return 1

    return 0


async def cmd_batch(args) -> int:
    """Handle the 'batch' command."""
    try:
        urls = _load_urls_from_file(args.file)
    except FileNotFoundError as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1

    if not urls:
        print("No URLs found in file.", file=sys.stderr)
        return 1

    max_urls = min(args.max_urls, len(urls))
    urls = urls[:max_urls]

    output_dir = Path(args.output)
    output_dir.mkdir(parents=True, exist_ok=True)

    print(f"Batch crawling {max_urls} URLs...")
    print(f"Output directory: {output_dir}")
    print(f"Concurrency: {args.max_concurrent}")

    config = CrawlConfig(
        max_concurrent=args.max_concurrent,
        rate_limit=args.rate_limit,
        timeout=args.timeout,
    )

    results = []
    async with AsyncCrawler(config) as crawler:
        results = await crawler.crawl_batch(
            urls,
            show_progress=args.progress,
        )

    # Write results
    success_count = sum(1 for r in results if r.status_code == 200)
    error_count = len(results) - success_count

    for i, result in enumerate(results):
        filename = Path(urllib.parse.urlparse(result.url).path.strip("/").replace("/", "_") or f"page_{i}")
        filename = filename.with_suffix(".md" if args.format == "md" else ".json")

        # Sanitize filename
        safe_name = re.sub(r'[<>:"/\\|?*]', "_", str(filename))[:200]
        if not safe_name or safe_name == "_":
            safe_name = f"url_{i}"
        out_path = output_dir / safe_name

        if args.format == "json":
            content = json.dumps({
                "url": result.url,
                "status": result.status_code,
                "title": result.title,
                "content": result.content,
                "links": result.links,
                "error": result.error,
            }, ensure_ascii=False, indent=2)
        else:
            lines = [f"# {result.title or result.url}\n\n",
                     f"**URL:** {result.url}\n",
                     f"**Status:** {result.status_code}\n"]
            if result.error:
                lines.append(f"**Error:** {result.error}\n")
            lines.append(f"\n{result.content}\n")
            content = "".join(lines)

        out_path.write_text(content, encoding="utf-8", errors="replace")

    # Summary
    summary_path = output_dir / "_summary.json"
    summary_path.write_text(json.dumps({
        "total": len(results),
        "success": success_count,
        "errors": error_count,
        "success_rate": f"{success_count / len(results) * 100:.1f}%",
    }, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"\nDone! {success_count}/{len(results)} succeeded.")
    print(f"Results saved to: {output_dir}")
    print(f"Summary: {summary_path}")

    return 0


async def cmd_sitemap(args) -> int:
    """Handle the 'sitemap' command."""
    config = CrawlConfig(timeout=30)
    async with AsyncCrawler(config) as crawler:
        urls = await crawler.crawl_sitemap(args.url, max_urls=args.max_urls)

    print(f"Found {len(urls)} URLs in sitemap:")
    for url in urls:
        print(f"  {url}")

    if args.output:
        Path(args.output).write_text("\n".join(urls), encoding="utf-8")
        print(f"\nSaved to: {args.output}")

    return 0


def cmd_doctor(args) -> int:
    """Handle the 'doctor' command."""
    import platform
    print("=== scrape4ai Doctor ===\n")
    print(f"  Version:   {__version__}")
    print(f"  Python:    {sys.version.split()[0]}")
    print(f"  Platform:  {platform.system()} {platform.release()}")
    print(f"  Path:      {sys.executable}\n")

    # Check dependencies
    deps_status = []

    try:
        import aiohttp
        deps_status.append(("aiohttp", True, aiohttp.__version__))
    except ImportError:
        deps_status.append(("aiohttp", False, "not installed"))

    try:
        import httpx
        deps_status.append(("httpx", True, httpx.__version__))
    except ImportError:
        deps_status.append(("httpx", False, "not installed"))

    print("  Dependencies:")
    all_ok = True
    for name, installed, version in deps_status:
        status = "OK" if installed else "MISSING"
        mark = "[+]" if installed else "[-]"
        print(f"    {mark} {name:12s} {status:8s} {version or ''}")
        if not installed:
            all_ok = False

    if not any(d[1] for d in deps_status):
        print("\n  [!] ERROR: No HTTP library found!")
        print("  Install one of:")
        print("    pip install aiohttp   # Recommended (async)")
        print("    pip install httpx     # Alternative")
        return 1

    print("\n  Installation: OK")
    return 0


def main(argv: Optional[List[str]] = None) -> int:
    """Main entry point."""
    parser = _get_parser()
    args = parser.parse_args(argv)

    if hasattr(args, "func"):
        result = args.func(args)
        if asyncio.iscoroutine(result):
            try:
                return asyncio.run(result)
            except KeyboardInterrupt:
                print("\nInterrupted.", file=sys.stderr)
                return 130
        return result

    return 0


if __name__ == "__main__":
    sys.exit(main())
