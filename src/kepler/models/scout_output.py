"""Scout output data models."""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, HttpUrl, Field


class ScoutArticle(BaseModel):
    """Article as returned by a scout agent."""

    rank: int = Field(..., ge=1, le=30, description="Rank within scout results")
    title: str = Field(..., min_length=1, description="Article title")
    url: HttpUrl = Field(..., description="Article URL")
    author: Optional[str] = Field(None, description="Article author")
    source: str = Field(..., description="Publisher/domain")
    published_at: Optional[datetime] = Field(None, description="Publication date")
    reading_time_mins: Optional[int] = Field(
        None, ge=1, description="Estimated reading time"
    )
    reasoning: str = Field(..., description="Scout's reasoning for inclusion")

    class Config:
        """Pydantic config."""

        json_encoders = {
            datetime: lambda v: v.isoformat() if v else None,
        }


class ScoutOutput(BaseModel):
    """Output schema for scout agents."""

    run_id: str = Field(..., description="Discovery run identifier")
    agent: str = Field(
        ...,
        description="Scout identifier",
        pattern=r"^scout-(x|openai|gemini)$",
    )
    window: str = Field(
        ...,
        description="Time window searched",
        pattern=r"^\d+d$",
    )
    generated_at: datetime = Field(..., description="When results were generated")
    items: list[ScoutArticle] = Field(
        default_factory=list,
        max_length=30,
        description="Ranked articles from scout",
    )
    error: Optional[str] = Field(None, description="Error message if scout failed")

    @property
    def is_successful(self) -> bool:
        """Check if scout completed successfully."""
        return self.error is None and len(self.items) > 0

    @property
    def article_count(self) -> int:
        """Number of articles returned."""
        return len(self.items)

    class Config:
        """Pydantic config."""

        json_encoders = {
            datetime: lambda v: v.isoformat() if v else None,
        }
