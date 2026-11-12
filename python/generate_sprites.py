"""
In-Memory Sprite & Animation Generator for HexDefense
Loads valid, visually previewable SVG templates from `assets/templates/`,
modifies their attributes over time t in [0, 1) using XML ElementTree,
and rasterizes them directly in memory into Pygame Surfaces / raw pixel buffers with metadata.

No files are exported or written to disk by this module.
For disk export, see `export_sprites.py`.
"""

import io
import math
import copy
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Callable, Dict, List, Tuple, Any

import resvg_py

TEMPLATES_DIR = Path(__file__).resolve().parent / "assets" / "templates"
DEFAULT_SIZE = (32, 32)
DEFAULT_FPS = 10.0
DEFAULT_DURATION = 2.0

# Relative asset resolution mapping: full hex objects (32x32) vs small minions (12-16px)
ASSET_SIZES: Dict[str, Tuple[int, int]] = {
    # Full Hex Grid Tiles & Overlays (32x32 pixel size)
    "tile_ground": (32, 32),
    "tile_path": (32, 32),
    "tile_fog": (32, 32),
    "overlay_hover_valid": (32, 32),
    "overlay_hover_invalid": (32, 32),
    "overlay_selection": (32, 32),

    # Core & Spawners
    "core_nucleus": (32, 32),
    "tile_spore": (32, 32),
    "spawner_core": (32, 32),
    "spawner_acid": (32, 32),
    "spawner_magma": (32, 32),
    "spawner_void": (32, 32),
    "spawner_crystal": (32, 32),
    "spawner_spore": (32, 32),

    # Path Connectors & Hubs
    "path_connector": (32, 32),
    "path_seg_center": (32, 32),

    # Defense Foundations and Rotating Turrets (Idle and Attack variants)
    "tower_turret_base": (32, 32),
    "tower_artillery_base": (32, 32),
    "tower_pylon_base": (32, 32),
    "tower_turret_idle": (32, 32),
    "tower_turret_attack": (32, 32),
    "tower_artillery_idle": (32, 32),
    "tower_artillery_attack": (32, 32),
    "tower_pylon_idle": (32, 32),
    "tower_pylon_attack": (32, 32),

    # Modular Defense Component Parts (Standardized 64x64 Sockets)
    "part_foundation_standard": (32, 32),
    "part_foundation_reinforced": (32, 32),
    "part_chassis_turret": (32, 32),
    "part_chassis_artillery": (32, 32),
    "part_chassis_pylon": (32, 32),
    "part_barrel_single": (32, 32),
    "part_barrel_twin": (32, 32),
    "part_barrel_gatling": (32, 32),
    "part_barrel_mortar": (32, 32),
    "part_barrel_prism": (32, 32),
    "part_barrel_rail": (32, 32),
    "part_core_amber": (32, 32),
    "part_core_cyan": (32, 32),
    "part_core_emerald": (32, 32),
    "part_core_violet": (32, 32),
    "part_aux_cryo_fins": (32, 32),
    "part_aux_toxic_vials": (32, 32),
    "part_aux_ammo_drum": (32, 32),
    "part_aux_capacitor": (32, 32),



    # Slime Enemies (Walk, Spawn, and Pop variants)
    "slime_acid": (32, 32),
    "slime_acid_spawn": (32, 32),
    "slime_acid_pop": (32, 32),
    "slime_magma": (32, 32),
    "slime_magma_spawn": (32, 32),
    "slime_magma_pop": (32, 32),
    "slime_void": (32, 32),
    "slime_void_spawn": (32, 32),
    "slime_void_pop": (32, 32),
    "slime_crystal": (32, 32),
    "slime_crystal_spawn": (32, 32),
    "slime_crystal_pop": (32, 32),
    "slime_spore": (32, 32),
    "slime_spore_spawn": (32, 32),
    "slime_spore_pop": (32, 32),
    "slime_pop": (32, 32),
    "explosion": (32, 32),
    "projectile_bullet": (16, 16),
    "projectile_shell": (16, 16),
    "projectile_laser": (16, 16),
    "shadow_ellipse": (16, 16),
}

ASSET_DURATIONS: Dict[str, float] = {
    "slime_acid_spawn": 1.0,
    "slime_magma_spawn": 1.0,
    "slime_void_spawn": 1.0,
    "slime_acid_pop": 1.0,
    "slime_magma_pop": 1.0,
    "slime_void_pop": 1.0,
    "slime_pop": 1.0,
    "explosion": 0.8,
}




def rasterize_svg_to_bytes(svg_str: str, size: Tuple[int, int] = DEFAULT_SIZE) -> bytes:
    """Renders raw SVG string directly to PNG bytes in memory using resvg."""
    return resvg_py.svg_to_bytes(svg_str, width=size[0], height=size[1])


# --- SVG TEMPLATE EVALUATORS USING XML ELEMENTTREE ---

def eval_spawner_acid(t: float, root: ET.Element) -> str:
    dash_offset = int(t * 12)
    b1_y = 32 - 4 * math.sin(2 * math.pi * t)
    b1_r = 2.5 + 1.2 * math.sin(2 * math.pi * t)
    b2_x = 36 + 3 * math.cos(2 * math.pi * (t + 0.33))
    b2_y = 33 + 3 * math.sin(2 * math.pi * (t + 0.33))
    b3_r = 1.8 + 0.8 * math.sin(2 * math.pi * (t + 0.66))

    ring = root.find(".//*[@id='ring']")
    if ring is not None:
        ring.attrib["stroke-dashoffset"] = str(dash_offset)

    b1 = root.find(".//*[@id='bubble1']")
    if b1 is not None:
        b1.attrib["cy"] = f"{b1_y:.1f}"
        b1.attrib["r"] = f"{b1_r:.1f}"

    b1_sub = root.find(".//*[@id='bubble1_sub']")
    if b1_sub is not None:
        b1_sub.attrib["cy"] = f"{b1_y - 1:.1f}"

    b2 = root.find(".//*[@id='bubble2']")
    if b2 is not None:
        b2.attrib["cx"] = f"{b2_x:.1f}"
        b2.attrib["cy"] = f"{b2_y:.1f}"

    b3 = root.find(".//*[@id='bubble3']")
    if b3 is not None:
        b3.attrib["r"] = f"{b3_r:.1f}"

    return ET.tostring(root, encoding="unicode")


def eval_spawner_magma(t: float, root: ET.Element) -> str:
    dash_offset = int(t * 15)
    pulse = 1.0 + 0.15 * math.sin(2 * math.pi * t)
    core_r = 10.5 + 1.2 * math.sin(2 * math.pi * t)
    glow_c = int(240 + 15 * math.sin(2 * math.pi * t))

    ring = root.find(".//*[@id='ring']")
    if ring is not None:
        ring.attrib["stroke-dashoffset"] = str(dash_offset)

    core = root.find(".//*[@id='core']")
    if core is not None:
        core.attrib["r"] = f"{core_r:.1f}"

    crust1 = root.find(".//*[@id='crust1']")
    if crust1 is not None:
        crust1.attrib["transform"] = f"rotate({t*10:.1f} 32 32)"

    crust2 = root.find(".//*[@id='crust2']")
    if crust2 is not None:
        crust2.attrib["transform"] = f"rotate({-t*10:.1f} 32 32)"

    center_pulse = root.find(".//*[@id='center_pulse']")
    if center_pulse is not None:
        center_pulse.attrib["r"] = f"{2.8*pulse:.1f}"

    glow_dot = root.find(".//*[@id='glow_dot']")
    if glow_dot is not None:
        glow_dot.attrib["fill"] = f"rgb({glow_c}, 224, 71)"

    return ET.tostring(root, encoding="unicode")


def eval_spawner_void(t: float, root: ET.Element) -> str:
    rot1 = -30 + 360 * t
    rot2 = 45 - 360 * t
    dash_offset = int(t * 14)

    ring = root.find(".//*[@id='ring']")
    if ring is not None:
        ring.attrib["stroke-dashoffset"] = str(dash_offset)

    tendril1 = root.find(".//*[@id='tendril1']")
    if tendril1 is not None:
        tendril1.attrib["transform"] = f"rotate({rot1:.1f} 32 32)"

    tendril2 = root.find(".//*[@id='tendril2']")
    if tendril2 is not None:
        tendril2.attrib["transform"] = f"rotate({rot2:.1f} 32 32)"

    return ET.tostring(root, encoding="unicode")


def eval_spawner_crystal(t: float, root: ET.Element) -> str:
    dash_offset = int(t * 16)
    glow_pulse = 3.0 + 1.2 * math.sin(2 * math.pi * t)
    ring = root.find(".//*[@id='ring']")
    if ring is not None:
        ring.attrib["stroke-dashoffset"] = str(dash_offset)
    glow = root.find(".//*[@id='glow']")
    if glow is not None:
        glow.attrib["r"] = f"{glow_pulse:.1f}"
    return ET.tostring(root, encoding="unicode")


def eval_spawner_spore(t: float, root: ET.Element) -> str:
    dash_offset = int(t * 12)
    ring = root.find(".//*[@id='ring']")
    if ring is not None:
        ring.attrib["stroke-dashoffset"] = str(dash_offset)
    p1 = root.find(".//*[@id='pod1']")
    if p1 is not None:
        p1.attrib["r"] = f"{3.0 + 0.8 * math.sin(2 * math.pi * t):.1f}"
    p2 = root.find(".//*[@id='pod2']")
    if p2 is not None:
        p2.attrib["r"] = f"{2.8 + 0.7 * math.sin(2 * math.pi * (t + 0.33)):.1f}"
    p3 = root.find(".//*[@id='pod3']")
    if p3 is not None:
        p3.attrib["r"] = f"{3.0 + 0.8 * math.sin(2 * math.pi * (t + 0.66)):.1f}"
    return ET.tostring(root, encoding="unicode")


def eval_spawner_core(t: float, root: ET.Element) -> str:
    dash_offset = int(t * 18)
    core_pulse = 11.5 + 1.6 * math.sin(2 * math.pi * t)
    eye_pulse = 4.2 + 0.8 * math.sin(2 * math.pi * 2.0 * t)
    rot1 = t * 360.0
    rot2 = 60.0 - t * 360.0
    rot3 = 120.0 + t * 180.0

    border_glow = 2.0 + 0.8 * math.sin(2 * math.pi * t)
    base_hex = root.find(".//*[@id='base_hex']")
    if base_hex is not None:
        base_hex.attrib["stroke-width"] = f"{border_glow:.1f}"

    ring = root.find(".//*[@id='ring']")
    if ring is not None:
        ring.attrib["stroke-dashoffset"] = str(dash_offset)

    core = root.find(".//*[@id='core']")
    if core is not None:
        core.attrib["r"] = f"{core_pulse:.1f}"

    tendril1 = root.find(".//*[@id='tendril1']")
    if tendril1 is not None:
        tendril1.attrib["transform"] = f"rotate({rot1:.1f} 32 32)"

    tendril2 = root.find(".//*[@id='tendril2']")
    if tendril2 is not None:
        tendril2.attrib["transform"] = f"rotate({rot2:.1f} 32 32)"

    tendril3 = root.find(".//*[@id='tendril3']")
    if tendril3 is not None:
        tendril3.attrib["transform"] = f"rotate({rot3:.1f} 32 32)"

    eye = root.find(".//*[@id='eye']")
    if eye is not None:
        eye.attrib["r"] = f"{eye_pulse:.1f}"

    pupil = root.find(".//*[@id='pupil']")
    if pupil is not None:
        pupil_x = 32 + 1.2 * math.cos(2 * math.pi * t)
        pupil_y = 32 + 1.2 * math.sin(2 * math.pi * t)
        pupil.attrib["cx"] = f"{pupil_x:.1f}"
        pupil.attrib["cy"] = f"{pupil_y:.1f}"

    return ET.tostring(root, encoding="unicode")


def eval_tile_spore(t: float, root: ET.Element) -> str:
    pod_r = 10.8 + 1.6 * math.sin(2 * math.pi * t)
    aura_r = 15.5 + 1.4 * math.cos(2 * math.pi * t)
    aura_op = 0.55 + 0.35 * math.sin(2 * math.pi * t)
    nodule1_x = 32 + 4.5 * math.cos(2 * math.pi * t)
    nodule1_y = 32 + 4.5 * math.sin(2 * math.pi * t)
    nodule2_x = 32 + 3.8 * math.cos(2 * math.pi * t + 2.1)
    nodule2_y = 32 + 3.8 * math.sin(2 * math.pi * t + 2.1)
    nodule3_x = 32 + 4.2 * math.cos(2 * math.pi * t + 4.2)
    nodule3_y = 32 + 4.2 * math.sin(2 * math.pi * t + 4.2)
    border_glow = 1.6 + 0.6 * math.sin(2 * math.pi * t)

    base_hex = root.find(".//*[@id='base_hex']")
    if base_hex is not None:
        base_hex.attrib["stroke-width"] = f"{border_glow:.1f}"

    aura = root.find(".//*[@id='aura']")
    if aura is not None:
        aura.attrib["r"] = f"{aura_r:.1f}"

    pod = root.find(".//*[@id='pod']")
    if pod is not None:
        pod.attrib["r"] = f"{pod_r:.1f}"

    aura_mid = root.find(".//*[@id='aura_mid']")
    if aura_mid is not None:
        aura_mid.attrib["stop-opacity"] = f"{aura_op * 0.6:.2f}"

    aura_outer = root.find(".//*[@id='aura_outer']")
    if aura_outer is not None:
        aura_outer.attrib["stop-opacity"] = f"{aura_op:.2f}"

    n1 = root.find(".//*[@id='nodule1']")
    if n1 is not None:
        n1.attrib["cx"] = f"{nodule1_x:.1f}"
        n1.attrib["cy"] = f"{nodule1_y:.1f}"

    n2 = root.find(".//*[@id='nodule2']")
    if n2 is not None:
        n2.attrib["cx"] = f"{nodule2_x:.1f}"
        n2.attrib["cy"] = f"{nodule2_y:.1f}"

    n3 = root.find(".//*[@id='nodule3']")
    if n3 is not None:
        n3.attrib["cx"] = f"{nodule3_x:.1f}"
        n3.attrib["cy"] = f"{nodule3_y:.1f}"

    return ET.tostring(root, encoding="unicode")


def eval_core_nucleus(t: float, root: ET.Element) -> str:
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

    base_hex = root.find(".//*[@id='base_hex']")
    if base_hex is not None:
        base_hex.attrib["stroke-width"] = f"{border_glow:.1f}"

    shield = root.find(".//*[@id='shield']")
    if shield is not None:
        shield.attrib["r"] = f"{shield_r:.1f}"

    nucleus = root.find(".//*[@id='nucleus']")
    if nucleus is not None:
        nucleus.attrib["r"] = f"{nucleus_r:.1f}"

    shield_mid = root.find(".//*[@id='shield_mid']")
    if shield_mid is not None:
        shield_mid.attrib["stop-opacity"] = f"{shield_op * 0.7:.2f}"

    shield_outer = root.find(".//*[@id='shield_outer']")
    if shield_outer is not None:
        shield_outer.attrib["stop-opacity"] = f"{shield_op:.2f}"

    n1 = root.find(".//*[@id='nodule1']")
    if n1 is not None:
        n1.attrib["cx"] = f"{nodule1_x:.1f}"
        n1.attrib["cy"] = f"{nodule1_y:.1f}"

    n2 = root.find(".//*[@id='nodule2']")
    if n2 is not None:
        n2.attrib["cx"] = f"{nodule2_x:.1f}"
        n2.attrib["cy"] = f"{nodule2_y:.1f}"

    n3 = root.find(".//*[@id='nodule3']")
    if n3 is not None:
        n3.attrib["cx"] = f"{nodule3_x:.1f}"
        n3.attrib["cy"] = f"{nodule3_y:.1f}"

    return ET.tostring(root, encoding="unicode")


# --- TOWER TURRET (IDLE & ATTACK) ---

def eval_tower_turret_idle(t: float, root: ET.Element) -> str:
    # Turret Idle: resting barrels, gentle ambient optical sensor breathing (2s period)
    pulse = 0.5 + 0.5 * math.sin(2 * math.pi * t)
    core = root.find(".//*[@id='core']")
    if core is not None:
        core.attrib["r"] = f"{4.8 + 0.5 * pulse:.1f}"
    return ET.tostring(root, encoding="unicode")

def eval_tower_turret_attack(t: float, root: ET.Element) -> str:
    # Turret Attack: 2 attacks per second over 2.0s duration = 4 attacks total (0.5s per attack)
    # Alternating Left and Right barrels across the 2.0s animation
    # L1: t=0.0 (0s), R1: t=0.25 (0.5s), L2: t=0.5 (1.0s), R2: t=0.75 (1.5s)
    
    # Left barrel fires at sub-phase 0.0 and 0.5 (period = 0.5)
    t_left = (t * 2.0) % 1.0 # cycles twice over the 2s duration
    recoil_left = 3.5 * max(0.0, 1.0 - (t_left / 0.45)) if t_left < 0.45 else 0.0
    flash_left = max(0.0, 1.0 - (t_left / 0.25)) if t_left < 0.25 else 0.0

    # Right barrel fires at sub-phase 0.25 and 0.75 (offset by 0.25)
    t_right = ((t + 0.25) * 2.0) % 1.0
    recoil_right = 3.5 * max(0.0, 1.0 - (t_right / 0.45)) if t_right < 0.45 else 0.0
    flash_right = max(0.0, 1.0 - (t_right / 0.25)) if t_right < 0.25 else 0.0

    bl = root.find(".//*[@id='barrel_left']")
    br = root.find(".//*[@id='barrel_right']")
    if bl is not None:
        bl.attrib["transform"] = f"translate(0, {recoil_left:.1f})"
    if br is not None:
        br.attrib["transform"] = f"translate(0, {recoil_right:.1f})"

    fl = root.find(".//*[@id='flash_left']")
    fr = root.find(".//*[@id='flash_right']")
    if fl is not None:
        fl.attrib["opacity"] = f"{flash_left:.2f}"
    if fr is not None:
        fr.attrib["opacity"] = f"{flash_right:.2f}"

    core = root.find(".//*[@id='core']")
    if core is not None:
        pulse = 0.5 + 0.5 * math.sin(8 * math.pi * t)
        core.attrib["r"] = f"{4.8 + 1.0 * pulse:.1f}"

    return ET.tostring(root, encoding="unicode")

eval_tower_turret = eval_tower_turret_attack


# --- TOWER ARTILLERY (IDLE & ATTACK) ---

def eval_tower_artillery_idle(t: float, root: ET.Element) -> str:
    # Artillery Idle: resting cannon, cooling heat core
    hc = root.find(".//*[@id='heat_core']")
    if hc is not None:
        pulse = 0.5 + 0.5 * math.sin(2 * math.pi * t)
        hc.attrib["r"] = f"{2.6 + 0.4 * pulse:.1f}"
    return ET.tostring(root, encoding="unicode")

def eval_tower_artillery_attack(t: float, root: ET.Element) -> str:
    # Artillery Attack: 0.5 attack per second = 1 massive shot over the full 2.0s duration
    # Recoil kick at t=0, slow heavy pneumatic recovery t=0.05..0.70 (1.4s), settled t=0.70..1.0 (0.6s)
    recoil_max = 5.8
    if t < 0.06:
        recoil_y = recoil_max
        burst_op = 1.0
        spike_op = 1.0
        burst_rx = 12.0
    elif t < 0.70:
        progress = (t - 0.06) / 0.64
        recoil_y = recoil_max * ((1.0 - progress) ** 2.2)
        burst_op = max(0.0, 1.0 - (t / 0.16))
        spike_op = max(0.0, 1.0 - (t / 0.12))
        burst_rx = max(0.0, 12.0 * (1.0 - t / 0.20))
    else:
        recoil_y = 0.0
        burst_op = 0.0
        spike_op = 0.0
        burst_rx = 0.0

    ca = root.find(".//*[@id='cannon_assembly']")
    if ca is not None:
        ca.attrib["transform"] = f"translate(0, {recoil_y:.1f})"

    mb = root.find(".//*[@id='muzzle_burst']")
    if mb is not None:
        mb.attrib["opacity"] = f"{burst_op:.2f}"
        if burst_rx > 0:
            mb.attrib["rx"] = f"{burst_rx:.1f}"

    ms = root.find(".//*[@id='muzzle_spikes']")
    if ms is not None:
        ms.attrib["opacity"] = f"{spike_op:.2f}"

    hc = root.find(".//*[@id='heat_core']")
    if hc is not None:
        heat_val = max(0.0, 1.0 - (t / 0.65))
        hc.attrib["r"] = f"{2.6 + 1.8 * heat_val:.1f}"

    return ET.tostring(root, encoding="unicode")

eval_tower_artillery = eval_tower_artillery_attack


# --- TOWER PYLON (IDLE & ATTACK) ---

def eval_tower_pylon_idle(t: float, root: ET.Element) -> str:
    # Pylon Idle: low calm glow hum, beam hidden
    pulse = 0.5 + 0.5 * math.sin(2 * math.pi * t)
    bg = root.find(".//*[@id='laser_beam_group']")
    if bg is not None:
        bg.attrib["opacity"] = "0.0"
    lt = root.find(".//*[@id='lens_tip']")
    if lt is not None:
        lt.attrib["r"] = f"{2.8 + 0.4 * pulse:.1f}"
    return ET.tostring(root, encoding="unicode")

def eval_tower_pylon_attack(t: float, root: ET.Element) -> str:
    # Pylon Attack: 1 attack per second over 2.0s duration = 2 laser discharge pulses (at t=0.0 and t=0.5)
    # The laser discharge starts immediately on frame 0 (sub_t=0.0) aligned with the attack trigger:
    # - sub_t in [0.0..0.25]: peak laser discharge, beam spike, and aperture bloom (frames 0..2)
    # - sub_t in [0.25..1.0]: beam cutoff, capacitor recharge & cooling (frames 3..9)
    sub_t = (t * 2.0) % 1.0

    if sub_t < 0.25:
        # Firing phase: starts at maximum intensity at sub_t=0.0 and decays smoothly
        beam_prog = sub_t / 0.25
        flare_op = max(0.0, 1.0 - beam_prog ** 1.8)
        beam_op = max(0.0, 1.0 - beam_prog ** 1.4)
        tip_r = 2.8 + 2.2 * flare_op
        core_r = 1.3 + 1.2 * flare_op
        crystal_r = 2.5 + 2.0 * flare_op
    else:
        # Recharge / cooling phase
        recharge_prog = (sub_t - 0.25) / 0.75
        beam_op = 0.0
        flare_op = 0.0
        # Gentle recharge capacitor pulse building up towards the next shot
        charge_pulse = 0.5 + 0.5 * math.sin(math.pi * recharge_prog)
        tip_r = 2.8 + 0.4 * charge_pulse
        core_r = 1.3 + 0.3 * charge_pulse
        crystal_r = 2.5 + 0.8 * charge_pulse

    bg = root.find(".//*[@id='laser_beam_group']")
    if bg is not None:
        bg.attrib["opacity"] = f"{beam_op:.2f}"

    lt = root.find(".//*[@id='lens_tip']")
    if lt is not None:
        lt.attrib["r"] = f"{tip_r:.1f}"

    lc = root.find(".//*[@id='lens_core']")
    if lc is not None:
        lc.attrib["r"] = f"{core_r:.1f}"

    cg = root.find(".//*[@id='crystal_glow']")
    if cg is not None:
        cg.attrib["r"] = f"{crystal_r:.1f}"

    return ET.tostring(root, encoding="unicode")

eval_tower_pylon = eval_tower_pylon_attack


# ==============================================================================
# MODULAR DEFENSE COMPONENT PARTS (STANDARDIZED 64x64 SOCKET SYSTEM)
# XML ElementTree mutators reading templates from python/assets/templates/
# ==============================================================================

# --- 1. Foundations ---

def eval_part_foundation_standard(t: float, root: ET.Element) -> str:
    """Standard hexagonal foundation (static frame)."""
    return ET.tostring(root, encoding="unicode")

def eval_part_foundation_reinforced(t: float, root: ET.Element) -> str:
    """Heavy reinforced foundation with pulsing conduit ring."""
    pulse = 0.5 + 0.5 * math.sin(2 * math.pi * t)
    ring = root.find(".//*[@id='conduit_ring']")
    if ring is not None:
        ring.attrib["opacity"] = f"{0.5 + 0.5 * pulse:.2f}"
    return ET.tostring(root, encoding="unicode")


# --- 2. Chassis ---

def eval_part_chassis_turret(t: float, root: ET.Element) -> str:
    """Naked rounded kinetic turret dome (aimed via node rotation)."""
    return ET.tostring(root, encoding="unicode")

def eval_part_chassis_artillery(t: float, root: ET.Element) -> str:
    """Naked angular artillery chassis."""
    return ET.tostring(root, encoding="unicode")

def eval_part_chassis_pylon(t: float, root: ET.Element) -> str:
    """Resonance ring chassis with pulsing aperture."""
    pulse = 0.5 + 0.5 * math.sin(2 * math.pi * t)
    aperture = root.find(".//*[@id='center_aperture']")
    if aperture is not None:
        aperture.attrib["opacity"] = f"{0.7 + 0.3 * pulse:.2f}"
    return ET.tostring(root, encoding="unicode")


# --- 3. Modular Barrels ---

def eval_part_barrel_single(t: float, root: ET.Element) -> str:
    """Single rifled cannon with recoil animation along Y."""
    recoil = 3.5 * max(0.0, 1.0 - (t / 0.35)) if t < 0.35 else 0.0
    group = root.find(".//*[@id='barrel_group']")
    if group is not None:
        group.attrib["transform"] = f"translate(0, {recoil:.1f})"
    return ET.tostring(root, encoding="unicode")

def eval_part_barrel_twin(t: float, root: ET.Element) -> str:
    """Twin alternating high-cadence kinetic barrels with independent recoil."""
    t_left = (t * 2.0) % 1.0
    recoil_l = 3.5 * max(0.0, 1.0 - (t_left / 0.45)) if t_left < 0.45 else 0.0
    t_right = ((t + 0.25) * 2.0) % 1.0
    recoil_r = 3.5 * max(0.0, 1.0 - (t_right / 0.45)) if t_right < 0.45 else 0.0

    b_l = root.find(".//*[@id='barrel_left']")
    if b_l is not None:
        b_l.attrib["transform"] = f"translate(0, {recoil_l:.1f})"
    b_r = root.find(".//*[@id='barrel_right']")
    if b_r is not None:
        b_r.attrib["transform"] = f"translate(0, {recoil_r:.1f})"
    return ET.tostring(root, encoding="unicode")

def eval_part_barrel_gatling(t: float, root: ET.Element) -> str:
    """Hex-rotary gatling cluster barrel."""
    pulse = 0.5 + 0.5 * math.sin(6 * math.pi * t)
    muzzle = root.find(".//*[@id='gat_muzzle']")
    if muzzle is not None:
        muzzle.attrib["r"] = f"{1.5 + 1.0 * pulse:.1f}"
    return ET.tostring(root, encoding="unicode")

def eval_part_barrel_mortar(t: float, root: ET.Element) -> str:
    """Wide-bore siege mortar chute with heavy recoil."""
    recoil = 5.0 * max(0.0, 1.0 - (t / 0.40)) if t < 0.40 else 0.0
    chute = root.find(".//*[@id='mortar_chute']")
    if chute is not None:
        chute.attrib["transform"] = f"translate(0, {recoil:.1f})"
    return ET.tostring(root, encoding="unicode")

def eval_part_barrel_prism(t: float, root: ET.Element) -> str:
    """Harmonic beam focus array with pulsing tip lens."""
    pulse = 0.5 + 0.5 * math.sin(4 * math.pi * t)
    lens = root.find(".//*[@id='prism_lens']")
    if lens is not None:
        lens.attrib["opacity"] = f"{0.75 + 0.25 * pulse:.2f}"
    return ET.tostring(root, encoding="unicode")

def eval_part_barrel_rail(t: float, root: ET.Element) -> str:
    """Electromagnetic railgun accelerator rails with charging pulse."""
    pulse = 0.5 + 0.5 * math.sin(6 * math.pi * t)
    rl = root.find(".//*[@id='rail_l']")
    rr = root.find(".//*[@id='rail_r']")
    op = f"{0.6 + 0.4 * pulse:.2f}"
    if rl is not None:
        rl.attrib["opacity"] = op
    if rr is not None:
        rr.attrib["opacity"] = op
    return ET.tostring(root, encoding="unicode")


# --- 4. Central Power Cores ---

def eval_part_core_amber(t: float, root: ET.Element) -> str:
    pulse = 0.5 + 0.5 * math.sin(2 * math.pi * t)
    cg = root.find(".//*[@id='core_glow']")
    if cg is not None:
        cg.attrib["r"] = f"{5.5 + 1.0 * pulse:.1f}"
    return ET.tostring(root, encoding="unicode")

def eval_part_core_cyan(t: float, root: ET.Element) -> str:
    pulse = 0.5 + 0.5 * math.sin(2 * math.pi * t)
    cg = root.find(".//*[@id='core_glow']")
    if cg is not None:
        cg.attrib["r"] = f"{6.0 + 1.2 * pulse:.1f}"
    return ET.tostring(root, encoding="unicode")

def eval_part_core_emerald(t: float, root: ET.Element) -> str:
    pulse = 0.5 + 0.5 * math.sin(3 * math.pi * t)
    cg = root.find(".//*[@id='core_glow']")
    if cg is not None:
        cg.attrib["r"] = f"{5.8 + 1.2 * pulse:.1f}"
    return ET.tostring(root, encoding="unicode")

def eval_part_core_violet(t: float, root: ET.Element) -> str:
    pulse = 0.5 + 0.5 * math.sin(3 * math.pi * t)
    cg = root.find(".//*[@id='core_glow']")
    if cg is not None:
        cg.attrib["r"] = f"{6.2 + 1.4 * pulse:.1f}"
    return ET.tostring(root, encoding="unicode")


# --- 5. Auxiliary Flank Hardpoints ---

def eval_part_aux_cryo_fins(t: float, root: ET.Element) -> str:
    pulse = 0.5 + 0.5 * math.sin(2 * math.pi * t)
    fl = root.find(".//*[@id='fin_l']")
    fr = root.find(".//*[@id='fin_r']")
    op = f"{0.7 + 0.3 * pulse:.2f}"
    if fl is not None:
        fl.attrib["opacity"] = op
    if fr is not None:
        fr.attrib["opacity"] = op
    return ET.tostring(root, encoding="unicode")

def eval_part_aux_toxic_vials(t: float, root: ET.Element) -> str:
    pulse = 0.5 + 0.5 * math.sin(3 * math.pi * t)
    bl = root.find(".//*[@id='bubble_l']")
    br = root.find(".//*[@id='bubble_r']")
    r_val = f"{1.5 + 0.6 * pulse:.1f}"
    if bl is not None:
        bl.attrib["r"] = r_val
    if br is not None:
        br.attrib["r"] = r_val
    return ET.tostring(root, encoding="unicode")

def eval_part_aux_ammo_drum(t: float, root: ET.Element) -> str:
    return ET.tostring(root, encoding="unicode")

def eval_part_aux_capacitor(t: float, root: ET.Element) -> str:
    pulse = 0.5 + 0.5 * math.sin(5 * math.pi * t)
    op = f"{0.6 + 0.4 * pulse:.2f}"
    for cid in ["cap_l1", "cap_l2", "cap_l3"]:
        line = root.find(f".//*[@id='{cid}']")
        if line is not None:
            line.attrib["opacity"] = op
    return ET.tostring(root, encoding="unicode")




def eval_path_seg_center(t: float, root: ET.Element) -> str:
    # Gentle organic breathing pulse (no spinning)
    pulse = 0.5 + 0.5 * math.sin(2 * math.pi * t)
    core_r = 3.0 + 0.7 * pulse
    outer_r = 5.8 + 1.0 * pulse
    glow_op = 0.35 + 0.25 * pulse

    core = root.find(".//*[@id='core']")
    if core is not None:
        core.attrib["r"] = f"{core_r:.1f}"

    og = root.find(".//*[@id='outer_glow']")
    if og is not None:
        og.attrib["r"] = f"{outer_r:.1f}"
        og.attrib["opacity"] = f"{glow_op:.2f}"

    hl = root.find(".//*[@id='highlight']")
    if hl is not None:
        hl.attrib["opacity"] = f"{0.6 + 0.35 * pulse:.2f}"

    return ET.tostring(root, encoding="unicode")


def eval_path_connector(t: float, root: ET.Element) -> str:
    w1 = math.sin(2 * math.pi * t)
    w2 = math.cos(2 * math.pi * t)

    trunk_ctrl_y1 = 30 + 3.0 * w1
    trunk_ctrl_y2 = 34 - 3.0 * w1
    b1_ctrl = 23 + 2.0 * w2
    b2_ctrl = 41 - 2.0 * w2

    sheath = root.find(".//*[@id='sheath']")
    if sheath is not None:
        sheath.attrib["d"] = (
            f"M 4 23 Q 20 {trunk_ctrl_y1 - 6:.1f} 32 25 Q 48 {trunk_ctrl_y2 - 5:.1f} 60 24 "
            f"L 60 40 Q 46 {trunk_ctrl_y2 + 6:.1f} 32 39 Q 18 {trunk_ctrl_y1 + 5:.1f} 4 41 Z"
        )

    for cid, fid in [("capillary1_bg", "capillary1_fg")]:
        c_bg = root.find(f".//*[@id='{cid}']")
        c_fg = root.find(f".//*[@id='{fid}']")
        d_val = f"M 12 32 Q 22 {b1_ctrl:.1f} 34 26 Q 44 {b1_ctrl + 2:.1f} 54 32"
        if c_bg is not None: c_bg.attrib["d"] = d_val
        if c_fg is not None: c_fg.attrib["d"] = d_val

    for cid, fid in [("capillary2_bg", "capillary2_fg")]:
        c_bg = root.find(f".//*[@id='{cid}']")
        c_fg = root.find(f".//*[@id='{fid}']")
        d_val = f"M 16 32 Q 28 {b2_ctrl:.1f} 42 37 Q 50 {b2_ctrl - 2:.1f} 56 32"
        if c_bg is not None: c_bg.attrib["d"] = d_val
        if c_fg is not None: c_fg.attrib["d"] = d_val

    for tid in ["trunk_bg", "trunk_grad", "trunk_fg"]:
        elem = root.find(f".//*[@id='{tid}']")
        if elem is not None:
            elem.attrib["d"] = f"M 4 32 Q 20 {trunk_ctrl_y1:.1f} 32 32 Q 46 {trunk_ctrl_y2:.1f} 60 32"

    pulses_group = root.find(".//*[@id='pulses']")
    if pulses_group is not None:
        pulses_group.clear()
        for pulse_offset in [0.0, 0.5]:
            pt = (t + pulse_offset) % 1.0
            px = 10 + pt * 44.0
            py = 32 + 2.8 * math.sin(pt * 2 * math.pi + t * 2 * math.pi)
            p_rad = 3.4 + 1.2 * math.sin(pt * math.pi)
            op = math.sin(pt * math.pi) * 0.95

            c1 = ET.SubElement(pulses_group, "circle")
            c1.attrib["cx"] = f"{px:.1f}"
            c1.attrib["cy"] = f"{py:.1f}"
            c1.attrib["r"] = f"{p_rad:.1f}"
            c1.attrib["fill"] = "#bef264"
            c1.attrib["opacity"] = f"{op:.2f}"

            c2 = ET.SubElement(pulses_group, "circle")
            c2.attrib["cx"] = f"{px:.1f}"
            c2.attrib["cy"] = f"{py:.1f}"
            c2.attrib["r"] = f"{p_rad * 0.5:.1f}"
            c2.attrib["fill"] = "#ffffff"
            c2.attrib["opacity"] = f"{op * 0.9:.2f}"

        for seed_i, (b_x, b_y, phase_off) in enumerate([(18, 26, 0.1), (34, 38, 0.4), (46, 27, 0.7)]):
            c_drift = ((t + phase_off) % 1.0) * 10 - 5
            c_op = 0.5 + 0.4 * math.sin(2 * math.pi * (t + phase_off))
            dot = ET.SubElement(pulses_group, "circle")
            dot.attrib["cx"] = f"{b_x + c_drift:.1f}"
            dot.attrib["cy"] = f"{b_y:.1f}"
            dot.attrib["r"] = "1.4"
            dot.attrib["fill"] = "#a3e635"
            dot.attrib["opacity"] = f"{c_op:.2f}"

    return ET.tostring(root, encoding="unicode")



def eval_slime_acid(t: float, root: ET.Element) -> str:
    # 2 step cycles per 2s animation (1 step/sec)
    cycle_t = (2 * t) % 1.0
    s_val = math.sin(2 * math.pi * cycle_t - math.pi / 2.0)
    wobble_rot = 4.5 * math.sin(4 * math.pi * t)

    # Base scale inside the 64x64 viewBox (scout size ~52%)
    base_scale = 0.52

    # Pronounced squish & stretch: 0.76 (flat pancake) to 1.26 (elongated lunge)
    sy = (1.0 + 0.26 * s_val) * base_scale
    sx = (1.0 - 0.21 * s_val) * base_scale

    carrier = root.find(".//*[@id='slime_carrier']")
    if carrier is not None:
        carrier.attrib["transform"] = f"translate(32 32) scale({sx:.3f} {sy:.3f}) rotate({wobble_rot:.2f}) translate(-32 -32)"

    # Pseudopods flare outward when pancake flat, tuck in when lunging forward
    spread = -s_val  # +1 when pancake flat, -1 when elongated
    p1 = root.find(".//*[@id='pseudopod1']")
    if p1 is not None:
        p1_s = 1.0 + 0.25 * spread
        p1.attrib["transform"] = f"translate(48 24) scale({p1_s:.3f}) translate(-48 -24)"

    p2 = root.find(".//*[@id='pseudopod2']")
    if p2 is not None:
        p2_s = 1.0 + 0.25 * spread
        p2.attrib["transform"] = f"translate(15 44) scale({p2_s:.3f}) translate(-15 -44)"

    # Internal cytoplasmic streaming (vacuoles surge forward during lunge)
    vacuole1 = root.find(".//*[@id='vacuole1']")
    if vacuole1 is not None:
        vacuole1.attrib["cx"] = f"{25.0 - 2.5 * s_val:.2f}"
        vacuole1.attrib["cy"] = f"{24.0 - 4.5 * s_val:.2f}"
        vacuole1.attrib["r"] = f"{8.0 - 1.2 * s_val:.2f}"

    vacuole2 = root.find(".//*[@id='vacuole2']")
    if vacuole2 is not None:
        vacuole2.attrib["cx"] = f"{41.0 + 2.0 * s_val:.2f}"
        vacuole2.attrib["cy"] = f"{33.0 - 3.5 * s_val:.2f}"
        vacuole2.attrib["r"] = f"{6.0 - 1.0 * s_val:.2f}"

    vacuole3 = root.find(".//*[@id='vacuole3']")
    if vacuole3 is not None:
        vacuole3.attrib["cx"] = f"{28.0 - 1.5 * s_val:.2f}"
        vacuole3.attrib["cy"] = f"{42.0 - 3.0 * s_val:.2f}"

    vacuole4 = root.find(".//*[@id='vacuole4']")
    if vacuole4 is not None:
        vacuole4.attrib["cx"] = f"{36.0 + 1.2 * s_val:.2f}"
        vacuole4.attrib["cy"] = f"{21.0 - 2.0 * s_val:.2f}"

    # Inclusions move alongside vacuoles
    inc1 = root.find(".//*[@id='inclusion1']")
    if inc1 is not None:
        inc1.attrib["cx"] = f"{23.0 - 2.5 * s_val:.2f}"
        inc1.attrib["cy"] = f"{22.0 - 4.0 * s_val:.2f}"

    inc2 = root.find(".//*[@id='inclusion2']")
    if inc2 is not None:
        inc2.attrib["cx"] = f"{39.0 + 1.8 * s_val:.2f}"
        inc2.attrib["cy"] = f"{34.0 - 3.0 * s_val:.2f}"

    inc3 = root.find(".//*[@id='inclusion3']")
    if inc3 is not None:
        inc3.attrib["cx"] = f"{29.0 - 1.2 * s_val:.2f}"
        inc3.attrib["cy"] = f"{41.0 - 2.5 * s_val:.2f}"

    return ET.tostring(root, encoding="unicode")


def eval_slime_magma(t: float, root: ET.Element) -> str:
    # 2 step cycles per 2s animation (1 step/sec)
    cycle_t = (2 * t) % 1.0
    s_val = math.sin(2 * math.pi * cycle_t - math.pi / 2.0)

    # Base scale inside the 64x64 viewBox (juggernaut size ~70%)
    base_scale = 0.70

    # Heavy, massive molten lava squish: 0.78 (compressed blob) to 1.22 (heaving lunge)
    sy = (1.0 + 0.22 * s_val) * base_scale
    sx = (1.0 - 0.18 * s_val) * base_scale

    carrier = root.find(".//*[@id='slime_carrier']")
    if carrier is not None:
        carrier.attrib["transform"] = f"translate(32 32) scale({sx:.3f} {sy:.3f}) translate(-32 -32)"

    # Basalt tectonic plates drift outward dramatically when flattened and snap inward during lunge
    spread = -s_val  # +1 when flattened, -1 when elongated
    p1 = root.find(".//*[@id='plate1']")
    if p1 is not None:
        p1.attrib["transform"] = f"translate({-3.2 * spread:.2f} {-2.2 * spread:.2f})"

    p2 = root.find(".//*[@id='plate2']")
    if p2 is not None:
        p2.attrib["transform"] = f"translate({3.2 * spread:.2f} {-2.2 * spread:.2f})"

    p3 = root.find(".//*[@id='plate3']")
    if p3 is not None:
        p3.attrib["transform"] = f"translate({-2.8 * spread:.2f} {2.8 * spread:.2f})"

    p4 = root.find(".//*[@id='plate4']")
    if p4 is not None:
        p4.attrib["transform"] = f"translate({2.8 * spread:.2f} {2.8 * spread:.2f})"

    p5 = root.find(".//*[@id='plate5']")
    if p5 is not None:
        p5.attrib["transform"] = f"translate(0.0 {3.5 * spread:.2f})"

    # Fissures open wide and glow brightly when pancake flat
    fissure_boost = max(0.0, spread)
    f1 = root.find(".//*[@id='fissure1']")
    if f1 is not None:
        f1.attrib["stroke-width"] = f"{2.5 + 1.8 * fissure_boost:.2f}"

    f2 = root.find(".//*[@id='fissure2']")
    if f2 is not None:
        f2.attrib["stroke-width"] = f"{2.0 + 1.5 * fissure_boost:.2f}"

    f3 = root.find(".//*[@id='fissure3']")
    if f3 is not None:
        f3.attrib["stroke-width"] = f"{2.0 + 1.3 * fissure_boost:.2f}"

    # Vents flare when under high pressure
    v1 = root.find(".//*[@id='vent1']")
    if v1 is not None:
        v1.attrib["r"] = f"{3.0 + 1.2 * fissure_boost:.2f}"
        v1.attrib["opacity"] = f"{0.70 + 0.30 * fissure_boost:.2f}"

    v2 = root.find(".//*[@id='vent2']")
    if v2 is not None:
        v2.attrib["r"] = f"{2.5 + 1.0 * fissure_boost:.2f}"
        v2.attrib["opacity"] = f"{0.65 + 0.35 * fissure_boost:.2f}"

    return ET.tostring(root, encoding="unicode")


def eval_slime_void(t: float, root: ET.Element) -> str:
    # 2 step cycles per 2s animation (1 step/sec)
    cycle_t = (2 * t) % 1.0
    s_val = math.sin(2 * math.pi * cycle_t - math.pi / 2.0)
    two_pi_t = 2 * math.pi * t

    # Base scale inside the 64x64 viewBox (medium cosmic entity ~60%)
    base_scale = 0.60

    # Cosmic tendril expansion and lunge
    tendril_sy = 1.0 + 0.28 * s_val
    tendril_sx = 1.0 - 0.20 * s_val
    tendril_rot = 9.0 * math.sin(4 * math.pi * t)

    carrier = root.find(".//*[@id='slime_carrier']")
    if carrier is not None:
        c_sy = (1.0 + 0.15 * s_val) * base_scale
        c_sx = (1.0 - 0.12 * s_val) * base_scale
        carrier.attrib["transform"] = f"translate(32 32) scale({c_sx:.3f} {c_sy:.3f}) translate(-32 -32)"

    tendrils = root.find(".//*[@id='tendrils']")
    if tendrils is not None:
        tendrils.attrib["transform"] = f"translate(32 32) scale({tendril_sx:.3f} {tendril_sy:.3f}) rotate({tendril_rot:.2f}) translate(-32 -32)"

    # Pulsing void corona expands and contracts
    corona = root.find(".//*[@id='corona']")
    if corona is not None:
        corona_r = 23.0 + 3.8 * s_val
        corona.attrib["r"] = f"{corona_r:.2f}"

    # Singularity core contracts on lunge, expands on gather
    singularity = root.find(".//*[@id='singularity_core']")
    if singularity is not None:
        sing_r = 14.0 - 2.2 * s_val
        sing_stroke = 1.5 + 1.0 * s_val
        singularity.attrib["r"] = f"{sing_r:.2f}"
        singularity.attrib["stroke-width"] = f"{sing_stroke:.2f}"

    # Event horizon accretion ring rotation
    ring = root.find(".//*[@id='accretion_ring']")
    if ring is not None:
        ring_rot = -30.0 + 360.0 * t
        ring.attrib["transform"] = f"rotate({ring_rot:.1f} 32 32)"

    # Orbiting accretion nodes along elliptical horizon
    node1 = root.find(".//*[@id='node1']")
    if node1 is not None:
        n1_x = 32.0 + 10.5 * math.cos(two_pi_t)
        n1_y = 32.0 + 6.0 * math.sin(two_pi_t)
        node1.attrib["cx"] = f"{n1_x:.2f}"
        node1.attrib["cy"] = f"{n1_y:.2f}"

    node2 = root.find(".//*[@id='node2']")
    if node2 is not None:
        n2_x = 32.0 + 10.5 * math.cos(two_pi_t + math.pi)
        n2_y = 32.0 + 6.0 * math.sin(two_pi_t + math.pi)
        node2.attrib["cx"] = f"{n2_x:.2f}"
        node2.attrib["cy"] = f"{n2_y:.2f}"

    return ET.tostring(root, encoding="unicode")


def eval_slime_crystal(t: float, root: ET.Element) -> str:
    # Slow, ponderous tread with subtle chitin flexing
    cycle_t = (2 * t) % 1.0
    s_val = math.sin(2 * math.pi * cycle_t - math.pi / 2.0)
    base_scale = 0.58
    sy = (1.0 + 0.12 * s_val) * base_scale
    sx = (1.0 - 0.08 * s_val) * base_scale
    carrier = root.find(".//*[@id='slime_carrier']")
    if carrier is not None:
        carrier.attrib["transform"] = f"translate(32 32) scale({sx:.3f} {sy:.3f}) translate(-32 -32)"
    return ET.tostring(root, encoding="unicode")


def eval_slime_spore(t: float, root: ET.Element) -> str:
    # Rapid vibration and high-speed surging
    cycle_t = (3 * t) % 1.0
    s_val = math.sin(2 * math.pi * cycle_t - math.pi / 2.0)
    wobble = 5.0 * math.sin(6 * math.pi * t)
    base_scale = 0.50
    sy = (1.0 + 0.30 * s_val) * base_scale
    sx = (1.0 - 0.22 * s_val) * base_scale
    carrier = root.find(".//*[@id='slime_carrier']")
    if carrier is not None:
        carrier.attrib["transform"] = f"translate(32 32) scale({sx:.3f} {sy:.3f}) rotate({wobble:.2f}) translate(-32 -32)"
    return ET.tostring(root, encoding="unicode")


def eval_slime_crystal_spawn(t: float, root: ET.Element) -> str:
    p = t ** 0.8
    scale = p * 0.58
    carrier = root.find(".//*[@id='slime_carrier']")
    if carrier is not None:
        carrier.attrib["transform"] = f"translate(32 32) scale({scale:.3f}) translate(-32 -32)"
        carrier.attrib["opacity"] = f"{p:.2f}"
    return ET.tostring(root, encoding="unicode")


def eval_slime_spore_spawn(t: float, root: ET.Element) -> str:
    p = t ** 0.8
    scale = p * 0.50
    carrier = root.find(".//*[@id='slime_carrier']")
    if carrier is not None:
        carrier.attrib["transform"] = f"translate(32 32) scale({scale:.3f}) translate(-32 -32)"
        carrier.attrib["opacity"] = f"{p:.2f}"
    return ET.tostring(root, encoding="unicode")


def eval_slime_pop(t: float, root: ET.Element) -> str:
    # 0.0 to 1.0 single-cycle explosion/pop
    # Core rapidly expands then dissolves before reaching frame boundary (radius <= 24)
    pop_r = 6.0 + 18.0 * (t ** 0.6)
    pop_op = max(0.0, 1.0 - (t / 0.60)) ** 1.5

    core = root.find(".//*[@id='pop_core']")
    if core is not None:
        core.attrib["r"] = f"{pop_r:.1f}"
        core.attrib["opacity"] = f"{pop_op:.2f}"

    # Shockwave ring expands from center (32, 32) and dissolves into vapor before reaching edge (r <= 26)
    ring = root.find(".//*[@id='pop_ring']")
    if ring is not None:
        ring_r = 8.0 + 18.0 * (t ** 0.7)
        ring_op = max(0.0, 1.0 - (t / 0.75)) ** 1.4
        ring.attrib["r"] = f"{ring_r:.1f}"
        ring.attrib["opacity"] = f"{ring_op:.2f}"

    # Radial droplets fly outwards and evaporate well within the 64x64 frame
    droplets = [
        ("drop1", 0.0, -1.0),
        ("drop2", 0.7, -0.7),
        ("drop3", 1.0, 0.0),
        ("drop4", 0.7, 0.7),
        ("drop5", 0.0, 1.0),
        ("drop6", -0.7, 0.7),
        ("drop7", -1.0, 0.0),
        ("drop8", -0.7, -0.7),
    ]
    drop_dist = 6.0 + 18.0 * (1.0 - (1.0 - t) ** 1.8)
    drop_op = max(0.0, 1.0 - (t / 0.75))
    for did, dx, dy in droplets:
        drop = root.find(f".//*[@id='{did}']")
        if drop is not None:
            drop.attrib["cx"] = f"{32.0 + dx * drop_dist:.1f}"
            drop.attrib["cy"] = f"{32.0 + dy * drop_dist:.1f}"
            drop.attrib["opacity"] = f"{drop_op:.2f}"

    return ET.tostring(root, encoding="unicode")


eval_slime_acid_pop = eval_slime_pop


def eval_slime_magma_pop(t: float, root: ET.Element) -> str:
    # 0.0 to 1.0 single-cycle magma explosion/pop
    pop_r = 6.0 + 19.0 * (t ** 0.55)
    pop_op = max(0.0, 1.0 - (t / 0.65)) ** 1.6

    core = root.find(".//*[@id='pop_core']")
    if core is not None:
        core.attrib["r"] = f"{pop_r:.1f}"
        core.attrib["opacity"] = f"{pop_op:.2f}"

    ring = root.find(".//*[@id='pop_ring']")
    if ring is not None:
        ring_r = 8.0 + 18.0 * (t ** 0.7)
        ring_op = max(0.0, 1.0 - (t / 0.75)) ** 1.4
        ring.attrib["r"] = f"{ring_r:.1f}"
        ring.attrib["opacity"] = f"{ring_op:.2f}"

    droplets = [
        ("drop1", 0.0, -1.0), ("drop2", 0.7, -0.7), ("drop3", 1.0, 0.0),
        ("drop4", 0.7, 0.7), ("drop5", 0.0, 1.0), ("drop6", -0.7, 0.7),
        ("drop7", -1.0, 0.0), ("drop8", -0.7, -0.7),
    ]
    drop_dist = 6.0 + 19.0 * (1.0 - (1.0 - t) ** 1.8)
    drop_op = max(0.0, 1.0 - (t / 0.75))
    for did, dx, dy in droplets:
        drop = root.find(f".//*[@id='{did}']")
        if drop is not None:
            drop.attrib["cx"] = f"{32.0 + dx * drop_dist:.1f}"
            drop.attrib["cy"] = f"{32.0 + dy * drop_dist:.1f}"
            drop.attrib["opacity"] = f"{drop_op:.2f}"

    return ET.tostring(root, encoding="unicode")


def eval_slime_void_pop(t: float, root: ET.Element) -> str:
    # 0.0 to 1.0 single-cycle void collapse/pop
    pop_r = 5.0 + 20.0 * (t ** 0.7)
    pop_op = max(0.0, 1.0 - (t / 0.70)) ** 1.5

    core = root.find(".//*[@id='pop_core']")
    if core is not None:
        core.attrib["r"] = f"{pop_r:.1f}"
        core.attrib["opacity"] = f"{pop_op:.2f}"

    ring = root.find(".//*[@id='pop_ring']")
    if ring is not None:
        ring_r = 7.0 + 19.0 * (t ** 0.75)
        ring_op = max(0.0, 1.0 - (t / 0.75))
        ring.attrib["r"] = f"{ring_r:.1f}"
        ring.attrib["opacity"] = f"{ring_op:.2f}"

    droplets = [
        ("drop1", 0.0, -1.0), ("drop2", 0.7, -0.7), ("drop3", 1.0, 0.0),
        ("drop4", 0.7, 0.7), ("drop5", 0.0, 1.0), ("drop6", -0.7, 0.7),
        ("drop7", -1.0, 0.0), ("drop8", -0.7, -0.7),
    ]
    drop_dist = 6.0 + 18.0 * (1.0 - (1.0 - t) ** 2.0)
    drop_op = max(0.0, 1.0 - (t / 0.75))
    for did, dx, dy in droplets:
        drop = root.find(f".//*[@id='{did}']")
        if drop is not None:
            drop.attrib["cx"] = f"{32.0 + dx * drop_dist:.1f}"
            drop.attrib["cy"] = f"{32.0 + dy * drop_dist:.1f}"
            drop.attrib["opacity"] = f"{drop_op:.2f}"

    return ET.tostring(root, encoding="unicode")


def eval_explosion(t: float, root: ET.Element) -> str:
    # 0.0 to 1.0 single-cycle artillery blast explosion
    # Phase 1: High-intensity white/yellow nuclear flash core
    # Phase 2: High-pressure expanding fireball with shockwave ring
    # Phase 3: Dark turbulent smoke billows and settling fiery shrapnel
    if t < 0.25:
        # Initial nuclear core flash
        p = t / 0.25
        core_r = 4.0 + 16.0 * (p ** 0.5)
        core_op = 1.0
        ring_r = 5.0 + 19.0 * (p ** 0.6)
        ring_op = 0.95
        smoke_op = 0.0
    elif t < 0.60:
        # Fireball expansion and shockwave
        p = (t - 0.25) / 0.35
        core_r = 20.0 + 8.0 * (p ** 0.8)
        core_op = max(0.0, 1.0 - p * 0.7)
        ring_r = 24.0 + 7.0 * p
        ring_op = max(0.0, 0.95 - p * 1.2)
        smoke_r = 12.0 + 14.0 * (p ** 0.7)
        smoke_op = min(0.85, p * 1.5)
        smoke = root.find(".//*[@id='exp_smoke']")
        if smoke is not None:
            smoke.attrib["r"] = f"{smoke_r:.1f}"
            smoke.attrib["opacity"] = f"{smoke_op:.2f}"
    else:
        # Smoke billow dissipation and debris cooling
        p = (t - 0.60) / 0.40
        core_r = 28.0 + 2.0 * p
        core_op = max(0.0, 0.30 * (1.0 - p))
        ring_r = 31.0
        ring_op = 0.0
        smoke_r = 26.0 + 5.0 * p
        smoke_op = max(0.0, 0.85 * (1.0 - p))
        smoke = root.find(".//*[@id='exp_smoke']")
        if smoke is not None:
            smoke.attrib["r"] = f"{smoke_r:.1f}"
            smoke.attrib["opacity"] = f"{smoke_op:.2f}"

    core = root.find(".//*[@id='exp_core']")
    if core is not None:
        core.attrib["r"] = f"{core_r:.1f}"
        core.attrib["opacity"] = f"{core_op:.2f}"

    ring = root.find(".//*[@id='exp_ring']")
    if ring is not None:
        ring.attrib["r"] = f"{ring_r:.1f}"
        ring.attrib["opacity"] = f"{ring_op:.2f}"

    # Debris / flame clumps expanding outwards with physics deceleration
    debris = [
        ("eblast1", 0.0, -1.0), ("eblast2", 0.7, -0.7), ("eblast3", 1.0, 0.0),
        ("eblast4", 0.7, 0.7), ("eblast5", 0.0, 1.0), ("eblast6", -0.7, 0.7),
        ("eblast7", -1.0, 0.0), ("eblast8", -0.7, -0.7),
    ]
    deb_dist = 4.0 + 26.0 * (1.0 - (1.0 - t) ** 2.2)
    deb_op = max(0.0, 1.0 - (t / 0.85)) ** 1.5
    for did, dx, dy in debris:
        d = root.find(f".//*[@id='{did}']")
        if d is not None:
            d.attrib["cx"] = f"{32.0 + dx * deb_dist:.1f}"
            d.attrib["cy"] = f"{32.0 + dy * deb_dist:.1f}"
            d.attrib["opacity"] = f"{deb_op:.2f}"

    return ET.tostring(root, encoding="unicode")


def eval_slime_acid_spawn(t: float, root: ET.Element) -> str:
    # 0.0 to 1.0 spawn emergence (1.0s duration)
    # Centered top-down emergence: always centered at (32, 32)
    # The last frame (t=1.0) is identical to the first walk frame (eval_slime_acid at t=0.0)
    if t >= 1.0 - 1e-5:
        return eval_slime_acid(0.0, root)

    progress = min(1.0, max(0.0, t))
    base_scale = 0.52

    if progress < 0.60:
        p = progress / 0.60
        sy = (0.05 + 0.90 * (p ** 1.3)) * base_scale
        sx = (0.35 + 0.55 * (p ** 0.8)) * base_scale
        op = 0.30 + 0.65 * p
    else:
        p = (progress - 0.60) / 0.40
        # Rebound settling into pancake flat gather pose (sy -> 0.74 * base_scale, sx -> 1.21 * base_scale)
        sy = ((0.95 - 0.21 * p) + 0.08 * math.sin(p * math.pi)) * base_scale
        sx = ((0.90 + 0.31 * p) - 0.06 * math.sin(p * math.pi)) * base_scale
        op = 0.95 + 0.05 * p

    carrier = root.find(".//*[@id='slime_carrier']")
    if carrier is not None:
        carrier.attrib["transform"] = f"translate(32 32) scale({sx:.3f} {sy:.3f}) translate(-32 -32)"
        carrier.attrib["opacity"] = f"{op:.2f}"

    p_spread = min(1.0, progress * 1.2)
    p_scale = 1.0 + 0.25 * p_spread
    p1 = root.find(".//*[@id='pseudopod1']")
    if p1 is not None:
        p1.attrib["transform"] = f"translate(48 24) scale({p_scale:.3f}) translate(-48 -24)"
    p2 = root.find(".//*[@id='pseudopod2']")
    if p2 is not None:
        p2.attrib["transform"] = f"translate(15 44) scale({p_scale:.3f}) translate(-15 -44)"

    v_prog = min(1.0, progress * 1.1)
    vacuole1 = root.find(".//*[@id='vacuole1']")
    if vacuole1 is not None:
        vacuole1.attrib["cx"] = f"{25.0 + 2.5 * v_prog:.2f}"
        vacuole1.attrib["cy"] = f"{24.0 + 4.5 * v_prog:.2f}"
        vacuole1.attrib["r"] = f"{(8.0 + 1.2 * v_prog) * v_prog:.2f}"

    vacuole2 = root.find(".//*[@id='vacuole2']")
    if vacuole2 is not None:
        vacuole2.attrib["cx"] = f"{41.0 - 2.0 * v_prog:.2f}"
        vacuole2.attrib["cy"] = f"{33.0 + 3.5 * v_prog:.2f}"
        vacuole2.attrib["r"] = f"{(6.0 + 1.0 * v_prog) * v_prog:.2f}"

    vacuole3 = root.find(".//*[@id='vacuole3']")
    if vacuole3 is not None:
        vacuole3.attrib["cx"] = f"{28.0 + 1.5 * v_prog:.2f}"
        vacuole3.attrib["cy"] = f"{42.0 + 3.0 * v_prog:.2f}"

    vacuole4 = root.find(".//*[@id='vacuole4']")
    if vacuole4 is not None:
        vacuole4.attrib["cx"] = f"{36.0 - 1.2 * v_prog:.2f}"
        vacuole4.attrib["cy"] = f"{21.0 + 2.0 * v_prog:.2f}"

    inc1 = root.find(".//*[@id='inclusion1']")
    if inc1 is not None:
        inc1.attrib["cx"] = f"{23.0 + 2.5 * v_prog:.2f}"
        inc1.attrib["cy"] = f"{22.0 + 4.0 * v_prog:.2f}"

    inc2 = root.find(".//*[@id='inclusion2']")
    if inc2 is not None:
        inc2.attrib["cx"] = f"{39.0 - 1.8 * v_prog:.2f}"
        inc2.attrib["cy"] = f"{34.0 + 3.0 * v_prog:.2f}"

    inc3 = root.find(".//*[@id='inclusion3']")
    if inc3 is not None:
        inc3.attrib["cx"] = f"{29.0 + 1.2 * v_prog:.2f}"
        inc3.attrib["cy"] = f"{41.0 + 2.5 * v_prog:.2f}"

    return ET.tostring(root, encoding="unicode")


def eval_slime_magma_spawn(t: float, root: ET.Element) -> str:
    # 0.0 to 1.0 spawn emergence (1.0s duration)
    # Centered top-down emergence: always centered at (32, 32)
    # The last frame (t=1.0) is identical to the first walk frame (eval_slime_magma at t=0.0)
    if t >= 1.0 - 1e-5:
        return eval_slime_magma(0.0, root)

    progress = min(1.0, max(0.0, t))
    base_scale = 0.70

    if progress < 0.60:
        p = progress / 0.60
        sy = (0.08 + 0.90 * (p ** 1.3)) * base_scale
        sx = (0.45 + 0.50 * (p ** 0.8)) * base_scale
        op = 0.35 + 0.65 * p
        spread = p
    else:
        p = (progress - 0.60) / 0.40
        sy = ((0.98 - 0.20 * p) + 0.06 * math.sin(p * math.pi)) * base_scale
        sx = ((0.95 + 0.23 * p) - 0.06 * math.sin(p * math.pi)) * base_scale
        op = 1.0
        spread = 1.0

    carrier = root.find(".//*[@id='slime_carrier']")
    if carrier is not None:
        carrier.attrib["transform"] = f"translate(32 32) scale({sx:.3f} {sy:.3f}) translate(-32 -32)"
        carrier.attrib["opacity"] = f"{op:.2f}"

    p1 = root.find(".//*[@id='plate1']")
    if p1 is not None:
        p1.attrib["transform"] = f"translate({-3.2 * spread:.2f} {-2.2 * spread:.2f})"
    p2 = root.find(".//*[@id='plate2']")
    if p2 is not None:
        p2.attrib["transform"] = f"translate({3.2 * spread:.2f} {-2.2 * spread:.2f})"
    p3 = root.find(".//*[@id='plate3']")
    if p3 is not None:
        p3.attrib["transform"] = f"translate({-2.8 * spread:.2f} {2.8 * spread:.2f})"
    p4 = root.find(".//*[@id='plate4']")
    if p4 is not None:
        p4.attrib["transform"] = f"translate({2.8 * spread:.2f} {2.8 * spread:.2f})"
    p5 = root.find(".//*[@id='plate5']")
    if p5 is not None:
        p5.attrib["transform"] = f"translate(0.0 {3.5 * spread:.2f})"

    fissure_boost = spread
    for fid, base_w in [("fissure1", 2.5), ("fissure2", 2.0), ("fissure3", 2.0)]:
        f = root.find(f".//*[@id='{fid}']")
        if f is not None:
            f.attrib["stroke-width"] = f"{base_w + 2.0 * fissure_boost:.2f}"

    return ET.tostring(root, encoding="unicode")


def eval_slime_void_spawn(t: float, root: ET.Element) -> str:
    # 0.0 to 1.0 spawn emergence (1.0s duration)
    # The last frame (t=1.0) is identical to the first walk frame (eval_slime_void at t=0.0)
    if t >= 1.0 - 1e-5:
        return eval_slime_void(0.0, root)

    progress = min(1.0, max(0.0, t))
    base_scale = 0.60

    if progress < 0.65:
        p = progress / 0.65
        c_sy = (0.10 + 0.80 * (p ** 1.3)) * base_scale
        c_sx = (0.20 + 0.80 * (p ** 0.8)) * base_scale
        rot = (1.0 - p) * 180.0
        op = 0.20 + 0.80 * p
    else:
        p = (progress - 0.65) / 0.35
        c_sy = (0.90 - 0.05 * p) * base_scale
        c_sx = (1.00 + 0.12 * p) * base_scale
        rot = (1.0 - p) * 30.0
        op = 1.0

    carrier = root.find(".//*[@id='slime_carrier']")
    if carrier is not None:
        carrier.attrib["transform"] = f"translate(32 32) scale({c_sx:.3f} {c_sy:.3f}) rotate({rot:.1f}) translate(-32 -32)"
        carrier.attrib["opacity"] = f"{op:.2f}"

    tendrils = root.find(".//*[@id='tendrils']")
    if tendrils is not None:
        t_sx = (0.4 + 0.8 * progress)
        t_sy = (0.3 + 0.42 * progress)
        tendrils.attrib["transform"] = f"translate(32 32) scale({t_sx:.3f} {t_sy:.3f}) translate(-32 -32)"

    corona = root.find(".//*[@id='corona']")
    if corona is not None:
        corona.attrib["r"] = f"{19.20 * progress:.2f}"

    singularity = root.find(".//*[@id='singularity_core']")
    if singularity is not None:
        singularity.attrib["r"] = f"{16.20 * min(1.0, progress * 1.2):.2f}"
        singularity.attrib["stroke-width"] = f"{0.50 * progress:.2f}"

    ring = root.find(".//*[@id='accretion_ring']")
    if ring is not None:
        ring.attrib["transform"] = f"rotate({-30.0 + 360.0 * (1.0 - progress):.1f} 32 32)"

    node1 = root.find(".//*[@id='node1']")
    if node1 is not None:
        node1.attrib["cx"] = f"{32.0 + 10.5 * progress:.2f}"
        node1.attrib["cy"] = "32.00"

    node2 = root.find(".//*[@id='node2']")
    if node2 is not None:
        node2.attrib["cx"] = f"{32.0 - 10.5 * progress:.2f}"
        node2.attrib["cy"] = "32.00"

    return ET.tostring(root, encoding="unicode")


# Registry of Animated Assets -> Evaluator Function
ANIMATED_ASSETS: Dict[str, Callable[[float, ET.Element], str]] = {
    "core_nucleus": eval_core_nucleus,
    "tile_spore": eval_tile_spore,
    "spawner_core": eval_spawner_core,
    "spawner_acid": eval_spawner_acid,
    "spawner_magma": eval_spawner_magma,
    "spawner_void": eval_spawner_void,
    "spawner_crystal": eval_spawner_crystal,
    "spawner_spore": eval_spawner_spore,
    "path_connector": eval_path_connector,
    "path_seg_center": eval_path_seg_center,
    "tower_turret_idle": eval_tower_turret_idle,
    "tower_turret_attack": eval_tower_turret_attack,
    "tower_artillery_idle": eval_tower_artillery_idle,
    "tower_artillery_attack": eval_tower_artillery_attack,
    "tower_pylon_idle": eval_tower_pylon_idle,
    "tower_pylon_attack": eval_tower_pylon_attack,
    "slime_acid": eval_slime_acid,
    "slime_acid_spawn": eval_slime_acid_spawn,
    "slime_acid_pop": eval_slime_acid_pop,
    "slime_magma": eval_slime_magma,
    "slime_magma_spawn": eval_slime_magma_spawn,
    "slime_magma_pop": eval_slime_magma_pop,
    "slime_void": eval_slime_void,
    "slime_void_spawn": eval_slime_void_spawn,
    "slime_void_pop": eval_slime_void_pop,
    "slime_crystal": eval_slime_crystal,
    "slime_crystal_spawn": eval_slime_crystal_spawn,
    "slime_crystal_pop": eval_slime_pop,
    "slime_spore": eval_slime_spore,
    "slime_spore_spawn": eval_slime_spore_spawn,
    "slime_spore_pop": eval_slime_pop,
    "slime_pop": eval_slime_pop,
    "explosion": eval_explosion,
    "part_foundation_standard": eval_part_foundation_standard,
    "part_foundation_reinforced": eval_part_foundation_reinforced,
    "part_chassis_turret": eval_part_chassis_turret,
    "part_chassis_artillery": eval_part_chassis_artillery,
    "part_chassis_pylon": eval_part_chassis_pylon,
    "part_barrel_single": eval_part_barrel_single,
    "part_barrel_twin": eval_part_barrel_twin,
    "part_barrel_gatling": eval_part_barrel_gatling,
    "part_barrel_mortar": eval_part_barrel_mortar,
    "part_barrel_prism": eval_part_barrel_prism,
    "part_barrel_rail": eval_part_barrel_rail,
    "part_core_amber": eval_part_core_amber,
    "part_core_cyan": eval_part_core_cyan,
    "part_core_emerald": eval_part_core_emerald,
    "part_core_violet": eval_part_core_violet,
    "part_aux_cryo_fins": eval_part_aux_cryo_fins,
    "part_aux_toxic_vials": eval_part_aux_toxic_vials,
    "part_aux_ammo_drum": eval_part_aux_ammo_drum,
    "part_aux_capacitor": eval_part_aux_capacitor,
}

STATIC_ASSETS: List[str] = [
    "tile_ground",
    "tile_path",
    "tile_fog",
    "overlay_hover_valid",
    "overlay_hover_invalid",
    "overlay_selection",
    "tower_turret_base",
    "tower_artillery_base",
    "tower_pylon_base",
    "projectile_bullet",
    "projectile_shell",
    "shadow_ellipse",
]


class SpriteGenerator:
    """
    Generates in-memory animation frame SVGs, surfaces, and metadata
    from valid SVG templates in assets/templates/.
    """

    def __init__(self, templates_dir: Path | str = TEMPLATES_DIR):
        self.templates_dir = Path(templates_dir)
        self._raw_templates: Dict[str, str] = {}
        self._parsed_trees: Dict[str, ET.Element] = {}
        self._load_templates()

    def _load_templates(self):
        """Loads all available .svg files in the templates folder."""
        if not self.templates_dir.exists():
            return
        for svg_path in self.templates_dir.glob("*.svg"):
            text = svg_path.read_text(encoding="utf-8")
            self._raw_templates[svg_path.stem] = text
            try:
                self._parsed_trees[svg_path.stem] = ET.fromstring(text)
            except Exception as e:
                print(f"[WARN] Failed to parse template {svg_path.name}: {e}")

    def get_static_svg(self, name: str) -> str:
        """Returns the raw SVG string for a static asset."""
        return self._raw_templates.get(name, "")

    def get_animation_svgs(self, name: str, frames_count: int) -> List[str]:
        """Evaluates and returns N frames of SVG strings for an animation using XML trees."""
        eval_fn = ANIMATED_ASSETS.get(name)
        if not eval_fn:
            return []

        # Map variant names (e.g. tower_turret_attack, slime_acid_spawn) back to their base template
        template_name = name
        for prefix in ["tower_turret", "tower_artillery", "tower_pylon", "slime_acid", "slime_magma", "slime_void", "slime_crystal", "slime_spore"]:
            if name.startswith(prefix) and not name.endswith("_pop"):
                template_name = prefix
                break

        base_tree = self._parsed_trees.get(template_name)
        if base_tree is None:
            return []

        svg_frames = []
        is_spawn = name.endswith("_spawn")
        for f in range(frames_count):
            if is_spawn and frames_count > 1:
                t = f / (frames_count - 1)
            else:
                t = f / max(1, frames_count)
            # Deepcopy tree for independent frame mutation
            frame_tree = copy.deepcopy(base_tree)
            svg_frames.append(eval_fn(t, frame_tree))
        return svg_frames


    def generate_all_in_memory(
        self,
        size: Tuple[int, int] = DEFAULT_SIZE,
        duration: float = DEFAULT_DURATION,
        fps: float = DEFAULT_FPS,
    ) -> Dict[str, Dict[str, Any]]:
        """
        Returns a dictionary of all static and animated assets:
        {
          "name": {
             "is_animated": bool,
             "frames_svg": List[str],
             "meta": dict,
          }
        }
        """
        results = {}

        # Static
        for name in STATIC_ASSETS:
            svg = self.get_static_svg(name)
            asset_size = ASSET_SIZES.get(name, size)
            if svg:
                results[name] = {
                    "is_animated": False,
                    "frames_svg": [svg],
                    "meta": {
                        "name": name,
                        "frame_width": asset_size[0],
                        "frame_height": asset_size[1],
                        "frames": 1,
                        "fps": 0,
                        "duration": 0.0,
                        "loop": False,
                    },
                }

        # Animated
        for name in ANIMATED_ASSETS:
            anim_duration = ASSET_DURATIONS.get(name, duration)
            frames_count = max(1, int(round(anim_duration * fps)))
            svg_list = self.get_animation_svgs(name, frames_count)
            asset_size = ASSET_SIZES.get(name, size)
            is_loop = not (name.endswith("_pop") or name.endswith("_spawn") or name.endswith("_attack"))
            if svg_list:
                results[name] = {
                    "is_animated": True,
                    "frames_svg": svg_list,
                    "meta": {
                        "name": name,
                        "frame_width": asset_size[0],
                        "frame_height": asset_size[1],
                        "frames": frames_count,
                        "fps": fps,
                        "duration": anim_duration,
                        "loop": is_loop,
                    },
                }

        return results
