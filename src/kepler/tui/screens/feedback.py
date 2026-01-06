"""See less feedback dialog."""

from dataclasses import dataclass
from typing import Optional

from textual.app import ComposeResult
from textual.containers import Vertical
from textual.screen import ModalScreen
from textual.widgets import Input, Label, Static
from textual.binding import Binding


@dataclass
class SeeLessFeedback:
    """Feedback from see less dialog."""

    reason_type: str  # "topic", "author", "publisher", "other"
    reason_value: str


class SeeLessFeedbackDialog(ModalScreen[Optional[SeeLessFeedback]]):
    """Dialog for 'see less' feedback."""

    BINDINGS = [
        Binding("t", "select_topic", "Topic", show=False),
        Binding("a", "select_author", "Author", show=False),
        Binding("p", "select_publisher", "Publisher", show=False),
        Binding("o", "select_other", "Other", show=False),
        Binding("c", "cancel", "Cancel", show=False),
        Binding("escape", "cancel", "Cancel"),
    ]

    def __init__(self) -> None:
        """Initialize dialog."""
        super().__init__()
        self.reason_type: Optional[str] = None
        self._showing_input = False

    def compose(self) -> ComposeResult:
        """Compose dialog content."""
        with Vertical(id="feedback-dialog"):
            yield Static("Why see less?", id="feedback-title")
            yield Static(
                "[t]opic  [a]uthor  [p]ublisher  [o]ther  [c]ancel",
                id="feedback-options",
            )
            yield Label("Enter value:", id="value-label")
            yield Input(
                placeholder="e.g., bitcoin, @author, site.com",
                id="feedback-value",
            )

    def on_mount(self) -> None:
        """Handle mount."""
        # Hide input initially
        self.query_one("#value-label").display = False
        self.query_one("#feedback-value").display = False

    def action_select_topic(self) -> None:
        """Select topic reason."""
        self._show_input("topic", "Topic to see less of (e.g., bitcoin):")

    def action_select_author(self) -> None:
        """Select author reason."""
        self._show_input("author", "Author to see less of:")

    def action_select_publisher(self) -> None:
        """Select publisher reason."""
        self._show_input("publisher", "Publisher to see less of (e.g., medium.com):")

    def action_select_other(self) -> None:
        """Select other reason."""
        self._show_input("other", "Other reason:")

    def action_cancel(self) -> None:
        """Cancel dialog."""
        self.dismiss(None)

    def _show_input(self, reason_type: str, label: str) -> None:
        """Show input field for reason value."""
        self.reason_type = reason_type
        self._showing_input = True

        # Update label and show input
        label_widget = self.query_one("#value-label", Label)
        label_widget.update(label)
        label_widget.display = True

        input_widget = self.query_one("#feedback-value", Input)
        input_widget.display = True
        input_widget.focus()

        # Hide options
        self.query_one("#feedback-options").display = False

    def on_input_submitted(self, event: Input.Submitted) -> None:
        """Handle input submission."""
        if self.reason_type and event.value.strip():
            self.dismiss(SeeLessFeedback(
                reason_type=self.reason_type,
                reason_value=event.value.strip(),
            ))
        else:
            # Empty input - cancel
            self.dismiss(None)

    def on_key(self, event) -> None:
        """Handle key events."""
        # If not showing input, let bindings handle it
        if not self._showing_input:
            return

        # If showing input, only handle escape
        if event.key == "escape":
            self.dismiss(None)
