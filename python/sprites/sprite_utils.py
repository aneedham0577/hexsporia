"""Shared SVG rasterization and sprite-sheet export helpers."""

from __future__ import annotations

import json
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Sequence, Tuple

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent

try:
    import resvg_py
except ImportError:
    venv_path = PROJECT_ROOT / ".venv" / "Lib" / "site-packages"
    if venv_path.exists():
        sys.path.insert(0, str(venv_path))
    import resvg_py


def rasterize_svg_to_bytes(svg_str: str, size: Tuple[int, int]) -> bytes:
    """Rasterize an SVG string to PNG bytes at (width, height)."""
    w, h = size
    return resvg_py.svg_to_bytes(svg_str, width=w, height=h)


def build_horizontal_strip_svg(
    svg_list: Sequence[str],
    frame_size: Tuple[int, int],
) -> str:
    """Combine a sequence of per-frame SVGs into a single horizontal strip SVG."""
    n_frames = len(svg_list)
    if n_frames == 1:
        return svg_list[0]

    fw, fh = frame_size
    sheet_w = n_frames * fw
    sheet_h = fh

    try:
        sample_root = ET.fromstring(svg_list[0])
        vb = sample_root.attrib.get("viewBox")
        if vb:
            vb_parts = [float(p) for p in vb.replace(",", " ").split()]
            src_w, src_h = vb_parts[2], vb_parts[3]
        else:
            src_w = float(sample_root.attrib.get("width", 64))
            src_h = float(sample_root.attrib.get("height", 64))
    except Exception:
        src_w, src_h = 64.0, 64.0

    comp_vb_w = n_frames * src_w
    comp_vb_h = src_h

    inner_elements = []
    for i, svg_str in enumerate(svg_list):
        try:
            root = ET.fromstring(svg_str)
            children_str = "".join(ET.tostring(child, encoding="unicode") for child in root)
            inner_elements.append(
                f'<g transform="translate({i * src_w}, 0)" clip-path="url(#frame_clip_{i})">\n'
                f'<clipPath id="frame_clip_{i}"><rect x="0" y="0" width="{src_w}" height="{src_h}" /></clipPath>\n'
                f'{children_str}\n</g>'
            )
        except Exception:
            inner_elements.append(f'<g transform="translate({i * src_w}, 0)">\n{svg_str}\n</g>')

    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{sheet_w}" height="{sheet_h}" '
        f'viewBox="0 0 {comp_vb_w} {comp_vb_h}">\n'
        f'{"".join(inner_elements)}\n'
        f'</svg>'
    )


def write_sprite_sheet(
    asset_name: str,
    svg_list: Sequence[str],
    out_dir: Path,
    frame_size: Tuple[int, int],
    fps: float = 0.0,
    duration: float = 0.0,
    is_animated: bool = False,
) -> None:
    """Render svg_list into out_dir/sheet.png and out_dir/meta.json."""
    n_frames = len(svg_list)
    if n_frames == 0:
        return

    out_dir.mkdir(parents=True, exist_ok=True)
    fw, fh = frame_size
    sheet_w = n_frames * fw
    sheet_h = fh

    composite_svg = build_horizontal_strip_svg(svg_list, frame_size)
    png_bytes = rasterize_svg_to_bytes(composite_svg, size=(sheet_w, sheet_h))
    (out_dir / "sheet.png").write_bytes(png_bytes)

    meta_data = {
        "name": asset_name,
        "image": "sheet.png",
        "frame_width": fw,
        "frame_height": fh,
        "sheet_width": sheet_w,
        "sheet_height": sheet_h,
        "frames": n_frames,
        "hframes": n_frames,
        "vframes": 1,
        "fps": fps if is_animated else 0,
        "duration": duration if is_animated else 0.0,
        "loop": bool(is_animated),
        "godot_hints": {
            "hframes": n_frames,
            "vframes": 1,
            "frame": 0,
            "speed_scale": fps if is_animated else 0,
        },
    }
    (out_dir / "meta.json").write_text(json.dumps(meta_data, indent=2), encoding="utf-8")


def write_ui_png(svg_str: str, out_path: Path, size: Tuple[int, int]) -> None:
    """Rasterize an SVG string directly to a standalone PNG file."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_bytes(rasterize_svg_to_bytes(svg_str, size=size))
