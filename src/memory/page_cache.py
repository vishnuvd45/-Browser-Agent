"""Page visit cache for tracking visited pages."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any


@dataclass
class PageVisit:
    """Record of a page visit."""
    url: str
    title: str
    visit_count: int = 1
    first_visited: str = ""
    last_visited: str = ""
    content_hash: str = ""


class PageCache:
    """Cache of visited pages with visit counting."""

    def __init__(self, max_entries: int = 200):
        self.max_entries = max_entries
        self._cache: dict[str, PageVisit] = {}

    def record_visit(self, url: str, title: str = "", content_hash: str = "") -> PageVisit:
        """Record a page visit."""
        now = datetime.now(timezone.utc).isoformat()

        if url in self._cache:
            visit = self._cache[url]
            visit.visit_count += 1
            visit.last_visited = now
            if title:
                visit.title = title
            if content_hash:
                visit.content_hash = content_hash
        else:
            if len(self._cache) >= self.max_entries:
                self._evict_oldest()
            visit = PageVisit(
                url=url,
                title=title,
                visit_count=1,
                first_visited=now,
                last_visited=now,
                content_hash=content_hash,
            )
            self._cache[url] = visit

        return visit

    def get_visit_count(self, url: str) -> int:
        """Get the number of times a URL has been visited."""
        visit = self._cache.get(url)
        return visit.visit_count if visit else 0

    def has_visited(self, url: str) -> bool:
        """Check if a URL has been visited."""
        return url in self._cache

    def get_all_visits(self) -> list[PageVisit]:
        """Get all page visit records."""
        return list(self._cache.values())

    def _evict_oldest(self) -> None:
        """Remove the least recently visited entry."""
        if not self._cache:
            return
        oldest_url = min(self._cache, key=lambda k: self._cache[k].last_visited)
        del self._cache[oldest_url]
