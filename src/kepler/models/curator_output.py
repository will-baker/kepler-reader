"""Curator output data model."""

from datetime import datetime

from pydantic import BaseModel, Field

from kepler.models.article import Article


class CuratorOutput(BaseModel):
    """Output schema for curator agent."""

    run_id: str = Field(..., description="Discovery run identifier")
    generated_at: datetime = Field(..., description="When curation completed")
    top_articles: list[Article] = Field(
        ...,
        min_length=1,
        max_length=10,
        description="Top 10 curated articles",
    )

    @property
    def article_count(self) -> int:
        """Number of articles in output."""
        return len(self.top_articles)

    def get_article_by_rank(self, rank: int) -> Article | None:
        """Get article by its rank."""
        for article in self.top_articles:
            if article.rank == rank:
                return article
        return None

    def get_article_by_url(self, url: str) -> Article | None:
        """Get article by URL."""
        for article in self.top_articles:
            if str(article.url) == url:
                return article
        return None

    class Config:
        """Pydantic config."""

        json_encoders = {
            datetime: lambda v: v.isoformat() if v else None,
        }
