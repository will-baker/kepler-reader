"""Base scout agent class."""

import json
import logging
from abc import abstractmethod
from pathlib import Path
from urllib.parse import urlparse

from kepler.agents.base import BaseAgent
from kepler.config.settings import Settings
from kepler.models.scout_output import ScoutArticle, ScoutOutput

logger = logging.getLogger(__name__)


class BaseScout(BaseAgent[ScoutOutput]):
    """Base class for scout agents."""

    # Override in subclass with scout directory name
    scout_name: str = ""

    def __init__(self, settings: Settings):
        """Initialize scout agent.

        Args:
            settings: Application settings.
        """
        super().__init__(settings)
        self._config: dict | None = None

    @abstractmethod
    async def run(
        self,
        prompt: str,
        run_id: str,
        time_window: str = "7d",
    ) -> ScoutOutput:
        """Execute scout search and return results.

        Args:
            prompt: Search prompt from orchestrator.
            run_id: Discovery run identifier.
            time_window: Time window for search (e.g., "7d", "30d").

        Returns:
            ScoutOutput with up to 30 ranked articles.
        """
        ...

    def load_config(self) -> dict:
        """Load scout-specific config.json.

        Returns:
            Scout configuration dict.
        """
        if self._config is None:
            config_path = self._get_config_path()
            if config_path.exists():
                self._config = json.loads(config_path.read_text())
            else:
                self._config = self._get_default_config()
        return self._config

    def load_system_prompt(self) -> str:
        """Load the scout template from template file.

        Returns:
            Scout template text.
        """
        template_path = self._get_template_path()
        if template_path.exists():
            return template_path.read_text()
        return f"[Template not found for {self.scout_name}]"

    def filter_blacklisted(
        self, articles: list[ScoutArticle]
    ) -> list[ScoutArticle]:
        """Remove articles from blacklisted domains.

        Args:
            articles: List of scout articles.

        Returns:
            Filtered list without blacklisted domains.
        """
        config = self.load_config()
        blacklist = set(config.get("blacklisted_domains", []))

        filtered = []
        for article in articles:
            domain = urlparse(str(article.url)).netloc.lower()
            # Remove www. prefix for comparison
            if domain.startswith("www."):
                domain = domain[4:]

            if domain not in blacklist:
                filtered.append(article)

        return filtered

    def _get_config_path(self) -> Path:
        """Get path to config.json for this scout."""
        return self.settings.scouts_dir / self.scout_name / "config.json"

    def _get_template_path(self) -> Path:
        """Get path to template.md for this scout."""
        return self.settings.scouts_dir / self.scout_name / "template.md"

    def _get_default_config(self) -> dict:
        """Get default configuration for scout."""
        return {
            "blacklisted_domains": ["reddit.com", "medium.com", "linkedin.com"],
            "max_items": 30,
            "timeout_seconds": 2700,
        }

    def _parse_articles_from_json(self, json_str: str) -> list[ScoutArticle]:
        """Parse articles from JSON response.

        Args:
            json_str: JSON string containing article list.

        Returns:
            List of ScoutArticle objects.
        """
        # Clean up JSON string
        json_str = self._ensure_json_response(json_str)

        try:
            data = json.loads(json_str)
        except json.JSONDecodeError as e:
            logger.warning(f"JSON decode error: {e}. Response: {json_str[:200]}")
            return []

        # Handle both array and object with items key
        if isinstance(data, list):
            items = data
            logger.debug(f"Parsed JSON as array with {len(items)} items")
        elif isinstance(data, dict) and "items" in data:
            items = data["items"]
            logger.debug(f"Parsed JSON as dict with 'items' key, {len(items)} items")
        else:
            logger.warning(f"Unexpected JSON structure. Type: {type(data)}, Keys: {data.keys() if isinstance(data, dict) else 'N/A'}")
            return []

        articles = []
        for i, item in enumerate(items[:30]):  # Limit to 30
            try:
                # Ensure rank is set
                if "rank" not in item:
                    item["rank"] = i + 1
                article = ScoutArticle.model_validate(item)
                articles.append(article)
            except Exception as e:
                # Skip invalid articles
                logger.debug(f"Skipping invalid article at index {i}: {e}")
                continue

        logger.debug(f"Successfully parsed {len(articles)} articles out of {len(items)} items")
        return articles

    def _get_agent_identifier(self) -> str:
        """Get the agent identifier for ScoutOutput.

        Returns:
            Agent identifier string (e.g., "scout-x").
        """
        # Map scout_name to agent identifier
        mapping = {
            "x-scout": "scout-x",
            "deepresearch-openai": "scout-openai",
            "deepresearch-gemini": "scout-gemini",
        }
        return mapping.get(self.scout_name, f"scout-{self.scout_name}")
