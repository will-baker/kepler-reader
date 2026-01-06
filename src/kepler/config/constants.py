"""Application constants for Kepler."""

from pathlib import Path

# Default paths
KEPLER_HOME = Path.home() / ".kepler"

# Colors (Kepler space mission theme)
INTERNATIONAL_ORANGE = "#FF4F00"
DARK_RED = "#8B0000"
DARK_BACKGROUND = "#1a1a1a"
SECONDARY_BACKGROUND = "#2a2a2a"
DIM_TEXT = "#888888"

# Model names
ORCHESTRATOR_MODEL = "claude-sonnet-4-20250514"
CURATOR_MODEL = "claude-sonnet-4-20250514"
FEEDBACK_MODEL = "claude-3-5-haiku-20241022"
OPENAI_DEEP_RESEARCH_MODEL = "o3-deep-research"
GEMINI_DEEP_RESEARCH_AGENT = "deep-research-pro-preview-12-2025"
XAI_MODEL = "grok-4-1-fast"

# Timeouts (seconds)
ORCHESTRATOR_TIMEOUT = 60
CURATOR_TIMEOUT = 120
SCOUT_TIMEOUT = 2700  # 45 minutes
EXTRACTION_TIMEOUT = 30
OPENAI_CLIENT_TIMEOUT = 3600  # 1 hour for deep research polling

# Polling intervals (seconds)
SCOUT_POLL_INTERVAL = 10
SCHEDULE_CHECK_INTERVAL = 60

# Limits
MAX_SCOUT_ARTICLES = 30
MAX_CURATOR_ARTICLES = 10
MAX_BLACKLISTED_DOMAINS = 50
MAX_RUN_AGE_DAYS = 30

# HTTP headers
USER_AGENT = "Mozilla/5.0 (compatible; KeplerBot/1.0; +https://github.com/kepler-reader)"

# ASCII art logo
KEPLER_LOGO = """
   ██╗  ██╗███████╗██████╗ ██╗     ███████╗██████╗
   ██║ ██╔╝██╔════╝██╔══██╗██║     ██╔════╝██╔══██╗
   █████╔╝ █████╗  ██████╔╝██║     █████╗  ██████╔╝
   ██╔═██╗ ██╔══╝  ██╔═══╝ ██║     ██╔══╝  ██╔══██╗
   ██║  ██╗███████╗██║     ███████╗███████╗██║  ██╗
   ╚═╝  ╚═╝╚══════╝╚═╝     ╚══════╝╚══════╝╚═╝  ╚═╝
"""
