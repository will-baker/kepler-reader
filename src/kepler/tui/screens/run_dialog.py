"""Run discovery dialog."""

from dataclasses import dataclass
from typing import Optional

from textual.app import ComposeResult
from textual.containers import Vertical, Horizontal
from textual.screen import ModalScreen
from textual.widgets import Button, Input, Label, Static


@dataclass
class RunDiscoveryResult:
    """Result from run discovery dialog."""

    custom_prompt: Optional[str] = None
    confirmed: bool = False


class RunDiscoveryDialog(ModalScreen[Optional[RunDiscoveryResult]]):
    """Dialog for starting a discovery run."""

    BINDINGS = [
        ("escape", "cancel", "Cancel"),
    ]

    def compose(self) -> ComposeResult:
        """Compose dialog content."""
        with Vertical(id="run-dialog"):
            yield Static("Run New Discovery?", id="run-title")
            yield Static(
                "This will search for articles using AI agents.\n"
                "The process takes approximately 30-45 minutes.",
                id="run-description",
            )
            yield Label("Custom prompt (optional):")
            yield Input(
                placeholder="e.g., 'focus on AI this weekend'",
                id="custom-prompt",
            )
            with Horizontal(id="run-buttons"):
                yield Button("Cancel", variant="default", id="cancel")
                yield Button("Run Discovery", variant="primary", id="run")

    def on_button_pressed(self, event: Button.Pressed) -> None:
        """Handle button press."""
        if event.button.id == "cancel":
            self.dismiss(None)
        elif event.button.id == "run":
            prompt_input = self.query_one("#custom-prompt", Input)
            prompt = prompt_input.value.strip() or None
            self.dismiss(RunDiscoveryResult(custom_prompt=prompt, confirmed=True))

    def on_input_submitted(self, event: Input.Submitted) -> None:
        """Handle enter in input field."""
        prompt = event.value.strip() or None
        self.dismiss(RunDiscoveryResult(custom_prompt=prompt, confirmed=True))

    def action_cancel(self) -> None:
        """Cancel dialog."""
        self.dismiss(None)
