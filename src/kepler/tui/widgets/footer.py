"""Footer bar widget."""

from textual.widgets import Static
from textual.reactive import reactive


class FooterBar(Static):
    """Context-sensitive footer bar showing keyboard shortcuts."""

    context: reactive[str] = reactive("list")  # "list", "reader", "running"
    run_status: reactive[str] = reactive("")

    # Shortcut hints for each context
    HINTS = {
        "list": "↑/↓:navigate  →:read  s:save  a:see less  o:open  O:open all  ?:help  q:quit",
        "reader": "↑/↓:scroll  n:next  s:save  a:see less  o:open  c:copy  ?:help  q:quit",
        "running": "Discovery in progress...  ←/→:navigate",
        "empty": "R:run discovery  ?:help  q:quit",
    }

    def __init__(self) -> None:
        """Initialize footer bar."""
        super().__init__()

    def on_mount(self) -> None:
        """Handle mount event."""
        self._update_content()

    def watch_context(self, value: str) -> None:
        """React to context changes."""
        self._update_content()

    def watch_run_status(self, value: str) -> None:
        """React to run status changes."""
        self._update_content()

    def _update_content(self) -> None:
        """Update footer content."""
        if self.run_status:
            self.update(f" {self.run_status}")
        else:
            hints = self.HINTS.get(self.context, self.HINTS["list"])
            self.update(f" {hints}")

    def set_context(self, ctx: str) -> None:
        """Set current context.

        Args:
            ctx: Context name ("list", "reader", "running", "empty").
        """
        self.context = ctx

    def set_run_status(self, status: str) -> None:
        """Set run status message.

        Args:
            status: Status message or empty string to clear.
        """
        self.run_status = status

    def show_message(self, message: str, duration: float = 2.0) -> None:
        """Show temporary message.

        Args:
            message: Message to show.
            duration: How long to show (seconds).
        """
        original_status = self.run_status
        self.run_status = message

        # Reset after duration
        self.set_timer(duration, lambda: setattr(self, "run_status", original_status))
