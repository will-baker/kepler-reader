"""Orchestrator agent for generating scout prompts."""

import json
from datetime import datetime
from typing import Optional

import anthropic
import httpx

from kepler.agents.base import BaseAgent
from kepler.config.settings import Settings
from kepler.models.orchestrator import OrchestratorOutput, ScoutPrompts


class OrchestratorAgent(BaseAgent[OrchestratorOutput]):
    """Generates prompts for scout agents based on user preferences."""

    template_name = "orchestrator.md"

    def __init__(self, settings: Settings):
        """Initialize orchestrator agent.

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
        scout_templates: dict[str, str],
        custom_prompt: Optional[str] = None,
    ) -> OrchestratorOutput:
        """Generate scout prompts based on user preferences.

        Args:
            preferences: Content of Preferences.md file.
            scout_templates: Dict mapping scout names to their templates.
            custom_prompt: Optional user-provided custom prompt.

        Returns:
            OrchestratorOutput with generated prompts for each scout.
        """
        system_prompt = self.load_system_prompt()
        run_id = datetime.now().strftime("%Y-%m-%dT%H-%M-%SZ")

        # Build user message with all context
        user_content = self._build_user_message(
            preferences, scout_templates, custom_prompt
        )

        # Call Claude API
        response = self.client.messages.create(
            model=self.settings.orchestrator_model,
            max_tokens=4096,
            system=system_prompt,
            messages=[{"role": "user", "content": user_content}],
            timeout=self.settings.orchestrator_timeout,
        )

        # Parse JSON response
        response_text = response.content[0].text
        json_str = self._ensure_json_response(response_text)

        try:
            data = json.loads(json_str)
        except json.JSONDecodeError as e:
            raise ValueError(f"Failed to parse orchestrator response as JSON: {e}")

        # Validate and create output
        # Ensure run_id is set
        data["run_id"] = run_id

        return OrchestratorOutput.model_validate(data)

    def _build_user_message(
        self,
        preferences: str,
        scout_templates: dict[str, str],
        custom_prompt: Optional[str],
    ) -> str:
        """Build the user message for the orchestrator.

        Args:
            preferences: User preferences content.
            scout_templates: Scout template contents.
            custom_prompt: Optional custom prompt.

        Returns:
            Formatted user message.
        """
        message_parts = [
            "## User Preferences",
            "",
            preferences,
            "",
            "## Scout Templates",
            "",
        ]

        # Add each scout template
        for scout_name, template in scout_templates.items():
            display_name = scout_name.replace("-", " ").title()
            message_parts.extend([
                f"### {display_name} Template",
                "",
                template,
                "",
            ])

        # Add custom prompt if provided
        message_parts.extend([
            "## Custom Prompt",
            "",
            custom_prompt if custom_prompt else "None - use default settings",
            "",
            "## Instructions",
            "",
            "Generate prompts for each scout agent based on the user preferences "
            "and scout templates above. Return your response as valid JSON matching "
            "the output format specified in your system prompt.",
        ])

        return "\n".join(message_parts)

    def load_scout_templates(self) -> dict[str, str]:
        """Load all scout templates from disk.

        Returns:
            Dict mapping scout names to template contents.
        """
        templates = {}
        scouts_dir = self.settings.scouts_dir

        for scout_name in ["x-scout", "deepresearch-openai", "deepresearch-gemini"]:
            template_path = scouts_dir / scout_name / "template.md"
            if template_path.exists():
                templates[scout_name] = template_path.read_text()
            else:
                templates[scout_name] = f"[Template not found for {scout_name}]"

        return templates

    def load_preferences(self) -> str:
        """Load user preferences from Preferences.md.

        Returns:
            Content of Preferences.md file.
        """
        prefs_path = self.settings.preferences_path
        if prefs_path.exists():
            return prefs_path.read_text()
        return "[Preferences not found - please create ~/.kepler/Preferences.md]"
