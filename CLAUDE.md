# CLAUDE.md

## Project

Taylor Scrape Hub - Modular web scraping framework with per-domain engines.

## Commands

```bash
uv sync                                    # Install all dependencies
uv run python -m src.main --engine itu     # Run specific engine
uv run python -m src.main --engine brics --overwrite  # Overwrite mode
uv run python -m src.main                  # Run all engines
```

## Architecture

```
src/
├── main.py            # CLI entry point (--engine, --output, --overwrite, --proxy)
├── config.py          # .env settings (OUTPUT_DIR, PROXY_URL)
├── engine_registry.py # Load engines.yaml
├── utils.py           # compute_record_id(), parse_date()
└── engines/
    ├── base.py        # BaseEngine abstract class (parse, save_csv, dedup, _sleep)
    ├── itu.py         # ITU news - static Fetcher
    └── brics.py       # BRICS events - WordPress AJAX API
```

## Adding a New Engine

1. Add entry to `engines.yaml` (id, domain, start_link)
2. Create `src/engines/<name>.py` extending `BaseEngine`
3. Register in `src/main.py` `ENGINE_MAP`
4. Override `parse()` → return `list[Record]`

## Conventions

- Config: `.env` (secrets) + `engines.yaml` (engine specs)
- CSV fields: id, engine, category, link, created_at, title
- CSV uses `QUOTE_ALL` (strict double-quoted)
- Dedup by `id` (md5 of link) before appending
- Random sleep 1-5s between requests (`BaseEngine._sleep()`)
- Data dir: `data/news.csv` (tracked in git)

## Key APIs

- `scrapling.Fetcher` for static pages, `Fetcher.post()` for APIs
- `page.css('selector')` returns list of Selector objects
- Selector: `.attrib.get('href')`, `.get_all_text(strip=True)`, `.text`
- scrapling CSS API uses `css()` not `css_first()`, returns list not single

## Dependencies

All managed by uv. `uv sync` installs everything including transitive deps.
Note: scrapling 0.4.7 has undeclared dependency on `browserforge` - included in pyproject.toml.
