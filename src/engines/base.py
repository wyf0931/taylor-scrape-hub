"""Base engine interface."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from pathlib import Path

from ..config import Settings


@dataclass
class Record:
    """A single scraped record."""

    id: str
    category: str
    link: str
    created_at: str
    title: str

    def to_row(self) -> list[str]:
        """Convert to a CSV-compatible row."""
        return [self.id, self.category, self.link, self.created_at, self.title]


class BaseEngine(ABC):
    """Abstract base class for domain-specific scrape engines."""

    name: str = "base"

    HEADERS = ["id", "category", "link", "created_at", "title"]

    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    @abstractmethod
    def parse(self) -> list[Record]:
        """Scrape and parse target pages.

        Returns:
            List of extracted records.
        """

    def save_csv(self, records: list[Record], output_path: Path | None = None) -> Path:
        """Save records to a CSV file.

        Args:
            records: Records to write.
            output_path: Custom output path. Defaults to data/<engine_name>_news.csv.

        Returns:
            Path to the written CSV file.
        """
        import csv

        if output_path is None:
            output_path = self.settings.output_dir / f"{self.name}_news.csv"

        output_path.parent.mkdir(parents=True, exist_ok=True)

        with open(output_path, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(self.HEADERS)
            for record in records:
                writer.writerow(record.to_row())

        return output_path
