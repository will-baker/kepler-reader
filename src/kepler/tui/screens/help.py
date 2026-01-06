"""Help screen."""

from textual.app import ComposeResult
from textual.containers import Container
from textual.screen import ModalScreen
from textual.widgets import Static


HELP_TEXT = """
                         KEPLER HELP

  NAVIGATION
  ↑/↓         Move selection in list / Scroll in reader
  ←           Focus list pane
  →           Focus reader pane
  n           Next article

  TRIAGE
  s           Save article to SavedArticles.md
  a           See less (provide feedback to tune curation)

  ACTIONS
  o           Open current article in browser
  O (Shift)   Open all 10 articles in browser tabs
  c           Copy URL to clipboard
  C (Shift)   Copy as markdown link

  SYSTEM
  R           Run new discovery (with optional prompt)
  ?           Show this help
  q           Quit

  CONFIGURATION
  Preferences: ~/.kepler/Preferences.md
  Press 'p' to open preferences in $EDITOR

  Press any key to close
"""


class HelpScreen(ModalScreen):
    """Help screen showing keyboard shortcuts."""

    # No bindings - handled in on_key

    def compose(self) -> ComposeResult:
        """Compose help screen."""
        with Container(id="help-container"):
            yield Static(HELP_TEXT, id="help-content")

    def on_key(self, event) -> None:
        """Handle any key press to close."""
        self.dismiss(None)
