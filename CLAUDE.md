# CLAUDE.md

## Project

Taylor Scrape Hub - Modular web scraping framework with per-domain engines.

## Tech Stack

- Python 3.10 (system packages via `--system-site-packages`)
- scrapling (web fetching + anti-bot)
- python-dotenv (config)
- CSV output for data

## Commands

```bash
.venv/bin/python -m src.main --engine itu           # Run scraper
.venv/bin/python -m src.main --engine itu --output custom.csv
```

## Architecture

```
src/
├── main.py          # CLI entry point
├── config.py        # .env settings
├── utils.py         # Helpers (md5, date parsing)
├── engines/
│   ├── base.py      # BaseEngine abstract class
│   └── itu.py       # ITU engine implementation
engines.yaml         # Engine registry (domain, start_link, etc.)
data/                # CSV output
```

## Adding a New Engine

1. Add entry to `engines.yaml`
2. Create `src/engines/<name>.py` extending `BaseEngine`
3. Register in `src/main.py` `ENGINE_MAP`

## Conventions

- Config in `.env`, engine specs in `engines.yaml`
- CSV fields: id (md5), engine, category, link, created_at, title
- Strings in CSV are double-quoted (strict mode)
- Dedup by `id` (md5 of link)
- Random sleep 1-5s between requests
- Data dir: `data/` (tracked in git)

## Environment

- Use existing `.venv` with `--system-site-packages` (scrapling installed system-wide)
- Do NOT run `uv venv` without `--system-site-packages` flag
- Run with `.venv/bin/python -m src.main` (not `uv run`)
