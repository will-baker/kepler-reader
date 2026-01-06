"""Base agent class for Kepler agents."""

from abc import ABC, abstractmethod
from pathlib import Path
from typing import Generic, TypeVar

from pydantic import BaseModel

from kepler.config.settings import Settings

T = TypeVar("T", bound=BaseModel)


class BaseAgent(ABC, Generic[T]):
    """Abstract base class for all agents."""

    # Override in subclass with template filename
    template_name: str = ""

    def __init__(self, settings: Settings):
        """Initialize the agent.

        Args:
            settings: Application settings.
        """
        self.settings = settings

    @abstractmethod
    async def run(self, **kwargs) -> T:
        """Execute the agent and return typed output.

        Args:
            **kwargs: Agent-specific arguments.

        Returns:
            Agent output as a Pydantic model.
        """
        ...

    def load_system_prompt(self) -> str:
        """Load the system prompt from template file.

        Returns:
            System prompt text.

        Raises:
            FileNotFoundError: If template file doesn't exist.
        """
        if not self.template_name:
            raise ValueError(f"{self.__class__.__name__} must define template_name")

        template_path = self.settings.templates_dir / self.template_name
        if not template_path.exists():
            raise FileNotFoundError(f"Template not found: {template_path}")

        return template_path.read_text()

    def _ensure_json_response(self, content: str) -> str:
        """Extract JSON from response content.

        Handles cases where the model wraps JSON in markdown code blocks.

        Args:
            content: Raw response content.

        Returns:
            Extracted JSON string.
        """
        content = content.strip()

        # Handle markdown code blocks
        if content.startswith("```json"):
            content = content[7:]
        elif content.startswith("```"):
            content = content[3:]

        if content.endswith("```"):
            content = content[:-3]

        return content.strip()
