"""Manage LLM context window to stay within token limits."""

from __future__ import annotations

from typing import Any


class ContextManager:
    """Manages the context window for LLM interactions.

    Handles summarization of old history to keep the prompt within
    token limits while preserving relevant information.
    """

    def __init__(self, max_history_entries: int = 15, max_dom_chars: int = 8000):
        self.max_history_entries = max_history_entries
        self.max_dom_chars = max_dom_chars
        self._full_history: list[dict[str, Any]] = []

    def add_history_entry(self, entry: dict[str, Any]) -> None:
        """Add a new action/result entry to the history."""
        self._full_history.append(entry)

    def get_recent_history(self) -> list[dict[str, Any]]:
        """Get the most recent history entries that fit in context."""
        if len(self._full_history) <= self.max_history_entries:
            return self._full_history.copy()

        # Keep all entries but only return the most recent ones
        return self._full_history[-self.max_history_entries:]

    def get_full_history(self) -> list[dict[str, Any]]:
        """Get the complete untruncated history."""
        return self._full_history.copy()

    def truncate_dom(self, dom_text: str) -> str:
        """Truncate DOM text to fit within context limits."""
        if len(dom_text) <= self.max_dom_chars:
            return dom_text
        return dom_text[:self.max_dom_chars] + "\n... (DOM truncated)"

    def truncate_content(self, content: str, max_chars: int = 2000) -> str:
        """Truncate page content to fit within context limits."""
        if len(content) <= max_chars:
            return content
        return content[:max_chars] + "\n... (content truncated)"

    def summarize_old_history(self) -> str:
        """Create a summary of older history entries not in the recent window."""
        if len(self._full_history) <= self.max_history_entries:
            return ""

        old = self._full_history[:-self.max_history_entries]
        pages_visited = set()
        actions_taken = []

        for entry in old:
            url = entry.get("page_url", "")
            if url:
                pages_visited.add(url)
            desc = entry.get("action_description", "")
            if desc:
                actions_taken.append(desc)

        summary_parts = []
        if pages_visited:
            summary_parts.append(
                f"Previously visited {len(pages_visited)} pages: "
                + ", ".join(list(pages_visited)[:5])
            )
        if actions_taken:
            summary_parts.append(f"Took {len(actions_taken)} earlier actions")

        return "; ".join(summary_parts) if summary_parts else ""

    def build_history_for_prompt(self) -> list[dict[str, Any]]:
        """Build the history list suitable for the prompt, including summary."""
        recent = self.get_recent_history()
        summary = self.summarize_old_history()

        if summary:
            summary_entry = {
                "action_description": f"[Earlier: {summary}]",
                "success": True,
                "error": None,
            }
            return [summary_entry] + recent
        return recent

    def clear(self) -> None:
        """Clear all history."""
        self._full_history.clear()
