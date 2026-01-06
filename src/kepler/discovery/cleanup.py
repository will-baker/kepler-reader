"""Cleanup of old discovery runs."""

import shutil
from datetime import datetime, timedelta
from pathlib import Path

from kepler.config.constants import MAX_RUN_AGE_DAYS


async def cleanup_old_runs(
    kepler_home: Path,
    max_age_days: int = MAX_RUN_AGE_DAYS,
) -> int:
    """Delete runs older than max_age_days.

    Args:
        kepler_home: Path to ~/.kepler/ directory.
        max_age_days: Maximum age in days (default 30).

    Returns:
        Number of runs deleted.
    """
    runs_dir = kepler_home / "runs"

    if not runs_dir.exists():
        return 0

    cutoff = datetime.now() - timedelta(days=max_age_days)
    deleted = 0

    for run_dir in runs_dir.iterdir():
        if not run_dir.is_dir():
            continue

        try:
            # Parse run_id as timestamp (format: YYYY-MM-DDTHH-MM-SSZ)
            run_time = datetime.strptime(run_dir.name, "%Y-%m-%dT%H-%M-%SZ")

            if run_time < cutoff:
                shutil.rmtree(run_dir)
                deleted += 1

        except ValueError:
            # Skip directories that don't match expected format
            continue
        except OSError:
            # Skip if deletion fails
            continue

    return deleted


def get_latest_run(kepler_home: Path) -> Path | None:
    """Get the most recent run directory.

    Args:
        kepler_home: Path to ~/.kepler/ directory.

    Returns:
        Path to latest run directory or None.
    """
    runs_dir = kepler_home / "runs"

    if not runs_dir.exists():
        return None

    runs = []
    for run_dir in runs_dir.iterdir():
        if not run_dir.is_dir():
            continue

        try:
            run_time = datetime.strptime(run_dir.name, "%Y-%m-%dT%H-%M-%SZ")
            runs.append((run_time, run_dir))
        except ValueError:
            continue

    if not runs:
        return None

    # Sort by time descending and return latest
    runs.sort(key=lambda x: x[0], reverse=True)
    return runs[0][1]


def list_runs(kepler_home: Path) -> list[tuple[datetime, Path]]:
    """List all runs sorted by date (newest first).

    Args:
        kepler_home: Path to ~/.kepler/ directory.

    Returns:
        List of (datetime, path) tuples.
    """
    runs_dir = kepler_home / "runs"

    if not runs_dir.exists():
        return []

    runs = []
    for run_dir in runs_dir.iterdir():
        if not run_dir.is_dir():
            continue

        try:
            run_time = datetime.strptime(run_dir.name, "%Y-%m-%dT%H-%M-%SZ")
            runs.append((run_time, run_dir))
        except ValueError:
            continue

    runs.sort(key=lambda x: x[0], reverse=True)
    return runs


def get_run_age_str(run_time: datetime) -> str:
    """Get human-readable age string for a run.

    Args:
        run_time: Run datetime.

    Returns:
        Age string (e.g., "2h ago", "3d ago").
    """
    now = datetime.now()
    delta = now - run_time

    if delta.days > 0:
        if delta.days == 1:
            return "1 day ago"
        return f"{delta.days} days ago"

    hours = delta.seconds // 3600
    if hours > 0:
        if hours == 1:
            return "1 hour ago"
        return f"{hours} hours ago"

    minutes = delta.seconds // 60
    if minutes > 0:
        if minutes == 1:
            return "1 minute ago"
        return f"{minutes} minutes ago"

    return "just now"
