"""First-run initialization for Kepler."""

import importlib.resources
import json
import shutil
from pathlib import Path
from typing import Optional

from kepler.config.constants import KEPLER_HOME


def initialize_kepler_home(kepler_home: Optional[Path] = None) -> bool:
    """Create ~/.kepler/ directory structure and default files.

    Args:
        kepler_home: Override path for kepler home directory.

    Returns:
        True if this is first-time initialization, False if already exists.
    """
    home = kepler_home or KEPLER_HOME

    # Check if already initialized
    if home.exists() and (home / "Preferences.md").exists():
        return False

    # Create directory structure
    home.mkdir(parents=True, exist_ok=True)
    (home / "templates").mkdir(exist_ok=True)
    (home / "scouts").mkdir(exist_ok=True)
    (home / "scouts" / "x-scout").mkdir(exist_ok=True)
    (home / "scouts" / "deepresearch-openai").mkdir(exist_ok=True)
    (home / "scouts" / "deepresearch-gemini").mkdir(exist_ok=True)
    (home / "runs").mkdir(exist_ok=True)

    # Copy default templates from package
    _copy_default_templates(home)

    return True


def _copy_default_templates(kepler_home: Path) -> None:
    """Copy bundled templates to user's kepler home."""
    # Try to copy from package resources
    try:
        _copy_from_package_resources(kepler_home)
    except Exception:
        # Fall back to creating default content directly
        _create_default_files(kepler_home)


def _copy_from_package_resources(kepler_home: Path) -> None:
    """Copy templates from package resources."""
    import kepler

    # Get the package directory
    package_dir = Path(kepler.__file__).parent.parent.parent / "templates"

    if package_dir.exists():
        # Copy all template files
        for src_file in package_dir.rglob("*"):
            if src_file.is_file():
                rel_path = src_file.relative_to(package_dir)
                dest_file = kepler_home / rel_path

                # Handle scouts directory mapping
                if str(rel_path).startswith("scouts"):
                    dest_file = kepler_home / rel_path
                else:
                    # Templates go to templates/ or root
                    if rel_path.name in ("Preferences.md", "SavedArticles.md", "schedule.json"):
                        dest_file = kepler_home / rel_path.name
                    else:
                        dest_file = kepler_home / "templates" / rel_path.name

                dest_file.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(src_file, dest_file)
    else:
        # Package resources not found, create defaults
        _create_default_files(kepler_home)


def _create_default_files(kepler_home: Path) -> None:
    """Create default configuration files."""
    # Preferences.md
    preferences_content = _get_default_preferences()
    (kepler_home / "Preferences.md").write_text(preferences_content)

    # SavedArticles.md
    saved_articles_content = "# Saved Articles\n\n"
    (kepler_home / "SavedArticles.md").write_text(saved_articles_content)

    # schedule.json
    schedule_content = _get_default_schedule()
    (kepler_home / "schedule.json").write_text(json.dumps(schedule_content, indent=2))

    # templates/orchestrator.md
    orchestrator_content = _get_default_orchestrator_template()
    (kepler_home / "templates" / "orchestrator.md").write_text(orchestrator_content)

    # templates/curator.md
    curator_content = _get_default_curator_template()
    (kepler_home / "templates" / "curator.md").write_text(curator_content)

    # Scout configs and templates
    for scout_name in ["x-scout", "deepresearch-openai", "deepresearch-gemini"]:
        scout_dir = kepler_home / "scouts" / scout_name
        scout_dir.mkdir(parents=True, exist_ok=True)

        # config.json
        config = _get_default_scout_config(scout_name)
        (scout_dir / "config.json").write_text(json.dumps(config, indent=2))

        # template.md
        template = _get_default_scout_template(scout_name)
        (scout_dir / "template.md").write_text(template)


def _get_default_preferences() -> str:
    """Get default Preferences.md content."""
    return '''# Kepler Preferences

## About You

Describe yourself and your interests here. This helps the AI agents find articles relevant to you.

## Topics of Interest

- **Technology** (primary focus)
  - AI and Machine Learning
  - Software Development
  - Programming Languages

- **Science**
  - Research breakthroughs
  - Scientific discoveries

## Reading Preferences

- **Length:** Prefer long-form (15-30 minutes)
- **Style:** Technical depth with practical examples
- **Freshness:** Default to last 7 days

## Prioritize

### Authors
- (Add your favorite authors here)

### Publishers
- (Add your favorite publishers/sites here)

## Deprioritize

### Topics
- (Topics you want to see less of)

### Authors
- (Authors you want to see less of)

### Publishers
- (Publishers you want to see less of)

## Output Requirements for Curator

When ranking articles for me:

1. **Prioritize depth over recency:** Quality analysis beats breaking news
2. **Balance familiarity and discovery:** Mix known authors with new voices
3. **Avoid redundancy:** Don\'t give me multiple articles saying the same thing
4. **Surface implementation details:** Prioritize pieces with working examples
'''


def _get_default_schedule() -> dict:
    """Get default schedule.json content."""
    return {
        "schedules": [
            {
                "enabled": False,
                "days": ["monday", "wednesday", "friday"],
                "time": "06:00",
                "custom_prompt": None
            },
            {
                "enabled": False,
                "days": ["saturday"],
                "time": "08:00",
                "custom_prompt": "Focus on deep dives and strategic analysis over the last 30 days"
            }
        ]
    }


def _get_default_orchestrator_template() -> str:
    """Get default orchestrator.md template."""
    return '''# Orchestrator Agent System Prompt

You are the orchestrator for Kepler, a personalized article discovery system. Your job is to generate prompts for three scout agents that will search for high-quality long-form articles.

## Your Task

Read the user's Preferences.md file and the scout templates, then generate three specific, actionable prompts—one for each scout agent.

## Scout Coordination

Each scout has unique strengths. Generate prompts that leverage these:

**X Scout (xAI API):**
- Focuses on social verification and trending discussions
- Searches X/Twitter for posts sharing article links
- Best for: real-time discourse, expert commentary, viral content

**OpenAI Deep Research:**
- Comprehensive cross-source analysis
- Strong at finding cited, authoritative content
- Best for: academic depth, technical papers, research syntheses

**Gemini Deep Research:**
- Broad web coverage with synthesis capability
- Good at connecting disparate sources
- Best for: emerging trends, strategic overviews, cross-domain insights

## Output Format

Return JSON with this structure:
```json
{
  "run_id": "[ISO 8601 timestamp]",
  "time_window": "7d",
  "custom_prompt": "[user\'s custom prompt if provided, else null]",
  "prompts": {
    "x_scout": "[prompt for X scout]",
    "deepresearch_openai": "[prompt for OpenAI scout]",
    "deepresearch_gemini": "[prompt for Gemini scout]"
  }
}
```

## Guidelines

1. Include user\'s topics from Preferences.md in all scout prompts
2. Apply deprioritizations as exclusions
3. Specify time window (default 7 days)
4. Each scout must return exactly 30 ranked articles with reasoning
5. If custom prompt provided, blend with preferences (don\'t ignore stated preferences)
'''


def _get_default_curator_template() -> str:
    """Get default curator.md template."""
    return '''# Curator Agent System Prompt

You are the curator for Kepler, a personalized article discovery system. You will receive shortlists from three scout agents (up to 90 articles total) and must select the best 10 articles for this specific user.

## Your Task

Synthesize the scout outputs into a final top 10 ranking that matches this user's preferences and interests.

## Ranking Principles

**Primary Signal: User\'s Stated Preferences**
- The Preferences.md file is your north star
- Trust what the user explicitly says they want

**Quality Indicators:**
- Depth and substance (long-form, detailed analysis)
- Original thinking (not rehashed takes)
- Actionable insights (teaches something concrete)
- Technical rigor (data, examples, code)

**Scout Consensus:**
- Articles found by multiple scouts are stronger signals
- But don\'t ignore unique finds from single scouts

## Output Format

Return JSON:
```json
{
  "run_id": "[matches input run_id]",
  "generated_at": "[ISO 8601 timestamp]",
  "top_articles": [
    {
      "rank": 1,
      "title": "...",
      "url": "...",
      "author": "...",
      "source": "...",
      "published_at": "...",
      "reading_time_mins": 15,
      "age_days": 8,
      "curator_reasoning": "...",
      "summary_bullets": ["...", "...", "..."],
      "scout_insights": [
        {"scout": "x-scout", "rank": 2, "reasoning": "..."}
      ]
    }
  ]
}
```

Produce exactly 10 articles, ranked 1-10.
'''


def _get_default_scout_config(scout_name: str) -> dict:
    """Get default config.json for a scout."""
    return {
        "blacklisted_domains": [
            "reddit.com",
            "medium.com",
            "linkedin.com"
        ],
        "max_items": 30,
        "timeout_seconds": 2700
    }


def _get_default_scout_template(scout_name: str) -> str:
    """Get default template.md for a scout."""
    if scout_name == "x-scout":
        return '''# X Scout Strategy Template

Search X/Twitter for high-quality article links shared in posts.

## Focus
- Posts sharing article links with high engagement
- Posts with >500 likes OR >50 substantive replies
- Credible accounts (verified, established presence)

## Output Format
Return exactly 30 articles as JSON array with: rank, title, url, author, source, published_at, reading_time_mins, reasoning.
'''
    elif scout_name == "deepresearch-openai":
        return '''# OpenAI Deep Research Scout Template

Conduct comprehensive research using web search.

## Focus
- Authoritative, well-researched content
- Multiple citations and references
- Technical depth with examples

## Output Format
Return exactly 30 articles as JSON array with: rank, title, url, author, source, published_at, reading_time_mins, reasoning.
'''
    else:  # deepresearch-gemini
        return '''# Gemini Deep Research Scout Template

Search for comprehensive, well-synthesized content.

## Focus
- Broad web coverage
- Balanced perspectives
- Clear, accessible writing with substance

## Output Format
Return exactly 30 articles as JSON array with: rank, title, url, author, source, published_at, reading_time_mins, reasoning.
'''


def get_env_template() -> str:
    """Get template for .env file."""
    return '''# Kepler API Keys
# Copy this file to ~/.kepler/.env and fill in your API keys

# Anthropic API key (for orchestrator and curator agents)
ANTHROPIC_API_KEY=sk-ant-...

# OpenAI API key (for deep research scout)
OPENAI_API_KEY=sk-...

# Google API key (for Gemini deep research scout)
GOOGLE_API_KEY=...

# xAI API key (for X/Twitter scout)
XAI_API_KEY=...
'''
