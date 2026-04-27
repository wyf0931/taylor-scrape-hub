# Taylor Scrape Hub

A modular web scraping framework with per-domain engine support.

## Quick Start

```bash
# Install
uv sync

# Run
uv run python -m src.main --engine itu
uv run python -m src.main --engine brics --overwrite
uv run python -m src.main                        # run all engines
```

## Project Structure

```
├── .env                  # Configuration
├── .env.example          # Config template
├── engines.yaml          # Engine registry
├── CLAUDE.md             # Claude Code context
├── src/
│   ├── main.py           # CLI entry point
│   ├── config.py         # Settings loader
│   ├── engine_registry.py # Engine YAML loader
│   ├── utils.py          # Helpers (md5, date parsing)
│   └── engines/
│       ├── base.py       # Abstract base engine
│       ├── itu.py        # ITU news engine
│       └── brics.py      # BRICS events engine
├── data/                 # CSV output (tracked in git)
└── tests/
```

## CLI Options

```
--engine <name>     Run specific engine (omit for all)
--output <path>     Custom CSV output path
--overwrite         Overwrite instead of append
--proxy <url>       Proxy URL override
```

## Output Format (CSV)

| Field | Description |
|-------|-------------|
| id | MD5 hash of link (dedup key) |
| engine | Source engine name |
| category | Article/event category |
| link | URL |
| created_at | Publication date (YYYY-MM-DD) |
| title | Title |

## Adding a New Engine

1. Add entry to `engines.yaml`
2. Create `src/engines/<name>.py` extending `BaseEngine`
3. Register in `src/main.py` `ENGINE_MAP`

## Dependencies

Managed via `uv`:
- scrapling - web fetching + anti-bot
- browserforge - browser fingerprint generation
- playwright - browser automation (scrapling dependency)
- python-dotenv - env config
- pyyaml - engine registry
