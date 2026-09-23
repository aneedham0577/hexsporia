"""
Sprite and Tile Generator for HexDefense
Converts source vector SVG assets in `assets/` into 32x32 raster sprites in `sprites/`.

Directory Structure:
  assets/
    enemies/
      acid/acid.svg
      magma/magma.svg
      void/void.svg
    defenses/
      turret/turret.svg
      artillery/artillery.svg
      pylon/pylon.svg
    tiles/
      ground/ground.svg
      fog/fog.svg
      path/path.svg
      core/core.svg
      spawners/
        acid/acid.svg
        magma/magma.svg
        void/void.svg
      path_segments/
        e/e.svg
        se/se.svg
        sw/sw.svg
        w/w.svg
        nw/nw.svg
        ne/ne.svg

Outputs to sprites/:
  sprites/
    slime_acid.png
    slime_magma.png
    slime_void.png
    tower_turret.png
    tower_artillery.png
    tower_pylon.png
    tile_ground.png
    tile_fog.png
    tile_path.png
    core_nucleus.png
    spawner_acid.png
    spawner_magma.png
    spawner_void.png
    path_seg_e.png
    path_seg_se.png
    path_seg_sw.png
    path_seg_w.png
    path_seg_nw.png
    path_seg_ne.png
"""

import sys
from pathlib import Path
import pygame

# Mapping of source SVG paths (relative to assets/) to output sprite filenames (in sprites/)
ASSET_MAPPINGS = {
    # Enemies
    Path("enemies/acid/acid.svg"): "slime_acid.png",
    Path("enemies/magma/magma.svg"): "slime_magma.png",
    Path("enemies/void/void.svg"): "slime_void.png",

    # Defenses (top-down view)
    Path("defenses/turret/turret.svg"): "tower_turret.png",
    Path("defenses/artillery/artillery.svg"): "tower_artillery.png",
    Path("defenses/pylon/pylon.svg"): "tower_pylon.png",

    # Base Tiles
    Path("tiles/ground/ground.svg"): "tile_ground.png",
    Path("tiles/fog/fog.svg"): "tile_fog.png",
    Path("tiles/path/path.svg"): "tile_path.png",
    Path("tiles/core/core.svg"): "core_nucleus.png",

    # Spawner Tiles
    Path("tiles/spawners/acid/acid.svg"): "spawner_acid.png",
    Path("tiles/spawners/magma/magma.svg"): "spawner_magma.png",
    Path("tiles/spawners/void/void.svg"): "spawner_void.png",

    # Directional Path Segments
    Path("tiles/path_segments/e/e.svg"): "path_seg_e.png",
    Path("tiles/path_segments/se/se.svg"): "path_seg_se.png",
    Path("tiles/path_segments/sw/sw.svg"): "path_seg_sw.png",
    Path("tiles/path_segments/w/w.svg"): "path_seg_w.png",
    Path("tiles/path_segments/nw/nw.svg"): "path_seg_nw.png",
    Path("tiles/path_segments/ne/ne.svg"): "path_seg_ne.png",
}

def convert_svg_to_sprite(
    svg_path: Path,
    out_path: Path,
    size: tuple[int, int] = (32, 32),
) -> bool:
    """Renders an SVG file to a 32x32 transparent PNG sprite using pygame-ce."""
    if not svg_path.exists():
        print(f"  [ERROR] Missing source SVG: {svg_path}")
        return False

    try:
        surf = pygame.image.load_sized_svg(str(svg_path), size)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        pygame.image.save(surf, str(out_path))
        print(f"  [OK] {svg_path} -> {out_path.name} ({surf.get_width()}x{surf.get_height()})")
        return True
    except Exception as e:
        print(f"  [FAIL] Error converting {svg_path}: {e}")
        return False

def convert_all(
    assets_dir: Path | str = "assets",
    output_dir: Path | str = "sprites",
    size: tuple[int, int] = (32, 32),
) -> int:
    """Converts all configured SVG assets into target sprites."""
    pygame.init()
    assets_root = Path(assets_dir)
    out_root = Path(output_dir)
    out_root.mkdir(parents=True, exist_ok=True)

    print(f"Converting SVG assets from '{assets_root.resolve()}' to '{out_root.resolve()}'...")
    success_count = 0

    for rel_svg, out_filename in ASSET_MAPPINGS.items():
        svg_file = assets_root / rel_svg
        dest_file = out_root / out_filename
        if convert_svg_to_sprite(svg_file, dest_file, size=size):
            success_count += 1

    print(f"Successfully converted {success_count}/{len(ASSET_MAPPINGS)} sprites.")
    return 0 if success_count == len(ASSET_MAPPINGS) else 1

if __name__ == "__main__":
    sys.exit(convert_all())
