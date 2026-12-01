"""Single source of truth for authored sprite frame resolution + Godot filter mode.

Change FRAME_PX / TEXTURE_FILTER here (or pass --size / --filter to python/export.py).
Godot stays in sync via HexMath + project.godot.
"""

from __future__ import annotations

import re
from pathlib import Path

# --- the numbers ---
FRAME_PX: int = 64
# Canvas sampling when sprites are scaled in-game: "nearest" (point) or "linear" (smooth).
TEXTURE_FILTER: str = "linear"

_FILTER_ALIASES = {
    "nearest": "nearest",
    "point": "nearest",
    "linear": "linear",
    "smooth": "linear",
}

# Godot project setting: rendering/textures/canvas_textures/default_texture_filter
_PROJECT_FILTER = {"nearest": 0, "linear": 1}
# CanvasItem.TextureFilter enum values used in GDScript
_CANVAS_FILTER = {"nearest": 1, "linear": 2}  # TEXTURE_FILTER_NEAREST / LINEAR

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
HEX_MATH_PATH = PROJECT_ROOT / "godot" / "assets" / "scripts" / "hex_math.gd"
PROJECT_GODOT_PATH = PROJECT_ROOT / "godot" / "project.godot"
THIS_FILE = Path(__file__).resolve()


def frame_size() -> tuple[int, int]:
    return (FRAME_PX, FRAME_PX)


def normalize_filter(mode: str) -> str:
    key = str(mode).strip().lower()
    if key not in _FILTER_ALIASES:
        raise ValueError(f"TEXTURE_FILTER must be nearest|linear (got {mode!r})")
    return _FILTER_ALIASES[key]


def set_frame_px(px: int) -> None:
    """Update FRAME_PX in this module (in-memory + on disk) and sync Godot."""
    global FRAME_PX
    px = int(px)
    if px < 8:
        raise ValueError(f"FRAME_PX must be >= 8, got {px}")
    FRAME_PX = px
    _persist_python()
    sync_godot()


def set_texture_filter(mode: str) -> None:
    """Update TEXTURE_FILTER (nearest|linear) and sync Godot defaults + HexMath."""
    global TEXTURE_FILTER
    TEXTURE_FILTER = normalize_filter(mode)
    _persist_python()
    sync_godot()


def _persist_python() -> None:
    text = THIS_FILE.read_text(encoding="utf-8")
    updated, n1 = re.subn(
        r"^(FRAME_PX:\s*int\s*=\s*)\d+",
        rf"\g<1>{FRAME_PX}",
        text,
        count=1,
        flags=re.MULTILINE,
    )
    updated, n2 = re.subn(
        r'^(TEXTURE_FILTER:\s*str\s*=\s*")[^"]*(")',
        rf"\g<1>{TEXTURE_FILTER}\2",
        updated,
        count=1,
        flags=re.MULTILINE,
    )
    if n1 != 1 or n2 != 1:
        raise RuntimeError("Failed to persist FRAME_PX/TEXTURE_FILTER in sprite_config.py")
    THIS_FILE.write_text(updated, encoding="utf-8")


def sync_godot(px: int | None = None, filter_mode: str | None = None) -> None:
    """Keep HexMath + project.godot aligned with FRAME_PX / TEXTURE_FILTER."""
    px = FRAME_PX if px is None else int(px)
    mode = normalize_filter(TEXTURE_FILTER if filter_mode is None else filter_mode)
    canvas_filter = _CANVAS_FILTER[mode]
    project_filter = _PROJECT_FILTER[mode]

    if HEX_MATH_PATH.exists():
        text = HEX_MATH_PATH.read_text(encoding="utf-8")
        updated, n = re.subn(
            r"(const SPRITE_FRAME_PX:\s*float\s*=\s*)\d+(\.\d+)?",
            rf"\g<1>{px}.0",
            text,
            count=1,
        )
        if n != 1:
            raise RuntimeError("Failed to sync SPRITE_FRAME_PX in hex_math.gd")
        if re.search(r"const ART_TEXTURE_FILTER:\s*int\s*=", updated):
            updated, n2 = re.subn(
                r"(const ART_TEXTURE_FILTER:\s*int\s*=\s*)\d+",
                rf"\g<1>{canvas_filter}",
                updated,
                count=1,
            )
            if n2 != 1:
                raise RuntimeError("Failed to sync ART_TEXTURE_FILTER in hex_math.gd")
        else:
            updated, n2 = re.subn(
                r"(const SPRITE_FRAME_PX:\s*float\s*=\s*\d+\.0\s*\n)",
                rf"\1"
                rf"## CanvasItem filter for scaled art. Sync via python/export.py --filter "
                rf"(1=NEAREST, 2=LINEAR).\n"
                rf"const ART_TEXTURE_FILTER: int = {canvas_filter}\n",
                updated,
                count=1,
            )
            if n2 != 1:
                raise RuntimeError("Failed to insert ART_TEXTURE_FILTER in hex_math.gd")
        HEX_MATH_PATH.write_text(updated, encoding="utf-8")

    if PROJECT_GODOT_PATH.exists():
        text = PROJECT_GODOT_PATH.read_text(encoding="utf-8")
        updated, n = re.subn(
            r"(textures/canvas_textures/default_texture_filter\s*=\s*)\d+",
            rf"\g<1>{project_filter}",
            text,
            count=1,
        )
        if n != 1:
            raise RuntimeError("Failed to sync default_texture_filter in project.godot")
        PROJECT_GODOT_PATH.write_text(updated, encoding="utf-8")
