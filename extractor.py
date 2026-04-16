"""
ContentExtractor - LLM-friendly HTML to Markdown extractor.

Pure Python implementation using only standard library.
Optimized for AI/RAG use cases.
"""

import html.parser
import re
import urllib.parse
from typing import Any, Dict, List, Optional
from .config import CrawlConfig


class ContentExtractor:
    """
    Extract clean, LLM-ready Markdown content from HTML.

    Features:
    - Removes scripts, styles, ads, navigation
    - Preserves semantic structure (headings, lists, tables, code blocks)
    - Fixes common encoding issues (Chinese GBK, etc.)
    - Strips tracking params from URLs
    - Configurable content filters
    """

    # Tags that contain actual content
    CONTENT_TAGS = {
        "article", "main", "section", "div", "p", "h1", "h2", "h3",
        "h4", "h5", "h6", "li", "td", "th", "tr", "blockquote",
        "pre", "code", "span", "a", "em", "strong", "b", "i",
        "ul", "ol", "dl", "dt", "dd", "table", "thead", "tbody",
        "tfoot", "figure", "figcaption", "details", "summary",
    }

    # Tags to completely remove (no content extraction)
    REMOVE_TAGS = {
        "script", "style", "noscript", "iframe", "object", "embed",
        "applet", "link", "meta", "head", "header", "footer",
        "nav", "aside", "form", "input", "button", "select",
        "textarea", "label", "canvas", "svg", "video", "audio",
        "source", "track", "area", "map", "base", "bgsound",
        "comment", "template",
    }

    # Chinese/Asian language patterns that need special handling
    CJK_PATTERNS = re.compile(
        r"[\u4e00-\u9fff\u3040-\u309f\u30a0-\u30ff"
        r"\uac00-\ud7af\u0800-\u4e00]"
    )

    def _extract_title(self, html: str) -> str:
        """Extract title from HTML before processing."""
        # Try <title> tag
        match = re.search(r"<title[^>]*>([^<]+)</title>", html, re.IGNORECASE)
        if match:
            return match.group(1).strip()
        # Try <meta og:title>
        match = re.search(
            r'<meta[^>]+property=["\']og:title["\'][^>]+content=["\']([^"\']+)["\']',
            html, re.IGNORECASE,
        )
        if match:
            return match.group(1).strip()
        # Try alternate og:title meta order
        match = re.search(
            r'<meta[^>]+content=["\']([^"\']+)["\'][^>]+property=["\']og:title["\']',
            html, re.IGNORECASE,
        )
        if match:
            return match.group(1).strip()
        return ""

    def __init__(self, config: Optional[CrawlConfig] = None):
        self.config = config or CrawlConfig()

    def extract(
        self,
        html: str,
        base_url: str = "",
    ) -> Dict[str, Any]:
        """
        Extract structured content from HTML.

        Args:
            html: Raw HTML string
            base_url: Base URL for resolving relative links

        Returns:
            Dictionary with:
            - title: Page title
            - content: Clean Markdown content
            - links: List of absolute URLs
            - images: List of image URLs
            - summary: Auto-generated one-line summary
            - metadata: Additional extracted metadata
        """
        # Step 0: Extract title from <title> tag before processing
        title = self._extract_title(html)

        # Step 1: Pre-process HTML
        html = self._preprocess(html, base_url)

        # Step 2: Remove unwanted elements
        html = self._remove_unwanted(html)

        # Step 3: Parse and extract content
        parser = MarkdownBuilder(base_url=base_url, config=self.config)
        try:
            parser.feed(html)
        except Exception:
            pass

        content = parser.get_markdown()

        # Step 4: Post-process
        content = self._postprocess(content)

        # Step 5: Enforce length limits
        if len(content) > self.config.max_content_length:
            content = content[: self.config.max_content_length]
            # Try to truncate at paragraph boundary
            last_newline = content.rfind("\n\n")
            if last_newline > self.config.max_content_length // 2:
                content = content[:last_newline]

        # Filter short content
        if len(content.strip()) < self.config.min_content_length:
            content = content.strip()

        # Summary
        summary = self._generate_summary(content)

        return {
            "title": title or parser.title or "",
            "content": content,
            "links": parser.links,
            "images": parser.images,
            "summary": summary,
            "metadata": {
                "word_count": len(content.split()),
                "char_count": len(content),
                "link_count": len(parser.links),
                "image_count": len(parser.images),
                "has_cjk": bool(self.CJK_PATTERNS.search(content)),
            },
        }

    def _preprocess(self, html: str, base_url: str) -> str:
        """Pre-process HTML before parsing."""
        # Fix common encoding issues
        html = html.replace("\r\n", "\n")

        # Remove HTML comments
        html = re.sub(r"<!--[\s\S]*?-->", "", html)

        # Remove CDATA sections
        html = re.sub(r"<!\[CDATA\[[\s\S]*?\]\]>", "", html)

        # Fix relative URLs (basic)
        if base_url:
            parsed = urllib.parse.urlparse(base_url)
            base = f"{parsed.scheme}://{parsed.netloc}"

            # Fix src without protocol
            html = re.sub(r'(src|href)="//', rf'\1="{base}', html)
            html = re.sub(r'(src|href)="/', rf'\1="{base}/', html)

        # Remove tracking params from links
        tracking_params = {
            "utm_source", "utm_medium", "utm_campaign", "utm_term",
            "utm_content", "utm_id", "ref", "source", "via",
            "fbclid", "gclid", "mc_cid", "mc_eid",
        }
        for param in tracking_params:
            html = re.sub(
                rf"([?&])({re.escape(param)}=[^&\"'\s]+)",
                r"\1",
                html,
                flags=re.IGNORECASE,
            )

        # Normalize whitespace
        html = re.sub(r"[ \t]+", " ", html)
        html = re.sub(r"\n{3,}", "\n\n", html)

        return html

    def _remove_unwanted(self, html: str) -> str:
        """Remove unwanted HTML elements."""
        # Remove specific tags entirely
        for tag in self.REMOVE_TAGS:
            # Self-closing and with content
            html = re.sub(
                rf"<(?:{tag})[\s\S]*?</(?:{tag})>",
                "",
                html,
                flags=re.IGNORECASE,
            )
            html = re.sub(
                rf"<(?:{tag})\b[^>]*>",
                "",
                html,
                flags=re.IGNORECASE,
            )

        # Remove empty tags
        html = re.sub(r"<(\w+)[^>]*>\s*</\1>", "", html, flags=re.IGNORECASE)

        return html

    def _postprocess(self, content: str) -> str:
        """Post-process extracted Markdown."""
        # Fix multiple blank lines
        content = re.sub(r"\n{3,}", "\n\n", content)

        # Fix missing blank lines before headings
        content = re.sub(r"\n(#{1,6} )", r"\n\n\1", content)

        # Fix missing blank lines before code blocks
        content = re.sub(r"\n(```)", r"\n\n\1", content)

        # Fix list item spacing
        content = re.sub(r"\n\n([-*+]) ", r"\n\1 ", content)

        # Remove trailing whitespace on lines
        lines = [line.rstrip() for line in content.splitlines()]
        content = "\n".join(lines)

        # Trim
        content = content.strip()

        return content

    def _generate_summary(self, content: str, max_length: int = 200) -> str:
        """Generate a one-line summary from content."""
        if not content:
            return ""

        # Take first meaningful paragraph
        paragraphs = re.split(r"\n\n+", content)
        first_para = ""
        for para in paragraphs:
            para = para.strip()
            if len(para) > 30 and not para.startswith("#"):
                first_para = para
                break

        if not first_para:
            first_para = content.split("\n")[0] if content else ""

        # Truncate at word boundary
        if len(first_para) > max_length:
            truncated = first_para[:max_length]
            last_space = truncated.rfind(" ")
            if last_space > max_length * 0.5:
                truncated = truncated[:last_space]
            first_para = truncated + "..."

        return first_para


class MarkdownBuilder(html.parser.HTMLParser):
    """Build Markdown from HTML using Python's stdlib HTMLParser."""

    BLOCK_TAGS = {
        "p", "div", "h1", "h2", "h3", "h4", "h5", "h6",
        "blockquote", "pre", "ul", "ol", "li", "tr",
        "table", "thead", "tbody", "tfoot", "article",
        "section", "main", "header", "footer", "nav",
        "aside", "figure", "figcaption", "details",
    }

    def __init__(self, base_url: str = "", config: Optional[CrawlConfig] = None):
        super().__init__()
        self.base_url = base_url
        self.config = config or CrawlConfig()
        self._result: List[str] = []
        self._in_code_block = False
        self._code_lang = ""
        self._code_buffer: List[str] = []
        self._in_pre = False
        self._list_stack: List[str] = []
        self._table_row: List[str] = []
        self._in_table = False
        self._link_stack: List[str] = []
        self._title: str = ""
        self._meta_description: str = ""
        self.links: List[str] = []
        self.images: List[str] = []
        self._seen_links: set = set()
        self._tag_stack: List[str] = []
        self._skip_depth = 0

    @property
    def title(self) -> str:
        return self._title

    def get_markdown(self) -> str:
        result = "\n".join(self._result)
        return result.strip()

    def handle_starttag(self, tag: str, attrs: List[tuple]) -> None:
        tag_lower = tag.lower()
        self._tag_stack.append(tag_lower)

        attrs_dict = {k: v or "" for k, v in attrs}

        if tag_lower in ("script", "style", "noscript", "iframe",
                          "form", "input", "button", "select",
                          "textarea", "canvas", "svg", "nav", "footer", "header"):
            self._skip_depth += 1
            return

        # Title
        if tag_lower == "title":
            pass  # collect in handle_data

        # Headings
        elif tag_lower in ("h1", "h2", "h3", "h4", "h5", "h6"):
            level = tag_lower[1]
            self._result.append(f"\n{'#' * int(level)} ")

        # Paragraph
        elif tag_lower == "p":
            self._result.append("\n\n")

        # Bold
        elif tag_lower in ("strong", "b"):
            self._result.append("**")

        # Italic
        elif tag_lower in ("em", "i", "cite"):
            self._result.append("*")

        # Code (inline)
        elif tag_lower == "code" and not self._in_pre:
            self._result.append("`")

        # Code block
        elif tag_lower == "pre":
            self._in_pre = True
            self._code_buffer = []
            # Check for language hint
            class_attr = attrs_dict.get("class", "")
            lang_match = re.search(r"language-(\w+)", class_attr)
            if lang_match:
                self._code_lang = lang_match.group(1)
            else:
                self._code_lang = ""
            self._result.append("\n\n```" + self._code_lang + "\n")

        # Line break
        elif tag_lower in ("br",):
            self._result.append("  \n")

        # Horizontal rule
        elif tag_lower in ("hr",):
            self._result.append("\n\n---\n\n")

        # Links
        elif tag_lower == "a":
            href = attrs_dict.get("href", "")
            if href:
                # Resolve relative URLs
                if self.base_url and not href.startswith(("http://", "https://", "//")):
                    import urllib.parse
                    href = urllib.parse.urljoin(self.base_url, href)
                self._link_stack.append(href)
                if href and href not in self._seen_links:
                    self._seen_links.add(href)
                    if self.config.extract_links:
                        self.links.append(href)
                self._result.append("[")
            else:
                self._link_stack.append("")

        # Images
        elif tag_lower == "img":
            src = attrs_dict.get("src", "") or attrs_dict.get("data-src", "")
            alt = attrs_dict.get("alt", "")
            if src:
                if self.base_url and not src.startswith(("http://", "https://", "//")):
                    import urllib.parse
                    src = urllib.parse.urljoin(self.base_url, src)
                if self.config.extract_images:
                    self.images.append(src)
                self._result.append(f"![{alt}]({src})")
            elif alt:
                self._result.append(alt)

        # Lists
        elif tag_lower == "ul":
            self._list_stack.append("ul")
            self._result.append("\n")

        elif tag_lower == "ol":
            self._list_stack.append("ol")
            self._result.append("\n")

        elif tag_lower == "li":
            prefix = "1. " if self._list_stack and self._list_stack[-1] == "ol" else "- "
            self._result.append(f"\n{prefix}")

        # Tables
        elif tag_lower == "table":
            self._in_table = True
            self._table_row = []

        elif tag_lower in ("thead", "tbody", "tfoot"):
            pass

        elif tag_lower == "tr":
            self._table_row = []

        elif tag_lower in ("th", "td"):
            self._table_row.append("")
            if self._table_row and len(self._table_row) == 1:
                self._result.append("| ")

        # Blockquote
        elif tag_lower == "blockquote":
            self._result.append("\n\n> ")

        # Definition list
        elif tag_lower == "dl":
            self._result.append("\n")

        elif tag_lower in ("dt", "dd"):
            self._result.append("\n")

        # Span / div (generic inline)
        elif tag_lower == "span":
            pass

        # Details/summary (HTML5)
        elif tag_lower == "details":
            self._result.append("\n\n")

        elif tag_lower == "summary":
            self._result.append("**")

        # Figure
        elif tag_lower == "figure":
            self._result.append("\n\n")

        # Generic block tag
        elif tag_lower in self.BLOCK_TAGS:
            self._result.append("\n")

    def handle_endtag(self, tag: str) -> None:
        tag_lower = tag.lower()

        if self._skip_depth > 0:
            if tag_lower in ("script", "style", "noscript", "iframe",
                              "form", "input", "button", "select",
                              "textarea", "canvas", "svg", "nav", "footer", "header"):
                self._skip_depth -= 1
            if self._tag_stack:
                self._tag_stack.pop()
            return

        # Pop from tag stack
        if self._tag_stack and self._tag_stack[-1] == tag_lower:
            self._tag_stack.pop()

        # Code block
        if tag_lower == "pre":
            self._in_pre = False
            code_text = "".join(self._code_buffer).rstrip()
            self._result.append(code_text + "\n```\n\n")
            self._code_buffer = []

        # Headings
        elif tag_lower in ("h1", "h2", "h3", "h4", "h5", "h6"):
            self._result.append("\n")

        # Paragraph
        elif tag_lower == "p":
            pass

        # Bold
        elif tag_lower in ("strong", "b"):
            self._result.append("**")

        # Italic
        elif tag_lower in ("em", "i", "cite"):
            self._result.append("*")

        # Code (inline)
        elif tag_lower == "code" and not self._in_pre:
            self._result.append("`")

        # Links
        elif tag_lower == "a":
            href = self._link_stack.pop() if self._link_stack else ""
            self._result.append("]")
            if href:
                self._result.append(f"({href})")

        # Lists
        elif tag_lower == "ul":
            if self._list_stack and self._list_stack[-1] == "ul":
                self._list_stack.pop()
            self._result.append("\n")

        elif tag_lower == "ol":
            if self._list_stack and self._list_stack[-1] == "ol":
                self._list_stack.pop()
            self._result.append("\n")

        elif tag_lower == "li":
            pass

        # Tables
        elif tag_lower == "table":
            self._in_table = False
            self._result.append("\n\n")

        elif tag_lower in ("th", "td"):
            self._result.append(" | ")

        elif tag_lower == "tr":
            if self._table_row:
                self._result.append("\n")
                # Separator for table header
                col_count = len(self._table_row)
                self._result.append("|" + "|".join(["---"] * col_count) + "|")
            self._table_row = []

        # Blockquote
        elif tag_lower == "blockquote":
            self._result.append("\n")

        # Summary
        elif tag_lower == "summary":
            self._result.append("**\n")

        # Details
        elif tag_lower == "details":
            self._result.append("\n")

    def handle_data(self, data: str) -> None:
        if self._skip_depth > 0:
            return

        if not self._tag_stack:
            return

        current_tag = self._tag_stack[-1] if self._tag_stack else ""

        # Collect title from <title> tag
        if current_tag == "title":
            self._title += data
            return

        # Collect code block content
        if self._in_pre:
            self._code_buffer.append(data)
            return

        # Skip excessive whitespace
        data = re.sub(r"[ \t]+", " ", data)
        data = re.sub(r"\n[ \t]+", "\n", data)

        if not data.strip():
            return

        self._result.append(data)

    def handle_entityref(self, name: str) -> None:
        entities = {
            "nbsp": " ", "&amp;": "&", "&lt;": "<", "&gt;": ">",
            "&quot;": '"', "&apos;": "'", "&copy;": "(c)",
            "&reg;": "(R)", "&trade;": "(TM)", "&mdash;": "--",
            "&ndash;": "-", "&hellip;": "...", "&bull;": "-",
            "&lsquo;": "'", "&rsquo;": "'", "&ldquo;": '"',
            "&rdquo;": '"', "&deg;": " deg",
        }
        if self._skip_depth > 0:
            return
        self._result.append(entities.get(f"&{name};", f"&{name};"))

    def handle_charref(self, name: str) -> None:
        if self._skip_depth > 0:
            return
        try:
            if name.startswith("x"):
                char = chr(int(name[1:], 16))
            else:
                char = chr(int(name))
            self._result.append(char)
        except (ValueError, OverflowError):
            self._result.append(f"&#{name};")
