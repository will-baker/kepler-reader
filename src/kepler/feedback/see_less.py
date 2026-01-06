"""See less feedback handler using Claude Haiku."""

from datetime import date

import anthropic
import httpx

from kepler.config.settings import Settings
from kepler.models.article import Article


class SeeLessFeedbackHandler:
    """Handles 'see less' feedback using Claude Haiku."""

    def __init__(self, settings: Settings):
        """Initialize handler.

        Args:
            settings: Application settings.
        """
        self.settings = settings

        # Create HTTP client with SSL verification setting
        # Use custom cert path if provided, otherwise use verify_ssl boolean
        verify = settings.ssl_cert_path if (settings.verify_ssl and settings.ssl_cert_path) else settings.verify_ssl
        http_client = httpx.Client(verify=verify)
        self.client = anthropic.Anthropic(
            api_key=settings.anthropic_api_key,
            http_client=http_client
        )

    async def generate_preference_line(
        self,
        reason_type: str,
        reason_value: str,
        article: Article,
    ) -> str:
        """Generate a preference line using Haiku.

        Args:
            reason_type: Type of reason ("topic", "author", "publisher").
            reason_value: User-provided value.
            article: Article being dismissed.

        Returns:
            Formatted preference line to add to Preferences.md.
        """
        today = date.today().isoformat()

        prompt = f"""Generate a single line to add to a Preferences.md file under the Deprioritize section.

The user wants to see less content related to:
- Type: {reason_type}
- Value: {reason_value}
- Article context: "{article.title}" from {article.source}

Format the response as EXACTLY one line like this:
- {reason_type.title()}: {reason_value} (added {today}: brief 3-5 word reason)

The reason should be a brief explanation based on context. Do not include quotes.
Return ONLY the formatted line, nothing else."""

        response = self.client.messages.create(
            model=self.settings.feedback_model,
            max_tokens=100,
            messages=[{"role": "user", "content": prompt}],
        )

        line = response.content[0].text.strip()

        # Ensure it starts with "- "
        if not line.startswith("- "):
            line = f"- {line}"

        return line

    def append_to_preferences(self, line: str, reason_type: str) -> None:
        """Append preference line to Preferences.md.

        Args:
            line: Formatted preference line.
            reason_type: Type of reason for section selection.
        """
        from kepler.persistence.preferences import PreferencesManager

        manager = PreferencesManager(self.settings.kepler_home)

        # Map reason type to section name
        section_map = {
            "topic": "Topics",
            "author": "Authors",
            "publisher": "Publishers",
            "other": "Topics",  # Default to topics for "other"
        }
        section = section_map.get(reason_type, "Topics")

        manager.append_deprioritization(section, line)
