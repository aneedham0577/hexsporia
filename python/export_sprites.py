"""
Sprite Exporter for HexDefense
Imports in-memory assets from `generate_sprites.py` and exports them to:
  sprites/<asset_name>/sheet.png
  sprites/<asset_name>/meta.json
"""

import argparse
import json
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import List, Tuple

from generate_sprites import (
    ASSET_SIZES,
    DEFAULT_DURATION,
    DEFAULT_FPS,
    DEFAULT_SIZE,
    SpriteGenerator,
    rasterize_svg_to_bytes,
    resvg_py,
)



def export_asset_sheet(
    asset_name: str,
    svg_list: List[str],
    out_dir: Path,
    frame_size: Tuple[int, int] = DEFAULT_SIZE,
    fps: float = DEFAULT_FPS,
    duration: float = DEFAULT_DURATION,
    is_animated: bool = False,
):
    """
    Renders an asset into out_dir / 'sheet.png' and out_dir / 'meta.json'.
    For static sprites: sheet.png is a 1x1 frame (width x height), frames=1.
    For animated sprites: sheet.png is a horizontal strip (N*width x height), frames=N.
    """
    retired = set(json.loads((Path(__file__).parent / "retired_sprites.json").read_text(encoding="utf-8")))
    if asset_name in retired:
        return
    out_dir.mkdir(parents=True, exist_ok=True)
    fw, fh = frame_size
    n_frames = len(svg_list)

    if n_frames == 0:
        return

    sheet_w = n_frames * fw
    sheet_h = fh

    # Build horizontal strip SVG
    if n_frames == 1:
        composite_svg = svg_list[0]
    else:
        # Determine internal SVG coordinate space from first frame (e.g. viewBox 0 0 64 64)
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
                inner_elements.append(
                    f'<g transform="translate({i * src_w}, 0)">\n{svg_str}\n</g>'
                )

        composite_svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{sheet_w}" height="{sheet_h}" viewBox="0 0 {comp_vb_w} {comp_vb_h}">
{''.join(inner_elements)}
</svg>"""

    sheet_png_path = out_dir / "sheet.png"
    meta_json_path = out_dir / "meta.json"

    # Render PNG directly to disk via pure resvg
    png_bytes = rasterize_svg_to_bytes(composite_svg, size=(sheet_w, sheet_h))
    sheet_png_path.write_bytes(png_bytes)

    # Meta metadata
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
        "loop": True if is_animated else False,
        "godot_hints": {
            "hframes": n_frames,
            "vframes": 1,
            "frame": 0,
            "speed_scale": fps if is_animated else 0,
        },
    }
    meta_json_path.write_text(json.dumps(meta_data, indent=2), encoding="utf-8")


def export_all(
    templates_dir: Path | str = "assets/templates",
    output_dir: Path | str = "sprites",
    size: Tuple[int, int] = DEFAULT_SIZE,
    duration: float = DEFAULT_DURATION,
    fps: float = DEFAULT_FPS,
) -> int:
    """Exports all in-memory assets generated from templates to sprites/<asset_name>/"""
    generator = SpriteGenerator(templates_dir=templates_dir)
    out_root = Path(output_dir)
    out_root.mkdir(parents=True, exist_ok=True)

    print(f"=== Exporting Sprites from '{Path(templates_dir).resolve()}' into '{out_root.resolve()}' ===")
    print(f"Settings: Size={size[0]}x{size[1]}, Duration={duration}s, FPS={fps}")

    assets = generator.generate_all_in_memory(size=size, duration=duration, fps=fps)

    count_static = 0
    count_anim = 0

    for name, data in assets.items():
        is_anim = data["is_animated"]
        svg_list = data["frames_svg"]
        asset_dir = out_root / name
        asset_size = ASSET_SIZES.get(name, size)

        export_asset_sheet(
            asset_name=name,
            svg_list=svg_list,
            out_dir=asset_dir,
            frame_size=asset_size,
            fps=fps if is_anim else 0,
            duration=duration if is_anim else 0.0,
            is_animated=is_anim,
        )

        fw, fh = asset_size
        if is_anim:
            print(f"  [ANIMATED] {name} -> {name}/sheet.png ({len(svg_list)} frames, {len(svg_list)*fw}x{fh}px)")
            count_anim += 1
        else:
            print(f"  [STATIC]   {name} -> {name}/sheet.png (1x1 frame, {fw}x{fh}px)")
            count_static += 1

    print(f"\n[SUCCESS] Exported {count_static} static sprites and {count_anim} animations.")
    return 0


def main():
    parser = argparse.ArgumentParser(description="HexDefense Sprite Exporter")
    parser.add_argument("--templates", default="assets/templates", help="SVG templates directory (default: assets/templates)")
    parser.add_argument("--output", default="sprites", help="Output directory (default: sprites)")
    parser.add_argument("--size", type=int, default=DEFAULT_SIZE[0], help=f"Frame width and height in px (default {DEFAULT_SIZE[0]})")
    parser.add_argument("--duration", type=float, default=DEFAULT_DURATION, help=f"Animation cycle duration in seconds (default {DEFAULT_DURATION}s)")
    parser.add_argument("--fps", type=float, default=DEFAULT_FPS, help=f"Frames per second (default {DEFAULT_FPS})")

    args = parser.parse_args()
    return export_all(
        templates_dir=args.templates,
        output_dir=args.output,
        size=(args.size, args.size),
        duration=args.duration,
        fps=args.fps,
    )


if __name__ == "__main__":
    sys.exit(main())
