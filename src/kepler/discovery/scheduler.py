"""Discovery scheduler for automatic runs."""

import asyncio
from datetime import datetime
from typing import Callable, Optional

from kepler.config.settings import Settings
from kepler.config.constants import SCHEDULE_CHECK_INTERVAL
from kepler.models.state import ScheduleConfig


class DiscoveryScheduler:
    """Checks schedule and triggers discovery runs."""

    def __init__(
        self,
        settings: Settings,
        on_trigger: Callable[[Optional[str]], None],
    ):
        """Initialize scheduler.

        Args:
            settings: Application settings.
            on_trigger: Callback to trigger discovery run.
                Takes optional custom_prompt argument.
        """
        self.settings = settings
        self.on_trigger = on_trigger
        self._running = False
        self._task: Optional[asyncio.Task] = None
        self._last_trigger: Optional[datetime] = None

    def load_schedule(self) -> ScheduleConfig:
        """Load schedule.json configuration.

        Returns:
            ScheduleConfig object.
        """
        path = self.settings.schedule_path
        if path.exists():
            import json
            data = json.loads(path.read_text())
            return ScheduleConfig.model_validate(data)
        return ScheduleConfig(schedules=[])

    async def start(self) -> None:
        """Start the scheduler background task."""
        if self._running:
            return

        self._running = True
        self._task = asyncio.create_task(self._run_loop())

    async def stop(self) -> None:
        """Stop the scheduler."""
        self._running = False
        if self._task:
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass
            self._task = None

    @property
    def is_running(self) -> bool:
        """Check if scheduler is running."""
        return self._running

    async def _run_loop(self) -> None:
        """Main scheduler loop."""
        while self._running:
            try:
                await self._check_schedule()
            except Exception:
                # Don't let errors stop the scheduler
                pass

            await asyncio.sleep(SCHEDULE_CHECK_INTERVAL)

    async def _check_schedule(self) -> None:
        """Check if any schedule should trigger."""
        now = datetime.now()
        config = self.load_schedule()

        for schedule in config.get_enabled_schedules():
            if self._should_trigger(schedule, now):
                # Prevent double-trigger in same minute
                if self._last_trigger:
                    delta = (now - self._last_trigger).total_seconds()
                    if delta < 120:
                        continue

                self._last_trigger = now

                # Trigger discovery run
                try:
                    await asyncio.get_event_loop().run_in_executor(
                        None,
                        lambda: self.on_trigger(schedule.custom_prompt),
                    )
                except Exception:
                    # Don't let trigger errors stop scheduler
                    pass

    def _should_trigger(self, schedule, now: datetime) -> bool:
        """Check if a schedule should trigger now.

        Args:
            schedule: Schedule to check.
            now: Current datetime.

        Returns:
            True if schedule should trigger.
        """
        # Check day of week
        day_name = now.strftime("%A").lower()
        if day_name not in schedule.days:
            return False

        # Check time (must match hour and minute exactly)
        try:
            schedule_hour, schedule_minute = map(int, schedule.time.split(":"))
        except ValueError:
            return False

        return now.hour == schedule_hour and now.minute == schedule_minute

    def get_next_run_time(self) -> Optional[datetime]:
        """Calculate when the next scheduled run will occur.

        Returns:
            Next run datetime or None if no schedules enabled.
        """
        config = self.load_schedule()
        enabled = config.get_enabled_schedules()

        if not enabled:
            return None

        now = datetime.now()
        next_runs = []

        for schedule in enabled:
            try:
                hour, minute = map(int, schedule.time.split(":"))
            except ValueError:
                continue

            for day_name in schedule.days:
                # Find next occurrence of this day
                days_ahead = self._days_until(day_name, now)

                next_run = now.replace(
                    hour=hour,
                    minute=minute,
                    second=0,
                    microsecond=0,
                )

                if days_ahead == 0 and next_run <= now:
                    days_ahead = 7

                from datetime import timedelta
                next_run = next_run + timedelta(days=days_ahead)
                next_runs.append(next_run)

        return min(next_runs) if next_runs else None

    def _days_until(self, day_name: str, from_date: datetime) -> int:
        """Calculate days until a day of week.

        Args:
            day_name: Day name (lowercase).
            from_date: Starting date.

        Returns:
            Number of days (0-6).
        """
        days = [
            "monday", "tuesday", "wednesday", "thursday",
            "friday", "saturday", "sunday"
        ]

        try:
            target_day = days.index(day_name)
        except ValueError:
            return 0

        current_day = from_date.weekday()
        days_ahead = target_day - current_day

        if days_ahead < 0:
            days_ahead += 7

        return days_ahead
