from __future__ import annotations

import json
from pathlib import Path
from typing import Any


def load_preferences(path: str | Path) -> dict[str, Any]:
    config_path = Path(path)
    with config_path.open("r", encoding="utf-8") as file:
        return json.load(file)


def selected_values(values: list[str], limit: int | None) -> list[str]:
    if limit is None or limit <= 0:
        return values
    return values[:limit]

