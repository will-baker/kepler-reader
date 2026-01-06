"""X/Twitter scout using xAI API."""

import asyncio
import logging
import os
from datetime import datetime, timedelta
from typing import Optional

from kepler.agents.scouts.base_scout import BaseScout
from kepler.config.settings import Settings
from kepler.models.scout_output import ScoutArticle, ScoutOutput

logger = logging.getLogger(__name__)


class XScout(BaseScout):
    """Scout using xAI API to search X/Twitter for articles."""

    scout_name = "x-scout"

    def __init__(self, settings: Settings):
        """Initialize X scout.

        Args:
            settings: Application settings.
        """
        super().__init__(settings)
        self._client = None

    def _get_client(self):
        """Lazily initialize xAI client."""
        if self._client is None:
            # Configure gRPC to use IPv4 only (fixes corporate network IPv6 routing issues)
            os.environ.setdefault("GRPC_DNS_RESOLVER", "native")

            # Use custom SSL certificate if provided
            if self.settings.ssl_cert_path:
                os.environ.setdefault("GRPC_DEFAULT_SSL_ROOTS_FILE_PATH", self.settings.ssl_cert_path)

            from xai_sdk import Client

            self._client = Client(api_key=self.settings.xai_api_key)
        return self._client

    async def run(
        self,
        prompt: str,
        run_id: str,
        time_window: str = "7d",
    ) -> ScoutOutput:
        """Search X for articles using xAI's x_search tool.

        Args:
            prompt: Search prompt from orchestrator.
            run_id: Discovery run identifier.
            time_window: Time window for search (e.g., "7d").

        Returns:
            ScoutOutput with up to 30 ranked articles.
        """
        try:
            # Parse time window
            days = int(time_window.rstrip("d"))
            from_date = datetime.now() - timedelta(days=days)
            to_date = datetime.now()

            # Enhance prompt with output format instructions
            enhanced_prompt = self._build_enhanced_prompt(prompt)

            # Run the search (in thread pool since xAI SDK may be sync)
            result = await asyncio.get_event_loop().run_in_executor(
                None,
                lambda: self._execute_search(enhanced_prompt, from_date, to_date),
            )

            # Log the raw response for debugging
            logger.debug(f"X Scout raw response (first 500 chars): {result[:500]}")
            logger.debug(f"X Scout raw response length: {len(result)} chars")

            # Parse articles from response
            articles = self._parse_articles_from_json(result)
            logger.debug(f"X Scout parsed {len(articles)} articles from response")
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
                error=f"X Scout failed: {str(e)}",
            )

    def _execute_search(
        self,
        prompt: str,
        from_date: datetime,
        to_date: datetime,
    ) -> str:
        """Execute the xAI search (synchronous).

        Args:
            prompt: Enhanced search prompt.
            from_date: Start of search window.
            to_date: End of search window.

        Returns:
            Response content as string.
        """
        from xai_sdk.chat import user
        from xai_sdk.tools import x_search

        client = self._get_client()

        # Create chat with x_search tool
        chat = client.chat.create(
            model=self.settings.xai_model,
            tools=[
                x_search(
                    from_date=from_date,
                    to_date=to_date,
                )
            ],
            include=["inline_citations"],
        )

        # Add the search prompt
        chat.append(user(prompt))

        # Stream and collect response
        full_response = None
        for response, chunk in chat.stream():
            full_response = response

        if full_response is None:
            raise ValueError("No response from xAI API")

        return full_response.content

    def _build_enhanced_prompt(self, prompt: str) -> str:
        """Build enhanced prompt with output format instructions.

        Args:
            prompt: Original orchestrator prompt.

        Returns:
            Enhanced prompt with JSON output instructions.
        """
        return f"""{prompt}

IMPORTANT OUTPUT FORMAT:
Return your findings as a JSON array with exactly 30 articles (or fewer if not enough found).
Each article must have these fields:
- rank: number (1-30)
- title: string (article title)
- url: string (full article URL)
- author: string or null (article author)
- source: string (publisher/domain)
- published_at: string or null (ISO 8601 date if known)
- reading_time_mins: number or null (estimated reading time)
- reasoning: string (2-3 sentences explaining why this article is valuable, social proof signals, and relevance to user interests)

Return ONLY the JSON array, no other text. Example format:
[
  {{
    "rank": 1,
    "title": "Article Title",
    "url": "https://example.com/article",
    "author": "Author Name",
    "source": "example.com",
    "published_at": "2026-01-01T10:00:00Z",
    "reading_time_mins": 15,
    "reasoning": "High engagement from technical community. Provides deep analysis on the topic."
  }}
]
"""
