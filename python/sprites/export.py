"""
Unified Asset Exporter for HexDefense

One-stop command to:
  1. Render all static and animated SVG templates to sprite sheets in `godot/assets/sprites/` (and `python/sprites/`).
  2. Generate all Godot SpriteFrames (`.tres`) animation resources in `godot/assets/animations/`.

Usage:
  python python/export.py
  python python/export.py --godot-only
  python python/export.py --fps 10.0 --duration 2.0
"""

import argparse
import sys
import time
from pathlib import Path

# Add python directory to sys.path so sibling imports work smoothly
CURRENT_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = CURRENT_DIR.parent.parent
if str(CURRENT_DIR) not in sys.path:
    sys.path.insert(0, str(CURRENT_DIR))

from export_sprites import export_all, DEFAULT_FPS, DEFAULT_DURATION
import compile_modular_sprites
import generate_spriteframes
import generate_tactical_ui
import sprite_config


def main():
    parser = argparse.ArgumentParser(description="HexDefense Unified Asset Exporter")
    parser.add_argument(
        "--templates",
        type=Path,
        default=CURRENT_DIR.parent / "assets" / "templates",
        help="Directory containing source SVG templates (default: python/assets/templates)",
    )
    parser.add_argument(
        "--godot-sprites",
        type=Path,
        default=PROJECT_ROOT / "godot" / "assets" / "sprites",
        help="Target directory for Godot sprite sheets (default: godot/assets/sprites)",
    )
    parser.add_argument(
        "--godot-animations",
        type=Path,
        default=PROJECT_ROOT / "godot" / "assets" / "animations",
        help="Target directory for Godot .tres animations (default: godot/assets/animations)",
    )
    parser.add_argument(
        "--size",
        type=int,
        default=None,
        help=f"Frame resolution in px (default: sprite_config.FRAME_PX={sprite_config.FRAME_PX}). Persists + syncs Godot.",
    )
    parser.add_argument(
        "--filter",
        choices=["nearest", "point", "linear", "smooth"],
        default=None,
        help=(
            "Godot canvas texture filter for scaled art: nearest/point or linear/smooth "
            f"(default: sprite_config.TEXTURE_FILTER={sprite_config.TEXTURE_FILTER}). Persists + syncs Godot."
        ),
    )
    parser.add_argument(
        "--duration",
        type=float,
        default=DEFAULT_DURATION,
        help=f"Animation cycle duration in seconds (default {DEFAULT_DURATION}s)",
    )
    parser.add_argument(
        "--fps",
        type=float,
        default=DEFAULT_FPS,
        help=f"Frames per second (default {DEFAULT_FPS})",
    )

    args = parser.parse_args()

    # Knobs: --size / --filter persist to sprite_config and sync Godot.
    if args.size is not None:
        sprite_config.set_frame_px(args.size)
    if args.filter is not None:
        sprite_config.set_texture_filter(args.filter)
    if args.size is None and args.filter is None:
        sprite_config.sync_godot()
    frame_px = sprite_config.FRAME_PX
    tex_filter = sprite_config.TEXTURE_FILTER

    start_time = time.perf_counter()
    print("==================================================")
    print("   HexDefense Unified Asset Exporter Pipeline     ")
    print("==================================================")
    print(f"Templates:     {args.templates.resolve()}")
    print(f"Godot Sprites: {args.godot_sprites.resolve()}")
    print(f"Settings:      {frame_px}x{frame_px}px | filter={tex_filter} | {args.duration:.1f}s cycle | {args.fps:.1f} FPS")
    print(f"Config:        python/sprite_config.py FRAME_PX={frame_px} TEXTURE_FILTER={tex_filter}\n")

    # Step 1: Export base sprites to Godot
    print("[1/4] Rendering Base Sprites to Godot...")
    code = export_all(
        templates_dir=args.templates,
        output_dir=args.godot_sprites,
        size=(frame_px, frame_px),
        duration=args.duration,
        fps=args.fps,
    )
    if code != 0:
        print("[ERROR] Failed to export sprites to Godot.")
        return code

    # Step 2: Compile modular defense sprites
    print("\n[2/4] Compiling Modular Defense Sprites...")
    code = compile_modular_sprites.compile_all(
        templates_dir=args.templates,
        output_dir=args.godot_sprites,
        frame_size=(frame_px, frame_px),
    )
    if code != 0:
        print("[ERROR] Failed to compile modular defense sprites.")
        return code

    # Step 3: Generate tactical UI textures & animated logo
    print("\n[3/4] Generating Tactical UI & Logo...")
    code = generate_tactical_ui.generate_all(
        templates_dir=args.templates,
        sprites_dir=args.godot_sprites,
        frame_px=frame_px,
    )
    if code != 0:
        print("[ERROR] Failed to generate tactical UI.")
        return code

    # Step 4: Generate Godot SpriteFrames (.tres)
    print("\n[4/4] Generating Godot SpriteFrames (.tres)...")
    args.godot_animations.mkdir(parents=True, exist_ok=True)
    
    # 3a. Standard SpriteFrames
    for item in sorted(args.godot_sprites.iterdir()):
        if item.is_dir():
            generate_spriteframes.generate_standard_spriteframes(str(item), str(args.godot_animations))

    # 3b. Combined Defense SpriteFrames (attack + idle)
    for defense_asset in ["tower_turret", "tower_artillery", "tower_pylon"]:
        generate_spriteframes.generate_defense_spriteframes(defense_asset, str(args.godot_sprites), str(args.godot_animations))

    # 3c. Combined Slime SpriteFrames (default + spawn)
    for slime in generate_spriteframes.SLIME_NAMES:
        generate_spriteframes.generate_slime_spriteframes(slime, str(args.godot_sprites), str(args.godot_animations))

    elapsed = time.perf_counter() - start_time
    print(f"\n[DONE] Full pipeline completed in {elapsed:.2f}s!")
    print("All Godot sprites and animation resources are up to date.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
