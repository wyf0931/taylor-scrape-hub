"""CLI entry point for taylor-scrape-hub."""

from __future__ import annotations

import argparse
import sys
from dataclasses import replace
from pathlib import Path

from .config import Settings
from .engines.itu import ITUEngine
from .engines.brics import BricsEngine


ENGINE_MAP: dict[str, type] = {
    "itu": ITUEngine,
    "brics": BricsEngine,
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
        default=None,
        help="Scrape engine to use. Omit to run all engines.",
    )
    parser.add_argument("--output", type=Path, default=None, help="Custom output CSV path")
    parser.add_argument("--proxy", type=str, default=None, help="Proxy URL override")
    parser.add_argument(
        "--overwrite",
        action="store_true",
        help="Overwrite CSV instead of appending",
    )
    parser.add_argument(
        "--detail",
        action="store_true",
        help="Fetch detail pages for articles in news.csv",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Re-download existing detail pages",
    )
    args = parser.parse_args(argv)

    settings = Settings.load()

    if args.proxy:
        settings = replace(settings, proxy_url=args.proxy)

    engines_to_run = (
        [(args.engine, ENGINE_MAP[args.engine])] if args.engine else list(ENGINE_MAP.items())
    )

    # Detail mode: fetch article full text
    if args.detail:
        if not args.engine:
            print("Error: --detail requires --engine <name>")
            sys.exit(1)

        from .detail_fetcher import load_tasks_from_csv, fetch_details, show_errors

        csv_path = args.output or settings.output_dir / "news.csv"
        if not csv_path.exists():
            print(f"Error: {csv_path} not found. Run without --detail first.")
            sys.exit(1)

        tasks = load_tasks_from_csv(csv_path, args.engine)
        if not tasks:
            print(f"No records found for engine '{args.engine}'")
            return

        print(f"Found {len(tasks)} articles for '{args.engine}'")

        stats = fetch_details(
            tasks=tasks,
            output_dir=settings.output_dir,
            skip_existing=not args.force,
        )
        print(stats)
        if stats.failed:
            show_errors(stats)
        return

    # Normal mode: scrape listings
    output_path = args.output
    mode = "w" if args.overwrite else "a"
    total = 0

    for engine_name, engine_cls in engines_to_run:
        print(f"\n{'='*50}")
        print(f"Running engine: {engine_name}")
        print(f"{'='*50}")

        engine = engine_cls(settings)
        records = engine.parse()

        if not records:
            # Dedup even when no new records — just read existing
            if output_path is None:
                output_path = settings.output_dir / "news.csv"
            print("No new records found.")
            continue

        # Dedup against existing data
        new_records = engine.dedup(records, output_path)
        skipped = len(records) - len(new_records)

        if skipped:
            print(f"Skipped {skipped} duplicate(s)")

        if not new_records:
            print("All records already exist, nothing to write.")
            continue

        path = engine.save_csv(new_records, output_path, mode=mode)
        print(f"Found {len(new_records)} new record(s), total scraped: {len(records)}")
        print(f"Saved to: {path}")
        total += len(new_records)

        # Switch to append after first engine writes header
        if mode == "w":
            mode = "a"

    print(f"\n✅ Done. {total} new record(s) saved.")


if __name__ == "__main__":
    main()
