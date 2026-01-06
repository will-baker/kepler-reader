"""Header bar widget."""

from textual.app import ComposeResult
from textual.widgets import Static
from textual.reactive import reactive

from kepler import __version__


class HeaderBar(Static):
    """Header bar showing app info and status."""

    last_run: reactive[str] = reactive("No runs yet")
    read_count: reactive[str] = reactive("0/10")

    def __init__(self) -> None:
        """Initialize header bar."""
        super().__init__()

    def compose(self) -> ComposeResult:
        """Compose header content."""
        yield Static(id="header-content")

    def on_mount(self) -> None:
        """Handle mount event."""
        self._update_content()

    def watch_last_run(self, value: str) -> None:
        """React to last_run changes."""
        self._update_content()

    def watch_read_count(self, value: str) -> None:
        """React to read_count changes."""
        self._update_content()

    def _update_content(self) -> None:
        """Update header content."""
        content = self.query_one("#header-content", Static)
        content.update(
            f" KEPLER v{__version__}          "
            f"Last run: {self.last_run}          "
            f"Articles: {self.read_count} read"
        )

    def set_last_run(self, text: str) -> None:
        """Set last run text."""
        self.last_run = text

    def set_read_count(self, read: int, total: int) -> None:
        """Set read count."""
        self.read_count = f"{read}/{total}"
