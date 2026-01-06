"""Article cache management."""

from pathlib import Path
from typing import Optional


class ArticleCache:
    """Manages cached article content for a discovery run."""

    def __init__(self, run_dir: Path):
        """Initialize cache for a run directory.

        Args:
            run_dir: Path to the run directory (e.g., runs/2026-01-05T17-31-00Z).
        """
        self.run_dir = run_dir
        self.cache_dir = run_dir / "cache"
        self.cache_dir.mkdir(parents=True, exist_ok=True)

    def get(self, rank: int) -> Optional[str]:
        """Get cached article content by rank.

        Args:
            rank: Article rank (1-10).

        Returns:
            Cached content or None if not cached.
        """
        path = self._get_path(rank)
        if path.exists():
            return path.read_text()
        return None

    def put(self, rank: int, content: str) -> None:
        """Cache article content.

        Args:
            rank: Article rank (1-10).
            content: Article content to cache.
        """
        path = self._get_path(rank)
        path.write_text(content)

    def is_cached(self, rank: int) -> bool:
        """Check if article is cached.

        Args:
            rank: Article rank (1-10).

        Returns:
            True if article is in cache.
        """
        return self._get_path(rank).exists()

    def get_or_fetch(
        self,
        rank: int,
        fetch_fn,
    ) -> Optional[str]:
        """Get from cache or fetch and cache.

        Args:
            rank: Article rank (1-10).
            fetch_fn: Callable that returns content string or None.

        Returns:
            Article content or None.
        """
        # Check cache first
        cached = self.get(rank)
        if cached is not None:
            return cached

        # Fetch content
        content = fetch_fn()
        if content is not None:
            self.put(rank, content)

        return content

    def clear(self) -> int:
        """Clear all cached content.

        Returns:
            Number of files deleted.
        """
        count = 0
        for path in self.cache_dir.glob("article-*.md"):
            path.unlink()
            count += 1
        return count

    def list_cached(self) -> list[int]:
        """List all cached article ranks.

        Returns:
            List of cached article ranks.
        """
        ranks = []
        for path in self.cache_dir.glob("article-*.md"):
            try:
                rank = int(path.stem.split("-")[1])
                ranks.append(rank)
            except (IndexError, ValueError):
                continue
        return sorted(ranks)

    def _get_path(self, rank: int) -> Path:
        """Get cache file path for rank.

        Args:
            rank: Article rank.

        Returns:
            Path to cache file.
        """
        return self.cache_dir / f"article-{rank}.md"
