"""SavedArticles.md manager."""

from datetime import date
from pathlib import Path

from kepler.models.article import Article


class SavedArticlesManager:
    """Manages SavedArticles.md file."""

    def __init__(self, kepler_home: Path):
        """Initialize manager.

        Args:
            kepler_home: Path to ~/.kepler/ directory.
        """
        self.file_path = kepler_home / "SavedArticles.md"

    def save_article(self, article: Article) -> None:
        """Append article to SavedArticles.md.

        Args:
            article: Article to save.
        """
        today = date.today().isoformat()
        entry = f"- [{article.title}]({article.url}) - {article.source}\n"

        # Read existing content
        if self.file_path.exists():
            content = self.file_path.read_text()
        else:
            content = "# Saved Articles\n\n"

        # Check if today's header exists
        date_header = f"## {today}"

        if date_header not in content:
            # Insert new date header after the main header
            lines = content.split("\n")
            insert_idx = 2  # After "# Saved Articles" and blank line

            # Find where to insert (after main header, before existing dates)
            for i, line in enumerate(lines):
                if line.startswith("## "):
                    insert_idx = i
                    break

            lines.insert(insert_idx, date_header)
            lines.insert(insert_idx + 1, entry.rstrip())
            content = "\n".join(lines)
        else:
            # Append under existing date header
            lines = content.split("\n")
            for i, line in enumerate(lines):
                if line == date_header:
                    # Insert after the header
                    lines.insert(i + 1, entry.rstrip())
                    break
            content = "\n".join(lines)

        self.file_path.write_text(content)

    def read(self) -> str:
        """Read saved articles content.

        Returns:
            Content of SavedArticles.md.
        """
        if self.file_path.exists():
            return self.file_path.read_text()
        return "# Saved Articles\n\n"

    def get_saved_urls(self) -> list[str]:
        """Get list of saved article URLs.

        Returns:
            List of URL strings.
        """
        content = self.read()
        urls = []

        import re
        # Find markdown links: [text](url)
        pattern = r'\[([^\]]+)\]\(([^)]+)\)'
        for match in re.finditer(pattern, content):
            urls.append(match.group(2))

        return urls

    def count_saved(self) -> int:
        """Count saved articles.

        Returns:
            Number of saved articles.
        """
        return len(self.get_saved_urls())
