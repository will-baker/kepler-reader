"""Discovery runner orchestrating the full pipeline."""

import asyncio
import json
import time
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Callable, Optional

from kepler.agents.orchestrator import OrchestratorAgent
from kepler.agents.curator import CuratorAgent
from kepler.agents.scouts import (
    XScout,
    OpenAIDeepResearchScout,
    GeminiDeepResearchScout,
)
from kepler.config.settings import Settings
from kepler.extraction.fetcher import ArticleFetcher
from kepler.extraction.extractor import ArticleExtractor
from kepler.extraction.cache import ArticleCache
from kepler.models.curator_output import CuratorOutput
from kepler.models.orchestrator import OrchestratorOutput
from kepler.models.scout_output import ScoutOutput
from kepler.models.state import RunState
from kepler.utils.logging import get_logger

logger = get_logger(__name__)


@dataclass
class DiscoveryProgress:
    """Progress update during discovery run."""

    stage: str  # "orchestrator", "scouts", "curator", "extraction"
    scout_status: dict[str, str] = field(default_factory=dict)
    elapsed_seconds: int = 0
    message: str = ""

    @property
    def is_complete(self) -> bool:
        """Check if discovery is complete."""
        return self.stage == "complete"


class DiscoveryRunner:
    """Orchestrates the full discovery pipeline."""

    def __init__(
        self,
        settings: Settings,
        on_progress: Optional[Callable[[DiscoveryProgress], None]] = None,
    ):
        """Initialize discovery runner.

        Args:
            settings: Application settings.
            on_progress: Optional callback for progress updates.
        """
        self.settings = settings
        self.on_progress = on_progress

        # Initialize agents
        self.orchestrator = OrchestratorAgent(settings)
        self.curator = CuratorAgent(settings)

        # Scouts will be initialized with settings
        self.scouts = {
            "x-scout": XScout(settings),
            "deepresearch-openai": OpenAIDeepResearchScout(settings),
            "deepresearch-gemini": GeminiDeepResearchScout(settings),
        }

    async def run(
        self,
        custom_prompt: Optional[str] = None,
    ) -> CuratorOutput:
        """Execute full discovery pipeline.

        Args:
            custom_prompt: Optional custom prompt for this run.

        Returns:
            CuratorOutput with top 10 curated articles.
        """
        start_time = time.time()
        run_id = datetime.now().strftime("%Y-%m-%dT%H-%M-%SZ")
        logger.info(f"Starting discovery run {run_id}")

        # Create run directory
        run_dir = self.settings.runs_dir / run_id
        run_dir.mkdir(parents=True, exist_ok=True)
        logger.debug(f"Created run directory: {run_dir}")

        # Load preferences and scout templates
        try:
            preferences = self.orchestrator.load_preferences()
            scout_templates = self.orchestrator.load_scout_templates()
            logger.debug(f"Loaded preferences and {len(scout_templates)} scout templates")
        except Exception as e:
            logger.error(f"Failed to load preferences/templates: {e}", exc_info=True)
            raise

        # Stage 1: Orchestrator
        self._emit_progress(
            "orchestrator", {}, self._elapsed(start_time),
            "Generating scout prompts..."
        )
        logger.info("Stage 1: Running orchestrator")

        try:
            orchestrator_output = await self.orchestrator.run(
                preferences=preferences,
                scout_templates=scout_templates,
                custom_prompt=custom_prompt,
            )
            logger.info(f"Orchestrator completed. Time window: {orchestrator_output.time_window}")
        except Exception as e:
            logger.error(f"Orchestrator failed: {e}", exc_info=True)
            raise

        # Save orchestrator output
        self._save_json(run_dir / "orchestrator-output.json", orchestrator_output)

        # Stage 2: Scouts (parallel)
        scout_status = {name: "pending" for name in self.scouts}
        self._emit_progress(
            "scouts", scout_status, self._elapsed(start_time),
            "Starting scouts..."
        )
        logger.info(f"Stage 2: Running {len(self.scouts)} scouts in parallel")

        try:
            scout_outputs = await self._run_scouts_parallel(
                orchestrator_output,
                run_id,
                scout_status,
                start_time,
                run_dir,
            )
            successful_scouts = [s for s in scout_outputs if not s.error]
            logger.info(f"Scouts completed: {len(successful_scouts)}/{len(scout_outputs)} successful")
        except Exception as e:
            logger.error(f"Scout execution failed: {e}", exc_info=True)
            raise

        # Stage 3: Curator
        self._emit_progress(
            "curator", scout_status, self._elapsed(start_time),
            "Curating top 10..."
        )
        logger.info("Stage 3: Running curator")

        try:
            curator_output = await self.curator.run(
                preferences=preferences,
                scout_outputs=scout_outputs,
                run_id=run_id,
            )
            logger.info(f"Curator completed with {len(curator_output.top_articles)} articles")
        except Exception as e:
            logger.error(f"Curator failed: {e}", exc_info=True)
            raise

        # Save curator output
        self._save_json(run_dir / "curator-shortlist.json", curator_output)

        # Stage 4: Extraction
        self._emit_progress(
            "extraction", scout_status, self._elapsed(start_time),
            "Extracting articles..."
        )
        logger.info("Stage 4: Extracting article content")

        try:
            await self._extract_articles_parallel(curator_output, run_dir)
            logger.info("Article extraction completed")
        except Exception as e:
            logger.error(f"Article extraction failed: {e}", exc_info=True)
            # Don't raise - extraction failures are non-fatal

        # Initialize run state
        state = RunState(run_id=run_id)
        self._save_json(run_dir / "state.json", state)

        # Complete
        total_time = self._elapsed(start_time)
        self._emit_progress(
            "complete", scout_status, total_time,
            "Discovery complete!"
        )
        logger.info(f"Discovery run {run_id} completed successfully in {total_time}s")

        return curator_output

    async def _run_scouts_parallel(
        self,
        orchestrator_output: OrchestratorOutput,
        run_id: str,
        scout_status: dict[str, str],
        start_time: float,
        run_dir: Path,
    ) -> list[ScoutOutput]:
        """Run all scouts in parallel with progress updates.

        Args:
            orchestrator_output: Output from orchestrator.
            run_id: Discovery run identifier.
            scout_status: Dict to track scout statuses.
            start_time: Discovery start time.
            run_dir: Run directory for saving outputs.

        Returns:
            List of ScoutOutput from each scout.
        """

        async def run_scout(name: str, prompt: str) -> ScoutOutput:
            """Run a single scout with progress tracking."""
            logger.info(f"Starting scout: {name}")
            scout_status[name] = "running"
            self._emit_progress(
                "scouts", scout_status, self._elapsed(start_time),
                f"{name} searching..."
            )

            try:
                result = await asyncio.wait_for(
                    self.scouts[name].run(
                        prompt=prompt,
                        run_id=run_id,
                        time_window=orchestrator_output.time_window,
                    ),
                    timeout=self.settings.scout_timeout,
                )

                if result.error:
                    scout_status[name] = "failed"
                    logger.warning(f"Scout {name} failed: {result.error}")
                else:
                    scout_status[name] = "completed"
                    logger.info(f"Scout {name} completed with {len(result.items)} items")

            except asyncio.TimeoutError:
                logger.error(f"Scout {name} timed out after {self.settings.scout_timeout}s")
                result = ScoutOutput(
                    run_id=run_id,
                    agent=self.scouts[name]._get_agent_identifier(),
                    window=orchestrator_output.time_window,
                    generated_at=datetime.now(),
                    items=[],
                    error="Scout timed out",
                )
                scout_status[name] = "failed"

            except Exception as e:
                logger.error(f"Scout {name} failed with exception: {e}", exc_info=True)
                result = ScoutOutput(
                    run_id=run_id,
                    agent=self.scouts[name]._get_agent_identifier(),
                    window=orchestrator_output.time_window,
                    generated_at=datetime.now(),
                    items=[],
                    error=f"Scout error: {str(e)}",
                )
                scout_status[name] = "failed"

            self._emit_progress(
                "scouts", scout_status, self._elapsed(start_time),
                f"{name} {'completed' if result.is_successful else 'failed'}"
            )

            return result

        # Create tasks for all scouts
        tasks = [
            run_scout("x-scout", orchestrator_output.prompts.x_scout),
            run_scout(
                "deepresearch-openai",
                orchestrator_output.prompts.deepresearch_openai,
            ),
            run_scout(
                "deepresearch-gemini",
                orchestrator_output.prompts.deepresearch_gemini,
            ),
        ]

        # Run all scouts in parallel
        results = await asyncio.gather(*tasks, return_exceptions=True)

        # Process results and save outputs
        scout_outputs = []
        scout_names = ["x-scout", "deepresearch-openai", "deepresearch-gemini"]

        for i, result in enumerate(results):
            name = scout_names[i]

            if isinstance(result, ScoutOutput):
                scout_outputs.append(result)
                # Save scout output
                output_name = name.replace("-", "_").replace("deepresearch_", "")
                self._save_json(run_dir / f"scout-{output_name}.json", result)

            elif isinstance(result, Exception):
                # Create error output
                error_output = ScoutOutput(
                    run_id=run_id,
                    agent=self.scouts[name]._get_agent_identifier(),
                    window=orchestrator_output.time_window,
                    generated_at=datetime.now(),
                    items=[],
                    error=f"Exception: {str(result)}",
                )
                scout_outputs.append(error_output)

        return scout_outputs

    async def _extract_articles_parallel(
        self,
        curator_output: CuratorOutput,
        run_dir: Path,
    ) -> None:
        """Extract all articles in parallel.

        Args:
            curator_output: Curator output with top 10 articles.
            run_dir: Run directory for caching.
        """
        cache = ArticleCache(run_dir)
        extractor = ArticleExtractor()

        async def extract_one(rank: int, url: str) -> None:
            """Extract a single article."""
            async with ArticleFetcher(
                timeout=self.settings.extraction_timeout,
                verify_ssl=self.settings.verify_ssl,
                ssl_cert_path=self.settings.ssl_cert_path,
            ) as fetcher:
                html = await fetcher.fetch(url)

            if html:
                extracted = extractor.extract(html, url)
                if extracted:
                    cache.put(rank, extracted.content)

        # Create extraction tasks
        tasks = [
            extract_one(article.rank, str(article.url))
            for article in curator_output.top_articles
        ]

        # Run all extractions in parallel
        await asyncio.gather(*tasks, return_exceptions=True)

    def _emit_progress(
        self,
        stage: str,
        scout_status: dict[str, str],
        elapsed: int,
        message: str,
    ) -> None:
        """Emit progress update.

        Args:
            stage: Current stage.
            scout_status: Scout status dict.
            elapsed: Elapsed seconds.
            message: Progress message.
        """
        if self.on_progress:
            progress = DiscoveryProgress(
                stage=stage,
                scout_status=dict(scout_status),
                elapsed_seconds=elapsed,
                message=message,
            )
            self.on_progress(progress)

    def _elapsed(self, start_time: float) -> int:
        """Calculate elapsed seconds.

        Args:
            start_time: Start time.

        Returns:
            Elapsed seconds.
        """
        return int(time.time() - start_time)

    def _save_json(self, path: Path, data) -> None:
        """Save data as JSON.

        Args:
            path: File path.
            data: Data to save (Pydantic model or dict).
        """
        if hasattr(data, "model_dump"):
            content = data.model_dump(mode="json")
        else:
            content = data

        path.write_text(json.dumps(content, indent=2, default=str))
