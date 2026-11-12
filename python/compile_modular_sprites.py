"""
Compiles:
1. Base Core Defense Heads across 3 Visual Tiers (tower_*_lvl1, lvl2, lvl3)
2. Left Outrigger Modules across 2 Visual Tiers (part_module_*_l_lvl1, lvl2)
3. Right Outrigger Modules for Tier 3 Merges (part_module_*_r_lvl1)
4. Base Hex Foundations across 3 Visual Tiers (part_foundation_standard, mid, reinforced)
into godot/assets/sprites/
"""

import json
import xml.etree.ElementTree as ET
from pathlib import Path

try:
    import resvg_py
except ImportError:
    import sys
    venv_path = Path(__file__).resolve().parent.parent / ".venv" / "Lib" / "site-packages"
    if venv_path.exists():
        sys.path.insert(0, str(venv_path))
    import resvg_py

PROJECT_ROOT = Path(__file__).resolve().parent.parent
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

def build_horizontal_strip_svg(svg_content: str, frames: int = 20, frame_size: tuple = (32, 32)) -> str:
    root = ET.fromstring(svg_content)
    vb = root.attrib.get("viewBox", "0 0 64 64")
    vb_parts = [float(p) for p in vb.replace(",", " ").split()]
    src_w, src_h = vb_parts[2], vb_parts[3]

    fw, fh = frame_size
    sheet_w = frames * fw
    sheet_h = fh
    comp_vb_w = frames * src_w
    comp_vb_h = src_h

    inner_elements = []
    children_str = "".join(ET.tostring(child, encoding="unicode") for child in root)
    for i in range(frames):
        inner_elements.append(
            f'<g transform="translate({i * src_w}, 0)">\n'
            f'{children_str}\n</g>'
        )

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{sheet_w}" height="{sheet_h}" viewBox="0 0 {comp_vb_w} {comp_vb_h}">
{''.join(inner_elements)}
</svg>"""

def main():
    print(f"=== Compiling Modular Defense Sprites & Head Progression ===")
    print(f"Templates: {TEMPLATES_DIR}")
    print(f"Output: {SPRITES_OUT_DIR}\n")

    compiled_count = 0
    retired = set(json.loads((PROJECT_ROOT / "python/retired_sprites.json").read_text(encoding="utf-8")))
    for asset_name in ALL_TARGET_SPRITES:
        if asset_name in retired:
            continue
        svg_file = TEMPLATES_DIR / f"{asset_name}.svg"
        if not svg_file.exists():
            print(f"[ERROR] Template missing: {svg_file}")
            continue

        svg_content = svg_file.read_text(encoding="utf-8")
        strip_svg = build_horizontal_strip_svg(svg_content, frames=20, frame_size=(32, 32))

        out_asset_dir = SPRITES_OUT_DIR / asset_name
        out_asset_dir.mkdir(parents=True, exist_ok=True)

        png_bytes = resvg_py.svg_to_bytes(strip_svg, width=640, height=32)
        (out_asset_dir / "sheet.png").write_bytes(png_bytes)

        meta_data = {
            "name": asset_name,
            "image": "sheet.png",
            "frame_width": 32,
            "frame_height": 32,
            "sheet_width": 640,
            "sheet_height": 32,
            "frames": 20,
            "hframes": 20,
            "vframes": 1,
            "fps": 10.0,
            "duration": 2.0,
            "loop": True,
            "godot_hints": {
                "hframes": 20,
                "vframes": 1,
                "frame": 0,
                "speed_scale": 10.0
            }
        }
        (out_asset_dir / "meta.json").write_text(json.dumps(meta_data, indent=2), encoding="utf-8")

        # Create Godot .import file
        import_content = f"""[remap]

importer="texture"
type="CompressedTexture2D"
uid="uid://{asset_name}_ctex_uid"
path="res://.godot/imported/sheet.png-{asset_name}.ctex"
metadata={{
"vram_texture": false
}}

[deps]

source_file="res://assets/sprites/{asset_name}/sheet.png"
dest_files=["res://.godot/imported/sheet.png-{asset_name}.ctex"]

[params]

compress/mode=0
compress/high_quality=false
compress/lossy_quality=0.7
compress/uastc_level=0
compress/rdo_quality_loss=0.0
compress/hdr_compression=1
compress/normal_map=0
compress/channel_pack=0
mipmaps/generate=false
mipmaps/limit=-1
roughness/mode=0
roughness/src_normal=""
process/channel_remap/red=0
process/channel_remap/green=1
process/channel_remap/blue=2
process/channel_remap/alpha=3
process/fix_alpha_border=true
process/premult_alpha=false
process/normal_map_invert_y=false
process/hdr_as_srgb=false
process/hdr_clamp_exposure=false
process/size_limit=0
detect_3d/compress_to=1
"""
        (out_asset_dir / "sheet.png.import").write_text(import_content, encoding="utf-8")
        print(f"  [COMPILED] {asset_name} -> sheet.png + .import")
        compiled_count += 1

    print(f"\n[SUCCESS] Successfully compiled {compiled_count} modular defense assets into Godot.")

if __name__ == "__main__":
    main()
