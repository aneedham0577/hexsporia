import sys
from pathlib import Path
venv_path = Path('.venv/Lib/site-packages')
if venv_path.exists():
    sys.path.insert(0, str(venv_path))
_PYTHON_DIR = Path(__file__).resolve().parent
if str(_PYTHON_DIR) not in sys.path:
    sys.path.insert(0, str(_PYTHON_DIR))
import resvg_py
import math
from sprite_config import FRAME_PX

out_dir = Path('godot/assets/sprites/ui')
out_dir.mkdir(parents=True, exist_ok=True)

# 1. ui_range_ring.png — design space 256; raster size follows FRAME_PX
_UI = 256  # SVG viewBox units (stable design coords)
cx, cy, r = _UI / 2, _UI / 2, 120
d_elements = []
num_dashes = 48
for i in range(num_dashes):
    a1 = (i * 2 * math.pi) / num_dashes
    a2 = ((i + 0.5) * 2 * math.pi) / num_dashes
    x1 = cx + r * math.cos(a1)
    y1 = cy + r * math.sin(a1)
    x2 = cx + r * math.cos(a2)
    y2 = cy + r * math.sin(a2)
    d_elements.append(f'<path d="M {x1:.2f} {y1:.2f} A {r} {r} 0 0 1 {x2:.2f} {y2:.2f}" stroke="#ffffff" stroke-width="2.5" stroke-linecap="square" fill="none" opacity="0.85" />')

# Subtle semi-transparent radar fill without intrusive crosshairs
d_elements.insert(0, f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="#38bdf8" opacity="0.08" />')

svg_range = f'''<svg xmlns="http://www.w3.org/2000/svg" width="{_UI}" height="{_UI}" viewBox="0 0 {_UI} {_UI}">
{''.join(d_elements)}
</svg>'''
with open(out_dir / 'ui_range_ring.png', 'wb') as f:
    f.write(resvg_py.svg_to_bytes(svg_range, width=FRAME_PX, height=FRAME_PX))

# 2. ui_min_range_hazard.png (256x256) - Clean striped/dashed hazard perimeter ring, NO radial crosshairs
d_haz = []
# Soft translucent warning tint inside deadzone
d_haz.append(f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="#ef4444" opacity="0.08" />')

num_haz = 48
for i in range(num_haz):
    a1 = (i * 2 * math.pi) / num_haz
    a2 = ((i + 0.5) * 2 * math.pi) / num_haz
    x1 = cx + r * math.cos(a1)
    y1 = cy + r * math.sin(a1)
    x2 = cx + r * math.cos(a2)
    y2 = cy + r * math.sin(a2)
    # Alternating warning colors (rose/amber) for high tactical clarity
    col = "#f43f5e" if (i % 2 == 0) else "#fbbf24"
    d_haz.append(f'<path d="M {x1:.2f} {y1:.2f} A {r} {r} 0 0 1 {x2:.2f} {y2:.2f}" stroke="{col}" stroke-width="2.2" stroke-linecap="butt" fill="none" opacity="0.9" />')

svg_haz = f'''<svg xmlns="http://www.w3.org/2000/svg" width="{_UI}" height="{_UI}" viewBox="0 0 {_UI} {_UI}">
{''.join(d_haz)}
</svg>'''
with open(out_dir / 'ui_min_range_hazard.png', 'wb') as f:
    f.write(resvg_py.svg_to_bytes(svg_haz, width=FRAME_PX, height=FRAME_PX))

# 3. ui_selection_bracket.png (pointy-top hex brackets)
cxb, cyb = _UI / 2, _UI / 2
hex_r = 112
corners = []
for i in range(6):
    ang = math.pi / 6 + i * (math.pi / 3)
    corners.append((cxb + hex_r * math.cos(ang), cyb + hex_r * math.sin(ang)))

b_elements = []
for i in range(6):
    p = corners[i]
    prev_p = corners[(i - 1) % 6]
    next_p = corners[(i + 1) % 6]
    v1 = ((prev_p[0] - p[0]) * 0.32, (prev_p[1] - p[1]) * 0.32)
    v2 = ((next_p[0] - p[0]) * 0.32, (next_p[1] - p[1]) * 0.32)
    b_elements.append(f'<polyline points="{p[0]+v1[0]:.2f},{p[1]+v1[1]:.2f} {p[0]:.2f},{p[1]:.2f} {p[0]+v2[0]:.2f},{p[1]+v2[1]:.2f}" stroke="#38bdf8" stroke-width="10" stroke-linecap="round" stroke-linejoin="round" fill="none" />')
    b_elements.append(f'<polyline points="{p[0]+v1[0]*0.6:.2f},{p[1]+v1[1]*0.6:.2f} {p[0]:.2f},{p[1]:.2f} {p[0]+v2[0]*0.6:.2f},{p[1]+v2[1]*0.6:.2f}" stroke="#f0f9ff" stroke-width="4" stroke-linecap="round" stroke-linejoin="round" fill="none" />')

svg_bracket = f'''<svg xmlns="http://www.w3.org/2000/svg" width="{_UI}" height="{_UI}" viewBox="0 0 {_UI} {_UI}">
{''.join(b_elements)}
</svg>'''
with open(out_dir / 'ui_selection_bracket.png', 'wb') as f:
    f.write(resvg_py.svg_to_bytes(svg_bracket, width=FRAME_PX, height=FRAME_PX))

# 3b. Outline overlays (no fill) for hover / selection — scaled to hex in BoardView
for name, svg_path in [
    ("overlay_hover_valid", Path("python/assets/templates/overlay_hover_valid.svg")),
    ("overlay_selection", Path("python/assets/templates/overlay_selection.svg")),
]:
    if svg_path.exists():
        sheet_dir = Path("godot/assets/sprites") / name
        sheet_dir.mkdir(parents=True, exist_ok=True)
        png = resvg_py.svg_to_bytes(svg_path.read_text(encoding="utf-8"), width=FRAME_PX, height=FRAME_PX)
        (sheet_dir / "sheet.png").write_bytes(png)
        (sheet_dir / "meta.json").write_text(
            __import__('json').dumps({
                "name": name,
                "image": "sheet.png",
                "frame_width": FRAME_PX,
                "frame_height": FRAME_PX,
                "sheet_width": FRAME_PX,
                "sheet_height": FRAME_PX,
                "frames": 1,
                "hframes": 1,
                "vframes": 1,
                "fps": 0,
                "duration": 0.0,
                "loop": False,
            }, indent=2),
            encoding="utf-8",
        )

# 4. ui_logo_hexsporia — animation-friendly spore core: bloom + orbit ticks
def _logo_frame_svg(frame: int, total: int = 8) -> str:
    """Clearer idle: hex shell, pulsing spore, orbiting tick marks."""
    t = (frame / float(total)) * 2.0 * math.pi
    core_r = 2 + (1 if math.sin(t) > 0.0 else 0)
    ring_r = 6 + (1 if frame % 4 >= 2 else 0)
    # Orbiting bright tick (one of 6 vertices)
    hot = frame % 6
    ticks = []
    for i in range(6):
        ang = math.radians(-30 + 60 * i)
        x2 = 16 + math.cos(ang) * ring_r
        y2 = 16 + math.sin(ang) * ring_r
        x1 = 16 + math.cos(ang) * 4
        y1 = 16 + math.sin(ang) * 4
        if i == hot:
            col, op, sw = "#bbf7d0", 1.0, 1.5
        elif i == (hot - 1) % 6 or i == (hot + 1) % 6:
            col, op, sw = "#4ade80", 0.65, 1.0
        else:
            col, op, sw = "#22d3ee", 0.35, 1.0
        ticks.append(
            f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" '
            f'stroke="{col}" stroke-width="{sw}" opacity="{op:.2f}" stroke-linecap="square"/>'
        )
    # Expanding soft ring (drawn as hex)
    bloom = 5 + (frame % 4)
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32" width="32" height="32">
  <polygon points="16,1 29,8 29,24 16,31 3,24 3,8" fill="#0b1220"/>
  <polygon points="16,3 27,9.5 27,22.5 16,29 5,22.5 5,9.5" fill="#111827" stroke="#22d3ee" stroke-width="1"/>
  <polygon points="16,{16 - bloom} {16 + bloom * 0.866:.1f},{16 - bloom * 0.5:.1f} {16 + bloom * 0.866:.1f},{16 + bloom * 0.5:.1f} 16,{16 + bloom} {16 - bloom * 0.866:.1f},{16 + bloom * 0.5:.1f} {16 - bloom * 0.866:.1f},{16 - bloom * 0.5:.1f}" fill="none" stroke="#166534" stroke-width="1" opacity="0.55"/>
  {''.join(ticks)}
  <circle cx="16" cy="16" r="5" fill="#14532d" stroke="#4ade80" stroke-width="1"/>
  <circle cx="16" cy="16" r="{core_r}" fill="#bbf7d0"/>
  <rect x="15" y="15" width="1" height="1" fill="#ecfccb"/>
</svg>'''


NUM_LOGO_FRAMES = 8
logo_frames = [_logo_frame_svg(i, NUM_LOGO_FRAMES) for i in range(NUM_LOGO_FRAMES)]

# Static mark (frame 0) for menu fallback / project icon sync
with open(out_dir / 'ui_logo_hexsporia.png', 'wb') as f:
    f.write(resvg_py.svg_to_bytes(logo_frames[0], width=FRAME_PX, height=FRAME_PX))
Path('godot/icon.svg').write_text(logo_frames[0], encoding='utf-8')
# Keep template as the canonical still (frame 0 composition)
Path('python/assets/templates/ui_logo_hexsporia.svg').write_text(logo_frames[0], encoding='utf-8')

# Animated strip: godot/assets/sprites/ui_logo_hexsporia/sheet.png
logo_anim_dir = Path('godot/assets/sprites/ui_logo_hexsporia')
logo_anim_dir.mkdir(parents=True, exist_ok=True)
fw = fh = FRAME_PX
sheet_w = NUM_LOGO_FRAMES * fw
inner = []
for i, svg in enumerate(logo_frames):
    # Strip wrapper children only
    body = svg
    # Extract inner markup between svg tags
    start = body.find('>') + 1
    end = body.rfind('</svg>')
    children = body[start:end]
    # viewBox is still 32×32 design space; place frames side-by-side then rasterize at FRAME_PX
    inner.append(
        f'<g transform="translate({i * 32}, 0)" clip-path="url(#logo_clip_{i})">'
        f'<clipPath id="logo_clip_{i}"><rect x="0" y="0" width="32" height="32"/></clipPath>'
        f'{children}</g>'
    )
composite = f'''<svg xmlns="http://www.w3.org/2000/svg" width="{sheet_w}" height="{fh}" viewBox="0 0 {NUM_LOGO_FRAMES * 32} 32">
{''.join(inner)}
</svg>'''
(logo_anim_dir / 'sheet.png').write_bytes(resvg_py.svg_to_bytes(composite, width=sheet_w, height=fh))
(logo_anim_dir / 'meta.json').write_text(
    __import__('json').dumps({
        "name": "ui_logo_hexsporia",
        "image": "sheet.png",
        "frame_width": fw,
        "frame_height": fh,
        "sheet_width": sheet_w,
        "sheet_height": fh,
        "frames": NUM_LOGO_FRAMES,
        "hframes": NUM_LOGO_FRAMES,
        "vframes": 1,
        "fps": 8.0,
        "duration": NUM_LOGO_FRAMES / 8.0,
        "loop": True,
    }, indent=2),
    encoding='utf-8',
)

print("Successfully generated tactical UI textures!")
print(f"  Logo idle strip: {logo_anim_dir / 'sheet.png'} ({NUM_LOGO_FRAMES} frames @ 8 FPS)")
