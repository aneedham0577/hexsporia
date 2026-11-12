import sys
from pathlib import Path
venv_path = Path('.venv/Lib/site-packages')
if venv_path.exists():
    sys.path.insert(0, str(venv_path))
import resvg_py
import math

out_dir = Path('godot/assets/sprites/ui')
out_dir.mkdir(parents=True, exist_ok=True)

# 1. ui_range_ring.png (256x256)
cx, cy, r = 128, 128, 120
d_elements = []
num_dashes = 60
for i in range(num_dashes):
    a1 = (i * 2 * math.pi) / num_dashes
    a2 = ((i + 0.6) * 2 * math.pi) / num_dashes
    x1 = cx + r * math.cos(a1)
    y1 = cy + r * math.sin(a1)
    x2 = cx + r * math.cos(a2)
    y2 = cy + r * math.sin(a2)
    d_elements.append(f'<path d="M {x1:.2f} {y1:.2f} A {r} {r} 0 0 1 {x2:.2f} {y2:.2f}" stroke="#38bdf8" stroke-width="4" stroke-linecap="round" fill="none" opacity="0.8" />')

# Cardinal ticks
for angle in [0, math.pi/2, math.pi, 3*math.pi/2]:
    x1 = cx + (r - 12) * math.cos(angle)
    y1 = cy + (r - 12) * math.sin(angle)
    x2 = cx + (r + 4) * math.cos(angle)
    y2 = cy + (r + 4) * math.sin(angle)
    d_elements.append(f'<line x1="{x1:.2f}" y1="{y1:.2f}" x2="{x2:.2f}" y2="{y2:.2f}" stroke="#bae6fd" stroke-width="4" stroke-linecap="round" />')

svg_range = f'''<svg xmlns="http://www.w3.org/2000/svg" width="256" height="256" viewBox="0 0 256 256">
{''.join(d_elements)}
</svg>'''
with open(out_dir / 'ui_range_ring.png', 'wb') as f:
    f.write(resvg_py.svg_to_bytes(svg_range))

# 2. ui_min_range_hazard.png (256x256)
d_haz = []
num_haz = 48
for i in range(num_haz):
    a1 = (i * 2 * math.pi) / num_haz
    a2 = ((i + 0.5) * 2 * math.pi) / num_haz
    x1 = cx + r * math.cos(a1)
    y1 = cy + r * math.sin(a1)
    x2 = cx + r * math.cos(a2)
    y2 = cy + r * math.sin(a2)
    d_haz.append(f'<path d="M {x1:.2f} {y1:.2f} A {r} {r} 0 0 1 {x2:.2f} {y2:.2f}" stroke="#f43f5e" stroke-width="4" stroke-linecap="round" fill="none" opacity="0.85" />')

for angle in [math.pi/4, 3*math.pi/4, 5*math.pi/4, 7*math.pi/4]:
    x1 = cx + (r - 12) * math.cos(angle)
    y1 = cy + (r - 12) * math.sin(angle)
    x2 = cx + (r + 4) * math.cos(angle)
    y2 = cy + (r + 4) * math.sin(angle)
    d_haz.append(f'<line x1="{x1:.2f}" y1="{y1:.2f}" x2="{x2:.2f}" y2="{y2:.2f}" stroke="#fecdd3" stroke-width="4" stroke-linecap="round" />')

svg_haz = f'''<svg xmlns="http://www.w3.org/2000/svg" width="256" height="256" viewBox="0 0 256 256">
{''.join(d_haz)}
</svg>'''
with open(out_dir / 'ui_min_range_hazard.png', 'wb') as f:
    f.write(resvg_py.svg_to_bytes(svg_haz))

# 3. ui_selection_bracket.png (128x128 pointy-top hex brackets)
cxb, cyb = 64, 64
hex_r = 56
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
    b_elements.append(f'<polyline points="{p[0]+v1[0]:.2f},{p[1]+v1[1]:.2f} {p[0]:.2f},{p[1]:.2f} {p[0]+v2[0]:.2f},{p[1]+v2[1]:.2f}" stroke="#38bdf8" stroke-width="5" stroke-linecap="round" stroke-linejoin="round" fill="none" />')
    b_elements.append(f'<polyline points="{p[0]+v1[0]*0.6:.2f},{p[1]+v1[1]*0.6:.2f} {p[0]:.2f},{p[1]:.2f} {p[0]+v2[0]*0.6:.2f},{p[1]+v2[1]*0.6:.2f}" stroke="#f0f9ff" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" fill="none" />')

svg_bracket = f'''<svg xmlns="http://www.w3.org/2000/svg" width="128" height="128" viewBox="0 0 128 128">
{''.join(b_elements)}
</svg>'''
with open(out_dir / 'ui_selection_bracket.png', 'wb') as f:
    f.write(resvg_py.svg_to_bytes(svg_bracket))

print("Successfully generated tactical UI textures!")
