"""Reader pane widget."""

from textual.app import ComposeResult
from textual.containers import Vertical, ScrollableContainer
from textual.widgets import Static, Markdown
from textual.reactive import reactive

from kepler.models.article import Article
from kepler.utils.time_helpers import format_date, format_reading_time


class ReaderHeader(Static):
    """Fixed header showing article metadata."""

    def __init__(self, id: str = "reader-header") -> None:
        """Initialize reader header."""
        super().__init__(id=id)
        self._article: Article | None = None

    def set_article(self, article: Article | None) -> None:
        """Update header with new article.

        Args:
            article: Article to display.
        """
        self._article = article
        self._update_display()

    def _update_display(self) -> None:
        """Update header display."""
        if self._article is None:
            self.update("")
            return

        a = self._article
        reading_time = format_reading_time(a.reading_time_mins)
        pub_date = format_date(a.published_at)

        header = f"""━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
{a.title}
{a.author or 'Unknown'} │ {a.source}
Published: {pub_date} │ {reading_time} read
{a.url}

Kepler: {a.curator_reasoning or 'No reasoning provided'}
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"""

        self.update(header)


class ReaderContent(ScrollableContainer):
    """Scrollable article content area."""

    def __init__(self, id: str = "reader-content") -> None:
        """Initialize reader content."""
        super().__init__(id=id)
        self._content_widget: Markdown | None = None

    def compose(self) -> ComposeResult:
        """Compose content."""
        self._content_widget = Markdown("")
        yield self._content_widget

    def set_content(self, markdown_content: str) -> None:
        """Update displayed content.

        Args:
            markdown_content: Markdown content to display.
        """
        if self._content_widget:
            self._content_widget.update(markdown_content)

    def clear_content(self) -> None:
        """Clear displayed content."""
        self.set_content("")


class ReaderPane(Vertical):
    """Right pane showing article content."""

    can_focus = True

    def __init__(self, id: str = "reader-pane") -> None:
        """Initialize reader pane."""
        super().__init__(id=id)
        self._current_article: Article | None = None

    def compose(self) -> ComposeResult:
        """Compose reader pane."""
        yield ReaderHeader()
        yield ReaderContent()

    @property
    def current_article(self) -> Article | None:
        """Get currently displayed article."""
        return self._current_article

    def display_article(
        self,
        article: Article,
        content: str | None,
    ) -> None:
        """Display an article.

        Args:
            article: Article to display.
            content: Extracted content or None if extraction failed.
        """
        self._current_article = article

        # Update header
        header = self.query_one(ReaderHeader)
        header.set_article(article)

        # Update content
        reader_content = self.query_one(ReaderContent)

        if content:
            reader_content.set_content(content)
        else:
            # Extraction failed - show fallback
            fallback = self._get_fallback_content(article)
            reader_content.set_content(fallback)

    def display_empty(self) -> None:
        """Display empty state."""
        self._current_article = None

        header = self.query_one(ReaderHeader)
        header.set_article(None)

        reader_content = self.query_one(ReaderContent)
        reader_content.set_content(
            "\n\n\n        No article selected.\n\n"
            "        Select an article from the list."
        )

    def display_no_articles(self) -> None:
        """Display no articles state."""
        self._current_article = None

        header = self.query_one(ReaderHeader)
        header.set_article(None)

        reader_content = self.query_one(ReaderContent)
        reader_content.set_content(
            "\n\n\n        No articles yet.\n\n"
            "        Press R to run discovery."
        )

    def _get_fallback_content(self, article: Article) -> str:
        """Get fallback content when extraction fails.

        Args:
            article: Article that failed extraction.

        Returns:
            Fallback message.
        """
        bullets = ""
        if article.summary_bullets:
            bullets = "\n**Key Takeaways:**\n"
            for bullet in article.summary_bullets:
                bullets += f"- {bullet}\n"

        return f"""
This article could not be extracted for terminal viewing.
It may contain interactive elements, require a subscription,
or use a format that doesn't extract well.

Press **'o'** to open in your browser for the full experience.

{bullets}
---

**URL:** {article.url}
"""
