"""HTML to Markdown converter optimized for terminal display."""

import re
from typing import Optional

from bs4 import BeautifulSoup
from markdownify import markdownify


class MarkdownConverter:
    """Converts HTML to terminal-friendly markdown."""

    def convert(self, html: str) -> str:
        """Convert HTML to terminal-friendly markdown.

        Args:
            html: HTML content to convert.

        Returns:
            Markdown string optimized for terminal display.
        """
        # Parse HTML
        soup = BeautifulSoup(html, "html.parser")

        # Pre-process: replace images with placeholders
        self._process_images(soup)

        # Pre-process: simplify links
        self._process_links(soup)

        # Convert to markdown
        md = markdownify(
            str(soup),
            heading_style="ATX",
            bullets="-",
            strip=["script", "style", "nav", "header", "footer"],
        )

        # Post-process
        md = self._clean_markdown(md)

        return md

    def _process_images(self, soup: BeautifulSoup) -> None:
        """Replace images with text placeholders.

        Args:
            soup: BeautifulSoup object to modify in place.
        """
        for img in soup.find_all("img"):
            alt = img.get("alt", "image")
            if not alt or alt.lower() in ("", "image", "img"):
                alt = "image"

            # Create placeholder text
            placeholder = soup.new_string(
                f"[Image: {alt}] (press 'o' to view in browser)"
            )
            img.replace_with(placeholder)

    def _process_links(self, soup: BeautifulSoup) -> None:
        """Process links for terminal display.

        Keep link text but dim the URLs.

        Args:
            soup: BeautifulSoup object to modify in place.
        """
        for link in soup.find_all("a"):
            href = link.get("href", "")
            text = link.get_text().strip()

            # Skip empty links
            if not text and not href:
                link.decompose()
                continue

            # If link text is same as URL, keep as-is
            if text == href or text.startswith("http"):
                continue

            # Otherwise, just keep the text
            # (markdown will preserve hyperlinks naturally)

    def _clean_markdown(self, md: str) -> str:
        """Clean up markdown for terminal display.

        Args:
            md: Raw markdown string.

        Returns:
            Cleaned markdown.
        """
        # Remove excessive blank lines
        md = re.sub(r'\n{3,}', '\n\n', md)

        # Clean up whitespace at line endings
        lines = [line.rstrip() for line in md.split('\n')]
        md = '\n'.join(lines)

        # Remove leading/trailing whitespace
        md = md.strip()

        # Ensure headings have space after #
        md = re.sub(r'^(#+)([^\s#])', r'\1 \2', md, flags=re.MULTILINE)

        return md


def html_to_markdown(html: str) -> str:
    """Convenience function to convert HTML to markdown.

    Args:
        html: HTML content.

    Returns:
        Markdown string.
    """
    converter = MarkdownConverter()
    return converter.convert(html)
