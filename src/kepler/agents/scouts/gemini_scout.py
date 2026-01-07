"""Gemini Deep Research scout."""

import asyncio
import logging
from datetime import datetime

import certifi
import httpx

from kepler.agents.scouts.base_scout import BaseScout
from kepler.config.settings import Settings
from kepler.models.scout_output import ScoutOutput

logger = logging.getLogger(__name__)


class GeminiDeepResearchScout(BaseScout):
    """Scout using Gemini Deep Research API."""

    scout_name = "deepresearch-gemini"

    def __init__(self, settings: Settings):
        """Initialize Gemini Deep Research scout.

        Args:
            settings: Application settings.
        """
        super().__init__(settings)
        self._client = None

    def _get_client(self):
        """Lazily initialize Gemini client."""
        if self._client is None:
            from google import genai
            from google.genai.types import HttpOptions

            logger.debug("Creating Gemini client with certifi SSL bundle")
            try:
                # Explicitly use certifi's CA bundle for SSL verification
                # This ensures consistent behavior across different runtime contexts
                http_client = httpx.Client(verify=certifi.where())
                http_options = HttpOptions(httpxClient=http_client)

                self._client = genai.Client(
                    api_key=self.settings.google_api_key,
                    http_options=http_options,
                )
                logger.debug("Gemini client created successfully")
            except Exception as e:
                logger.error(
                    f"Failed to create Gemini client: {type(e).__name__}: {str(e)}",
                    exc_info=True,
                )
                raise
        return self._client

    async def run(
        self,
        prompt: str,
        run_id: str,
        time_window: str = "7d",
    ) -> ScoutOutput:
        """Execute deep research using Gemini's Interactions API.

        Uses background mode with polling for long-running research tasks.

        Args:
            prompt: Search prompt from orchestrator.
            run_id: Discovery run identifier.
            time_window: Time window for search (e.g., "7d").

        Returns:
            ScoutOutput with up to 30 ranked articles.
        """
        try:
            # Enhance prompt with output format instructions
            enhanced_prompt = self._build_enhanced_prompt(prompt, time_window)

            # Start background research
            logger.debug("Getting Gemini client")
            client = self._get_client()

            logger.debug(f"Creating Gemini interaction with agent: {self.settings.gemini_deep_research_agent}")
            interaction = client.interactions.create(
                input=enhanced_prompt,
                agent=self.settings.gemini_deep_research_agent,
                background=True,
            )
            logger.debug(f"Gemini interaction created with ID: {interaction.id}")

            # Poll for completion
            # Gemini has max 60 min research time per docs
            poll_interval = 10  # seconds
            max_polls = min(self.settings.scout_timeout, 3600) // poll_interval

            for _ in range(max_polls):
                interaction = client.interactions.get(interaction.id)

                if interaction.status == "completed":
                    break
                elif interaction.status == "failed":
                    error_msg = getattr(interaction, "error", "Unknown error")
                    return ScoutOutput(
                        run_id=run_id,
                        agent=self._get_agent_identifier(),
                        window=time_window,
                        generated_at=datetime.now(),
                        items=[],
                        error=f"Gemini Deep Research failed: {error_msg}",
                    )

                await asyncio.sleep(poll_interval)

            if interaction.status != "completed":
                return ScoutOutput(
                    run_id=run_id,
                    agent=self._get_agent_identifier(),
                    window=time_window,
                    generated_at=datetime.now(),
                    items=[],
                    error="Gemini Deep Research timed out",
                )

            # Get output text from the last output
            output_text = ""
            if interaction.outputs:
                output_text = interaction.outputs[-1].text or ""

            # Parse articles from output
            articles = self._parse_articles_from_json(output_text)
            articles = self.filter_blacklisted(articles)

            # Re-rank after filtering
            for i, article in enumerate(articles):
                article.rank = i + 1

            return ScoutOutput(
                run_id=run_id,
                agent=self._get_agent_identifier(),
                window=time_window,
                generated_at=datetime.now(),
                items=articles[:30],
            )

        except Exception as e:
            logger.error(f"Gemini scout failed with error: {type(e).__name__}: {str(e)}", exc_info=True)
            return ScoutOutput(
                run_id=run_id,
                agent=self._get_agent_identifier(),
                window=time_window,
                generated_at=datetime.now(),
                items=[],
                error=f"Gemini Deep Research failed: {type(e).__name__}: {str(e)}",
            )

    def _build_enhanced_prompt(self, prompt: str, time_window: str) -> str:
        """Build enhanced prompt with output format instructions.

        Args:
            prompt: Original orchestrator prompt.
            time_window: Time window for search.

        Returns:
            Enhanced prompt with JSON output instructions.
        """
        return f"""{prompt}

TIME WINDOW: Search for articles published within the last {time_window}.

IMPORTANT OUTPUT FORMAT:
After completing your research, return your findings as a JSON array with exactly 30 articles (or fewer if not enough high-quality articles found).

Each article must have these fields:
- rank: number (1-30, ordered by relevance and quality)
- title: string (article title)
- url: string (full article URL)
- author: string or null (article author if known)
- source: string (publisher/domain)
- published_at: string or null (ISO 8601 date if known)
- reading_time_mins: number or null (estimated reading time based on length)
- reasoning: string (2-3 sentences explaining why this article is valuable, how it synthesizes information, and relevance to the search criteria)

Return ONLY the JSON array, no other text or explanation. Example format:
[
  {{
    "rank": 1,
    "title": "Article Title",
    "url": "https://example.com/article",
    "author": "Author Name",
    "source": "example.com",
    "published_at": "2026-01-01T10:00:00Z",
    "reading_time_mins": 15,
    "reasoning": "Comprehensive analysis synthesizing multiple sources. Provides balanced perspective on the topic."
  }}
]
"""
