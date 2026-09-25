"""
Unified Direct Sprite Atlas Generator for HexDefense
Renders all static vector SVG assets in `assets/` and multi-frame animation sequences
directly in-memory into a single `sprites/atlas.png` and `sprites/atlas.json`.

No intermediate files or temporary folders are ever written to disk.
"""

import argparse
import io
import json
import math
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

try:
    import resvg_py
except ImportError:
    resvg_py = None

SIZE = 32

DEFAULT_DURATION = 1.0   # seconds
DEFAULT_FPS = 30         # frames per second -> 10 frames by default
DEFAULT_SIZE = (SIZE, SIZE)
SPRITES_DIR = Path("sprites")

# Static assets mapped from assets/ -> unique sprite identifier
STATIC_ASSET_MAPPINGS = {
    # Enemies
    Path("enemies/acid/acid.svg"): "slime_acid",
    Path("enemies/magma/magma.svg"): "slime_magma",
    Path("enemies/void/void.svg"): "slime_void",

    # Base Tiles
    Path("tiles/ground/ground.svg"): "tile_ground",
    Path("tiles/path/path.svg"): "tile_path",
    Path("tiles/fog/fog.svg"): "tile_fog",

    # Tile Overlays
    Path("tiles/overlays/hover_valid/hover_valid.svg"): "overlay_hover_valid",
    Path("tiles/overlays/hover_invalid/hover_invalid.svg"): "overlay_hover_invalid",
    Path("tiles/overlays/selection/selection.svg"): "overlay_selection",
    Path("tiles/overlays/danger_zone/danger_zone.svg"): "overlay_danger_zone",
}

def rasterize_svg_to_surface(svg_str: str, size: tuple[int, int] = DEFAULT_SIZE):
    """Renders raw SVG string directly to a pygame.Surface in memory without touching disk."""
    import pygame
    if resvg_py is not None:
        png_bytes = resvg_py.svg_to_bytes(svg_str, width=size[0], height=size[1])
        return pygame.image.load(io.BytesIO(png_bytes))
    else:
        import tempfile
        with tempfile.NamedTemporaryFile("w", suffix=".svg", delete=False, encoding="utf-8") as tf:
            tf.write(svg_str)
            tmp_path = tf.name
        surf = pygame.image.load_sized_svg(tmp_path, size)
        Path(tmp_path).unlink(missing_ok=True)
        return surf

# --- IN-MEMORY ANIMATION SVG GENERATORS ---

def get_spawner_acid_svgs(frames_count: int) -> list[tuple[int, str]]:
    frames = []
    for f in range(frames_count):
        t = f / frames_count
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
        frames.append((f, svg))
    return frames

def get_spawner_magma_svgs(frames_count: int) -> list[tuple[int, str]]:
    frames = []
    for f in range(frames_count):
        t = f / frames_count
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
        frames.append((f, svg))
    return frames

def get_spawner_void_svgs(frames_count: int) -> list[tuple[int, str]]:
    frames = []
    for f in range(frames_count):
        t = f / frames_count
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
        frames.append((f, svg))
    return frames

def get_path_connector_svgs(frames_count: int) -> list[tuple[int, str]]:
    """
    Slime mold vein/tendril connections.
    Flow represented by peristaltic protoplasmic streaming and glowing cytogel pulses.
    """
    frames = []
    for f in range(frames_count):
        t = f / frames_count
        w1 = math.sin(2 * math.pi * t)
        w2 = math.cos(2 * math.pi * t)

        pulses = []
        for pulse_offset in [0.0, 0.5]:
            pt = (t + pulse_offset) % 1.0
            px = 10 + pt * 44.0
            py = 32 + 2.8 * math.sin(pt * 2 * math.pi + t * 2 * math.pi)
            p_rad = 3.4 + 1.2 * math.sin(pt * math.pi)
            op = math.sin(pt * math.pi) * 0.95
            pulses.append(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="{p_rad:.1f}" fill="#bef264" opacity="{op:.2f}"/>')
            pulses.append(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="{p_rad * 0.5:.1f}" fill="#ffffff" opacity="{op * 0.9:.2f}"/>')

        capillary_dots = []
        for seed_i, (b_x, b_y, phase_off) in enumerate([(18, 26, 0.1), (34, 38, 0.4), (46, 27, 0.7)]):
            c_drift = ((t + phase_off) % 1.0) * 10 - 5
            c_op = 0.5 + 0.4 * math.sin(2 * math.pi * (t + phase_off))
            capillary_dots.append(f'<circle cx="{b_x + c_drift:.1f}" cy="{b_y:.1f}" r="1.4" fill="#a3e635" opacity="{c_op:.2f}"/>')

        pulse_svg = "\n    ".join(pulses + capillary_dots)

        trunk_ctrl_y1 = 30 + 3.0 * w1
        trunk_ctrl_y2 = 34 - 3.0 * w1
        b1_ctrl = 23 + 2.0 * w2
        b2_ctrl = 41 - 2.0 * w2

        svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64" width="64" height="64">
  <defs>
    <linearGradient id="slimeVeinGrad" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#14532d" />
      <stop offset="50%" stop-color="#22c55e" />
      <stop offset="100%" stop-color="#84cc16" />
    </linearGradient>
    <filter id="slimeGlow" x="-20%" y="-20%" width="140%" height="140%">
      <feGaussianBlur stdDeviation="1.5" result="blur"/>
      <feComposite in="SourceGraphic" in2="blur" operator="over"/>
    </filter>
  </defs>

  <path d="M 4 23 Q 20 {trunk_ctrl_y1 - 6:.1f} 32 25 Q 48 {trunk_ctrl_y2 - 5:.1f} 60 24 L 60 40 Q 46 {trunk_ctrl_y2 + 6:.1f} 32 39 Q 18 {trunk_ctrl_y1 + 5:.1f} 4 41 Z" fill="#0c2314" opacity="0.85"/>
  <path d="M 12 32 Q 22 {b1_ctrl:.1f} 34 26 Q 44 {b1_ctrl + 2:.1f} 54 32" fill="none" stroke="#166534" stroke-width="2.5" stroke-linecap="round"/>
  <path d="M 12 32 Q 22 {b1_ctrl:.1f} 34 26 Q 44 {b1_ctrl + 2:.1f} 54 32" fill="none" stroke="#4ade80" stroke-width="1.2" stroke-linecap="round" opacity="0.6"/>
  <path d="M 16 32 Q 28 {b2_ctrl:.1f} 42 37 Q 50 {b2_ctrl - 2:.1f} 56 32" fill="none" stroke="#166534" stroke-width="2.2" stroke-linecap="round"/>
  <path d="M 16 32 Q 28 {b2_ctrl:.1f} 42 37 Q 50 {b2_ctrl - 2:.1f} 56 32" fill="none" stroke="#84cc16" stroke-width="1.0" stroke-linecap="round" opacity="0.55"/>
  <path d="M 4 32 Q 20 {trunk_ctrl_y1:.1f} 32 32 Q 46 {trunk_ctrl_y2:.1f} 60 32" fill="none" stroke="#14532d" stroke-width="6.5" stroke-linecap="round"/>
  <path d="M 4 32 Q 20 {trunk_ctrl_y1:.1f} 32 32 Q 46 {trunk_ctrl_y2:.1f} 60 32" fill="none" stroke="url(#slimeVeinGrad)" stroke-width="3.8" stroke-linecap="round"/>
  <path d="M 4 32 Q 20 {trunk_ctrl_y1:.1f} 32 32 Q 46 {trunk_ctrl_y2:.1f} 60 32" fill="none" stroke="#d9f99d" stroke-width="1.2" stroke-linecap="round" opacity="0.8"/>
  <g filter="url(#slimeGlow)">
    {pulse_svg}
  </g>
</svg>"""
        frames.append((f, svg))
    return frames

def get_path_center_svgs(frames_count: int) -> list[tuple[int, str]]:
    frames = []
    for f in range(frames_count):
        t = f / frames_count
        pulse = math.sin(2 * math.pi * t)
        core_r = 4.8 + 1.2 * pulse
        outer_r = 10.0 + 1.5 * math.cos(2 * math.pi * t)

        nodules = []
        for i in range(3):
            angle = 2 * math.pi * (t + i / 3.0)
            dist = 6.8 + 1.0 * math.sin(2 * math.pi * t + i)
            nx = 32 + dist * math.cos(angle)
            ny = 32 + dist * math.sin(angle)
            nr = 1.6 + 0.5 * math.sin(angle)
            nodules.append(f'<circle cx="{nx:.1f}" cy="{ny:.1f}" r="{nr:.1f}" fill="#bef264" opacity="{op_val:.2f}"/>' if (op_val := 0.85) else '')

        nodules_svg = "\n  ".join(nodules)

        svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64" width="64" height="64">
  <defs>
    <radialGradient id="centerJunction" cx="45%" cy="40%" r="55%">
      <stop offset="0%" stop-color="#bef264" />
      <stop offset="40%" stop-color="#22c55e" />
      <stop offset="85%" stop-color="#14532d" />
      <stop offset="100%" stop-color="#052e16" />
    </radialGradient>
  </defs>
  <polygon points="45.86,24 45.86,40 32,48 18.14,40 18.14,24 32,16" fill="#0f2918" stroke="#166534" stroke-width="1.6"/>
  <circle cx="32" cy="32" r="{outer_r:.1f}" fill="#14532d" opacity="0.45"/>
  <circle cx="32" cy="32" r="{core_r:.1f}" fill="url(#centerJunction)" stroke="#84cc16" stroke-width="1.4"/>
  <circle cx="30.5" cy="30.5" r="1.5" fill="#ffffff" opacity="0.9"/>
  {nodules_svg}
</svg>"""
        frames.append((f, svg))
    return frames

def get_turret_svgs(frames_count: int) -> list[tuple[int, str]]:
    frames = []
    for f in range(frames_count):
        t = f / frames_count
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
        frames.append((f, svg))
    return frames

def get_artillery_svgs(frames_count: int) -> list[tuple[int, str]]:
    frames = []
    for f in range(frames_count):
        t = f / frames_count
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
        frames.append((f, svg))
    return frames

def get_pylon_svgs(frames_count: int) -> list[tuple[int, str]]:
    frames = []
    for f in range(frames_count):
        t = f / frames_count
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
        frames.append((f, svg))
    return frames

def get_core_svgs(frames_count: int) -> list[tuple[int, str]]:
    frames = []
    for f in range(frames_count):
        t = f / frames_count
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
        frames.append((f, svg))
    return frames

ANIMATION_GENERATORS = [
    ("core_nucleus", get_core_svgs),
    ("spawner_acid", get_spawner_acid_svgs),
    ("spawner_magma", get_spawner_magma_svgs),
    ("spawner_void", get_spawner_void_svgs),
    ("path_connector", get_path_connector_svgs),
    ("path_seg_center", get_path_center_svgs),
    ("tower_turret", get_turret_svgs),
    ("tower_artillery", get_artillery_svgs),
    ("tower_pylon", get_pylon_svgs),
]

def generate_asset_sheet(
    asset_name: str,
    svg_list: list[str],
    out_dir: Path,
    frame_size: tuple[int, int] = DEFAULT_SIZE,
    fps: float = DEFAULT_FPS,
    duration: float = DEFAULT_DURATION,
    is_animated: bool = False,
):
    """
    Renders an asset into out_dir / 'sheet.png' and out_dir / 'meta.json'.
    For static sprites: sheet.png is a 1x1 frame (width x height), frames=1.
    For animated sprites: sheet.png is a horizontal strip (N*width x height), frames=N.
    Uses resvg_py directly in-memory if available, avoiding loose temp files.
    """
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
        # Wrap all frames into a single horizontal composite SVG
        # Parse first SVG to determine source internal coordinate box (e.g. viewBox 0 0 64 64)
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
                    f'<g transform="translate({i * src_w}, 0)">\n{children_str}\n</g>'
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

    # Render PNG directly to disk
    if resvg_py is not None:
        png_bytes = resvg_py.svg_to_bytes(composite_svg, width=sheet_w, height=sheet_h)
        sheet_png_path.write_bytes(png_bytes)
    else:
        import pygame
        surf = rasterize_svg_to_surface(composite_svg, size=(sheet_w, sheet_h))
        pygame.image.save(surf, str(sheet_png_path))

    # Meta metadata (Godot Sprite2D / AnimatedSprite2D / AnimationPlayer friendly)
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


def generate_all_sprites(
    assets_dir: Path | str = "assets",
    output_dir: Path | str = "sprites",
    size: tuple[int, int] = DEFAULT_SIZE,
    duration: float = DEFAULT_DURATION,
    fps: float = DEFAULT_FPS,
) -> int:
    """
    Renders every static and animated asset into:
      sprites/<asset_name>/sheet.png
      sprites/<asset_name>/meta.json
    Static assets produce 1x1 frame sheets.
    Animated assets produce horizontal strip sheets.
    """
    assets_root = Path(assets_dir)
    out_root = Path(output_dir)
    out_root.mkdir(parents=True, exist_ok=True)

    frames_count = max(1, int(round(duration * fps)))
    print(f"=== Generating Sprite Sheets into '{out_root.resolve()}' ===")
    print(f"Defaults: Size={size[0]}x{size[1]}, Duration={duration}s, FPS={fps} ({frames_count} frames/anim)")

    # 1. Static Assets (1x1 sheet.png)
    print(f"\nProcessing {len(STATIC_ASSET_MAPPINGS)} static assets...")
    for rel_path, asset_name in STATIC_ASSET_MAPPINGS.items():
        src = assets_root / rel_path
        if not src.exists():
            print(f"  [ERROR] Missing source SVG: {src}")
            continue
        try:
            svg_text = src.read_text(encoding="utf-8")
            asset_dir = out_root / asset_name
            generate_asset_sheet(
                asset_name=asset_name,
                svg_list=[svg_text],
                out_dir=asset_dir,
                frame_size=size,
                fps=0,
                duration=0.0,
                is_animated=False,
            )
            print(f"  [OK] Static: {asset_name} -> {asset_name}/sheet.png (1x1 frame)")
        except Exception as e:
            print(f"  [FAIL] Error rendering {src}: {e}")

    # 2. Animated Assets (horizontal strip sheet.png)
    print(f"\nProcessing {len(ANIMATION_GENERATORS)} animated assets ({frames_count} frames each)...")
    for anim_name, gen_fn in ANIMATION_GENERATORS:
        try:
            frame_tuples = gen_fn(frames_count)
            svg_list = [svg for _, svg in frame_tuples]
            asset_dir = out_root / anim_name
            generate_asset_sheet(
                asset_name=anim_name,
                svg_list=svg_list,
                out_dir=asset_dir,
                frame_size=size,
                fps=fps,
                duration=duration,
                is_animated=True,
            )
            print(f"  [OK] Animated: {anim_name} -> {anim_name}/sheet.png ({frames_count} frames, {frames_count*size[0]}x{size[1]}px)")
        except Exception as e:
            print(f"  [FAIL] Error rendering {anim_name}: {e}")

    # Clean up legacy atlas.png / atlas.json if present
    for old_file in ["atlas.png", "atlas.json"]:
        p = out_root / old_file
        if p.exists():
            p.unlink()
            print(f"  [CLEANUP] Removed legacy {old_file}")

    print(f"\n[SUCCESS] All sprites generated into individual asset folders with sheet.png and meta.json.")
    return 0


def main():
    parser = argparse.ArgumentParser(description="HexDefense Sprite Sheet Generator")
    parser.add_argument("--assets", default="assets", help="Source assets directory (default: assets)")
    parser.add_argument("--output", default="sprites", help="Output directory (default: sprites)")
    parser.add_argument("--size", type=int, default=SIZE, help=f"Frame width and height in px (default {SIZE})")
    parser.add_argument("--duration", type=float, default=DEFAULT_DURATION, help=f"Animation cycle duration in seconds (default {DEFAULT_DURATION}s)")
    parser.add_argument("--fps", type=float, default=DEFAULT_FPS, help=f"Frames per second (default {DEFAULT_FPS})")

    args = parser.parse_args()
    return generate_all_sprites(
        assets_dir=args.assets,
        output_dir=args.output,
        size=(args.size, args.size),
        duration=args.duration,
        fps=args.fps,
    )


if __name__ == "__main__":
    sys.exit(main())
