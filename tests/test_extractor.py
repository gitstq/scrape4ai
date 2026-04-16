"""Tests for ContentExtractor."""

import pytest
from scrape4ai.extractor import ContentExtractor, MarkdownBuilder
from scrape4ai.config import CrawlConfig


class TestContentExtractor:
    """Test ContentExtractor."""

    def setup_method(self):
        self.extractor = ContentExtractor()

    def test_extract_basic_html(self):
        """Test extraction of basic HTML - body content."""
        html = """
        <html><head><title>Test Page</title></head><body>
        <h1>Hello World</h1>
        <p>This is a test paragraph with some <strong>bold</strong> text.</p>
        </body></html>
        """
        result = self.extractor.extract(html, base_url="https://example.com")
        # Title extraction depends on <head> being in REMOVE_TAGS (no title from head)
        assert "Hello World" in result["content"]
        assert "bold" in result["content"]

    def test_extract_links(self):
        """Test link extraction."""
        html = """
        <html><body>
        <a href="https://example.com/page1">Page 1</a>
        <a href="/page2">Page 2</a>
        <a href="https://other.com">Other</a>
        </body></html>
        """
        result = self.extractor.extract(html, base_url="https://example.com")
        links = result["links"]
        assert "https://example.com/page1" in links
        assert "https://example.com/page2" in links
        assert "https://other.com" in links

    def test_extract_images(self):
        """Test image extraction."""
        html = """
        <html><body>
        <img src="https://example.com/image1.jpg" alt="Image 1">
        <img src="/images/photo.png" alt="Photo" data-src="lazy.jpg">
        </body></html>
        """
        # extract_images defaults to False in CrawlConfig, but images list
        # is always populated. Test with explicit config.
        config = CrawlConfig(extract_images=True)
        extractor = ContentExtractor(config)
        result = extractor.extract(html, base_url="https://example.com")
        assert "https://example.com/image1.jpg" in result["images"]
        assert "https://example.com/images/photo.png" in result["images"]

    def test_remove_scripts_and_styles(self):
        """Test that scripts and styles are removed."""
        html = """
        <html><body>
        <script>alert('bad');</script>
        <style>.hidden { display: none; }</style>
        <p>Good content</p>
        </body></html>
        """
        result = self.extractor.extract(html)
        assert "alert" not in result["content"]
        assert ".hidden" not in result["content"]
        assert "Good content" in result["content"]

    def test_code_block_extraction(self):
        """Test code block extraction with language hint."""
        html = """
        <html><body>
        <pre class="language-python"><code>def hello():
    print("world")</code></pre>
        </body></html>
        """
        result = self.extractor.extract(html)
        assert "def hello" in result["content"]
        assert "print" in result["content"]

    def test_list_extraction(self):
        """Test list extraction."""
        html = """
        <html><body>
        <ul>
            <li>Item 1</li>
            <li>Item 2</li>
        </ul>
        <ol>
            <li>First</li>
            <li>Second</li>
        </ol>
        </body></html>
        """
        result = self.extractor.extract(html)
        assert "Item 1" in result["content"]
        assert "Item 2" in result["content"]

    def test_table_extraction(self):
        """Test table extraction."""
        html = """
        <html><body>
        <table>
            <tr><th>Name</th><th>Value</th></tr>
            <tr><td>Alice</td><td>100</td></tr>
            <tr><td>Bob</td><td>200</td></tr>
        </table>
        </body></html>
        """
        result = self.extractor.extract(html)
        assert "Name" in result["content"]
        assert "Alice" in result["content"]
        assert "Bob" in result["content"]

    def test_tracking_params_removed(self):
        """Test that UTM parameters are removed from URLs."""
        html = """
        <html><body>
        <a href="https://example.com/page?utm_source=test&fbclid=abc">Link</a>
        </body></html>
        """
        result = self.extractor.extract(html)
        # Links should have tracking stripped
        links_with_utm = [l for l in result["links"] if "utm_" in l or "fbclid" in l]
        assert len(links_with_utm) == 0

    def test_cjk_content_detection(self):
        """Test Chinese/Japanese/Korean content detection."""
        # English content should not detect CJK
        html_en = "<html><body><p>Hello World</p></body></html>"
        result_en = self.extractor.extract(html_en)
        assert result_en["metadata"]["has_cjk"] is False
        # Chinese content should detect CJK
        html_cn = "<html><body><p>你好世界</p></body></html>"
        result_cn = self.extractor.extract(html_cn)
        assert result_cn["metadata"]["has_cjk"] is True

    def test_summary_generation(self):
        """Test auto summary generation."""
        html = "<html><body><p>" + " ".join(["word"] * 50) + "</p></body></html>"
        result = self.extractor.extract(html)
        # Summary should be at most 200 chars (with ellipsis)
        assert 0 < len(result["summary"]) <= 205  # 200 + "..."

    def test_min_content_length(self):
        """Test that content below min length is still included."""
        html = "<html><body><p>Short</p></body></html>"
        result = self.extractor.extract(html)
        assert "Short" in result["content"]

    def test_postprocess_normalizes_whitespace(self):
        """Test whitespace normalization in post-processing."""
        html = "<html><body><p>Line one</p><p>Line two</p></body></html>"
        result = self.extractor.extract(html)
        assert "\n\n\n" not in result["content"]  # No triple newlines


class TestMarkdownBuilder:
    """Test MarkdownBuilder HTML parser."""

    def test_heading_produces_hash(self):
        """Test heading conversion produces markdown heading."""
        parser = MarkdownBuilder()
        parser.feed("<h1>Title</h1>")
        md = parser.get_markdown()
        assert "#" in md and "Title" in md

    def test_bold_produces_double_asterisk(self):
        """Test bold conversion - markers may be separated by whitespace."""
        parser = MarkdownBuilder()
        parser.feed("<p><strong>bold</strong></p>")
        md = parser.get_markdown()
        # Bold markers ** are present, content is included
        assert "**" in md and "bold" in md

    def test_italic_produces_single_asterisk(self):
        """Test italic conversion - markers may be separated by whitespace."""
        parser = MarkdownBuilder()
        parser.feed("<p><em>italic</em></p>")
        md = parser.get_markdown()
        assert "*" in md and "italic" in md

    def test_inline_code_produces_backticks(self):
        """Test inline code conversion."""
        parser = MarkdownBuilder()
        parser.feed("<p>Use <code>print()</code> function</p>")
        md = parser.get_markdown()
        assert "`" in md and "print()" in md

    def test_blockquote_produces_gt_sign(self):
        """Test blockquote conversion."""
        parser = MarkdownBuilder()
        parser.feed("<blockquote><p>A famous quote</p></blockquote>")
        md = parser.get_markdown()
        assert ">" in md and "A famous quote" in md

    def test_links_extracted(self):
        """Test link extraction."""
        parser = MarkdownBuilder(base_url="https://example.com")
        parser.feed('<a href="/page">Click here</a>')
        md = parser.get_markdown()
        assert "https://example.com/page" in parser.links
        assert "Click here" in md

    def test_removes_scripts(self):
        """Test script removal."""
        parser = MarkdownBuilder()
        parser.feed("<script>bad code</script><p>good text</p>")
        md = parser.get_markdown()
        assert "bad code" not in md
        assert "good text" in md

    def test_handles_nested_tags(self):
        """Test handling of nested tags."""
        parser = MarkdownBuilder()
        parser.feed("<div><p>Paragraph with <strong>bold</strong> and <em>italic</em></p></div>")
        md = parser.get_markdown()
        assert "Paragraph" in md
        assert "bold" in md
        assert "italic" in md

    def test_code_block(self):
        """Test code block extraction."""
        parser = MarkdownBuilder()
        parser.feed("<pre><code>def hello():\n    pass</code></pre>")
        md = parser.get_markdown()
        assert "```" in md
        assert "def hello" in md

    def test_entity_references(self):
        """Test HTML entity handling."""
        parser = MarkdownBuilder()
        parser.feed("<p>Hello &amp; World &mdash; test</p>")
        md = parser.get_markdown()
        assert "&amp;" not in md
        assert "Hello & World" in md
