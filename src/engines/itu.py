"""ITU news engine.

Target: https://www.itu.int/hub/
Extracts articles from the news feed listing page.
"""

from __future__ import annotations

from scrapling import Fetcher

from .base import BaseEngine, Record
from ..engine_registry import EngineSpec, get_engine_spec
from ..utils import compute_record_id, parse_date

__all__ = ["ITUEngine"]


class ITUEngine(BaseEngine):
    """Scraper for ITU hub news articles."""

    name = "itu"

    def __init__(self, settings: Settings, spec: EngineSpec | None = None) -> None:
        super().__init__(settings)
        if spec is None:
            spec = get_engine_spec("itu")
        self._spec = spec

    def parse(self) -> list[Record]:
        """Fetch and parse ITU news listing page.

        Returns:
            List of news article records.
        """
        self._sleep()
        self._increment_request()

        fetcher = Fetcher()
        page = fetcher.get(self._spec.start_link)

        if not page:
            return []

        articles = page.css("article.card-linked.card-feed")
        records: list[Record] = []

        for article in articles:
            # Category
            cat_els = article.css(".card-feed__category")
            category = cat_els[0].get_all_text(strip=True) if cat_els else ""

            # Link
            link_els = article.css(".card-link")
            if not link_els:
                continue
            link_el = link_els[0]
            link = link_el.attrib.get("href", "").strip()

            if not link:
                continue

            # Title
            title = link_el.get_all_text(strip=True)

            # Date
            date_els = article.css(".card-feed__date")
            raw_date = date_els[0].get_all_text(strip=True) if date_els else ""
            created_at = parse_date(raw_date)

            records.append(
                Record(
                    id=compute_record_id(link),
                    engine=self.name,
                    category=category,
                    link=link,
                    created_at=created_at,
                    title=title,
                )
            )

        return records
