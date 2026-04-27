"""ITU news engine.

Target: https://www.itu.int/hub/
Extracts articles from the news feed listing page with pagination.
"""

from __future__ import annotations

import re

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

    def _fetch_page(self, page_num: int) -> list[Record]:
        """Fetch a single page of ITU news.

        Args:
            page_num: Page number (1-based).

        Returns:
            List of news records from this page.
        """
        self._sleep()
        self._increment_request()

        if page_num == 1:
            url = self._spec.start_link
        else:
            base = self._spec.start_link.split("?")[0]
            qs = self._spec.start_link.split("?")[1] if "?" in self._spec.start_link else ""
            url = f"{base.rstrip('/')}/page/{page_num}/?{qs}"

        fetcher = Fetcher()
        page = fetcher.get(url)

        if not page:
            return []

        articles = page.css("article.card-linked.card-feed")
        records: list[Record] = []

        for article in articles:
            cat_els = article.css(".card-feed__category")
            category = cat_els[0].get_all_text(strip=True) if cat_els else ""

            link_els = article.css(".card-link")
            if not link_els:
                continue
            link_el = link_els[0]
            link = link_el.attrib.get("href", "").strip()
            if not link:
                continue

            title = link_el.get_all_text(strip=True)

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

    def _get_total_pages(self, first_page_html: str) -> int:
        """Extract total page count from pagination component.

        Looks for the last page number in the pagination links.
        """
        # Match the last page-numbers href like /page/16/
        pages = re.findall(r'/page/(\d+)/', first_page_html)
        if pages:
            return max(int(p) for p in pages)
        return 1

    def parse(self) -> list[Record]:
        """Fetch all pages of ITU news.

        Returns:
            All news records across all pages.
        """
        all_records: list[Record] = []

        # Fetch first page
        self._sleep()
        self._increment_request()

        fetcher = Fetcher()
        page = fetcher.get(self._spec.start_link)

        if not page:
            return []

        # Extract total pages from first page HTML
        total_pages = self._get_total_pages(str(page.html_content))
        print(f"  Total pages: {total_pages}")

        # Parse first page
        articles = page.css("article.card-linked.card-feed")
        for article in articles:
            cat_els = article.css(".card-feed__category")
            category = cat_els[0].get_all_text(strip=True) if cat_els else ""
            link_els = article.css(".card-link")
            if not link_els:
                continue
            link_el = link_els[0]
            link = link_el.attrib.get("href", "").strip()
            if not link:
                continue
            title = link_el.get_all_text(strip=True)
            date_els = article.css(".card-feed__date")
            raw_date = date_els[0].get_all_text(strip=True) if date_els else ""
            created_at = parse_date(raw_date)
            all_records.append(
                Record(
                    id=compute_record_id(link),
                    engine=self.name,
                    category=category,
                    link=link,
                    created_at=created_at,
                    title=title,
                )
            )

        # Fetch remaining pages
        for page_num in range(2, total_pages + 1):
            print(f"  Fetching page {page_num}/{total_pages}...")
            records = self._fetch_page(page_num)
            all_records.extend(records)

        return all_records
