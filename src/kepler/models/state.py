"""State and schedule data models."""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field


class ArticleSaveRecord(BaseModel):
    """Record of a saved article."""

    rank: int = Field(..., ge=1, le=10, description="Article rank")
    saved_at: datetime = Field(..., description="When article was saved")

    class Config:
        """Pydantic config."""

        json_encoders = {
            datetime: lambda v: v.isoformat() if v else None,
        }


class ArticleDismissRecord(BaseModel):
    """Record of a dismissed article."""

    rank: int = Field(..., ge=1, le=10, description="Article rank")
    dismissed_at: datetime = Field(..., description="When article was dismissed")
    reason_type: str = Field(
        ...,
        description="Type of dismissal reason",
        pattern=r"^(topic|author|publisher|other)$",
    )
    reason_value: str = Field(..., description="Specific value for the reason")

    class Config:
        """Pydantic config."""

        json_encoders = {
            datetime: lambda v: v.isoformat() if v else None,
        }


class RunState(BaseModel):
    """Per-run UI state."""

    run_id: str = Field(..., description="Discovery run identifier")
    articles_read: list[int] = Field(
        default_factory=list,
        description="List of article ranks that have been viewed",
    )
    articles_saved: list[ArticleSaveRecord] = Field(
        default_factory=list,
        description="Records of saved articles",
    )
    articles_dismissed: list[ArticleDismissRecord] = Field(
        default_factory=list,
        description="Records of dismissed articles",
    )
    current_article: int = Field(
        default=1,
        ge=1,
        le=10,
        description="Currently selected article rank",
    )

    def mark_read(self, rank: int) -> None:
        """Mark an article as read."""
        if rank not in self.articles_read:
            self.articles_read.append(rank)

    def mark_saved(self, rank: int) -> None:
        """Mark an article as saved."""
        if not any(r.rank == rank for r in self.articles_saved):
            self.articles_saved.append(
                ArticleSaveRecord(rank=rank, saved_at=datetime.now())
            )

    def mark_dismissed(self, rank: int, reason_type: str, reason_value: str) -> None:
        """Mark an article as dismissed."""
        if not any(r.rank == rank for r in self.articles_dismissed):
            self.articles_dismissed.append(
                ArticleDismissRecord(
                    rank=rank,
                    dismissed_at=datetime.now(),
                    reason_type=reason_type,
                    reason_value=reason_value,
                )
            )

    def is_read(self, rank: int) -> bool:
        """Check if article has been read."""
        return rank in self.articles_read

    def is_saved(self, rank: int) -> bool:
        """Check if article has been saved."""
        return any(r.rank == rank for r in self.articles_saved)

    def is_dismissed(self, rank: int) -> bool:
        """Check if article has been dismissed."""
        return any(r.rank == rank for r in self.articles_dismissed)

    @property
    def read_count(self) -> int:
        """Number of articles read."""
        return len(self.articles_read)


class Schedule(BaseModel):
    """Single schedule entry."""

    enabled: bool = Field(default=False, description="Whether schedule is active")
    days: list[str] = Field(
        ...,
        description="Days of week (lowercase)",
        min_length=1,
    )
    time: str = Field(
        ...,
        description="Time of day (24-hour format HH:MM)",
        pattern=r"^\d{2}:\d{2}$",
    )
    custom_prompt: Optional[str] = Field(
        None, description="Custom prompt for this scheduled run"
    )


class ScheduleConfig(BaseModel):
    """Full schedule configuration."""

    schedules: list[Schedule] = Field(
        default_factory=list,
        description="List of scheduled runs",
    )

    def get_enabled_schedules(self) -> list[Schedule]:
        """Get only enabled schedules."""
        return [s for s in self.schedules if s.enabled]
