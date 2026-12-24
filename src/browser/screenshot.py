"""Screenshot capture and management."""

from __future__ import annotations

import asyncio
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional


class ScreenshotManager:
    """Manages screenshot capture and storage."""

    def __init__(self, output_dir: Path, session_id: str):
        self.output_dir = output_dir / session_id
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.step_counter = 0
        self.screenshots: list[dict] = []

    async def capture(self, page, step_label: str = "") -> str | None:
        """Capture a screenshot of the current page and return the file path."""
        self.step_counter += 1
        timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
        filename = f"step_{self.step_counter:03d}_{timestamp}.png"
        filepath = self.output_dir / filename

        try:
            await page.screenshot(path=str(filepath), full_page=False, timeout=10000)
            record = {
                "step": self.step_counter,
                "path": str(filepath),
                "filename": filename,
                "label": step_label,
                "url": page.url,
                "title": await page.title(),
                "timestamp": datetime.now(timezone.utc).isoformat(),
            }
            self.screenshots.append(record)
            return str(filepath)
        except Exception:
            return None

    def get_all_screenshots(self) -> list[dict]:
        """Return all captured screenshot records."""
        return self.screenshots.copy()

    def get_latest(self) -> dict | None:
        """Return the most recent screenshot record."""
        return self.screenshots[-1] if self.screenshots else None
