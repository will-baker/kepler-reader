"""Article list widget."""

from textual.app import ComposeResult
from textual.message import Message
from textual.widgets import ListItem, ListView, Static
from textual.reactive import reactive
from rich.text import Text

from kepler.models.article import Article
from kepler.utils.time_helpers import format_relative_time, format_reading_time


class ArticleSelected(Message):
    """Message sent when an article is selected."""

    def __init__(self, article: Article) -> None:
        """Initialize message.

        Args:
            article: Selected article.
        """
        self.article = article
        super().__init__()


class ArticleListItem(ListItem):
    """Single article item in the list."""

    def __init__(self, article: Article) -> None:
        """Initialize list item.

        Args:
            article: Article to display.
        """
        super().__init__()
        self.article = article

    def compose(self) -> ComposeResult:
        """Compose item content."""
        yield Static(id="article-content")

    def on_mount(self) -> None:
        """Handle mount event."""
        self._update_display()

    def _update_display(self) -> None:
        """Update the displayed content."""
        content = self.query_one("#article-content", Static)
        text = self._render_article()
        content.update(text)

    def _render_article(self) -> Text:
        """Render article as Rich Text.

        Returns:
            Rich Text object.
        """
        text = Text()

        # Title line
        title_style = "bold"
        if self.article.is_dismissed:
            title_style = "bold dark_red"
        elif self.article.is_saved:
            title_style = "bold green"

        text.append(self.article.title, style=title_style)
        text.append("\n")

        # Metadata line: source | age | reading time
        age = format_relative_time(self.article.published_at)
        reading_time = format_reading_time(self.article.reading_time_mins)

        text.append(self.article.source, style="dim")
        text.append(" │ ", style="dim")
        text.append(age, style="dim")
        text.append(" │ ", style="dim")
        text.append(reading_time, style="dim")

        return text

    def mark_read(self) -> None:
        """Mark article as read."""
        self.article.is_read = True

    def mark_saved(self) -> None:
        """Mark article as saved."""
        self.article.is_saved = True
        self._update_display()

    def mark_dismissed(self, reason: str) -> None:
        """Mark article as dismissed."""
        self.article.is_dismissed = True
        self.article.dismiss_reason = reason
        self._update_display()


class ArticleListPane(ListView):
    """Left pane showing article list."""

    can_focus = True
    selected_index: reactive[int] = reactive(0)

    def __init__(self, id: str = "list-pane") -> None:
        """Initialize list pane.

        Args:
            id: Widget ID.
        """
        super().__init__(id=id)
        self._articles: list[Article] = []

    @property
    def articles(self) -> list[Article]:
        """Get current articles."""
        return self._articles

    @property
    def current_article(self) -> Article | None:
        """Get currently selected article."""
        if 0 <= self.selected_index < len(self._articles):
            return self._articles[self.selected_index]
        return None

    def update_articles(self, articles: list[Article]) -> None:
        """Update the displayed articles.

        Args:
            articles: List of articles to display.
        """
        self._articles = articles
        self.clear()

        for article in articles:
            item = ArticleListItem(article)
            self.append(item)

        # Select first article
        if articles:
            self.selected_index = 0
            self.index = 0

    def on_list_view_selected(self, event: ListView.Selected) -> None:
        """Handle article selection."""
        if isinstance(event.item, ArticleListItem):
            # Update selected index
            for i, child in enumerate(self.children):
                if child == event.item:
                    self.selected_index = i
                    break

            # Mark as read and emit message
            event.item.mark_read()
            self.post_message(ArticleSelected(event.item.article))

    def select_next(self) -> None:
        """Select next article."""
        if self.selected_index < len(self._articles) - 1:
            self.selected_index += 1
            self.index = self.selected_index
            self._emit_selection()

    def select_previous(self) -> None:
        """Select previous article."""
        if self.selected_index > 0:
            self.selected_index -= 1
            self.index = self.selected_index
            self._emit_selection()

    def _emit_selection(self) -> None:
        """Emit selection message for current article."""
        article = self.current_article
        if article:
            self.post_message(ArticleSelected(article))

    def get_item_by_rank(self, rank: int) -> ArticleListItem | None:
        """Get list item by article rank.

        Args:
            rank: Article rank.

        Returns:
            ArticleListItem or None.
        """
        for child in self.children:
            if isinstance(child, ArticleListItem) and child.article.rank == rank:
                return child
        return None
