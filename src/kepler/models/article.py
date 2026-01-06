"""Article data model."""

from datetime import datetime, timezone
from typing import Optional

from pydantic import BaseModel, HttpUrl, Field


class ScoutInsight(BaseModel):
    """Scout-specific insight about an article."""

    scout: str = Field(..., description="Scout identifier (e.g., 'x-scout')")
    rank: int = Field(..., ge=1, le=30, description="Rank within scout's results")
    reasoning: str = Field(..., description="Scout's reasoning for this ranking")


class Article(BaseModel):
    """Represents an article in the curated list."""

    rank: int = Field(..., ge=1, le=10, description="Curator ranking (1-10)")
    title: str = Field(..., min_length=1, description="Article title")
    url: HttpUrl = Field(..., description="Article URL")
    author: Optional[str] = Field(None, description="Article author")
    source: str = Field(..., description="Publisher/domain")
    published_at: Optional[datetime] = Field(None, description="Publication date")
    reading_time_mins: Optional[int] = Field(
        None, ge=1, description="Estimated reading time in minutes"
    )
    age_days: Optional[int] = Field(
        None, ge=0, description="Days since publication"
    )
    curator_reasoning: Optional[str] = Field(
        None, description="Curator's reasoning for selection"
    )
    summary_bullets: list[str] = Field(
        default_factory=list, description="Key takeaway bullets"
    )
    scout_insights: list[ScoutInsight] = Field(
        default_factory=list, description="Insights from each scout"
    )

    # UI state (not persisted in curator output)
    is_read: bool = Field(default=False, description="Whether user has viewed")
    is_saved: bool = Field(default=False, description="Whether user has saved")
    is_dismissed: bool = Field(default=False, description="Whether user dismissed")
    dismiss_reason: Optional[str] = Field(None, description="Reason for dismissal")

    def calculate_age_days(self) -> Optional[int]:
        """Calculate age in days from published_at."""
        if self.published_at:
            # Handle both timezone-aware and timezone-naive datetimes
            if self.published_at.tzinfo is not None:
                # Published date is timezone-aware, use UTC now
                now = datetime.now(timezone.utc)
            else:
                # Published date is timezone-naive, use naive now
                now = datetime.now()

            delta = now - self.published_at
            return delta.days
        return None

    def update_age(self) -> None:
        """Update age_days based on current time."""
        self.age_days = self.calculate_age_days()

    class Config:
        """Pydantic config."""

        json_encoders = {
            datetime: lambda v: v.isoformat() if v else None,
        }
