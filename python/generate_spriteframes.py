import os
import json
import re

def get_texture_uid(import_path):
    if not os.path.exists(import_path):
        return None
    with open(import_path, "r", encoding="utf-8") as f:
        for line in f:
            m = re.match(r'^uid="([^"]+)"', line.strip())
            if m:
                return m.group(1)
    return None

def generate_sprite_frames(sprite_dir, out_dir):
    meta_path = os.path.join(sprite_dir, "meta.json")
    if not os.path.exists(meta_path):
        return None
    
    with open(meta_path, "r", encoding="utf-8") as f:
        meta = json.load(f)
        
    num_frames = meta.get("frames", 1)
    if num_frames <= 1:
        # Single frame tiles don't need animated SpriteFrames
        return None
        
    name = meta.get("name", os.path.basename(sprite_dir))
    fps = meta.get("fps", 10.0)
    loop = meta.get("loop", True)
    if name == "slime_pop":
        loop = False
        fps = 14.0
        
    fw = meta.get("frame_width", 32)
    fh = meta.get("frame_height", 32)
    
    sheet_rel = f"res://assets/sprites/{name}/sheet.png"
    import_path = os.path.join(sprite_dir, "sheet.png.import")
    uid = get_texture_uid(import_path)
    
    # Build .tres content
    lines = [
        '[gd_resource type="SpriteFrames" format=3]',
        ''
    ]
    
    # ExtResource for texture
    if uid:
        lines.append(f'[ext_resource type="Texture2D" uid="{uid}" path="{sheet_rel}" id="1_tex"]')
    else:
        lines.append(f'[ext_resource type="Texture2D" path="{sheet_rel}" id="1_tex"]')
    lines.append('')
    
    # SubResources for AtlasTextures
    for i in range(num_frames):
        x = i * fw
        lines.append(f'[sub_resource type="AtlasTexture" id="AtlasTexture_{i:02d}"]')
        lines.append('atlas = ExtResource("1_tex")')
        lines.append(f'region = Rect2({x}, 0, {fw}, {fh})')
        lines.append('')
        
    # Resource block
    lines.append('[resource]')
    frame_entries = ", ".join([f'{{"duration": 1.0, "texture": SubResource("AtlasTexture_{i:02d}")}}' for i in range(num_frames)])
    
    lines.append('animations = [{')
    lines.append(f'"frames": [{frame_entries}],')
    lines.append(f'"loop": {"true" if loop else "false"},')
    lines.append(f'"name": &"default",')
    lines.append(f'"speed": {fps:.1f}')
    lines.append('}]')
    lines.append('')
    
    out_file = os.path.join(out_dir, f"{name}.tres")
    with open(out_file, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    print(f"Generated: {out_file} ({num_frames} frames @ {fps} FPS, loop={loop})")
    return out_file

def main():
    base_dir = os.path.dirname(os.path.abspath(__file__))
    project_root = os.path.dirname(base_dir)
    sprites_dir = os.path.join(project_root, "godot", "assets", "sprites")
    out_dir = os.path.join(project_root, "godot", "assets", "animations")
    os.makedirs(out_dir, exist_ok=True)
    
    for item in sorted(os.listdir(sprites_dir)):
        p = os.path.join(sprites_dir, item)
        if os.path.isdir(p):
            generate_sprite_frames(p, out_dir)

if __name__ == "__main__":
    main()
