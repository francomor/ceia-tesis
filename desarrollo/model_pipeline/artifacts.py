"""Cache and persistence helpers: hashes, atomic JSON/CSV/joblib writes."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

import pandas as pd


def sha256_file(path: Path) -> str:
    """Content hash of an artifact, used as the cache key."""
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def save_json(path: Path, data: dict[str, Any]) -> None:
    """Atomic JSON write (temp ``.part`` then rename, repo-wide convention)."""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".part")
    tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False))
    tmp.replace(path)


def load_json(path: Path) -> dict[str, Any] | None:
    """Read a JSON artifact; ``None`` if absent (compute-or-load idiom)."""
    if not path.exists():
        return None
    data: dict[str, Any] = json.loads(path.read_text())
    return data


def save_csv(path: Path, df: pd.DataFrame) -> None:
    """Atomic CSV write, no index (mirrors ``dataset_builder.build._persist``)."""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".part")
    df.to_csv(tmp, index=False)
    tmp.replace(path)


def save_model(path: Path, model: Any) -> None:
    """Atomic joblib dump."""
    import joblib

    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".part")
    joblib.dump(model, tmp)
    tmp.replace(path)
