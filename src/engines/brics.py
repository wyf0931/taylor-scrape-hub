"""BRICS 2026 events engine.

Target: https://www.brics2026.gov.in/event-overview/
Uses WordPress admin-ajax API directly (no browser needed).
"""

from __future__ import annotations

import re

from scrapling import Fetcher

from .base import BaseEngine, Record
from ..engine_registry import EngineSpec, get_engine_spec
from ..utils import compute_record_id

__all__ = ["BricsEngine"]

AJAX_URL = "https://www.brics2026.gov.in/wp-admin/admin-ajax.php"


class BricsEngine(BaseEngine):
    """Scraper for BRICS 2026 events via WordPress AJAX API."""

    name = "brics"

    def __init__(self, settings: Settings, spec: EngineSpec | None = None) -> None:
        super().__init__(settings)
        if spec is None:
            spec = get_engine_spec("brics")
        self._spec = spec

    def _fetch_page(self, page: int) -> tuple[list[Record], int]:
        """Fetch a single page of events.

        Args:
            page: Page number (1-based).

        Returns:
            Tuple of (records, total_items).
        """
        self._sleep()
        self._increment_request()

        fetcher = Fetcher()
        resp = fetcher.post(
            AJAX_URL,
            data={
                "action": "filter_events_list",
                "paged": str(page),
                "year": "",
                "search": "",
                "seldocType": "",
            },
        )

        if not resp:
            return [], 0

        body = str(resp.html_content)

        # Extract total items from pagination text
        total_match = re.search(r"of (\d+) items", body)
        total_items = int(total_match.group(1)) if total_match else 0

        # Extract cards: link + title from <h6><a href="..." ...>Title</a></h6>
        pattern = r'<h6[^>]*>\s*<a\s+href="([^"]+)"[^>]*>(.*?)</a>'
        matches = re.findall(pattern, body, re.S)

        records: list[Record] = []
        for link, title_html in matches:
            title = re.sub(r"<[^>]+>", "", title_html).strip()
            if not link or not title:
                continue

            records.append(
                Record(
                    id=compute_record_id(link),
                    engine=self.name,
                    category="Event",
                    link=link,
                    created_at="",
                    title=title,
                )
            )

        return records, total_items

    def parse(self) -> list[Record]:
        """Fetch all pages of BRICS events.

        Returns:
            All event records across all pages.
        """
        all_records: list[Record] = []
        page = 1
        per_page = 9  # observed from pagination

        # Fetch first page to get total
        records, total_items = self._fetch_page(page)
        all_records.extend(records)

        if total_items == 0:
            return all_records

        total_pages = (total_items + per_page - 1) // per_page

        print(f"  Total items: {total_items}, pages: {total_pages}")

        for page in range(2, total_pages + 1):
            print(f"  Fetching page {page}/{total_pages}...")
            records, _ = self._fetch_page(page)
            all_records.extend(records)

        return all_records
