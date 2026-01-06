"""Article content extractor."""

import re
from dataclasses import dataclass
from typing import Optional

import trafilatura
from bs4 import BeautifulSoup
from markdownify import markdownify


@dataclass
class ExtractedArticle:
    """Extracted article content."""

    content: str
    title: Optional[str] = None
    author: Optional[str] = None
    extraction_method: str = "unknown"

    @property
    def is_empty(self) -> bool:
        """Check if extraction produced meaningful content."""
        return len(self.content.strip()) < 100


class ArticleExtractor:
    """Extracts main content from HTML."""

    def extract(self, html: str, url: str) -> Optional[ExtractedArticle]:
        """Extract article content from HTML.

        Uses trafilatura as primary extractor with fallback to
        basic HTML parsing.

        Args:
            html: Raw HTML content.
            url: Article URL (for context).

        Returns:
            ExtractedArticle or None if extraction failed.
        """
        # Try trafilatura first (optimized for articles)
        result = self._extract_with_trafilatura(html)
        if result and not result.is_empty:
            return result

        # Fallback to basic extraction
        result = self._extract_basic(html)
        if result and not result.is_empty:
            return result

        return None

    def _extract_with_trafilatura(self, html: str) -> Optional[ExtractedArticle]:
        """Extract using trafilatura.

        Args:
            html: Raw HTML content.

        Returns:
            ExtractedArticle or None.
        """
        try:
            # Extract content as markdown
            content = trafilatura.extract(
                html,
                include_comments=False,
                include_tables=True,
                include_formatting=True,
                output_format="markdown",
            )

            if not content:
                return None

            # Get metadata
            metadata = trafilatura.extract_metadata(html)
            title = metadata.title if metadata else None
            author = metadata.author if metadata else None

            # Process content for terminal display
            content = self._process_content(content)

            return ExtractedArticle(
                content=content,
                title=title,
                author=author,
                extraction_method="trafilatura",
            )

        except Exception:
            return None

    def _extract_basic(self, html: str) -> Optional[ExtractedArticle]:
        """Basic fallback extraction using BeautifulSoup.

        Args:
            html: Raw HTML content.

        Returns:
            ExtractedArticle or None.
        """
        try:
            soup = BeautifulSoup(html, "html.parser")

            # Remove script, style, nav, header, footer elements
            for element in soup.find_all([
                "script", "style", "nav", "header", "footer",
                "aside", "advertisement", "noscript"
            ]):
                element.decompose()

            # Try to find main content
            main_content = None

            # Look for article or main tags
            for tag in ["article", "main", "[role=main]"]:
                main_content = soup.select_one(tag)
                if main_content:
                    break

            # Fallback to body
            if not main_content:
                main_content = soup.body or soup

            # Get title
            title = None
            title_elem = soup.find("title")
            if title_elem:
                title = title_elem.get_text().strip()

            # Convert to markdown
            html_content = str(main_content)
            content = markdownify(
                html_content,
                heading_style="ATX",
                bullets="-",
                strip=["script", "style"],
            )

            # Process content
            content = self._process_content(content)

            return ExtractedArticle(
                content=content,
                title=title,
                author=None,
                extraction_method="basic",
            )

        except Exception:
            return None

    def _process_content(self, content: str) -> str:
        """Process extracted content for terminal display.

        Args:
            content: Raw extracted content.

        Returns:
            Processed content.
        """
        # Replace images with placeholders
        content = re.sub(
            r'!\[([^\]]*)\]\([^)]+\)',
            r'[Image: \1] (press \'o\' to view in browser)',
            content,
        )

        # Clean up excessive whitespace
        content = re.sub(r'\n{3,}', '\n\n', content)

        # Trim lines
        lines = [line.rstrip() for line in content.split('\n')]
        content = '\n'.join(lines)

        # Remove leading/trailing whitespace
        content = content.strip()

        return content


def extract_article(html: str, url: str) -> Optional[ExtractedArticle]:
    """Convenience function to extract article content.

    Args:
        html: Raw HTML content.
        url: Article URL.

    Returns:
        ExtractedArticle or None.
    """
    extractor = ArticleExtractor()
    return extractor.extract(html, url)
