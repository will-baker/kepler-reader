"""Preferences.md manager."""

from pathlib import Path
from typing import Optional


class PreferencesManager:
    """Manages Preferences.md file."""

    def __init__(self, kepler_home: Path):
        """Initialize manager.

        Args:
            kepler_home: Path to ~/.kepler/ directory.
        """
        self.file_path = kepler_home / "Preferences.md"

    def read(self) -> str:
        """Read preferences content.

        Returns:
            Content of Preferences.md.
        """
        if self.file_path.exists():
            return self.file_path.read_text()
        return ""

    def write(self, content: str) -> None:
        """Write preferences content.

        Args:
            content: New content for Preferences.md.
        """
        self.file_path.write_text(content)

    def append_deprioritization(
        self,
        section: str,
        line: str,
    ) -> None:
        """Append a line to a deprioritization section.

        Args:
            section: Section name ("Topics", "Authors", "Publishers").
            line: Line to append (should start with "- ").
        """
        content = self.read()
        section_header = f"### {section}"

        if section_header not in content:
            # Section doesn't exist - add it
            deprio_header = "## Deprioritize"
            if deprio_header not in content:
                content += f"\n\n{deprio_header}\n\n{section_header}\n{line}\n"
            else:
                # Add section after Deprioritize header
                parts = content.split(deprio_header)
                content = parts[0] + deprio_header + f"\n\n{section_header}\n{line}\n" + parts[1]
        else:
            # Insert after section header
            lines = content.split("\n")
            new_lines = []
            found_section = False

            for i, l in enumerate(lines):
                new_lines.append(l)
                if l.strip() == section_header:
                    found_section = True
                    # Insert the new line after the header
                    new_lines.append(line)

            content = "\n".join(new_lines)

        self.write(content)

    def get_topics_of_interest(self) -> list[str]:
        """Extract topics of interest from preferences.

        Returns:
            List of topic strings.
        """
        content = self.read()
        topics = []

        in_topics_section = False
        for line in content.split("\n"):
            if "## Topics of Interest" in line:
                in_topics_section = True
                continue
            if in_topics_section:
                if line.startswith("##"):
                    break
                if line.strip().startswith("-"):
                    # Extract topic (handle bold formatting)
                    topic = line.strip().lstrip("-").strip()
                    topic = topic.replace("**", "")
                    if topic:
                        topics.append(topic)

        return topics

    def get_deprioritized_topics(self) -> list[str]:
        """Extract deprioritized topics.

        Returns:
            List of deprioritized topic strings.
        """
        content = self.read()
        topics = []

        in_section = False
        for line in content.split("\n"):
            if "### Topics" in line and "Deprioritize" in content.split(line)[0]:
                in_section = True
                continue
            if in_section:
                if line.startswith("###") or line.startswith("##"):
                    break
                if line.strip().startswith("-"):
                    topic = line.strip().lstrip("-").strip()
                    # Extract just the topic name (before any parenthetical)
                    if "(" in topic:
                        topic = topic.split("(")[0].strip()
                    if ":" in topic:
                        topic = topic.split(":")[1].strip()
                    if topic:
                        topics.append(topic)

        return topics
