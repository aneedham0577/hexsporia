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

TEMPLATES_DIR = Path("assets/templates")
DEFAULT_SIZE = (32, 32)
DEFAULT_FPS = 30.0
DEFAULT_DURATION = 2.0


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


def eval_tower_turret(t: float, root: ET.Element) -> str:
    pulse = 0.5 + 0.5 * math.sin(2 * math.pi * t)
    emitter_r = 2.5 + 0.8 * pulse
    core_r = 6.5 + 0.8 * pulse

    e1 = root.find(".//*[@id='emitter1']")
    if e1 is not None:
        e1.attrib["r"] = f"{emitter_r:.1f}"

    e2 = root.find(".//*[@id='emitter2']")
    if e2 is not None:
        e2.attrib["r"] = f"{emitter_r:.1f}"

    core = root.find(".//*[@id='core']")
    if core is not None:
        core.attrib["r"] = f"{core_r:.1f}"

    return ET.tostring(root, encoding="unicode")


def eval_tower_artillery(t: float, root: ET.Element) -> str:
    pulse = 0.5 + 0.5 * math.sin(2 * math.pi * t)
    heat_r = 3.2 + 0.9 * pulse

    hc = root.find(".//*[@id='heat_core']")
    if hc is not None:
        hc.attrib["r"] = f"{heat_r:.1f}"

    return ET.tostring(root, encoding="unicode")


def eval_tower_pylon(t: float, root: ET.Element) -> str:
    ring_r = 21 + 2.0 * math.sin(2 * math.pi * t)
    glow_op = 0.5 + 0.4 * math.sin(2 * math.pi * t)

    pr = root.find(".//*[@id='pulse_ring']")
    if pr is not None:
        pr.attrib["r"] = f"{ring_r:.1f}"
        pr.attrib["opacity"] = f"{glow_op:.2f}"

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


# Registry of Animated Assets -> Evaluator Function
ANIMATED_ASSETS: Dict[str, Callable[[float, ET.Element], str]] = {
    "core_nucleus": eval_core_nucleus,
    "spawner_acid": eval_spawner_acid,
    "spawner_magma": eval_spawner_magma,
    "spawner_void": eval_spawner_void,
    "path_connector": eval_path_connector,
    "path_seg_center": eval_path_seg_center,
    "tower_turret": eval_tower_turret,
    "tower_artillery": eval_tower_artillery,
    "tower_pylon": eval_tower_pylon,
}

STATIC_ASSETS: List[str] = [
    "slime_acid",
    "slime_magma",
    "slime_void",
    "tile_ground",
    "tile_path",
    "tile_fog",
    "overlay_hover_valid",
    "overlay_hover_invalid",
    "overlay_selection",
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
        base_tree = self._parsed_trees.get(name)
        if not eval_fn or base_tree is None:
            return []

        svg_frames = []
        for f in range(frames_count):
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
        frames_count = max(1, int(round(duration * fps)))

        # Static
        for name in STATIC_ASSETS:
            svg = self.get_static_svg(name)
            if svg:
                results[name] = {
                    "is_animated": False,
                    "frames_svg": [svg],
                    "meta": {
                        "name": name,
                        "frame_width": size[0],
                        "frame_height": size[1],
                        "frames": 1,
                        "fps": 0,
                        "duration": 0.0,
                        "loop": False,
                    },
                }

        # Animated
        for name in ANIMATED_ASSETS:
            svg_list = self.get_animation_svgs(name, frames_count)
            if svg_list:
                results[name] = {
                    "is_animated": True,
                    "frames_svg": svg_list,
                    "meta": {
                        "name": name,
                        "frame_width": size[0],
                        "frame_height": size[1],
                        "frames": frames_count,
                        "fps": fps,
                        "duration": duration,
                        "loop": True,
                    },
                }

        return results
