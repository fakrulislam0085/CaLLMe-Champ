"""Where model weights are looked for. Same search order as the team's app: never downloads."""
from __future__ import annotations

import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def weight_dirs() -> list[Path]:
    """SAFEPLATE_YOLO_DIR, then models/ next to the code, then prep/models/ (the team laptop)."""
    return [Path(os.environ.get("SAFEPLATE_YOLO_DIR", ROOT / "models")), ROOT / "prep" / "models"]


def find_weight(name: str) -> Path | None:
    for d in weight_dirs():
        p = (d / name).resolve()
        if p.is_file():
            return p
    return None
