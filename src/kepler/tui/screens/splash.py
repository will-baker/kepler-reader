"""Splash screen widget."""

from textual.app import ComposeResult
from textual.containers import Container
from textual.screen import Screen
from textual.widgets import Static

from kepler import __version__
from kepler.config.constants import KEPLER_LOGO


class SplashScreen(Screen):
    """Splash screen shown on startup."""

    # No bindings - handled in on_key

    def __init__(
        self,
        first_run: bool = False,
        last_run: str | None = None,
        no_runs: bool = False,
    ) -> None:
        """Initialize splash screen.

        Args:
            first_run: Whether this is first time running.
            last_run: Last run timestamp string.
            no_runs: Whether there are no previous runs.
        """
        super().__init__()
        self.first_run = first_run
        self.last_run = last_run
        self.no_runs = no_runs

    def compose(self) -> ComposeResult:
        """Compose splash screen."""
        with Container(id="splash-container"):
            yield Static(KEPLER_LOGO, id="logo")
            yield Static(f"Article Probe v{__version__}", id="version")
            yield Static(self._get_status_message(), id="status")
            yield Static("\n\nPress any key to continue...", id="continue")

    def _get_status_message(self) -> str:
        """Get status message based on state."""
        if self.first_run:
            return (
                "\nKepler initialized!\n\n"
                "Edit ~/.kepler/Preferences.md to customize your interests.\n"
                "Press R to run first discovery."
            )
        elif self.no_runs:
            return "\nNo discovery runs yet.\nPress R to run discovery."
        elif self.last_run:
            return f"\nLast run: {self.last_run}"
        else:
            return ""

    def on_key(self, event) -> None:
        """Handle any key press."""
        self.dismiss(None)

    def on_mount(self) -> None:
        """Handle mount - auto-dismiss after delay if not first run."""
        if not self.first_run:
            self.set_timer(2.0, self._auto_dismiss)

    def _auto_dismiss(self) -> None:
        """Auto-dismiss the splash screen."""
        self.dismiss(None)
