"""Configuration loader."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv


@dataclass(frozen=True)
class Settings:
    """Application settings loaded from .env file."""

    output_dir: Path = field(default_factory=lambda: Path("data"))
    proxy_url: str = ""

    @classmethod
    def load(cls, env_file: Path | str = ".env") -> Settings:
        """Load settings from a .env file.

        Args:
            env_file: Path to the .env file.

        Returns:
            Populated Settings instance.
        """
        load_dotenv(env_file)

        output_dir = os.getenv("OUTPUT_DIR", "data")
        proxy_url = os.getenv("PROXY_URL", "")

        return cls(output_dir=Path(output_dir), proxy_url=proxy_url)
