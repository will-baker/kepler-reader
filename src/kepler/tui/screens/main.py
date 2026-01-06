"""Main screen with split pane layout."""

from textual.app import ComposeResult
from textual.containers import Horizontal
from textual.screen import Screen

from kepler.tui.widgets.article_list import ArticleListPane
from kepler.tui.widgets.reader import ReaderPane
from kepler.tui.widgets.header import HeaderBar
from kepler.tui.widgets.footer import FooterBar


class MainScreen(Screen):
    """Main screen with split pane layout."""

    def compose(self) -> ComposeResult:
        """Compose main screen."""
        yield HeaderBar()
        with Horizontal(id="main-content"):
            yield ArticleListPane()
            yield ReaderPane()
        yield FooterBar()
