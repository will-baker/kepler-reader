"""Time formatting utilities."""

from datetime import datetime, timezone
from typing import Optional


def format_relative_time(dt: Optional[datetime]) -> str:
    """Format datetime as relative time string.

    Args:
        dt: Datetime to format.

    Returns:
        Relative time string (e.g., "2h", "5d", "3w").
    """
    if dt is None:
        return "?"

    # Handle both timezone-aware and timezone-naive datetimes
    if dt.tzinfo is not None:
        # Input is timezone-aware, use UTC now
        now = datetime.now(timezone.utc)
    else:
        # Input is timezone-naive, use naive now
        now = datetime.now()

    delta = now - dt

    # Handle future dates
    if delta.total_seconds() < 0:
        return "future"

    days = delta.days
    hours = delta.seconds // 3600
    minutes = delta.seconds // 60

    if days >= 60:
        months = days // 30
        return f"{months}mo"
    elif days >= 14:
        weeks = days // 7
        return f"{weeks}w"
    elif days > 0:
        return f"{days}d"
    elif hours > 0:
        return f"{hours}h"
    elif minutes > 0:
        return f"{minutes}m"
    else:
        return "now"


def format_date(dt: Optional[datetime]) -> str:
    """Format datetime as readable date string.

    Args:
        dt: Datetime to format.

    Returns:
        Date string (e.g., "Dec 28, 2025").
    """
    if dt is None:
        return "Unknown date"

    return dt.strftime("%b %d, %Y")


def format_datetime(dt: Optional[datetime]) -> str:
    """Format datetime as full readable string.

    Args:
        dt: Datetime to format.

    Returns:
        Full datetime string (e.g., "Dec 28, 2025 at 10:30 AM").
    """
    if dt is None:
        return "Unknown"

    return dt.strftime("%b %d, %Y at %I:%M %p")


def format_reading_time(minutes: Optional[int]) -> str:
    """Format reading time.

    Args:
        minutes: Reading time in minutes.

    Returns:
        Formatted string (e.g., "15min").
    """
    if minutes is None:
        return "?"

    return f"{minutes}min"


def parse_time_window(window: str) -> int:
    """Parse time window string to days.

    Args:
        window: Time window string (e.g., "7d", "30d").

    Returns:
        Number of days.
    """
    try:
        return int(window.rstrip("d"))
    except ValueError:
        return 7  # Default
