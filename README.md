# Taylor Scrape Hub

A modular web scraping framework with per-domain engine support.

## Quick Start

```bash
# Install dependencies
uv venv --python 3.10 --system-site-packages
uv pip install --python .venv/bin/python python-dotenv

# Run ITU news scraper
.venv/bin/python -m src.main --engine itu

# Custom output path
.venv/bin/python -m src.main --engine itu --output ./data/custom.csv
```

## Project Structure

```
├── .env                  # Configuration (copy from .env.example)
├── .env.example          # Config template
├── src/
│   ├── main.py           # CLI entry point
│   ├── config.py         # Settings loader
│   ├── utils.py          # Helpers (date parsing, md5)
│   └── engines/
│       ├── base.py       # Abstract base engine
│       └── itu.py        # ITU news engine
├── data/                 # Output directory
└── tests/
```

## Adding a New Engine

1. Create `src/engines/<domain>.py`
2. Extend `BaseEngine` and implement `parse()`
3. Register in `src/main.py` `ENGINE_MAP`

## Output Format (CSV)

| Field | Description |
|-------|-------------|
| id | MD5 hash of link (dedup key) |
| category | Article category |
| link | Article URL |
| created_at | Publication date (YYYY-MM-DD) |
| title | Article title |

## Dependencies

- [scrapling](https://github.com/D4Vinci/Scrapling) - Adaptive web scraping framework
- python-dotenv - Environment config

## License

MIT
