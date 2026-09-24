"""
Unified Sprite and Animation Generator for HexDefense
Converts static vector SVG assets in `assets/` into `sprites/static/`
and generates multi-frame animation sequences in `sprites/<object_name>/<frame_idx>.png`.

Uses `resvg-py` for high-fidelity SVG rasterization.
"""

import math
import sys
from pathlib import Path

try:
    import resvg_py
except ImportError:
    resvg_py = None

SIZE = 32

FRAMES_COUNT = 10
DEFAULT_SIZE = (SIZE, SIZE)
SPRITES_DIR = Path("sprites")

# Static assets mapped from assets/ -> sprites/static/<filename>.png
STATIC_ASSET_MAPPINGS = {
    # Enemies
    Path("enemies/acid/acid.svg"): "slime_acid.png",
    Path("enemies/magma/magma.svg"): "slime_magma.png",
    Path("enemies/void/void.svg"): "slime_void.png",

    # Base Tiles
    Path("tiles/ground/ground.svg"): "tile_ground.png",
    Path("tiles/path/path.svg"): "tile_path.png",
    Path("tiles/fog/fog.svg"): "tile_fog.png",

    # Tile Overlays
    Path("tiles/overlays/hover_valid/hover_valid.svg"): "overlay_hover_valid.png",
    Path("tiles/overlays/hover_invalid/hover_invalid.svg"): "overlay_hover_invalid.png",
    Path("tiles/overlays/selection/selection.svg"): "overlay_selection.png",
    Path("tiles/overlays/danger_zone/danger_zone.svg"): "overlay_danger_zone.png",
}

def rasterize_svg_str(svg_str: str, out_path: Path, size: tuple[int, int] = DEFAULT_SIZE):
    """Renders raw SVG string to PNG at out_path."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    if resvg_py is not None:
        png_bytes = resvg_py.svg_to_bytes(svg_str, width=size[0], height=size[1])
        out_path.write_bytes(png_bytes)
    else:
        import pygame
        # Fallback if resvg not available
        tmp_svg = out_path.with_suffix(".tmp.svg")
        tmp_svg.write_text(svg_str, encoding="utf-8")
        surf = pygame.image.load_sized_svg(str(tmp_svg), size)
        pygame.image.save(surf, str(out_path))
        tmp_svg.unlink()

def convert_static_assets(assets_dir: Path, out_dir: Path, size: tuple[int, int] = DEFAULT_SIZE) -> int:
    """Converts static SVGs into sprites/static/."""
    static_out = out_dir / "static"
    static_out.mkdir(parents=True, exist_ok=True)
    success = 0
    print(f"Converting static SVGs from '{assets_dir}' to '{static_out}'...")

    for rel_path, out_filename in STATIC_ASSET_MAPPINGS.items():
        src = assets_dir / rel_path
        dest = static_out / out_filename
        if not src.exists():
            print(f"  [ERROR] Missing source SVG: {src}")
            continue
        try:
            svg_text = src.read_text(encoding="utf-8")
            rasterize_svg_str(svg_text, dest, size=size)
            print(f"  [OK] {rel_path} -> static/{out_filename}")
            success += 1
        except Exception as e:
            print(f"  [FAIL] Error converting {src}: {e}")

    return success

# --- ANIMATION GENERATORS ---

def generate_anim_frame(svg_str: str, name: str, frame_idx: int, out_dir: Path, size: tuple[int, int] = DEFAULT_SIZE):
    obj_dir = out_dir / name
    obj_dir.mkdir(parents=True, exist_ok=True)
    dest = obj_dir / f"{frame_idx}.png"
    rasterize_svg_str(svg_str, dest, size=size)

def generate_fog_frames(out_dir: Path, size: tuple[int, int] = DEFAULT_SIZE):
    for f in range(FRAMES_COUNT):
        t = f / FRAMES_COUNT
        angle1 = -15 + 360 * t
        angle2 = 25 - 360 * t
        wisp1_x = 28 + 4 * math.cos(2 * math.pi * t)
        wisp1_y = 28 + 3 * math.sin(2 * math.pi * t)
        wisp2_x = 36 - 3 * math.cos(2 * math.pi * t)
        wisp2_y = 38 - 4 * math.sin(2 * math.pi * t)
        op1 = 0.35 + 0.15 * math.sin(2 * math.pi * t)
        op2 = 0.30 + 0.15 * math.cos(2 * math.pi * t)

        svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64" width="64" height="64">
  <polygon points="32,1 58.85,16.5 58.85,47.5 32,63 5.15,47.5 5.15,16.5" fill="#151824" stroke="#242a3a" stroke-width="2"/>
  <polygon points="32,10 51.05,21 51.05,43 32,54 12.95,43 12.95,21" fill="#10131c" stroke="#1c202e" stroke-width="1.2"/>
  <ellipse cx="{wisp1_x:.1f}" cy="{wisp1_y:.1f}" rx="11" ry="6" fill="#283046" opacity="{op1:.2f}" transform="rotate({angle1:.1f} {wisp1_x:.1f} {wisp1_y:.1f})"/>
  <ellipse cx="{wisp2_x:.1f}" cy="{wisp2_y:.1f}" rx="10" ry="5" fill="#1e2436" opacity="{op2:.2f}" transform="rotate({angle2:.1f} {wisp2_x:.1f} {wisp2_y:.1f})"/>
  <circle cx="{32 + 9 * math.cos(2*math.pi*t):.1f}" cy="{32 + 9 * math.sin(2*math.pi*t):.1f}" r="1.5" fill="#475569" opacity="0.4"/>
  <circle cx="{32 + 12 * math.cos(2*math.pi*t + 2.5):.1f}" cy="{32 + 12 * math.sin(2*math.pi*t + 2.5):.1f}" r="1.2" fill="#64748b" opacity="0.35"/>
</svg>"""
        generate_anim_frame(svg, "tile_fog", f, out_dir, size)

def generate_spawner_acid_frames(out_dir: Path, size: tuple[int, int] = DEFAULT_SIZE):
    for f in range(FRAMES_COUNT):
        t = f / FRAMES_COUNT
        dash_offset = int(t * 12)
        b1_y = 32 - 4 * math.sin(2 * math.pi * t)
        b1_r = 2.5 + 1.2 * math.sin(2 * math.pi * t)
        b2_x = 36 + 3 * math.cos(2 * math.pi * (t + 0.33))
        b2_y = 33 + 3 * math.sin(2 * math.pi * (t + 0.33))
        b3_r = 1.8 + 0.8 * math.sin(2 * math.pi * (t + 0.66))

        svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64" width="64" height="64">
  <defs>
    <radialGradient id="acidPool" cx="45%" cy="40%" r="55%">
      <stop offset="0%" stop-color="#ecfccb" />
      <stop offset="35%" stop-color="#84cc16" />
      <stop offset="70%" stop-color="#365314" />
      <stop offset="100%" stop-color="#14532d" />
    </radialGradient>
  </defs>
  <polygon points="50.19,21.5 50.19,42.5 32,53 13.81,42.5 13.81,21.5 32,11" fill="#142318" stroke="#166534" stroke-width="2"/>
  <circle cx="32" cy="32" r="15" fill="#052e16" stroke="#22c55e" stroke-width="1.4" stroke-dasharray="4,2" stroke-dashoffset="{dash_offset}"/>
  <circle cx="32" cy="32" r="11" fill="url(#acidPool)" stroke="#84cc16" stroke-width="1.8"/>
  <circle cx="28" cy="{b1_y:.1f}" r="{b1_r:.1f}" fill="#bef264" opacity="0.9"/>
  <circle cx="27" cy="{b1_y - 1:.1f}" r="1.2" fill="#ffffff"/>
  <circle cx="{b2_x:.1f}" cy="{b2_y:.1f}" r="2.2" fill="#bef264" opacity="0.8"/>
  <circle cx="31" cy="36" r="{b3_r:.1f}" fill="#bef264" opacity="0.85"/>
  <circle cx="35" cy="25" r="1.4" fill="#a3e635"/>
</svg>"""
        generate_anim_frame(svg, "spawner_acid", f, out_dir, size)

def generate_spawner_magma_frames(out_dir: Path, size: tuple[int, int] = DEFAULT_SIZE):
    for f in range(FRAMES_COUNT):
        t = f / FRAMES_COUNT
        dash_offset = int(t * 15)
        pulse = 1.0 + 0.15 * math.sin(2 * math.pi * t)
        core_r = 10.5 + 1.2 * math.sin(2 * math.pi * t)
        glow_c = int(240 + 15 * math.sin(2 * math.pi * t))

        svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64" width="64" height="64">
  <defs>
    <radialGradient id="magmaCaldera" cx="45%" cy="40%" r="55%">
      <stop offset="0%" stop-color="#fef08a" />
      <stop offset="30%" stop-color="#f97316" />
      <stop offset="70%" stop-color="#b91c1c" />
      <stop offset="100%" stop-color="#450a0a" />
    </radialGradient>
  </defs>
  <polygon points="50.19,21.5 50.19,42.5 32,53 13.81,42.5 13.81,21.5 32,11" fill="#241412" stroke="#7f1d1d" stroke-width="2"/>
  <circle cx="32" cy="32" r="15" fill="#1c0f0e" stroke="#ea580c" stroke-width="1.4" stroke-dasharray="5,2.5" stroke-dashoffset="{dash_offset}"/>
  <circle cx="32" cy="32" r="{core_r:.1f}" fill="url(#magmaCaldera)" stroke="#f97316" stroke-width="1.8"/>
  <path d="M 26 27 Q 30 24 33 27 Q 30 32 25 30 Z" fill="#292524" transform="rotate({t*10:.1f} 32 32)"/>
  <path d="M 33 33 Q 38 31 39 36 Q 34 38 31 35 Z" fill="#292524" transform="rotate({-t*10:.1f} 32 32)"/>
  <circle cx="32" cy="31" r="{2.8*pulse:.1f}" fill="#ffffff" opacity="0.95"/>
  <circle cx="28" cy="35" r="1.6" fill="rgb({glow_c}, 224, 71)"/>
</svg>"""
        generate_anim_frame(svg, "spawner_magma", f, out_dir, size)

def generate_spawner_void_frames(out_dir: Path, size: tuple[int, int] = DEFAULT_SIZE):
    for f in range(FRAMES_COUNT):
        t = f / FRAMES_COUNT
        rot1 = -30 + 360 * t
        rot2 = 45 - 360 * t
        dash_offset = int(t * 14)

        svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64" width="64" height="64">
  <defs>
    <radialGradient id="voidRift" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#000000" />
      <stop offset="45%" stop-color="#2e1065" />
      <stop offset="75%" stop-color="#7e22ce" />
      <stop offset="100%" stop-color="#c084fc" />
    </radialGradient>
  </defs>
  <polygon points="50.19,21.5 50.19,42.5 32,53 13.81,42.5 13.81,21.5 32,11" fill="#170f2b" stroke="#581c87" stroke-width="2"/>
  <circle cx="32" cy="32" r="15" fill="#090514" stroke="#a855f7" stroke-width="1.4" stroke-dasharray="4,2" stroke-dashoffset="{dash_offset}"/>
  <circle cx="32" cy="32" r="11" fill="url(#voidRift)" stroke="#d8b4fe" stroke-width="1.8"/>
  <ellipse cx="32" cy="32" rx="9.5" ry="3.5" fill="none" stroke="#f0abfc" stroke-width="1.2" transform="rotate({rot1:.1f} 32 32)"/>
  <ellipse cx="32" cy="32" rx="9.5" ry="3.5" fill="none" stroke="#e879f9" stroke-width="1.2" transform="rotate({rot2:.1f} 32 32)"/>
  <circle cx="32" cy="32" r="3.2" fill="#000000" stroke="#f5d0fe" stroke-width="0.9"/>
</svg>"""
        generate_anim_frame(svg, "spawner_void", f, out_dir, size)

def generate_path_connector_frames(out_dir: Path, size: tuple[int, int] = DEFAULT_SIZE):
    for f in range(FRAMES_COUNT):
        t = f / FRAMES_COUNT
        shift = t * 14.0
        chevrons = []
        for base_x in [-2, 12, 26, 40, 54]:
            cx = base_x + shift
            if 8 <= cx <= 56:
                op = min(1.0, min((cx - 8) / 6.0, (56 - cx) / 6.0))
                chevrons.append(
                    f'<path d="M {cx-4:.1f} 27 L {cx+2:.1f} 32 L {cx-4:.1f} 37" fill="none" stroke="#ecfccb" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" opacity="{op:.2f}"/>'
                )
                chevrons.append(
                    f'<circle cx="{cx:.1f}" cy="32" r="1.3" fill="#a3e635" opacity="{op*0.8:.2f}"/>'
                )

        ch_svg = "\n  ".join(chevrons)
        svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64" width="64" height="64">
  <defs>
    <linearGradient id="connGrad" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#14532d" />
      <stop offset="50%" stop-color="#22c55e" />
      <stop offset="100%" stop-color="#84cc16" />
    </linearGradient>
  </defs>
  <path d="M 4 24 L 60 24 L 60 40 L 4 40 Z" fill="#0f2918" stroke="#166534" stroke-width="1.5"/>
  <path d="M 4 27 L 60 27 L 60 37 L 4 37 Z" fill="#052010"/>
  <path d="M 4 30 L 60 30 L 60 34 L 4 34 Z" fill="url(#connGrad)"/>
  {ch_svg}
</svg>"""
        generate_anim_frame(svg, "path_connector", f, out_dir, size)

def generate_path_center_frames(out_dir: Path, size: tuple[int, int] = DEFAULT_SIZE):
    for f in range(FRAMES_COUNT):
        t = f / FRAMES_COUNT
        pulse_r = 4.2 + 0.8 * math.sin(2 * math.pi * t)
        orb_x = 32 + 7.5 * math.cos(2 * math.pi * t)
        orb_y = 32 + 7.5 * math.sin(2 * math.pi * t)
        orb2_x = 32 - 6.5 * math.cos(2 * math.pi * t)
        orb2_y = 32 - 6.5 * math.sin(2 * math.pi * t)

        svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64" width="64" height="64">
  <polygon points="45.86,24 45.86,40 32,48 18.14,40 18.14,24 32,16" fill="#14261d" stroke="#166534" stroke-width="1.5"/>
  <polygon points="41.53,26.5 41.53,37.5 32,43 22.47,37.5 22.47,26.5 32,21" fill="#052e16"/>
  <circle cx="32" cy="32" r="{pulse_r:.1f}" fill="#22c55e" stroke="#84cc16" stroke-width="1.2"/>
  <circle cx="30.8" cy="30.8" r="1.4" fill="#ecfccb"/>
  <circle cx="{orb_x:.1f}" cy="{orb_y:.1f}" r="1.3" fill="#a3e635" opacity="0.85"/>
  <circle cx="{orb2_x:.1f}" cy="{orb2_y:.1f}" r="1.0" fill="#bef264" opacity="0.75"/>
</svg>"""
        generate_anim_frame(svg, "path_seg_center", f, out_dir, size)

def generate_turret_frames(out_dir: Path, size: tuple[int, int] = DEFAULT_SIZE):
    for f in range(FRAMES_COUNT):
        t = f / FRAMES_COUNT
        pulse = 0.5 + 0.5 * math.sin(2 * math.pi * t)
        emitter_r = 2.5 + 0.8 * pulse
        core_r = 6.5 + 0.8 * pulse

        svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64" width="64" height="64">
  <defs>
    <radialGradient id="turretBody" cx="45%" cy="40%" r="55%">
      <stop offset="0%" stop-color="#94a3b8" />
      <stop offset="60%" stop-color="#475569" />
      <stop offset="100%" stop-color="#1e293b" />
    </radialGradient>
    <radialGradient id="turretCore" cx="40%" cy="40%" r="60%">
      <stop offset="0%" stop-color="#e0f2fe" />
      <stop offset="40%" stop-color="#38bdf8" />
      <stop offset="100%" stop-color="#0284c7" />
    </radialGradient>
  </defs>
  <rect x="23" y="4" width="6" height="28" rx="2" fill="#334155" stroke="#0f172a" stroke-width="1.5"/>
  <rect x="35" y="4" width="6" height="28" rx="2" fill="#334155" stroke="#0f172a" stroke-width="1.5"/>
  <circle cx="26" cy="5" r="{emitter_r:.1f}" fill="#38bdf8"/>
  <circle cx="26" cy="5" r="1.4" fill="#ffffff"/>
  <circle cx="38" cy="5" r="{emitter_r:.1f}" fill="#38bdf8"/>
  <circle cx="38" cy="5" r="1.4" fill="#ffffff"/>
  <circle cx="32" cy="32" r="19" fill="url(#turretBody)" stroke="#0f172a" stroke-width="2"/>
  <circle cx="32" cy="32" r="13" fill="#1e293b" stroke="#334155" stroke-width="1.5"/>
  <circle cx="32" cy="32" r="{core_r:.1f}" fill="url(#turretCore)" stroke="#bae6fd" stroke-width="1.5"/>
  <circle cx="30" cy="30" r="2.2" fill="#ffffff" opacity="0.9"/>
</svg>"""
        generate_anim_frame(svg, "tower_turret", f, out_dir, size)

def generate_artillery_frames(out_dir: Path, size: tuple[int, int] = DEFAULT_SIZE):
    for f in range(FRAMES_COUNT):
        t = f / FRAMES_COUNT
        pulse = 0.5 + 0.5 * math.sin(2 * math.pi * t)
        heat_r = 3.2 + 0.9 * pulse

        svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64" width="64" height="64">
  <defs>
    <radialGradient id="artilleryBase" cx="45%" cy="40%" r="55%">
      <stop offset="0%" stop-color="#78716c" />
      <stop offset="60%" stop-color="#44403c" />
      <stop offset="100%" stop-color="#1c1917" />
    </radialGradient>
  </defs>
  <circle cx="32" cy="32" r="21" fill="url(#artilleryBase)" stroke="#1c1917" stroke-width="2"/>
  <circle cx="32" cy="32" r="15" fill="#292524" stroke="#44403c" stroke-width="1.5"/>
  <rect x="23" y="4" width="18" height="30" rx="3" fill="#57534e" stroke="#1c1917" stroke-width="2"/>
  <rect x="20" y="14" width="3.5" height="18" rx="1" fill="#a8a29e"/>
  <rect x="40.5" y="14" width="3.5" height="18" rx="1" fill="#a8a29e"/>
  <circle cx="32" cy="10" r="6.5" fill="#0c0a09" stroke="#292524" stroke-width="1.5"/>
  <circle cx="32" cy="10" r="{heat_r:.1f}" fill="#f97316"/>
  <circle cx="32" cy="10" r="1.5" fill="#fef08a"/>
</svg>"""
        generate_anim_frame(svg, "tower_artillery", f, out_dir, size)

def generate_pylon_frames(out_dir: Path, size: tuple[int, int] = DEFAULT_SIZE):
    for f in range(FRAMES_COUNT):
        t = f / FRAMES_COUNT
        ring_r = 21 + 2.0 * math.sin(2 * math.pi * t)
        glow_op = 0.5 + 0.4 * math.sin(2 * math.pi * t)

        svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64" width="64" height="64">
  <defs>
    <radialGradient id="pylonCore" cx="45%" cy="40%" r="55%">
      <stop offset="0%" stop-color="#ffffff" />
      <stop offset="35%" stop-color="#93c5fd" />
      <stop offset="75%" stop-color="#2563eb" />
      <stop offset="100%" stop-color="#1e3a8a" />
    </radialGradient>
  </defs>
  <circle cx="32" cy="32" r="{ring_r:.1f}" fill="none" stroke="#38bdf8" stroke-width="2" opacity="{glow_op:.2f}"/>
  <circle cx="32" cy="32" r="22" fill="none" stroke="#334155" stroke-width="2.5"/>
  <circle cx="32" cy="32" r="14" fill="#0f172a" stroke="#1e293b" stroke-width="1.5"/>
  <polygon points="32,6 38,20 26,20" fill="#38bdf8" stroke="#bae6fd" stroke-width="1.2"/>
  <circle cx="32" cy="11" r="4.5" fill="#38bdf8" stroke="#0f172a" stroke-width="1.5"/>
  <circle cx="32" cy="11" r="1.8" fill="#ffffff"/>
  <circle cx="14" cy="42" r="4" fill="#38bdf8" stroke="#0f172a" stroke-width="1.5"/>
  <circle cx="14" cy="42" r="1.5" fill="#ffffff"/>
  <circle cx="50" cy="42" r="4" fill="#38bdf8" stroke="#0f172a" stroke-width="1.5"/>
  <circle cx="50" cy="42" r="1.5" fill="#ffffff"/>
  <polygon points="32,18 43,32 32,46 21,32" fill="url(#pylonCore)" stroke="#bae6fd" stroke-width="1.5"/>
  <line x1="32" y1="18" x2="32" y2="46" stroke="#ffffff" stroke-width="1" opacity="0.8"/>
  <line x1="21" y1="32" x2="43" y2="32" stroke="#ffffff" stroke-width="1" opacity="0.8"/>
  <circle cx="32" cy="32" r="3.2" fill="#ffffff"/>
</svg>"""
        generate_anim_frame(svg, "tower_pylon", f, out_dir, size)

def generate_core_frames(out_dir: Path, size: tuple[int, int] = DEFAULT_SIZE):
    for f in range(FRAMES_COUNT):
        t = f / FRAMES_COUNT
        nucleus_r = 10.5 + 1.8 * math.sin(2 * math.pi * t)
        shield_r = 15.5 + 1.2 * math.cos(2 * math.pi * t)
        shield_op = 0.45 + 0.35 * math.sin(2 * math.pi * t)
        nodule1_x = 32 + 4.5 * math.cos(2 * math.pi * t)
        nodule1_y = 32 + 4.5 * math.sin(2 * math.pi * t)
        nodule2_x = 32 + 3.5 * math.cos(2 * math.pi * t + 2.1)
        nodule2_y = 32 + 3.5 * math.sin(2 * math.pi * t + 2.1)
        nodule3_x = 32 + 4.0 * math.cos(2 * math.pi * t + 4.2)
        nodule3_y = 32 + 4.0 * math.sin(2 * math.pi * t + 4.2)
        border_glow = 1.6 + 0.6 * math.sin(2 * math.pi * t)

        svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64" width="64" height="64">
  <defs>
    <radialGradient id="nucleusGrad" cx="45%" cy="40%" r="55%">
      <stop offset="0%" stop-color="#ffffff" />
      <stop offset="25%" stop-color="#fde047" />
      <stop offset="60%" stop-color="#f97316" />
      <stop offset="100%" stop-color="#dc2626" />
    </radialGradient>
    <radialGradient id="containmentShield" cx="50%" cy="50%" r="50%">
      <stop offset="60%" stop-color="#38bdf8" stop-opacity="0" />
      <stop offset="85%" stop-color="#38bdf8" stop-opacity="{shield_op * 0.7:.2f}" />
      <stop offset="100%" stop-color="#bae6fd" stop-opacity="{shield_op:.2f}" />
    </radialGradient>
  </defs>
  <polygon points="50.19,21.5 50.19,42.5 32,53 13.81,42.5 13.81,21.5 32,11" fill="#1e1b2e" stroke="#60a5fa" stroke-width="{border_glow:.1f}"/>
  <circle cx="32" cy="32" r="{shield_r:.1f}" fill="url(#containmentShield)"/>
  <circle cx="32" cy="32" r="{nucleus_r:.1f}" fill="url(#nucleusGrad)" stroke="#fef08a" stroke-width="1.8"/>
  <circle cx="{nodule1_x:.1f}" cy="{nodule1_y:.1f}" r="2.5" fill="#ffffff" opacity="0.9"/>
  <circle cx="{nodule2_x:.1f}" cy="{nodule2_y:.1f}" r="2.0" fill="#fef08a" opacity="0.9"/>
  <circle cx="{nodule3_x:.1f}" cy="{nodule3_y:.1f}" r="1.6" fill="#fde047" opacity="0.85"/>
</svg>"""
        generate_anim_frame(svg, "core_nucleus", f, out_dir, size)

def generate_all_animations(out_dir: Path, size: tuple[int, int] = DEFAULT_SIZE):
    """Generates all 10-frame animation sequences."""
    print("Generating animation sequences...")
    generators = [
        ("core_nucleus", generate_core_frames),
        ("spawner_acid", generate_spawner_acid_frames),
        ("spawner_magma", generate_spawner_magma_frames),
        ("spawner_void", generate_spawner_void_frames),
        ("path_connector", generate_path_connector_frames),
        ("path_seg_center", generate_path_center_frames),
        ("tower_turret", generate_turret_frames),
        ("tower_artillery", generate_artillery_frames),
        ("tower_pylon", generate_pylon_frames),
    ]
    for name, gen_fn in generators:
        gen_fn(out_dir, size=size)
        print(f"  [OK] {name} (0..9)")

def generate_all(
    assets_dir: Path | str = "assets",
    output_dir: Path | str = "sprites",
    size: tuple[int, int] = DEFAULT_SIZE,
) -> int:
    """Generates both static and animated sprites into the structured sprites directory."""
    assets_root = Path(assets_dir)
    out_root = Path(output_dir)
    out_root.mkdir(parents=True, exist_ok=True)

    print(f"=== Generating All Assets into '{out_root.resolve()}' ===")
    convert_static_assets(assets_root, out_root, size=size)
    generate_all_animations(out_root, size=size)
    print("=== All Sprites and Animations Generated Successfully! ===")
    return 0

if __name__ == "__main__":
    sys.exit(generate_all())
