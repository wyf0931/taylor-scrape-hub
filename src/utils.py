"""Utility functions."""

from __future__ import annotations

import hashlib
from datetime import datetime


def compute_record_id(link: str) -> str:
    """Compute an MD5 hash of a URL for deduplication.

    Args:
        link: The URL string.

    Returns:
        32-character lowercase hex digest.
    """
    return hashlib.md5(link.encode()).hexdigest()


def parse_date(date_str: str) -> str:
    """Parse a date like '23 Apr 2026' to 'YYYY-MM-DD'.

    Args:
        date_str: Date string in '%d %b %Y' format.

    Returns:
        ISO-formatted date string, or empty string on failure.
    """
    date_str = date_str.strip()
    for fmt in ("%d %b %Y", "%B %d, %Y", "%Y-%m-%d", "%d/%m/%Y"):
        try:
            return datetime.strptime(date_str, fmt).strftime("%Y-%m-%d")
        except ValueError:
            continue
    return ""
