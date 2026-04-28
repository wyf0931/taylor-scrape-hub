"""Detail page fetcher using trafilatura."""

from __future__ import annotations

import csv
import random
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path

from tqdm import tqdm

from .config import Settings


@dataclass(frozen=True)
class DetailTask:
    """A task to fetch a detail page."""

    record_id: str
    engine: str
    link: str


@dataclass
class DetailStats:
    """Summary statistics for detail fetching."""

    total: int = 0
    skipped: int = 0
    success: int = 0
    failed: int = 0
    errors: list[str] = field(default_factory=list)

    def __str__(self) -> str:
        return (
            f"\n{'='*50}\n"
            f"Detail fetch summary:\n"
            f"  Total:   {self.total}\n"
            f"  Skipped: {self.skipped} (already downloaded)\n"
            f"  Success: {self.success}\n"
            f"  Failed:  {self.failed}\n"
            f"{'='*50}"
        )


def load_tasks_from_csv(csv_path: Path, engine: str) -> list[DetailTask]:
    """Load detail tasks from news.csv for a given engine.

    Args:
        csv_path: Path to news.csv.
        engine: Engine name to filter.

    Returns:
        List of detail tasks.
    """
    tasks: list[DetailTask] = []
    with open(csv_path, encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            if row["engine"] == engine:
                tasks.append(
                    DetailTask(
                        record_id=row["id"],
                        engine=row["engine"],
                        link=row["link"],
                    )
                )
    return tasks


def _format_front_matter(meta) -> str:
    """Format trafilatura Document metadata as YAML front matter."""
    lines = ["---"]
    if meta.title:
        lines.append(f"title: {meta.title}")
    if meta.author:
        lines.append(f"author: {meta.author}")
    if meta.url:
        lines.append(f"url: {meta.url}")
    if meta.hostname:
        lines.append(f"hostname: {meta.hostname}")
    if meta.description:
        lines.append(f"description: {meta.description}")
    if meta.sitename:
        lines.append(f"sitename: {meta.sitename}")
    if meta.date:
        lines.append(f"date: {meta.date}")
    if meta.categories:
        lines.append(f"categories: {meta.categories}")
    if meta.tags:
        lines.append(f"tags: {meta.tags}")
    lines.append("---")
    return "\n".join(lines)


def fetch_details(
    tasks: list[DetailTask],
    output_dir: Path,
    skip_existing: bool = True,
) -> DetailStats:
    """Fetch detail pages using trafilatura.

    Args:
        tasks: List of detail tasks.
        output_dir: Base output directory (e.g. ./data).
        skip_existing: Skip files that already exist.

    Returns:
        Summary statistics.
    """
    from trafilatura import fetch_url, extract, extract_metadata

    stats = DetailStats(total=len(tasks))
    pbar = tqdm(tasks, desc="Fetching", unit="page", file=sys.stderr)

    for i, task in enumerate(pbar):
        dest_dir = output_dir / task.engine
        dest_file = dest_dir / f"{task.record_id}.md"

        # Skip existing — but validate content quality
        if skip_existing and dest_file.exists():
            try:
                existing = dest_file.read_text(encoding="utf-8")
                if "limited functionality in this browser" not in existing.lower():
                    stats.skipped += 1
                    _update_pbar(pbar, stats)
                    continue
                # else: fall through to re-fetch
            except Exception:
                stats.skipped += 1
                _update_pbar(pbar, stats)
                continue

        # Rate limiting
        if i > 0:
            time.sleep(random.uniform(1.0, 3.0))

        short_link = task.link[-50:] if len(task.link) > 50 else task.link
        pbar.set_description(f"[{task.engine}] {short_link}")

        try:
            html = fetch_url(task.link)

            # Detect pages that returned browser-compatibility stubs
            _INVALID_MARKERS = ["limited functionality in this browser", "we only support the recent versions of major browsers"]
            needs_stealthy = not html or any(m in html.lower() for m in _INVALID_MARKERS)
            if needs_stealthy:
                html = _stealthy_fetch(task.link)

            if not html:
                stats.failed += 1
                stats.errors.append(f"{task.record_id}: empty response")
                _update_pbar(pbar, stats)
                continue

            text = extract(html, output_format="markdown")
            meta = extract_metadata(html)

            if not text or not text.strip():
                stats.failed += 1
                stats.errors.append(f"{task.record_id}: extraction empty")
                _update_pbar(pbar, stats)
                continue

            # Extract images from the page
            images = _extract_images(html)

            # Build markdown with front matter
            front_matter = _format_front_matter(meta)
            content = _build_markdown(front_matter, text, images, task.link)

            dest_dir.mkdir(parents=True, exist_ok=True)
            dest_file.write_text(content, encoding="utf-8")
            stats.success += 1

        except Exception as e:
            stats.failed += 1
            stats.errors.append(f"{task.record_id}: {e}")

        _update_pbar(pbar, stats)

    pbar.close()
    return stats


def _update_pbar(pbar: tqdm, stats: DetailStats) -> None:
    """Update progress bar postfix with stats."""
    pbar.set_postfix_str(
        f"skip={stats.skipped} ok={stats.success} fail={stats.failed}"
    )


def _stealthy_fetch(url: str) -> str | None:
    """Fetch page using scrapling StealthyFetcher (Playwright-based) as fallback."""
    try:
        from scrapling import StealthyFetcher
        page = StealthyFetcher().fetch(url)
        html = page.body if hasattr(page, "body") else str(page)
        if isinstance(html, bytes):
            html = html.decode("utf-8", errors="replace")
        return html if html and len(html) > 200 else None
    except Exception:
        return None


# Patterns to strip from extracted text (cookie banners, browser warnings)
_JUNK_PATTERNS = [
    "This website will offer limited functionality in this browser.",
    "We only support the recent versions of major browsers",
    "Cookie",
    "Duration",
    "Description",
    "ARRAffinity",
    "cookielawinfo",
    "bcookie",
    "bscookie",
    "AnalyticsSyncHistory",
    "BIGipServer",
    "li_gc",
    "TS010592a8",
    "personalization_id",
    "VISITOR_INFO1_LIVE",
    "YSC",
    "yt-remote",
    "CONSENT",
    "_ga_T6",
    "_gat_UA",
    "_hjSession",
    "_hjFirstSeen",
    "_hjIncluded",
    "_hjAbsoluteSession",
    "_hjTLDTest",
    "Hotjar sets",
    "LinkedIn sets",
    "YouTube sets",
    "Facebook sets",
    "Twitter sets",
    "Google Analytics",
]


def _is_junk_line(line: str) -> bool:
    """Check if a line is part of cookie/consent banner junk."""
    return any(p.lower() in line.lower() for p in _JUNK_PATTERNS)


def _extract_images(html: str) -> list[str]:
    """Extract meaningful image URLs from HTML, skipping icons/logos."""
    import re

    _SKIP_PATTERNS = [
        ".svg",
        "social-share",
        "logo",
        "icon",
        "cookie",
        "shopping",
        "arrow",
        "chevron",
        "close",
        "menu",
        "favicon",
        "pixel",
        "1x1",
        "facebook",
        "twitter",
        "linkedin",
        "instagram",
        "whatsapp",
        "flickr",
        "youtube",
        "/link",
        "/link-",
        "footer-",
        "vector",
        "what.png",
    ]

    imgs = re.findall(r'<img[^>]+src=["\']([^"\']+)["\']', html)
    result: list[str] = []
    for img in imgs:
        # Skip tiny images, icons, SVGs, and UI elements
        if any(p in img.lower() for p in _SKIP_PATTERNS):
            continue
        # Only keep content images (jpg, png, webp, gif)
        if any(img.lower().endswith(ext) for ext in (".jpg", ".jpeg", ".png", ".webp", ".gif")):
            result.append(img)
    # Deduplicate while preserving order
    seen: set[str] = set()
    unique: list[str] = []
    for img in result:
        if img not in seen:
            seen.add(img)
            unique.append(img)
    return unique


def _build_markdown(front_matter: str, text: str, images: list[str], page_url: str) -> str:
    """Build final markdown with cleaned text and image gallery."""
    # Clean junk lines from text
    lines = text.split("\n")
    cleaned: list[str] = []
    in_junk_block = False
    junk_block_count = 0
    for line in lines:
        if _is_junk_line(line):
            in_junk_block = True
            junk_block_count += 1
            continue
        if in_junk_block:
            # End junk block when we see a non-junk line
            # But skip lines that are just table separators (|---)
            if line.strip() and not line.strip().startswith("|---") and not line.strip().startswith("|"):
                in_junk_block = False
                cleaned.append(line)
            elif junk_block_count > 5 and not line.strip().startswith("|"):
                in_junk_block = False
                if line.strip():
                    cleaned.append(line)
            continue
        cleaned.append(line)

    cleaned_text = "\n".join(cleaned).strip()

    # Remove trailing empty lines
    cleaned_text = "\n".join(line for line in cleaned_text.split("\n") if line.strip())

    # If cleaned text is empty after junk removal
    if not cleaned_text:
        if images:
            cleaned_text = "*This page is primarily an image gallery.*"
        else:
            cleaned_text = "*No extractable content on this page.*"

    parts = [front_matter, "", cleaned_text]

    # Append image gallery if images exist
    if images:
        parts.append("")
        parts.append("---")
        parts.append("")
        parts.append(f"## Images ({len(images)})")
        parts.append("")
        for img in images:
            parts.append(f"![{page_url}]({img})")
            parts.append("")

    return "\n".join(parts)


def show_errors(stats: DetailStats) -> None:
    """Print error details."""
    if stats.errors:
        print("\nFailed pages:")
        for err in stats.errors:
            print(f"  ❌ {err}")
