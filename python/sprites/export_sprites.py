"""
Sprite Exporter for HexDefense
Imports in-memory assets from `generate_sprites.py` and exports them to:
  sprites/<asset_name>/sheet.png
  sprites/<asset_name>/meta.json
"""

import argparse
import sys
from pathlib import Path
from typing import List, Tuple

from generate_sprites import (
    ASSET_SIZES,
    DEFAULT_DURATION,
    DEFAULT_FPS,
    DEFAULT_SIZE,
    SpriteGenerator,
)
from sprite_utils import write_sprite_sheet


def export_asset_sheet(
    asset_name: str,
    svg_list: List[str],
    out_dir: Path,
    frame_size: Tuple[int, int] = DEFAULT_SIZE,
    fps: float = DEFAULT_FPS,
    duration: float = DEFAULT_DURATION,
    is_animated: bool = False,
):
    """Render an asset into out_dir/sheet.png and out_dir/meta.json."""
    write_sprite_sheet(
        asset_name=asset_name,
        svg_list=svg_list,
        out_dir=out_dir,
        frame_size=frame_size,
        fps=fps,
        duration=duration,
        is_animated=is_animated,
    )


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
