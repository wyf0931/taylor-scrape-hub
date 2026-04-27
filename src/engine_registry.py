"""Engine registry loader."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import yaml


@dataclass(frozen=True)
class EngineSpec:
    """Configuration for a single engine."""

    id: str
    domain: str
    start_link: str


def load_engines(path: str = "engines.yaml") -> list[EngineSpec]:
    """Load engine specs from YAML file.

    Args:
        path: Path to engines.yaml.

    Returns:
        List of engine specifications.

    Raises:
        FileNotFoundError: If engines.yaml does not exist.
    """
    p = Path(path)
    if not p.exists():
        raise FileNotFoundError(f"engines.yaml not found at {path}")

    with open(p, encoding="utf-8") as f:
        data = yaml.safe_load(f)

    specs = []
    for item in data.get("engines", []):
        specs.append(
            EngineSpec(
                id=item["id"],
                domain=item["domain"],
                start_link=item["start_link"],
            )
        )
    return specs


def get_engine_spec(engine_id: str, path: str = "engines.yaml") -> EngineSpec:
    """Get a specific engine spec by ID.

    Args:
        engine_id: Engine identifier (e.g. 'itu').
        path: Path to engines.yaml.

    Returns:
        Matching EngineSpec.

    Raises:
        KeyError: If engine_id not found.
    """
    for spec in load_engines(path):
        if spec.id == engine_id:
            return spec
    raise KeyError(f"Engine '{engine_id}' not found in {path}")
