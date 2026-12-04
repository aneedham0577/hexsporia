"""
Compiles:
1. Base Core Defense Heads across 3 Visual Tiers (tower_*_lvl1, lvl2, lvl3)
2. Left Outrigger Modules across 2 Visual Tiers (part_module_*_l_lvl1, lvl2)
3. Right Outrigger Modules for Tier 3 Merges (part_module_*_r_lvl1)
4. Base Hex Foundations across 3 Visual Tiers (part_foundation_standard, mid, reinforced)
into godot/assets/sprites/
"""

import copy
import math
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
_PYTHON_DIR = Path(__file__).resolve().parent
if str(_PYTHON_DIR) not in sys.path:
    sys.path.insert(0, str(_PYTHON_DIR))

from sprite_config import frame_size as config_frame_size
from sprite_utils import write_sprite_sheet

TEMPLATES_DIR = PROJECT_ROOT / "python" / "assets" / "templates"
SPRITES_OUT_DIR = PROJECT_ROOT / "godot" / "assets" / "sprites"

ALL_TARGET_SPRITES = [
    # Legacy / Universal Foundations
    "part_foundation_standard",
    "part_foundation_mid",
    "part_foundation_reinforced",

    # Archetype-Specific Foundations across 3 Visual Tiers
    "part_foundation_turret_lvl1",
    "part_foundation_turret_lvl2",
    "part_foundation_turret_lvl3",
    "part_foundation_artillery_lvl1",
    "part_foundation_artillery_lvl2",
    "part_foundation_artillery_lvl3",
    "part_foundation_pylon_lvl1",
    "part_foundation_pylon_lvl2",
    "part_foundation_pylon_lvl3",
    "part_foundation_tesla_lvl1",
    "part_foundation_tesla_lvl2",
    "part_foundation_tesla_lvl3",
    "part_foundation_flak_lvl1",
    "part_foundation_flak_lvl2",
    "part_foundation_flak_lvl3",

    # Core Swivel Heads (Tiers 1, 2, 3)
    "tower_turret_lvl1",
    "tower_turret_lvl2",
    "tower_turret_lvl3",
    "tower_artillery_lvl1",
    "tower_artillery_lvl2",
    "tower_artillery_lvl3",
    "tower_pylon_lvl1",
    "tower_pylon_lvl2",
    "tower_pylon_lvl3",
    "tower_tesla_lvl1",
    "tower_tesla_lvl2",
    "tower_tesla_lvl3",
    "tower_flak_lvl1",
    "tower_flak_lvl2",
    "tower_flak_lvl3",

    # Left Modules (Donor 1: 2 Levels - L1 for Tier 2, L2 for Tier 3)
    "part_module_turret_l_lvl1",
    "part_module_turret_l_lvl2",
    "part_module_artillery_l_lvl1",
    "part_module_artillery_l_lvl2",
    "part_module_pylon_l_lvl1",
    "part_module_pylon_l_lvl2",
    "part_module_tesla_l_lvl1",
    "part_module_tesla_l_lvl2",
    "part_module_flak_l_lvl1",
    "part_module_flak_l_lvl2",

    # Right Modules (Donor 2: 1 Level - Tier 3 Capstone)
    "part_module_turret_r_lvl1",
    "part_module_artillery_r_lvl1",
    "part_module_pylon_r_lvl1",
    "part_module_tesla_r_lvl1",
    "part_module_flak_r_lvl1",
]

def _set_core_orb_brightness(root: ET.Element, intensity: float) -> None:
    """Pulse only the tagged center core — never the chassis / foundation."""
    for el in root.iter():
        if el.get("id") == "core_orb":
            # Keep a visible floor so the orb never disappears mid-cycle.
            el.set("opacity", f"{max(0.35, min(1.0, intensity)):.3f}")
            return


def _build_frame_svgs(svg_content: str, frames: int, motion: str) -> list[str]:
    """Return per-frame SVG strings for a modular defense asset."""
    if 'xmlns="http://www.w3.org/2000/svg"' not in svg_content and "<svg" in svg_content:
        svg_content = svg_content.replace("<svg", '<svg xmlns="http://www.w3.org/2000/svg"', 1)
    if motion != "core_pulse" or frames <= 1:
        return [svg_content]

    root = ET.fromstring(svg_content)
    frame_svgs: list[str] = []
    for i in range(frames):
        frame_root = copy.deepcopy(root)
        t = float(i) / float(max(1, frames))
        intensity = 0.55 + 0.45 * (0.5 + 0.5 * math.sin(t * math.tau))
        _set_core_orb_brightness(frame_root, intensity)
        frame_svgs.append(ET.tostring(frame_root, encoding="unicode"))
    return frame_svgs


def _strip_motion_for_asset(asset_name: str) -> tuple[str, int]:
    """Foundations/modules stay frozen; heads get a core-orb brightness strip."""
    if asset_name.startswith("tower_"):
        return "core_pulse", 20
    return "none", 1


def compile_all(
    templates_dir: Path = TEMPLATES_DIR,
    output_dir: Path = SPRITES_OUT_DIR,
    frame_size: tuple[int, int] | None = None,
) -> int:
    """Compile all modular defense sprites into output_dir."""
    if frame_size is None:
        frame_size = config_frame_size()

    print("=== Compiling Modular Defense Sprites & Head Progression ===")
    print(f"Templates: {templates_dir}")
    print(f"Output:    {output_dir}\n")

    compiled_count = 0
    for asset_name in ALL_TARGET_SPRITES:
        svg_file = templates_dir / f"{asset_name}.svg"
        if not svg_file.exists():
            print(f"[ERROR] Template missing: {svg_file}")
            continue

        svg_content = svg_file.read_text(encoding="utf-8")
        motion, frames = _strip_motion_for_asset(asset_name)
        frame_svgs = _build_frame_svgs(svg_content, frames=frames, motion=motion)
        is_anim = frames > 1
        write_sprite_sheet(
            asset_name=asset_name,
            svg_list=frame_svgs,
            out_dir=output_dir / asset_name,
            frame_size=frame_size,
            fps=10.0 if is_anim else 0.0,
            duration=2.0 if is_anim else 0.0,
            is_animated=is_anim,
        )
        print(f"  [COMPILED] {asset_name} -> {asset_name}/sheet.png ({frames} frames)")
        compiled_count += 1

    print(f"\n[SUCCESS] Successfully compiled {compiled_count} modular defense assets into Godot.")
    return 0


def main() -> int:
    return compile_all()


if __name__ == "__main__":
    sys.exit(main())
