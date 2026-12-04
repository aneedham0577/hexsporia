import os
import json
import re
import sys
from pathlib import Path

_PYTHON_DIR = Path(__file__).resolve().parent
if str(_PYTHON_DIR) not in sys.path:
    sys.path.insert(0, str(_PYTHON_DIR))
from sprite_config import FRAME_PX

SLIME_NAMES = ("slime_acid", "slime_magma", "slime_void", "slime_crystal", "slime_spore")

def get_texture_uid(import_path):
    if not os.path.exists(import_path):
        return None
    with open(import_path, "r", encoding="utf-8") as f:
        for line in f:
            m = re.match(r'^uid="([^"]+)"', line.strip())
            if m:
                return m.group(1)
    return None

def generate_defense_spriteframes(defense_name, sprites_dir, out_dir):
    """
    Creates a unified defense SpriteFrames (.tres) resource with:
      - 'idle': 10 frames @ 10.0 FPS from tower_{type}_idle/sheet.png (loop: true)
      - 'attack': 10 frames @ 10.0 FPS from tower_{type}_attack/sheet.png (loop: false)
    """
    idle_dir = os.path.join(sprites_dir, f"{defense_name}_idle")
    attack_dir = os.path.join(sprites_dir, f"{defense_name}_attack")
    if not os.path.exists(idle_dir) or not os.path.exists(attack_dir):
        return None
        
    idle_import = os.path.join(idle_dir, "sheet.png.import")
    attack_import = os.path.join(attack_dir, "sheet.png.import")
    idle_uid = get_texture_uid(idle_import)
    attack_uid = get_texture_uid(attack_import)
    
    idle_rel = f"res://assets/sprites/{defense_name}_idle/sheet.png"
    attack_rel = f"res://assets/sprites/{defense_name}_attack/sheet.png"
    
    lines = [
        '[gd_resource type="SpriteFrames" format=3]',
        ''
    ]
    
    # Textures
    if attack_uid:
        lines.append(f'[ext_resource type="Texture2D" uid="{attack_uid}" path="{attack_rel}" id="1_attack"]')
    else:
        lines.append(f'[ext_resource type="Texture2D" path="{attack_rel}" id="1_attack"]')
        
    if idle_uid:
        lines.append(f'[ext_resource type="Texture2D" uid="{idle_uid}" path="{idle_rel}" id="2_idle"]')
    else:
        lines.append(f'[ext_resource type="Texture2D" path="{idle_rel}" id="2_idle"]')
    lines.append('')
    
    def _frame_size(sheet_dir):
        meta_path = os.path.join(sheet_dir, "meta.json")
        fw = fh = FRAME_PX
        if os.path.exists(meta_path):
            with open(meta_path, "r", encoding="utf-8") as f:
                meta = json.load(f)
            fw = int(meta.get("frame_width", FRAME_PX))
            fh = int(meta.get("frame_height", FRAME_PX))
        return fw, fh

    atk_fw, atk_fh = _frame_size(attack_dir)
    idle_fw, idle_fh = _frame_size(idle_dir)

    # 20 attack frames (10 FPS, 2.0s total)
    for i in range(20):
        x = i * atk_fw
        lines.append(f'[sub_resource type="AtlasTexture" id="AtlasTexture_atk_{i:02d}"]')
        lines.append('atlas = ExtResource("1_attack")')
        lines.append(f'region = Rect2({x}, 0, {atk_fw}, {atk_fh})')
        lines.append('')

    # 20 idle frames (10 FPS, 2.0s total)
    for i in range(20):
        x = i * idle_fw
        lines.append(f'[sub_resource type="AtlasTexture" id="AtlasTexture_idle_{i:02d}"]')
        lines.append('atlas = ExtResource("2_idle")')
        lines.append(f'region = Rect2({x}, 0, {idle_fw}, {idle_fh})')
        lines.append('')
        
    lines.append('[resource]')
    atk_entries = ", ".join([f'{{"duration": 1.0, "texture": SubResource("AtlasTexture_atk_{i:02d}")}}' for i in range(20)])
    idle_entries = ", ".join([f'{{"duration": 1.0, "texture": SubResource("AtlasTexture_idle_{i:02d}")}}' for i in range(20)])

    
    lines.append('animations = [{')
    lines.append(f'"frames": [{atk_entries}],')
    lines.append('"loop": false,')
    lines.append('"name": &"attack",')
    lines.append('"speed": 10.0')
    lines.append('}, {')
    lines.append(f'"frames": [{idle_entries}],')
    lines.append('"loop": true,')
    lines.append('"name": &"idle",')
    lines.append('"speed": 10.0')
    lines.append('}]')
    lines.append('')
    
    out_file = os.path.join(out_dir, f"{defense_name}.tres")
    with open(out_file, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    print(f"Generated Tower: {out_file} (attack & idle @ 10.0 FPS)")
    return out_file

def generate_slime_spriteframes(slime_name, sprites_dir, out_dir):
    """
    Creates a unified slime SpriteFrames (.tres) resource with:
      - 'default': 20 walk frames @ 10.0 FPS from {slime_name}/sheet.png (loop: true)
      - 'spawn': 10 emergence frames @ 10.0 FPS from {slime_name}_spawn/sheet.png (loop: false)
    """
    walk_dir = os.path.join(sprites_dir, slime_name)
    spawn_dir = os.path.join(sprites_dir, f"{slime_name}_spawn")
    if not os.path.exists(walk_dir):
        return None

    walk_import = os.path.join(walk_dir, "sheet.png.import")
    walk_uid = get_texture_uid(walk_import)
    walk_rel = f"res://assets/sprites/{slime_name}/sheet.png"

    spawn_uid = None
    spawn_rel = None
    has_spawn = os.path.exists(spawn_dir)
    if has_spawn:
        spawn_import = os.path.join(spawn_dir, "sheet.png.import")
        spawn_uid = get_texture_uid(spawn_import)
        spawn_rel = f"res://assets/sprites/{slime_name}_spawn/sheet.png"

    lines = [
        '[gd_resource type="SpriteFrames" format=3]',
        ''
    ]

    # Textures
    if walk_uid:
        lines.append(f'[ext_resource type="Texture2D" uid="{walk_uid}" path="{walk_rel}" id="1_walk"]')
    else:
        lines.append(f'[ext_resource type="Texture2D" path="{walk_rel}" id="1_walk"]')

    if has_spawn:
        if spawn_uid:
            lines.append(f'[ext_resource type="Texture2D" uid="{spawn_uid}" path="{spawn_rel}" id="2_spawn"]')
        else:
            lines.append(f'[ext_resource type="Texture2D" path="{spawn_rel}" id="2_spawn"]')
    lines.append('')

    # Walk frames (20 frames @ 10 FPS = 2.0s)
    walk_meta_path = os.path.join(walk_dir, "meta.json")
    num_walk_frames = 20
    walk_fw = walk_fh = FRAME_PX
    if os.path.exists(walk_meta_path):
        with open(walk_meta_path, "r", encoding="utf-8") as f:
            walk_meta = json.load(f)
        num_walk_frames = int(walk_meta.get("frames", 20))
        walk_fw = int(walk_meta.get("frame_width", FRAME_PX))
        walk_fh = int(walk_meta.get("frame_height", FRAME_PX))

    for i in range(num_walk_frames):
        x = i * walk_fw
        lines.append(f'[sub_resource type="AtlasTexture" id="AtlasTexture_walk_{i:02d}"]')
        lines.append('atlas = ExtResource("1_walk")')
        lines.append(f'region = Rect2({x}, 0, {walk_fw}, {walk_fh})')
        lines.append('')

    # Spawn frames (10 frames @ 10 FPS = 1.0s)
    num_spawn_frames = 10
    if has_spawn:
        spawn_meta_path = os.path.join(spawn_dir, "meta.json")
        spw_fw = spw_fh = FRAME_PX
        if os.path.exists(spawn_meta_path):
            with open(spawn_meta_path, "r", encoding="utf-8") as f:
                spawn_meta = json.load(f)
            num_spawn_frames = spawn_meta.get("frames", 10)
            spw_fw = int(spawn_meta.get("frame_width", FRAME_PX))
            spw_fh = int(spawn_meta.get("frame_height", FRAME_PX))

        for i in range(num_spawn_frames):
            x = i * spw_fw
            lines.append(f'[sub_resource type="AtlasTexture" id="AtlasTexture_spw_{i:02d}"]')
            lines.append('atlas = ExtResource("2_spawn")')
            lines.append(f'region = Rect2({x}, 0, {spw_fw}, {spw_fh})')
            lines.append('')

    lines.append('[resource]')
    walk_entries = ", ".join([f'{{"duration": 1.0, "texture": SubResource("AtlasTexture_walk_{i:02d}")}}' for i in range(num_walk_frames)])

    anim_blocks = [
        '{\n"frames": [' + walk_entries + '],\n"loop": true,\n"name": &"default",\n"speed": 10.0\n}'
    ]

    if has_spawn:
        spw_entries = ", ".join([f'{{"duration": 1.0, "texture": SubResource("AtlasTexture_spw_{i:02d}")}}' for i in range(num_spawn_frames)])
        anim_blocks.append('{\n"frames": [' + spw_entries + '],\n"loop": false,\n"name": &"spawn",\n"speed": 10.0\n}')

    lines.append('animations = [' + ", ".join(anim_blocks) + ']')
    lines.append('')

    out_file = os.path.join(out_dir, f"{slime_name}.tres")
    with open(out_file, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    print(f"Generated Slime: {out_file} (default & spawn @ 10.0 FPS)")
    return out_file

def generate_standard_spriteframes(sprite_dir, out_dir):
    name = os.path.basename(sprite_dir)
    # Skip individual idle/attack sheets since they are combined by generate_defense_spriteframes
    if name.endswith("_idle") or name.endswith("_attack"):
        return None
    if name in ["tower_turret", "tower_artillery", "tower_pylon"]:
        return None

    # Skip slime spawn sheets and base slime sheets (combined by generate_slime_spriteframes)
    if name.endswith("_spawn") or name in SLIME_NAMES:
        return None

    meta_path = os.path.join(sprite_dir, "meta.json")
    if not os.path.exists(meta_path):
        return None
    with open(meta_path, "r", encoding="utf-8") as f:
        meta = json.load(f)
        
    num_frames = meta.get("frames", 1)
    if num_frames <= 1:
        return None
        
    fps = 10.0 # Always 10 FPS
    loop = meta.get("loop", True)
    if name.endswith("_pop") or name == "slime_pop" or name == "explosion":
        loop = False
        
    fw = meta.get("frame_width", FRAME_PX)
    fh = meta.get("frame_height", FRAME_PX)
    sheet_rel = f"res://assets/sprites/{name}/sheet.png"
    import_path = os.path.join(sprite_dir, "sheet.png.import")
    uid = get_texture_uid(import_path)
    
    lines = [
        '[gd_resource type="SpriteFrames" format=3]',
        ''
    ]
    if uid:
        lines.append(f'[ext_resource type="Texture2D" uid="{uid}" path="{sheet_rel}" id="1_tex"]')
    else:
        lines.append(f'[ext_resource type="Texture2D" path="{sheet_rel}" id="1_tex"]')
    lines.append('')
    
    for i in range(num_frames):
        x = i * fw
        lines.append(f'[sub_resource type="AtlasTexture" id="AtlasTexture_{i:02d}"]')
        lines.append('atlas = ExtResource("1_tex")')
        lines.append(f'region = Rect2({x}, 0, {fw}, {fh})')
        lines.append('')
        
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
    project_root = str(Path(__file__).resolve().parents[2])
    sprites_dir = os.path.join(project_root, "godot", "assets", "sprites")
    out_dir = os.path.join(project_root, "godot", "assets", "animations")
    os.makedirs(out_dir, exist_ok=True)
    
    # 1. Standard assets (includes pop animations)
    for item in sorted(os.listdir(sprites_dir)):
        p = os.path.join(sprites_dir, item)
        if os.path.isdir(p):
            generate_standard_spriteframes(p, out_dir)
            
    # 2. Combined Defense assets (idle + attack)
    for defense_asset in ["tower_turret", "tower_artillery", "tower_pylon"]:
        generate_defense_spriteframes(defense_asset, sprites_dir, out_dir)

    # 3. Combined Slime assets (default + spawn)
    for slime in SLIME_NAMES:
        generate_slime_spriteframes(slime, sprites_dir, out_dir)

if __name__ == "__main__":
    main()
