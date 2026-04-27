"""CLI entry point for taylor-scrape-hub."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .config import Settings
from .engines.itu import ITUEngine


ENGINE_MAP: dict[str, type] = {
    "itu": ITUEngine,
}


def main(argv: list[str] | None = None) -> None:
    """Run a scrape engine from the command line.

    Usage:
        uv run python -m src.main --engine itu
        uv run python -m src.main --engine itu --output custom.csv
        uv run python -m src.main --engine itu --proxy http://proxy:8080
    """
    parser = argparse.ArgumentParser(description="Taylor Scrape Hub")
    parser.add_argument(
        "--engine",
        choices=list(ENGINE_MAP.keys()),
        default="itu",
        help="Scrape engine to use (default: itu)",
    )
    parser.add_argument("--output", type=Path, default=None, help="Custom output CSV path")
    parser.add_argument("--proxy", type=str, default=None, help="Proxy URL override")
    args = parser.parse_args(argv)

    # Load config
    settings = Settings.load()

    # Override proxy if provided via CLI
    if args.proxy:
        from dataclasses import replace
        settings = replace(settings, proxy_url=args.proxy)

    # Instantiate engine and run
    engine_cls = ENGINE_MAP[args.engine]
    engine = engine_cls(settings)

    print(f"Running engine: {engine.name}")
    records = engine.parse()
    print(f"Found {len(records)} records")

    if not records:
        print("No records found.")
        return

    output_path = engine.save_csv(records, args.output)
    print(f"Saved to: {output_path}")


if __name__ == "__main__":
    main()
