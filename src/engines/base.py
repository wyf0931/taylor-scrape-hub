"""Base engine interface."""

from __future__ import annotations

import csv
import random
import time
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from pathlib import Path

from ..config import Settings


@dataclass
class Record:
    """A single scraped record."""

    id: str
    engine: str
    category: str
    link: str
    created_at: str
    title: str

    def to_row(self) -> list[str]:
        """Convert to a CSV-compatible row."""
        return [self.id, self.engine, self.category, self.link, self.created_at, self.title]


class BaseEngine(ABC):
    """Abstract base class for domain-specific scrape engines."""

    name: str = "base"

    HEADERS = ["id", "engine", "category", "link", "created_at", "title"]

    # Random sleep range between requests (seconds)
    SLEEP_MIN: float = 1.0
    SLEEP_MAX: float = 5.0

    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self._request_count: int = 0

    def _sleep(self) -> None:
        """Sleep between requests to avoid rate limiting."""
        if self._request_count > 0:
            delay = random.uniform(self.SLEEP_MIN, self.SLEEP_MAX)
            time.sleep(delay)

    def _increment_request(self) -> None:
        """Track request count for sleep scheduling."""
        self._request_count += 1

    @abstractmethod
    def parse(self) -> list[Record]:
        """Scrape and parse target pages.

        Returns:
            List of extracted records.
        """

    def save_csv(
        self,
        records: list[Record],
        output_path: Path | None = None,
        mode: str = "a",
    ) -> Path:
        """Save records to a CSV file.

        Uses strict quoting (all strings double-quoted).

        Args:
            records: Records to write.
            output_path: Custom output path. Defaults to data/news.csv.
            mode: File open mode. 'a' for append (default), 'w' for overwrite.

        Returns:
            Path to the written CSV file.
        """
        if output_path is None:
            output_path = self.settings.output_dir / "news.csv"

        output_path.parent.mkdir(parents=True, exist_ok=True)

        write_header = not output_path.exists() or mode == "w"

        with open(output_path, mode, newline="", encoding="utf-8") as f:
            writer = csv.writer(f, quoting=csv.QUOTE_ALL)
            if write_header:
                writer.writerow(self.HEADERS)
            for record in records:
                writer.writerow(record.to_row())

        return output_path

    def dedup(self, records: list[Record], existing_path: Path | None = None) -> list[Record]:
        """Filter out records that already exist in the CSV file.

        Args:
            records: New records to check.
            existing_path: Path to existing CSV. Defaults to data/news.csv.

        Returns:
            Records not yet in the existing file.
        """
        if existing_path is None:
            existing_path = self.settings.output_dir / "news.csv"

        if not existing_path.exists():
            return records

        existing_ids: set[str] = set()
        with open(existing_path, encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for row in reader:
                existing_ids.add(row["id"])

        return [r for r in records if r.id not in existing_ids]
