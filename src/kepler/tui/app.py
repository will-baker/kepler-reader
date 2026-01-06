"""Main Kepler TUI application."""

import json
import logging
import traceback
from pathlib import Path
from typing import Optional

from textual.app import App, ComposeResult
from textual.binding import Binding
from textual.containers import Horizontal
from textual.reactive import reactive

from kepler import __version__
from kepler.config.settings import get_settings, Settings
from kepler.config.initialization import initialize_kepler_home
from kepler.discovery.runner import DiscoveryRunner, DiscoveryProgress
from kepler.discovery.cleanup import cleanup_old_runs, get_latest_run, get_run_age_str
from kepler.extraction.cache import ArticleCache
from kepler.models.article import Article
from kepler.models.curator_output import CuratorOutput
from kepler.models.state import RunState
from kepler.tui.screens.splash import SplashScreen
from kepler.tui.screens.help import HelpScreen
from kepler.tui.screens.run_dialog import RunDiscoveryDialog, RunDiscoveryResult
from kepler.tui.screens.feedback import SeeLessFeedbackDialog, SeeLessFeedback
from kepler.tui.widgets.article_list import ArticleListPane, ArticleSelected
from kepler.tui.widgets.reader import ReaderPane
from kepler.tui.widgets.header import HeaderBar
from kepler.tui.widgets.footer import FooterBar
from kepler.utils.browser import open_in_browser, open_all_in_browser
from kepler.utils.clipboard import copy_to_clipboard, copy_markdown_link
from kepler.utils.logging import setup_logging, get_logger

logger = get_logger(__name__)


class KeplerApp(App):
    """Main Kepler TUI application."""

    TITLE = "KEPLER"
    CSS_PATH = "styles/theme.tcss"

    BINDINGS = [
        Binding("q", "quit", "Quit", priority=True),
        Binding("shift+slash", "help", "Help", key_display="?"),
        Binding("r", "run_discovery", "Run Discovery", key_display="R"),
        Binding("R", "run_discovery", "Run Discovery", show=False),
        Binding("s", "save_article", "Save"),
        Binding("a", "see_less", "See Less"),
        Binding("o", "open_browser", "Open"),
        Binding("O", "open_all", "Open All", key_display="Shift+O"),
        Binding("c", "copy_url", "Copy URL"),
        Binding("C", "copy_markdown", "Copy Markdown", key_display="Shift+C"),
        Binding("n", "next_article", "Next"),
        Binding("left", "focus_list", "Focus List"),
        Binding("right", "focus_reader", "Focus Reader"),
    ]

    # Reactive state
    current_run_id: reactive[Optional[str]] = reactive(None)
    is_discovery_running: reactive[bool] = reactive(False)

    def __init__(self) -> None:
        """Initialize the app."""
        super().__init__()
        self._settings: Optional[Settings] = None
        self._articles: list[Article] = []
        self._run_dir: Optional[Path] = None
        self._cache: Optional[ArticleCache] = None
        self._state: Optional[RunState] = None

    @property
    def settings(self) -> Settings:
        """Get application settings."""
        if self._settings is None:
            self._settings = get_settings()
        return self._settings

    def compose(self) -> ComposeResult:
        """Create child widgets."""
        yield HeaderBar()
        with Horizontal(id="main-content"):
            yield ArticleListPane()
            yield ReaderPane()
        yield FooterBar()

    def on_key(self, event) -> None:
        """Debug: log all key events and handle basic keys."""
        logger.debug(f"Key pressed: {event.key}")
        # Direct key handling as fallback
        if event.key == "q":
            self.exit()
        elif event.key == "r":
            self.action_run_discovery()
        elif event.key == "?":
            self.action_help()

    async def on_mount(self) -> None:
        """Handle app startup."""
        # Initialize kepler home if needed
        is_first_run = initialize_kepler_home(self.settings.kepler_home)

        # Setup logging
        setup_logging(self.settings.kepler_home)
        logger.info(f"Kepler v{__version__} starting")

        # Run cleanup
        await cleanup_old_runs(self.settings.kepler_home)

        # Determine startup state
        latest_run = get_latest_run(self.settings.kepler_home)

        def on_splash_dismissed(_: None) -> None:
            """Called when splash screen is dismissed."""
            logger.info("Splash dismissed, setting focus")
            self._set_initial_focus()

        if is_first_run:
            # First run - show splash with instructions
            self.push_screen(SplashScreen(first_run=True), on_splash_dismissed)
            self._show_empty_state()
        elif latest_run:
            # Load latest run
            self._run_dir = latest_run
            self.current_run_id = latest_run.name
            await self._load_run(latest_run)

            # Show splash with last run info
            from datetime import datetime
            run_time = datetime.strptime(latest_run.name, "%Y-%m-%dT%H-%M-%SZ")
            age_str = get_run_age_str(run_time)
            self.push_screen(SplashScreen(last_run=age_str), on_splash_dismissed)
        else:
            # No runs yet
            self.push_screen(SplashScreen(no_runs=True), on_splash_dismissed)
            self._show_empty_state()

    def _set_initial_focus(self) -> None:
        """Set focus on the article list pane."""
        try:
            list_pane = self.query_one(ArticleListPane)
            list_pane.focus()
        except Exception:
            pass  # Widget might not be ready yet

    def on_screen_resume(self) -> None:
        """Called when returning from a pushed screen."""
        self._set_initial_focus()

    async def _load_run(self, run_dir: Path) -> None:
        """Load a discovery run.

        Args:
            run_dir: Path to run directory.
        """
        # Load curator output
        curator_path = run_dir / "curator-shortlist.json"
        if not curator_path.exists():
            self._show_empty_state()
            return

        curator_data = json.loads(curator_path.read_text())
        curator_output = CuratorOutput.model_validate(curator_data)

        # Load state
        state_path = run_dir / "state.json"
        if state_path.exists():
            state_data = json.loads(state_path.read_text())
            self._state = RunState.model_validate(state_data)
        else:
            self._state = RunState(run_id=run_dir.name)

        # Setup cache
        self._cache = ArticleCache(run_dir)

        # Store articles
        self._articles = curator_output.top_articles

        # Apply saved state to articles
        for article in self._articles:
            if self._state.is_read(article.rank):
                article.is_read = True
            if self._state.is_saved(article.rank):
                article.is_saved = True
            if self._state.is_dismissed(article.rank):
                article.is_dismissed = True

        # Update UI
        self._update_article_list()
        self._update_header()

        # Select current article
        if self._state:
            self._select_article(self._state.current_article)

    def _show_empty_state(self) -> None:
        """Show empty state when no articles."""
        reader = self.query_one(ReaderPane)
        reader.display_no_articles()

        footer = self.query_one(FooterBar)
        footer.set_context("empty")

    def _update_article_list(self) -> None:
        """Update article list widget."""
        list_pane = self.query_one(ArticleListPane)
        list_pane.update_articles(self._articles)

    def _update_header(self) -> None:
        """Update header bar."""
        header = self.query_one(HeaderBar)

        if self._run_dir:
            from datetime import datetime
            run_time = datetime.strptime(self._run_dir.name, "%Y-%m-%dT%H-%M-%SZ")
            header.set_last_run(get_run_age_str(run_time))

        read_count = sum(1 for a in self._articles if a.is_read)
        header.set_read_count(read_count, len(self._articles))

    def _select_article(self, rank: int) -> None:
        """Select an article by rank.

        Args:
            rank: Article rank to select.
        """
        list_pane = self.query_one(ArticleListPane)
        for i, article in enumerate(self._articles):
            if article.rank == rank:
                list_pane.index = i
                list_pane.selected_index = i
                self._display_article(article)
                break

    def _display_article(self, article: Article) -> None:
        """Display article in reader pane.

        Args:
            article: Article to display.
        """
        reader = self.query_one(ReaderPane)

        # Get cached content
        content = None
        if self._cache:
            content = self._cache.get(article.rank)

        reader.display_article(article, content)

        # Update state
        if self._state:
            self._state.mark_read(article.rank)
            self._state.current_article = article.rank
            self._save_state()

        # Update header
        self._update_header()

    def _save_state(self) -> None:
        """Save current state to disk."""
        if self._state and self._run_dir:
            state_path = self._run_dir / "state.json"
            state_path.write_text(
                json.dumps(self._state.model_dump(mode="json"), indent=2)
            )

    # Event handlers

    async def on_article_selected(self, event: ArticleSelected) -> None:
        """Handle article selection from list."""
        self._display_article(event.article)

    # Actions

    def action_help(self) -> None:
        """Show help screen."""
        self.push_screen(HelpScreen())

    def action_run_discovery(self) -> None:
        """Start a discovery run."""
        if self.is_discovery_running:
            footer = self.query_one(FooterBar)
            footer.show_message("Discovery already running...")
            return

        # Show dialog with callback
        def handle_dialog_result(result: RunDiscoveryResult | None) -> None:
            if result is None or not result.confirmed:
                return

            # Start discovery
            self.is_discovery_running = True
            footer = self.query_one(FooterBar)
            footer.set_context("running")

            self.run_worker(
                self._run_discovery(result.custom_prompt),
                name="discovery",
                exclusive=True,
            )

        self.push_screen(RunDiscoveryDialog(), handle_dialog_result)

    async def _run_discovery(self, custom_prompt: Optional[str]) -> None:
        """Background worker for discovery.

        Args:
            custom_prompt: Optional custom prompt.
        """
        footer = self.query_one(FooterBar)

        def on_progress(progress: DiscoveryProgress) -> None:
            # Update footer with progress
            status_icons = []
            for scout, status in progress.scout_status.items():
                icon = "✓" if status == "completed" else "⏳" if status == "running" else "✗" if status == "failed" else "○"
                name = scout.replace("deepresearch-", "").replace("-", "")[:6]
                status_icons.append(f"{name}:{icon}")

            elapsed_min = progress.elapsed_seconds // 60
            status_str = " | ".join(status_icons)
            footer.set_run_status(
                f"Run in progress: {elapsed_min}min elapsed | {status_str}"
            )

        try:
            logger.info("Starting discovery run", extra={"custom_prompt": custom_prompt})
            runner = DiscoveryRunner(
                self.settings,
                on_progress=on_progress,
            )
            curator_output = await runner.run(custom_prompt)

            # Load new run
            self._run_dir = self.settings.runs_dir / curator_output.run_id
            self.current_run_id = curator_output.run_id
            await self._load_run(self._run_dir)

            footer.set_run_status("")
            footer.show_message("Discovery complete! New articles ready.")
            logger.info("Discovery run completed successfully")

        except Exception as e:
            # Log full error with traceback
            logger.error(
                f"Discovery run failed: {str(e)}",
                exc_info=True,
                extra={"custom_prompt": custom_prompt}
            )

            # Show user-friendly error with log file hint
            error_type = type(e).__name__
            error_msg = str(e)[:100]  # Show more than 50 chars
            footer.set_run_status("")
            footer.show_message(
                f"Discovery failed: {error_type}: {error_msg}. Check ~/.kepler/logs/ for details."
            )

        finally:
            self.is_discovery_running = False
            footer.set_context("list")

    def action_save_article(self) -> None:
        """Save current article."""
        list_pane = self.query_one(ArticleListPane)
        article = list_pane.current_article

        if not article:
            return

        # Import here to avoid circular dependency
        from kepler.persistence.saved_articles import SavedArticlesManager

        manager = SavedArticlesManager(self.settings.kepler_home)
        manager.save_article(article)

        # Update state
        article.is_saved = True
        if self._state:
            self._state.mark_saved(article.rank)
            self._save_state()

        # Update UI
        item = list_pane.get_item_by_rank(article.rank)
        if item:
            item.mark_saved()

        footer = self.query_one(FooterBar)
        footer.show_message("Article saved!")

    def action_see_less(self) -> None:
        """Show see less feedback dialog."""
        list_pane = self.query_one(ArticleListPane)
        article = list_pane.current_article

        if not article:
            return

        def handle_feedback_result(result: SeeLessFeedback | None) -> None:
            if result is None:
                return

            # Process feedback in a worker
            self.run_worker(
                self._process_see_less_feedback(article, result),
                name="see_less_feedback",
            )

        self.push_screen(SeeLessFeedbackDialog(), handle_feedback_result)

    async def _process_see_less_feedback(
        self,
        article: Article,
        result: SeeLessFeedback,
    ) -> None:
        """Process see less feedback in background.

        Args:
            article: Article to dismiss.
            result: Feedback result from dialog.
        """
        from kepler.feedback.see_less import SeeLessFeedbackHandler

        handler = SeeLessFeedbackHandler(self.settings)

        try:
            # Generate and save preference
            line = await handler.generate_preference_line(
                result.reason_type,
                result.reason_value,
                article,
            )
            handler.append_to_preferences(line, result.reason_type)

            # Update state
            article.is_dismissed = True
            article.dismiss_reason = f"{result.reason_type}: {result.reason_value}"

            if self._state:
                self._state.mark_dismissed(
                    article.rank,
                    result.reason_type,
                    result.reason_value,
                )
                self._save_state()

            # Update UI
            list_pane = self.query_one(ArticleListPane)
            item = list_pane.get_item_by_rank(article.rank)
            if item:
                item.mark_dismissed(article.dismiss_reason)

            footer = self.query_one(FooterBar)
            footer.show_message("Preference saved!")

        except Exception as e:
            footer = self.query_one(FooterBar)
            footer.show_message(f"Error: {str(e)[:30]}")

    def action_open_browser(self) -> None:
        """Open current article in browser."""
        list_pane = self.query_one(ArticleListPane)
        article = list_pane.current_article

        if article:
            open_in_browser(str(article.url))
            footer = self.query_one(FooterBar)
            footer.show_message("Opened in browser")

    def action_open_all(self) -> None:
        """Open all articles in browser."""
        if not self._articles:
            return

        # Confirm
        urls = [str(a.url) for a in self._articles]
        opened = open_all_in_browser(urls)

        footer = self.query_one(FooterBar)
        footer.show_message(f"Opened {opened} articles in browser")

    def action_copy_url(self) -> None:
        """Copy current article URL."""
        list_pane = self.query_one(ArticleListPane)
        article = list_pane.current_article

        if article:
            copy_to_clipboard(str(article.url))
            footer = self.query_one(FooterBar)
            footer.show_message("URL copied!")

    def action_copy_markdown(self) -> None:
        """Copy current article as markdown link."""
        list_pane = self.query_one(ArticleListPane)
        article = list_pane.current_article

        if article:
            copy_markdown_link(article.title, str(article.url))
            footer = self.query_one(FooterBar)
            footer.show_message("Markdown link copied!")

    def action_next_article(self) -> None:
        """Go to next article."""
        list_pane = self.query_one(ArticleListPane)
        list_pane.select_next()

    def action_focus_list(self) -> None:
        """Focus the article list pane."""
        list_pane = self.query_one(ArticleListPane)
        list_pane.focus()

        footer = self.query_one(FooterBar)
        footer.set_context("list")

    def action_focus_reader(self) -> None:
        """Focus the reader pane."""
        reader = self.query_one(ReaderPane)
        reader.focus()

        footer = self.query_one(FooterBar)
        footer.set_context("reader")
