"""OpenAI Deep Research scout."""

import asyncio
from datetime import datetime

import httpx

from kepler.agents.scouts.base_scout import BaseScout
from kepler.config.settings import Settings
from kepler.models.scout_output import ScoutOutput


class OpenAIDeepResearchScout(BaseScout):
    """Scout using OpenAI Deep Research API."""

    scout_name = "deepresearch-openai"

    def __init__(self, settings: Settings):
        """Initialize OpenAI Deep Research scout.

        Args:
            settings: Application settings.
        """
        super().__init__(settings)
        self._client = None

    def _get_client(self):
        """Lazily initialize OpenAI client."""
        if self._client is None:
            from openai import OpenAI

            # Create HTTP client with SSL verification setting
            # Use custom cert path if provided, otherwise use verify_ssl boolean
            verify = (
                self.settings.ssl_cert_path
                if (self.settings.verify_ssl and self.settings.ssl_cert_path)
                else self.settings.verify_ssl
            )
            http_client = httpx.Client(verify=verify)
            self._client = OpenAI(
                api_key=self.settings.openai_api_key,
                timeout=self.settings.openai_client_timeout,
                http_client=http_client,
            )
        return self._client

    async def run(
        self,
        prompt: str,
        run_id: str,
        time_window: str = "7d",
    ) -> ScoutOutput:
        """Execute deep research using OpenAI's Responses API.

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
            client = self._get_client()

            response = client.responses.create(
                model=self.settings.openai_deep_research_model,
                input=enhanced_prompt,
                background=True,
                tools=[{"type": "web_search_preview"}],
            )

            # Poll for completion
            poll_interval = 10  # seconds
            max_polls = self.settings.scout_timeout // poll_interval

            for _ in range(max_polls):
                if response.status == "completed":
                    break
                elif response.status == "failed":
                    error_msg = getattr(response, "error", "Unknown error")
                    return ScoutOutput(
                        run_id=run_id,
                        agent=self._get_agent_identifier(),
                        window=time_window,
                        generated_at=datetime.now(),
                        items=[],
                        error=f"OpenAI Deep Research failed: {error_msg}",
                    )

                await asyncio.sleep(poll_interval)
                response = client.responses.retrieve(response.id)

            if response.status != "completed":
                return ScoutOutput(
                    run_id=run_id,
                    agent=self._get_agent_identifier(),
                    window=time_window,
                    generated_at=datetime.now(),
                    items=[],
                    error="OpenAI Deep Research timed out",
                )

            # Parse articles from output
            output_text = response.output_text or ""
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
            return ScoutOutput(
                run_id=run_id,
                agent=self._get_agent_identifier(),
                window=time_window,
                generated_at=datetime.now(),
                items=[],
                error=f"OpenAI Deep Research failed: {str(e)}",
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
- reasoning: string (2-3 sentences explaining why this article is valuable, what makes it authoritative, and how it relates to the search criteria)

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
    "reasoning": "Comprehensive technical analysis with citations. Highly relevant to the search criteria."
  }}
]
"""
