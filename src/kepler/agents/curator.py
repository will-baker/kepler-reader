"""Curator agent for synthesizing scout outputs."""

import json
from datetime import datetime
from typing import Optional

import anthropic
import httpx

from kepler.agents.base import BaseAgent
from kepler.config.settings import Settings
from kepler.models.article import Article
from kepler.models.curator_output import CuratorOutput
from kepler.models.scout_output import ScoutOutput


class CuratorAgent(BaseAgent[CuratorOutput]):
    """Synthesizes scout outputs into final top 10 ranking."""

    template_name = "curator.md"

    def __init__(self, settings: Settings):
        """Initialize curator agent.

        Args:
            settings: Application settings.
        """
        super().__init__(settings)

        # Create HTTP client with SSL verification setting
        # Use custom cert path if provided, otherwise use verify_ssl boolean
        verify = settings.ssl_cert_path if (settings.verify_ssl and settings.ssl_cert_path) else settings.verify_ssl
        http_client = httpx.Client(verify=verify)
        self.client = anthropic.Anthropic(
            api_key=settings.anthropic_api_key,
            http_client=http_client
        )

    async def run(
        self,
        preferences: str,
        scout_outputs: list[ScoutOutput],
        run_id: str,
    ) -> CuratorOutput:
        """Synthesize scout outputs into final top 10 ranking.

        Args:
            preferences: Content of Preferences.md file.
            scout_outputs: List of ScoutOutput from each scout.
            run_id: Discovery run identifier.

        Returns:
            CuratorOutput with top 10 curated articles.
        """
        system_prompt = self.load_system_prompt()

        # Build user message with preferences and scout outputs
        user_content = self._build_user_message(preferences, scout_outputs, run_id)

        # Call Claude API
        response = self.client.messages.create(
            model=self.settings.curator_model,
            max_tokens=8192,
            system=system_prompt,
            messages=[{"role": "user", "content": user_content}],
            timeout=self.settings.curator_timeout,
        )

        # Parse JSON response
        response_text = response.content[0].text
        json_str = self._ensure_json_response(response_text)

        try:
            data = json.loads(json_str)
        except json.JSONDecodeError as e:
            raise ValueError(f"Failed to parse curator response as JSON: {e}")

        # Ensure required fields
        data["run_id"] = run_id
        if "generated_at" not in data:
            data["generated_at"] = datetime.now().isoformat()

        # Calculate age_days for each article
        output = CuratorOutput.model_validate(data)
        for article in output.top_articles:
            article.update_age()

        return output

    def _build_user_message(
        self,
        preferences: str,
        scout_outputs: list[ScoutOutput],
        run_id: str,
    ) -> str:
        """Build the user message for the curator.

        Args:
            preferences: User preferences content.
            scout_outputs: List of scout outputs.
            run_id: Discovery run identifier.

        Returns:
            Formatted user message.
        """
        message_parts = [
            "## User Preferences",
            "",
            preferences,
            "",
            "## Scout Results",
            "",
        ]

        # Format each scout's output
        for output in scout_outputs:
            scout_display = output.agent.replace("scout-", "").title()

            if output.error:
                message_parts.extend([
                    f"### {scout_display} Scout (FAILED)",
                    "",
                    f"Error: {output.error}",
                    "",
                ])
            else:
                # Convert scout articles to JSON-serializable format
                items_data = []
                for item in output.items:
                    item_dict = item.model_dump()
                    # Convert datetime to string
                    if item_dict.get("published_at"):
                        item_dict["published_at"] = item_dict["published_at"].isoformat()
                    # Convert HttpUrl to string
                    item_dict["url"] = str(item_dict["url"])
                    items_data.append(item_dict)

                message_parts.extend([
                    f"### {scout_display} Scout ({output.article_count} articles)",
                    "",
                    f"Time window: {output.window}",
                    "",
                    "```json",
                    json.dumps(items_data, indent=2),
                    "```",
                    "",
                ])

        # Add instructions
        total_articles = sum(o.article_count for o in scout_outputs)
        message_parts.extend([
            "## Instructions",
            "",
            f"You have received {total_articles} articles from the scouts above.",
            "Synthesize these into a final top 10 ranking based on the user's preferences.",
            "",
            f"Use run_id: {run_id}",
            "",
            "Return your response as valid JSON matching the output format in your system prompt.",
        ])

        return "\n".join(message_parts)

    def load_preferences(self) -> str:
        """Load user preferences from Preferences.md.

        Returns:
            Content of Preferences.md file.
        """
        prefs_path = self.settings.preferences_path
        if prefs_path.exists():
            return prefs_path.read_text()
        return "[Preferences not found]"
