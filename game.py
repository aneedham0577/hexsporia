import os
os.environ["PYGAME_HIDE_SUPPORT_PROMPT"] = "1"
import pygame
import math
import random
from pathlib import Path
from enum import IntEnum
from graph import Graph, GraphGenerator, NodeType, hex_distance

class DefenseType(IntEnum):
    TURRET = 0
    ARTILLERY = 1
    PYLON = 2

class Enemy:
    """An organic slime advancing along the DAG path network toward the core."""
    def __init__(self, current_node, target_node, slime_type: str, speed: float = 1.0, health: int = 100, initial_angle: float = 0.0):
        self.current_node = current_node
        self.target_node = target_node
        self.progress = 0.0  # 0.0 at current_node, 1.0 at target_node
        self.slime_type = slime_type
        self.speed = speed  # hex tiles per second
        self.max_health = health
        self.health = health
        self.anim_phase = random.uniform(0.0, 5.0)
        self.reached_core = False
        self.pos_px = (0.0, 0.0)
        self.current_angle = float(initial_angle)
        self.target_angle = float(initial_angle)
        # Spawner emergence animation (scales up as it emerges from the portal)
        self.is_emerging = True
        self.emerge_progress = 0.0
        self.emerge_duration = 0.85  # Seconds to inflate to full adult scale

        # Core absorption / shrink animation (when reaching core)
        self.is_shrinking = False
        self.shrink_progress = 0.0
        self.shrink_duration = 0.6  # Seconds to shrink into core nucleus

        # Death pop / explosion animation (when killed by defenses)
        self.is_dead = False
        self.death_progress = 0.0
        self.death_duration = 0.45  # Seconds for death pop effect




def pixel_to_hex(pixel_pos, center_x, center_y, size):
    """Pointy-topped 2D pixel space to rounded (q, r) axial hex coordinate."""
    px, py = pixel_pos
    x = (px - center_x) / size
    y = (py - center_y) / size
    q = (math.sqrt(3) / 3 * x) - (1 / 3 * y)
    r = (2 / 3) * y
    s = -q - r

    rq, rr, rs = round(q), round(r), round(s)
    q_diff, r_diff, s_diff = abs(rq - q), abs(rr - r), abs(rs - s)

    if q_diff > r_diff and q_diff > s_diff:
        rq = -rr - rs
    elif r_diff > s_diff:
        rr = -rq - rs
    return (int(rq), int(rr))


# --- CONFIG & VISUAL PALETTE ---
SCREEN_WIDTH, SCREEN_HEIGHT = 900, 750
HEX_RADIUS = 55.0

COLOR_BG = (10, 12, 18)                 # Deep void / dark empty space
COLOR_UNREVEALED = (18, 22, 32)         # Deep fog of war
COLOR_UNREVEALED_BORDER = (28, 34, 48)  # Subtle fog grid border
COLOR_CORE = (56, 189, 248)             # Sky blue core
COLOR_CORE_BORDER = (186, 230, 253)

# Neutral buildable ground (tactical slate terrain)
COLOR_GROUND = (33, 38, 52)             # Solid neutral buildable land
COLOR_GROUND_BORDER = (50, 58, 78)      # Crisp terrain boundary
COLOR_GROUND_INNER = (38, 44, 60)       # Subtle inner plateau facet

# Road / Path styling:
COLOR_PATH_BASE = (28, 33, 46)          # Integrated ground road base
COLOR_PATH_BORDER = (44, 52, 70)        # Road curbing
COLOR_PATH_INNER = (22, 26, 36)         # Inset recessed road bed

# Defense types styling & metadata (keyed by integer index)
DEFENSE_CONFIG = {
    DefenseType.TURRET: {
        "name": "Turret Shooter",
        "key": "T",
        "color": (56, 189, 248),      # Cyan blue
        "border": (186, 230, 253),    # Sky blue
        "core": (240, 249, 255),      # Bright white core
        "shape": "circle",
    },
    DefenseType.ARTILLERY: {
        "name": "Explosion Blaster",
        "key": "A",
        "color": (249, 115, 22),      # Explosive orange
        "border": (254, 215, 170),    # Warm peach
        "core": (254, 240, 138),      # Thermal yellow glow
        "shape": "triangle",
    },
    DefenseType.PYLON: {
        "name": "Laser Cannon",
        "key": "P",
        "color": (16, 185, 129),      # Emerald laser beam
        "border": (110, 231, 183),    # Mint green
        "core": (209, 250, 229),      # Bright optic white-green
        "shape": "diamond",
    },
}

# Unified combat stats for defense towers
TOWER_COMBAT_STATS = {
    DefenseType.TURRET: {
        "cooldown": 0.45,
        "range_hex": 2.5,        # 2.5 hex tiles reach
        "dmg": 22,
        "shoot_dur": 0.35,
        "proj_speed": 650.0,
    },
    DefenseType.ARTILLERY: {
        "cooldown": 1.25,
        "range_hex": 3.8,        # 3.8 hex tiles reach
        "dmg": 65,
        "shoot_dur": 0.70,
        "proj_speed": 400.0,
    },
    DefenseType.PYLON: {
        "cooldown": 0.75,
        "range_hex": 3.0,        # 3.0 hex tiles reach
        "dmg": 38,
        "shoot_dur": 0.40,
        "proj_speed": 0.0,       # Instant optic laser beam
    },
}



# Relative scale multipliers for slimes (proportional footprint along path conduits)
SLIME_RELATIVE_SCALE = {
    "slime_acid": 0.52,   # Nimble, light scout
    "slime_void": 0.60,   # Medium cosmic entity
    "slime_magma": 0.70,  # Bulky molten juggernaut
}

# Distinct lane colors
LANE_COLORS = [

    {"path": (244, 63, 94),  "portal": (251, 113, 133), "glow": (159, 18, 57)},   # Rose
    {"path": (234, 179, 8),  "portal": (250, 204, 21),  "glow": (133, 77, 14)},   # Amber
    {"path": (168, 85, 247), "portal": (192, 132, 252), "glow": (88, 28, 135)}    # Violet
]

SQRT3 = math.sqrt(3)

def draw_arrow(screen, color, start_pos, end_pos, arrow_size=10):
    """Draws an arrowhead on a directed edge pointing from start_pos to end_pos."""
    x1, y1 = start_pos
    x2, y2 = end_pos
    dx = x2 - x1
    dy = y2 - y1
    dist = math.hypot(dx, dy)
    if dist < 1e-4:
        return

    t = 0.65
    tip_x = x1 + dx * t
    tip_y = y1 + dy * t

    angle = math.atan2(dy, dx)
    angle1 = angle + math.pi - 0.48869  # ~28 degrees
    angle2 = angle + math.pi + 0.48869

    p1 = (tip_x + arrow_size * math.cos(angle1), tip_y + arrow_size * math.sin(angle1))
    p2 = (tip_x + arrow_size * math.cos(angle2), tip_y + arrow_size * math.sin(angle2))

    pygame.draw.polygon(screen, color, [(tip_x, tip_y), p1, p2])

class Game:
    """
    Renders and drives the Pygame application using pure Graph data queries.
    Optimized for high-performance rendering of large hex grids.
    """
    def __init__(self):
        pygame.init()
        self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
        pygame.display.set_caption("Procedural Hex Defense: Organic Spawner Expansion")
        self.clock = pygame.time.Clock()
        self.font = pygame.font.SysFont("consolas,menlo,monospace", 14, bold=True)
        self.header_font = pygame.font.SysFont("consolas,menlo,monospace", 19, bold=True)

        self.current_mode = 1
        self.allow_splits = True
        self.generator = GraphGenerator(num_spawners=self.current_mode, allow_splits=self.allow_splits)

        # Defense placement selection
        self.defense_types = [DefenseType.TURRET, DefenseType.ARTILLERY, DefenseType.PYLON]
        self.selected_defense_idx = 0

        # Camera state
        self.auto_fit = True
        self.hex_radius = 35.0
        self.center_x = SCREEN_WIDTH // 2
        self.center_y = (SCREEN_HEIGHT // 2) + 30
        self.user_hex_radius = 35.0
        self.user_pan_x = SCREEN_WIDTH // 2
        self.user_pan_y = (SCREEN_HEIGHT // 2) + 30
        self.is_panning = False
        self.last_mouse_pos = (0, 0)
        self.mouse_down_pos = (0, 0)
        self.has_dragged = False

        # Precalculated vertex unit offsets
        self.unit_offsets = [
            (math.cos(math.radians(60 * i - 30)), math.sin(math.radians(60 * i - 30)))
            for i in range(6)
        ]

        # Directional angle mapping in screen space:
        # dx = SQRT3 * dq + (SQRT3 / 2.0) * dr
        # dy = 1.5 * dr
        # In Pygame, rotate angle is counter-clockwise degrees.
        # Screen angle of (dx, dy) is math.atan2(dy, dx) clockwise from +X.
        # Counter-clockwise degrees from +X is -math.degrees(atan2(dy, dx)).
        self.dir_to_angle = {
            (1, 0): 0,          # East (screen 0°)
            (0, 1): -60,        # South-East (screen +60° -> Pygame -60°)
            (-1, 1): -120,      # South-West (screen +120° -> Pygame -120°)
            (-1, 0): 180,       # West (screen 180° -> Pygame 180°)
            (0, -1): 120,       # North-West (screen -120° -> Pygame +120°)
            (1, -1): 60,        # North-East (screen -60° -> Pygame +60°)
        }
        self.animations = {}  # name -> list of surfaces
        self.anim_meta = {}    # name -> dict(fps=float, frames=int, duration=float)
        self.raw_sprites = {}  # name -> surface
        self.scaled_sprite_cache = {}
        self.last_cache_radius = -1
        self._load_sprites()

        # Enemy Management & Spawning
        self.enemies = []
        self.spawn_timer = 0.0
        self.spawn_interval = 2.5  # Spawn a new slime every 2.5 seconds
        self.core_hp = 100
        self.max_core_hp = 100
        self.core_hit_timer = 0.0
        self.dt = 0.016
        self.defense_angles = {}  # coord -> float angle
        self.defense_cooldowns = {}  # coord -> float cooldown timer
        self.defense_shooting_timer = {}  # coord -> float remaining shooting animation time
        self.projectiles = []  # list of active visual combat projectiles / effects
        self.death_effects = []  # list of (x, y, progress, duration, size)



    def _load_sprites(self):
        import json
        sprites_dir = Path("sprites")
        if not sprites_dir.exists():
            return

        loaded_static = 0
        loaded_anim = 0

        # Primary loader: per-asset folders sprites/<asset_name>/sheet.png + meta.json
        for asset_dir in sprites_dir.iterdir():
            if not asset_dir.is_dir():
                continue

            sheet_path = asset_dir / "sheet.png"
            meta_path = asset_dir / "meta.json"
            name = asset_dir.name

            if sheet_path.exists():
                try:
                    sheet = pygame.image.load(str(sheet_path)).convert_alpha()
                    fps = 10.0
                    duration = 1.0
                    if meta_path.exists():
                        meta = json.loads(meta_path.read_text(encoding="utf-8"))
                        frames_count = meta.get("frames", 1)
                        fw = meta.get("frame_width", sheet.get_width() // max(1, frames_count))
                        fh = meta.get("frame_height", sheet.get_height())
                        fps = float(meta.get("fps", 10.0))
                        duration = float(meta.get("duration", 1.0))
                    else:
                        fw = sheet.get_height()
                        fh = sheet.get_height()
                        frames_count = sheet.get_width() // max(1, fw)

                    if frames_count > 1:
                        frames = []
                        for i in range(frames_count):
                            frame_rect = pygame.Rect(i * fw, 0, fw, fh)
                            frames.append(sheet.subsurface(frame_rect))
                        self.animations[name] = frames
                        self.anim_meta[name] = {
                            "fps": fps if fps > 0 else (frames_count / max(0.001, duration)),
                            "frames": frames_count,
                            "duration": duration,
                        }
                        self.raw_sprites[name] = frames[0]
                        loaded_anim += 1
                    else:
                        self.raw_sprites[name] = sheet
                        loaded_static += 1
                except Exception as e:
                    print(f"[WARN] Error loading asset '{name}': {e}")

        # Fallback: legacy atlas.png / atlas.json if per-asset folders weren't used
        atlas_png = sprites_dir / "atlas.png"
        atlas_json = sprites_dir / "atlas.json"
        if not self.raw_sprites and atlas_png.exists() and atlas_json.exists():
            try:
                meta = json.loads(atlas_json.read_text(encoding="utf-8"))
                sheet = pygame.image.load(str(atlas_png)).convert_alpha()
                frames_info = meta.get("frames", {})
                animations_info = meta.get("animations", {})
                meta_fps = float(meta.get("meta", {}).get("fps", 10.0))

                for anim_name, rect_list in animations_info.items():
                    anim_frames = [
                        sheet.subsurface(pygame.Rect(r["x"], r["y"], r["w"], r["h"]))
                        for r in rect_list
                    ]
                    if anim_frames:
                        self.animations[anim_name] = anim_frames
                        self.anim_meta[anim_name] = {
                            "fps": meta_fps,
                            "frames": len(anim_frames),
                            "duration": len(anim_frames) / max(0.001, meta_fps),
                        }
                        self.raw_sprites[anim_name] = anim_frames[0]

                for key, rect_data in frames_info.items():
                    if ":" not in key and key not in self.raw_sprites:
                        self.raw_sprites[key] = sheet.subsurface(
                            pygame.Rect(rect_data["x"], rect_data["y"], rect_data["w"], rect_data["h"])
                        )
                return
            except Exception as e:
                print(f"[WARN] Failed loading from master atlas ({e})")

        print(f"[OK] Loaded {loaded_static} static sprites and {loaded_anim} animations from per-asset sheets in {sprites_dir}/")

    def get_anim_frame(self, name: str, phase_offset: float = 0.0) -> int:
        """Computes current frame index for an animation based on elapsed time and its meta.json FPS."""
        info = self.anim_meta.get(name)
        if not info or info["frames"] <= 0:
            return 0
        now_sec = pygame.time.get_ticks() / 1000.0
        fps = info.get("fps", 10.0)
        n_frames = info["frames"]
        return int((now_sec + phase_offset) * fps) % n_frames

    def _get_scaled_sprite(self, name: str, size: int, angle: int = 0, frame: int = -1):
        size = max(1, int(size))
        actual_frame = -1
        if name in self.animations:
            if frame < 0:
                actual_frame = self.get_anim_frame(name)
            else:
                actual_frame = frame % len(self.animations[name])

        key = (name, actual_frame, size, angle)
        if key not in self.scaled_sprite_cache:
            raw = None
            if actual_frame >= 0 and name in self.animations:
                raw = self.animations[name][actual_frame]
            elif name in self.raw_sprites:
                raw = self.raw_sprites[name]

            if raw:
                if raw.get_size() == (size, size):
                    scaled = raw
                else:
                    scaled = pygame.transform.scale(raw, (size, size))
                if angle != 0:
                    scaled = pygame.transform.rotate(scaled, angle)
                self.scaled_sprite_cache[key] = scaled
            else:
                self.scaled_sprite_cache[key] = None
        return self.scaled_sprite_cache[key]

    @property
    def selected_defense_type(self):
        return self.defense_types[self.selected_defense_idx]

    @property
    def graph(self):
        return self.generator.graph

    def run(self):
        running = True
        while running:
            dt = self.clock.tick(60) / 1000.0
            dt = min(dt, 0.1)
            self.dt = dt
            running = self.handle_events()
            if not running:
                break
            self.update(dt)
            self.render()
        pygame.quit()

    def spawn_enemy(self):
        g = self.graph
        if not g.spawners:
            return

        # Randomly select an active spawner
        spawner_coord = random.choice(g.spawners)
        if spawner_coord == g.core:
            return

        spawner_node = g.get_node(spawner_coord)
        sub_type = getattr(spawner_node, "sub_type", 0) % 3
        type_name = {0: "slime_acid", 1: "slime_magma", 2: "slime_void"}.get(sub_type, "slime_acid")

        # Determine target along DAG toward core
        targets = g.dag.get(spawner_coord, [])
        if not targets:
            if hex_distance(spawner_coord, g.core) <= 1:
                target = g.core
            else:
                return
        else:
            min_dist = min(g.dist_to_core.get(t, 999) for t in targets)
            best_candidates = [t for t in targets if g.dist_to_core.get(t, 999) == min_dist]
            target = random.choice(best_candidates)

        speed_map = {"slime_acid": 1.35, "slime_magma": 0.85, "slime_void": 1.1}
        hp_map = {"slime_acid": 60, "slime_magma": 140, "slime_void": 90}

        du = (target[0] - spawner_coord[0], target[1] - spawner_coord[1])
        initial_angle = float((self.dir_to_angle.get(du, 0) - 90) % 360)

        enemy = Enemy(
            current_node=spawner_coord,
            target_node=target,
            slime_type=type_name,
            speed=speed_map.get(type_name, 1.0),
            health=hp_map.get(type_name, 100),
            initial_angle=initial_angle,
        )
        self.enemies.append(enemy)

    def update(self, dt: float):
        g = self.graph

        if self.core_hit_timer > 0.0:
            self.core_hit_timer = max(0.0, self.core_hit_timer - dt)

        # 1. Periodic Slime Spawning
        self.spawn_timer += dt
        if self.spawn_timer >= self.spawn_interval:
            self.spawn_timer = 0.0
            self.spawn_enemy()

        # 2. Slime Movement along DAG toward Core
        surviving = []
        # 2. Slime Movement along DAG toward Core & Core Shrinking
        surviving = []
        now_sec = pygame.time.get_ticks() / 1000.0
        for enemy in self.enemies:
            # Handle core absorption shrinking
            if enemy.is_shrinking:
                enemy.shrink_progress += dt / enemy.shrink_duration
                if enemy.shrink_progress >= 1.0:
                    # Finished shrinking into core
                    continue
                surviving.append(enemy)
                continue

            # Synchronized stepped movement: quick forward lunge, followed by a slow glide (never completely stopping)
            # Aligned with the 1.0 step/sec squish animation cycle
            step_phase = ((now_sec + enemy.anim_phase) * 1.0) % 1.0
            surge = ((1.0 + math.sin(2.0 * math.pi * step_phase - math.pi / 2.0)) / 2.0) ** 1.8
            step_factor = 0.25 + 1.55 * surge

            enemy.progress += dt * enemy.speed * step_factor

            # Spawner emergence growth: inflate organically as it emerges from the portal
            if enemy.is_emerging:
                enemy.emerge_progress = min(1.0, max(enemy.emerge_progress + dt / enemy.emerge_duration, enemy.progress / 0.7))
                if enemy.emerge_progress >= 1.0:
                    enemy.is_emerging = False

            # Smoothly lerp rotation toward target_angle via shortest angular difference
            diff = (enemy.target_angle - enemy.current_angle + 180.0) % 360.0 - 180.0
            turn_speed = 9.0  # radians/sec equivalent - smooth banking around path bends
            enemy.current_angle = (enemy.current_angle + diff * (1.0 - math.exp(-turn_speed * dt))) % 360.0

            while enemy.progress >= 1.0:
                enemy.current_node = enemy.target_node
                enemy.is_emerging = False
                if enemy.current_node == g.core:
                    # Trigger core absorption shrink animation!
                    enemy.is_shrinking = True
                    enemy.shrink_progress = 0.0
                    self.core_hp = max(0, self.core_hp - 10)
                    self.core_hit_timer = 0.4
                    break

                targets = g.dag.get(enemy.current_node, [])
                if not targets:
                    if hex_distance(enemy.current_node, g.core) <= 1:
                        enemy.target_node = g.core
                        enemy.progress -= 1.0
                        du = (enemy.target_node[0] - enemy.current_node[0], enemy.target_node[1] - enemy.current_node[1])
                        enemy.target_angle = float((self.dir_to_angle.get(du, 0) - 90) % 360)
                    else:
                        enemy.is_shrinking = True
                        enemy.shrink_progress = 0.0
                        self.core_hp = max(0, self.core_hp - 10)
                        self.core_hit_timer = 0.4
                        break
                else:
                    min_dist = min(g.dist_to_core.get(t, 999) for t in targets)
                    best_candidates = [t for t in targets if g.dist_to_core.get(t, 999) == min_dist]
                    enemy.target_node = random.choice(best_candidates)
                    enemy.progress -= 1.0
                    du = (enemy.target_node[0] - enemy.current_node[0], enemy.target_node[1] - enemy.current_node[1])
                    enemy.target_angle = float((self.dir_to_angle.get(du, 0) - 90) % 360)

            if not enemy.is_shrinking or enemy.shrink_progress < 1.0:
                surviving.append(enemy)

        self.enemies = surviving

        # 3. Defense Towers: Targeting, Attacking Slimes & Recoil Timers
        # Decrement shooting recoil animation timers
        for coord in list(self.defense_shooting_timer.keys()):
            self.defense_shooting_timer[coord] = max(0.0, self.defense_shooting_timer[coord] - dt)
            if self.defense_shooting_timer[coord] <= 0:
                del self.defense_shooting_timer[coord]

        # Tower firing configurations: (cooldown, range_hexes, damage, shoot_anim_dur)
        tower_stats = {
            DefenseType.TURRET: {"cooldown": 0.45, "range": 3.2, "dmg": 22, "shoot_dur": 0.35, "proj_speed": 650.0},
            DefenseType.ARTILLERY: {"cooldown": 1.25, "range": 4.5, "dmg": 65, "shoot_dur": 0.70, "proj_speed": 400.0},
            DefenseType.PYLON: {"cooldown": 0.75, "range": 3.8, "dmg": 38, "shoot_dur": 0.40, "proj_speed": 0.0}, # Instant beam
        }

        active_defenses = [c for c, n in g.nodes.items() if n.type == NodeType.DEFENSE]
        for d_coord in active_defenses:
            d_node = g.nodes[d_coord]
            stats = TOWER_COMBAT_STATS.get(d_node.sub_type, TOWER_COMBAT_STATS[DefenseType.TURRET])
            d_q, d_r = d_coord
            t_px = self.hex_radius * (SQRT3 * d_q + (SQRT3 / 2.0) * d_r) + self.center_x
            t_py = self.hex_radius * 1.5 * d_r + self.center_y
            max_range_px = self.hex_radius * stats["range_hex"]
            
            # Update cooldown timer
            curr_cd = self.defense_cooldowns.get(d_coord, 0.0)
            if curr_cd > 0:
                self.defense_cooldowns[d_coord] = max(0.0, curr_cd - dt)

            # Check if tower can attack (ONLY when enemy is strictly within physical range_px)
            if self.defense_cooldowns.get(d_coord, 0.0) <= 0:
                best_enemy = None
                best_dist = float("inf")

                for enemy in self.enemies:
                    if enemy.is_shrinking or enemy.emerge_progress < 0.3:
                        continue
                    # Strict screen distance check in pixels
                    px_dist = math.hypot(enemy.pos_px[0] - t_px, enemy.pos_px[1] - t_py)
                    if px_dist <= max_range_px:
                        # Priority to enemies closest to core
                        core_dist = g.dist_to_core.get(enemy.current_node, 100) - enemy.progress
                        if core_dist < best_dist:
                            best_dist = core_dist
                            best_enemy = enemy

                if best_enemy:
                    # Fire weapon!
                    self.defense_cooldowns[d_coord] = stats["cooldown"]
                    self.defense_shooting_timer[d_coord] = stats["shoot_dur"]

                    if d_node.sub_type == DefenseType.PYLON:
                        # Instant beam laser attack
                        best_enemy.health -= stats["dmg"]
                        self.projectiles.append({
                            "type": "laser",
                            "start": (t_px, t_py),
                            "target_enemy": best_enemy,
                            "target_pos": best_enemy.pos_px,
                            "timer": 0.18,
                            "max_timer": 0.18,
                            "color": (52, 211, 153),
                        })
                    elif d_node.sub_type == DefenseType.ARTILLERY:
                        # Heavy explosive shell
                        self.projectiles.append({
                            "type": "shell",
                            "pos": [t_px, t_py],
                            "start": (t_px, t_py),
                            "target_enemy": best_enemy,
                            "target_pos": best_enemy.pos_px,
                            "damage": stats["dmg"],
                            "speed": stats["proj_speed"],
                            "progress": 0.0,
                            "color": (251, 146, 60),
                        })
                    else:
                        # Rapid twin plasma bullet
                        self.projectiles.append({
                            "type": "bullet",
                            "pos": [t_px, t_py],
                            "target_enemy": best_enemy,
                            "damage": stats["dmg"],
                            "speed": stats["proj_speed"],
                            "color": (56, 189, 248),
                        })

        # 4. Projectile Flight, Hits, and Damage
        surviving_proj = []
        for p in self.projectiles:
            if p["type"] == "laser":
                p["timer"] -= dt
                if p["timer"] > 0:
                    surviving_proj.append(p)
            elif p["type"] == "bullet":
                target = p["target_enemy"]
                tx, ty = target.pos_px if target in self.enemies else p["pos"]
                dx = tx - p["pos"][0]
                dy = ty - p["pos"][1]
                dist = math.hypot(dx, dy)
                step = p["speed"] * dt
                if dist <= step or dist < 8:
                    # Impact bullet
                    if target in self.enemies:
                        target.health -= p["damage"]
                else:
                    p["pos"][0] += (dx / dist) * step
                    p["pos"][1] += (dy / dist) * step
                    surviving_proj.append(p)
            elif p["type"] == "shell":
                target = p["target_enemy"]
                tx, ty = target.pos_px if target in self.enemies else p["target_pos"]
                sx, sy = p["start"]
                total_dist = max(1.0, math.hypot(tx - sx, ty - sy))
                p["progress"] += (p["speed"] * dt) / total_dist
                if p["progress"] >= 1.0:
                    # Explode shell at impact point
                    impact_x = sx + (tx - sx)
                    impact_y = sy + (ty - sy)
                    if target in self.enemies:
                        target.health -= p["damage"]
                    # Splash damage to nearby slimes within 0.8 hex radius
                    splash_rad = self.hex_radius * 0.9
                    for other_e in self.enemies:
                        if other_e != target and not other_e.is_shrinking:
                            if math.hypot(other_e.pos_px[0] - impact_x, other_e.pos_px[1] - impact_y) <= splash_rad:
                                other_e.health -= int(p["damage"] * 0.5)
                else:
                    p["pos"][0] = sx + (tx - sx) * p["progress"]
                    p["pos"][1] = sy + (ty - sy) * p["progress"]
                    surviving_proj.append(p)

        self.projectiles = surviving_proj

        # 5. Check Slime Deaths -> Spawn Pop/Explosion Effect
        living_enemies = []
        for enemy in self.enemies:
            if enemy.health <= 0:
                # Slime exploded! Spawn pop animation at enemy position
                self.death_effects.append({
                    "pos": enemy.pos_px,
                    "progress": 0.0,
                    "duration": 0.45,
                    "slime_type": enemy.slime_type,
                })
            else:
                living_enemies.append(enemy)
        self.enemies = living_enemies

        # 6. Update Death Pop Effects
        surviving_effects = []
        for eff in self.death_effects:
            eff["progress"] += dt / eff["duration"]
            if eff["progress"] < 1.0:
                surviving_effects.append(eff)
        self.death_effects = surviving_effects

    def handle_events(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return False
            elif event.type == pygame.KEYDOWN:
                if event.key in [pygame.K_1, pygame.K_KP1]:
                    self.current_mode = 1
                    self.generator.reset(num_spawners=1)
                    self.enemies.clear()
                    self.defense_angles.clear()
                    self.core_hp = self.max_core_hp
                    self.spawn_timer = 0.0
                    self.auto_fit = True
                elif event.key in [pygame.K_2, pygame.K_KP2]:
                    self.current_mode = 2
                    self.generator.reset(num_spawners=2)
                    self.enemies.clear()
                    self.defense_angles.clear()
                    self.core_hp = self.max_core_hp
                    self.spawn_timer = 0.0
                    self.auto_fit = True
                elif event.key in [pygame.K_3, pygame.K_KP3]:
                    self.current_mode = 3
                    self.generator.reset(num_spawners=3)
                    self.enemies.clear()
                    self.defense_angles.clear()
                    self.core_hp = self.max_core_hp
                    self.spawn_timer = 0.0
                    self.auto_fit = True
                elif event.key == pygame.K_s:
                    self.allow_splits = not self.allow_splits
                    self.generator.allow_splits = self.allow_splits
                elif event.key == pygame.K_t:
                    self.selected_defense_idx = 0
                elif event.key == pygame.K_a:
                    self.selected_defense_idx = 1
                elif event.key == pygame.K_p:
                    self.selected_defense_idx = 2
                elif event.key == pygame.K_TAB:
                    self.selected_defense_idx = (self.selected_defense_idx + 1) % len(self.defense_types)
                elif event.key == pygame.K_r:
                    self.auto_fit = True
                elif event.key == pygame.K_SPACE:
                    mods = getattr(event, "mod", 0) | pygame.key.get_mods()
                    is_shift = bool(mods & pygame.KMOD_SHIFT)
                    is_ctrl = bool(mods & pygame.KMOD_CTRL)

                    if is_ctrl and is_shift:
                        step_count = 1000
                    elif is_ctrl:
                        step_count = 100
                    elif is_shift:
                        step_count = 10
                    else:
                        step_count = 1

                    for _ in range(step_count):
                        self.generator.step()

            elif event.type == pygame.MOUSEWHEEL:
                mx, my = pygame.mouse.get_pos()
                zoom_factor = 1.15 if event.y > 0 else (1.0 / 1.15)
                if self.auto_fit:
                    self.auto_fit = False
                    self.user_hex_radius = self.hex_radius
                    self.user_pan_x = self.center_x
                    self.user_pan_y = self.center_y

                new_radius = max(2.0, min(120.0, self.user_hex_radius * zoom_factor))
                ratio = new_radius / self.user_hex_radius
                self.user_pan_x = mx - (mx - self.user_pan_x) * ratio
                self.user_pan_y = my - (my - self.user_pan_y) * ratio
                self.user_hex_radius = new_radius

            elif event.type == pygame.MOUSEBUTTONDOWN:
                if event.button == 1:
                    self.is_panning = True
                    self.last_mouse_pos = event.pos
                    self.mouse_down_pos = event.pos
                    self.has_dragged = False
                    if self.auto_fit:
                        self.auto_fit = False
                        self.user_hex_radius = self.hex_radius
                        self.user_pan_x = self.center_x
                        self.user_pan_y = self.center_y
                elif event.button in (2, 3):
                    self.is_panning = True
                    self.last_mouse_pos = event.pos
                    if self.auto_fit:
                        self.auto_fit = False
                        self.user_hex_radius = self.hex_radius
                        self.user_pan_x = self.center_x
                        self.user_pan_y = self.center_y

            elif event.type == pygame.MOUSEBUTTONUP:
                if event.button == 1:
                    self.is_panning = False
                    if not self.has_dragged:
                        clicked_hex = pixel_to_hex(event.pos, self.center_x, self.center_y, self.hex_radius)
                        self.graph.place_defense(clicked_hex, sub_type=self.selected_defense_type)
                elif event.button in (2, 3):
                    self.is_panning = False

            elif event.type == pygame.MOUSEMOTION:
                if self.is_panning:
                    dx = event.pos[0] - last_mouse_pos[0] if (last_mouse_pos := self.last_mouse_pos) else 0
                    dx = event.pos[0] - self.last_mouse_pos[0]
                    dy = event.pos[1] - self.last_mouse_pos[1]
                    if abs(event.pos[0] - self.mouse_down_pos[0]) > 4 or abs(event.pos[1] - self.mouse_down_pos[1]) > 4:
                        self.has_dragged = True
                    self.user_pan_x += dx
                    self.user_pan_y += dy
                    self.last_mouse_pos = event.pos
        return True

    def render(self):
        g = self.graph
        # Camera computation from pure Graph cached bounds
        if self.auto_fit:
            min_x, max_x, min_y, max_y = g.cached_camera
            span_w = (max_x - min_x) + 2.5
            span_h = (max_y - min_y) + 2.5

            avail_w = SCREEN_WIDTH - 80
            avail_h = SCREEN_HEIGHT - 130
            self.hex_radius = min(55.0, min(avail_w / max(1.0, span_w), avail_h / max(1.0, span_h)))

            mid_unit_x = (min_x + max_x) / 2.0
            mid_unit_y = (min_y + max_y) / 2.0
            self.center_x = (SCREEN_WIDTH // 2) - (mid_unit_x * self.hex_radius)
            self.center_y = ((SCREEN_HEIGHT // 2) + 30) - (mid_unit_y * self.hex_radius)
        else:
            self.hex_radius = self.user_hex_radius
            self.center_x = self.user_pan_x
            self.center_y = self.user_pan_y

        hex_radius = self.hex_radius
        center_x = self.center_x
        center_y = self.center_y

        self.screen.fill(COLOR_BG)

        # Frustum culling box
        margin = hex_radius * 2.0
        v_min_x, v_max_x = -margin, SCREEN_WIDTH + margin
        v_min_y, v_max_y = -margin, SCREEN_HEIGHT + margin

        # Convert screen viewport to axial range for O(visible) bounding
        r_min = int((v_min_y - center_y) / (1.5 * hex_radius)) - 1
        r_max = int((v_max_y - center_y) / (1.5 * hex_radius)) + 1

        # Precompute sprite rendering parameters and decoupled animation clocks
        now = pygame.time.get_ticks()
        sprite_box_size = max(2, int(hex_radius * 2.0))
        sprite_half_box = sprite_box_size // 2

        # 1. Fog of War boundary tiles: Ambient, gentle drift (300ms per frame) with spatial phase
        for coord in g.cached_boundary:
            q, r = coord
            if not (r_min <= r <= r_max):
                continue
            px = hex_radius * (SQRT3 * q + (SQRT3 / 2.0) * r) + center_x
            if not (v_min_x <= px <= v_max_x):
                continue
            py = hex_radius * 1.5 * r + center_y
            if not (v_min_y <= py <= v_max_y):
                continue

            fog_sprite = self._get_scaled_sprite("tile_fog", sprite_box_size)
            if fog_sprite:
                self.screen.blit(fog_sprite, (int(px) - sprite_half_box, int(py) - sprite_half_box))

        # 2. Base board tiles (Ground, Path tiles underneath paths, spawners, core, defenses)
        nodes_dict = g.nodes
        core_pos = g.core

        for coord, node in nodes_dict.items():
            q, r = coord
            if not (r_min <= r <= r_max):
                continue
            px = hex_radius * (SQRT3 * q + (SQRT3 / 2.0) * r) + center_x
            if not (v_min_x <= px <= v_max_x):
                continue
            py = hex_radius * 1.5 * r + center_y
            if not (v_min_y <= py <= v_max_y):
                continue

            blit_x = int(px) - sprite_half_box
            blit_y = int(py) - sprite_half_box
            ntype = node.type

            # Spawners and Path nodes have a path tile underneath them; Core and Defenses have a ground tile underneath
            if ntype in (NodeType.PATH, NodeType.SPAWNER):
                s = self._get_scaled_sprite("tile_path", sprite_box_size)
                if s: self.screen.blit(s, (blit_x, blit_y))
            else:
                # Ground tile (under neutral ground, defense, or core)
                s = self._get_scaled_sprite("tile_ground", sprite_box_size)
                if s: self.screen.blit(s, (blit_x, blit_y))

        # 3. Path Connectors (rendered on top of base path tiles, beneath spawners/core/centers)
        # Traveling pulse (180ms per frame) with flow along edge coordinates toward core
        active_path_nodes = set()

        for u, targets in g.dag.items():
            p1_x = hex_radius * (SQRT3 * u[0] + (SQRT3 / 2.0) * u[1]) + center_x
            p1_y = hex_radius * 1.5 * u[1] + center_y
            u_in_view = (v_min_x <= p1_x <= v_max_x and v_min_y <= p1_y <= v_max_y)

            for v in targets:
                p2_x = hex_radius * (SQRT3 * v[0] + (SQRT3 / 2.0) * v[1]) + center_x
                p2_y = hex_radius * 1.5 * v[1] + center_y
                if not (u_in_view or (v_min_x <= p2_x <= v_max_x and v_min_y <= p2_y <= v_max_y)):
                    continue

                du = (v[0] - u[0], v[1] - u[1])
                angle = self.dir_to_angle.get(du, 0)

                # Midpoint between tile u and tile v
                mid_x = int((p1_x + p2_x) / 2.0)
                mid_y = int((p1_y + p2_y) / 2.0)

                # Distance-based flow phase along the path network (in seconds)
                flow_phase_sec = (u[0] * 0.12 + u[1] * 0.08 + v[0] * 0.04 + v[1] * 0.04)
                s_conn = self._get_scaled_sprite(
                    "path_connector",
                    sprite_box_size,
                    angle=angle,
                    frame=self.get_anim_frame("path_connector", phase_offset=flow_phase_sec),
                )
                if s_conn:
                    self.screen.blit(s_conn, s_conn.get_rect(center=(mid_x, mid_y)))
                    active_path_nodes.add(u)
                    active_path_nodes.add(v)

        if self.last_cache_radius != hex_radius:
            self.scaled_sprite_cache.clear()
            self.last_cache_radius = hex_radius

        # Precompute active enemy screen coordinates
        for enemy in self.enemies:
            q1, r1 = enemy.current_node
            q2, r2 = enemy.target_node
            p1_x = hex_radius * (SQRT3 * q1 + (SQRT3 / 2.0) * r1) + center_x
            p1_y = hex_radius * 1.5 * r1 + center_y
            p2_x = hex_radius * (SQRT3 * q2 + (SQRT3 / 2.0) * r2) + center_x
            p2_y = hex_radius * 1.5 * r2 + center_y
            enemy.pos_px = (
                p1_x + (p2_x - p1_x) * enemy.progress,
                p1_y + (p2_y - p1_y) * enemy.progress,
            )

        # 4. Top Feature Overlays: Spawners / Path Center Hubs / Core Nucleus / Defenses
        mx, my = pygame.mouse.get_pos()

        for coord, node in nodes_dict.items():
            q, r = coord
            if not (r_min <= r <= r_max):
                continue
            px = hex_radius * (SQRT3 * q + (SQRT3 / 2.0) * r) + center_x
            if not (v_min_x <= px <= v_max_x):
                continue
            py = hex_radius * 1.5 * r + center_y
            if not (v_min_y <= py <= v_max_y):
                continue

            blit_x = int(px) - sprite_half_box
            blit_y = int(py) - sprite_half_box
            ntype = node.type

            if coord == core_pos:
                core_frame = self.get_anim_frame("core_nucleus")
                s = self._get_scaled_sprite("core_nucleus", sprite_box_size, frame=core_frame)
                if s: self.screen.blit(s, (blit_x, blit_y))
                if self.core_hit_timer > 0.0:
                    hit_radius = int(hex_radius * (0.8 + self.core_hit_timer * 1.2))
                    pygame.draw.circle(self.screen, (239, 68, 68), (int(px), int(py)), hit_radius, width=2)
            elif ntype == NodeType.SPAWNER:
                spawner_sprite_name = {
                    0: "spawner_acid",
                    1: "spawner_magma",
                    2: "spawner_void",
                }.get(getattr(node, "sub_type", 0) % 3, "spawner_acid")
                # Offset spawner animation phase by location so they don't pulse synchronously
                spawner_phase_sec = (q * 0.35 + r * 0.65)
                s_frame = self.get_anim_frame(spawner_sprite_name, phase_offset=spawner_phase_sec)
                s = self._get_scaled_sprite(spawner_sprite_name, sprite_box_size, frame=s_frame)
                if s: self.screen.blit(s, (blit_x, blit_y))
            elif ntype == NodeType.PATH and coord in active_path_nodes:
                hub_phase_sec = (q * 0.2 + r * 0.15)
                hub_frame = self.get_anim_frame("path_seg_center", phase_offset=hub_phase_sec)
                center_sprite = self._get_scaled_sprite("path_seg_center", sprite_box_size, frame=hub_frame)
                if center_sprite:
                    self.screen.blit(center_sprite, (blit_x, blit_y))
            elif ntype == NodeType.DEFENSE:
                # Rotate upper cannon: track nearest approaching enemy strictly within firing range, else track mouse
                d_stats = TOWER_COMBAT_STATS.get(node.sub_type, TOWER_COMBAT_STATS[DefenseType.TURRET])
                max_range_px = hex_radius * d_stats["range_hex"]
                target_px, target_py = mx, my
                best_dist = float("inf")
                has_enemy_in_range = False
                for enemy in self.enemies:
                    if enemy.is_shrinking or enemy.emerge_progress < 0.3:
                        continue
                    edist = math.hypot(enemy.pos_px[0] - px, enemy.pos_px[1] - py)
                    if edist <= max_range_px and edist < best_dist:
                        best_dist = edist
                        target_px, target_py = enemy.pos_px
                        has_enemy_in_range = True

                dx = target_px - px
                dy = target_py - py
                desired_aim = float((-math.degrees(math.atan2(dy, dx)) - 90) % 360)
                curr_aim = self.defense_angles.get(coord, desired_aim)
                diff = (desired_aim - curr_aim + 180.0) % 360.0 - 180.0
                curr_aim = (curr_aim + diff * (1.0 - math.exp(-12.0 * self.dt))) % 360.0
                self.defense_angles[coord] = curr_aim
                aim_angle = int(round(curr_aim / 2.0) * 2) % 360

                base_sprite_name = {
                    DefenseType.TURRET: "tower_turret_base",
                    DefenseType.ARTILLERY: "tower_artillery_base",
                    DefenseType.PYLON: "tower_pylon_base",
                }.get(node.sub_type, "tower_turret_base")

                defense_sprite_name = {
                    DefenseType.TURRET: "tower_turret",
                    DefenseType.ARTILLERY: "tower_artillery",
                    DefenseType.PYLON: "tower_pylon",
                }.get(node.sub_type, "tower_turret")

                # 1. Blit static foundation base (grounded, not rotating)
                base_surf = self._get_scaled_sprite(base_sprite_name, sprite_box_size, angle=0)
                if base_surf:
                    self.screen.blit(base_surf, base_surf.get_rect(center=(int(px), int(py))))

                # Separate Idle vs Shooting Animation:
                # If shooting timer is active, evaluate shooting recoil animation frame.
                # When idle (no enemies attacked recently), remain rested in idle position (frame 15 / settled).
                shoot_time_remaining = self.defense_shooting_timer.get(coord, 0.0)
                stats = {
                    DefenseType.TURRET: 0.35,
                    DefenseType.ARTILLERY: 0.70,
                    DefenseType.PYLON: 0.40,
                }
                total_shoot_dur = stats.get(node.sub_type, 0.40)
                if shoot_time_remaining > 0:
                    shoot_t = max(0.0, min(1.0, 1.0 - (shoot_time_remaining / total_shoot_dur)))
                    d_frame = int(shoot_t * 19)
                else:
                    # Idle state: calm, settled, resting frame
                    d_frame = 15

                d_s = self._get_scaled_sprite(defense_sprite_name, sprite_box_size, angle=aim_angle, frame=d_frame)
                if d_s:
                    self.screen.blit(d_s, d_s.get_rect(center=(int(px), int(py))))

        # 5. Slimes (Enemies traveling along the path network toward Core)
        for enemy in self.enemies:
            e_px, e_py = enemy.pos_px
            if not (v_min_x <= e_px <= v_max_x and v_min_y <= e_py <= v_max_y):
                continue

            # Slimes are rendered at sprite_box_size so that every sprite pixel on screen
            # is identical in size to tiles, path connectors, and centers (hex_radius / 16.0).
            # Lerped heading angle along path (quantized to 2 degrees for cache performance)
            angle = int(round(enemy.current_angle / 2.0) * 2) % 360

            # Compute emergence or core absorption shrink factors
            if enemy.is_shrinking:
                t_shrink = enemy.shrink_progress
                # Ease-in cubic shrink curve into core center
                shrink_factor = max(0.0, 1.0 - t_shrink ** 1.6)
                alpha = int(255 * max(0.0, 1.0 - t_shrink))
                # Slight attraction glide directly toward core center
                core_px = hex_radius * (SQRT3 * core_pos[0] + (SQRT3 / 2.0) * core_pos[1]) + center_x
                core_py = hex_radius * 1.5 * core_pos[1] + center_y
                e_px = e_px + (core_px - e_px) * (t_shrink * 0.8)
                e_py = e_py + (core_py - e_py) * (t_shrink * 0.8)
                render_box = max(2, int(sprite_box_size * shrink_factor))
            elif enemy.is_emerging:
                t_grow = enemy.emerge_progress
                emerge_factor = min(1.0, max(0.0, 1.0 - (1.0 - t_grow) ** 2.2))
                alpha = int(255 * emerge_factor)
                rise_offset = int((1.0 - emerge_factor) * hex_radius * 0.25)
                e_py = e_py + rise_offset
                render_box = sprite_box_size
            else:
                alpha = 255
                render_box = sprite_box_size

            # Subtle drop shadow beneath slime (scaled when shrinking into core)
            shadow_w = int(hex_radius * 0.70 * (render_box / sprite_box_size))
            shadow_h = int(hex_radius * 0.35 * (render_box / sprite_box_size))
            if shadow_w > 0 and shadow_h > 0 and alpha > 20:
                shadow_surf = pygame.Surface((shadow_w, shadow_h), pygame.SRCALPHA)
                pygame.draw.ellipse(shadow_surf, (0, 0, 0, int(90 * (alpha / 255.0))), (0, 0, shadow_w, shadow_h))
                self.screen.blit(shadow_surf, (int(e_px) - shadow_w // 2, int(e_py) - shadow_h // 2 + int(hex_radius * 0.25)))

            # Animated slime sprite
            s_frame = self.get_anim_frame(enemy.slime_type, phase_offset=enemy.anim_phase)
            s_slime = self._get_scaled_sprite(enemy.slime_type, render_box, angle=angle, frame=s_frame)
            if s_slime:
                slime_rect = s_slime.get_rect(center=(int(e_px), int(e_py)))
                if alpha < 255:
                    faded = s_slime.copy()
                    faded.set_alpha(alpha)
                    self.screen.blit(faded, slime_rect)
                else:
                    self.screen.blit(s_slime, slime_rect)

            # Health bar above slime (only once established and not shrinking into core)
            if not enemy.is_emerging and not enemy.is_shrinking and enemy.health < enemy.max_health:
                bar_w = int(hex_radius * 0.6)
                bar_h = 3
                bx = int(e_px) - bar_w // 2
                by = int(e_py) - int(hex_radius * 0.45) - 4
                hp_ratio = max(0.0, enemy.health / enemy.max_health)
                pygame.draw.rect(self.screen, (30, 30, 30), (bx, by, bar_w, bar_h))
                pygame.draw.rect(self.screen, (239, 68, 68), (bx, by, int(bar_w * hp_ratio), bar_h))

        # 6. Active Projectiles & Laser Beams
        for p in self.projectiles:
            if p["type"] == "laser":
                sx, sy = p["start"]
                tx, ty = p["target_enemy"].pos_px if p["target_enemy"] in self.enemies else p["target_pos"]
                ratio = p["timer"] / p["max_timer"]
                # Pulsing laser beam line
                beam_alpha = int(255 * ratio)
                beam_width = max(2, int(hex_radius * 0.12 * ratio))
                # Outer glow
                pygame.draw.line(self.screen, (16, 185, 129), (int(sx), int(sy)), (int(tx), int(ty)), width=beam_width + 3)
                # Bright optic white core
                pygame.draw.line(self.screen, (240, 253, 244), (int(sx), int(sy)), (int(tx), int(ty)), width=max(1, beam_width - 1))
            elif p["type"] == "bullet":
                bx, by = p["pos"]
                bullet_r = max(2, int(hex_radius * 0.08))
                pygame.draw.circle(self.screen, (56, 189, 248), (int(bx), int(by)), bullet_r)
                pygame.draw.circle(self.screen, (255, 255, 255), (int(bx), int(by)), max(1, bullet_r // 2))
            elif p["type"] == "shell":
                sx, sy = p["pos"]
                shell_r = max(3, int(hex_radius * 0.11))
                pygame.draw.circle(self.screen, (249, 115, 22), (int(sx), int(sy)), shell_r)
                pygame.draw.circle(self.screen, (254, 240, 138), (int(sx), int(sy)), max(1, shell_r // 2))

        # 7. Slime Death Pop / Explosion Effects
        for eff in self.death_effects:
            d_px, d_py = eff["pos"]
            pop_t = eff["progress"]
            pop_frame = int(pop_t * 19)
            s_pop = self._get_scaled_sprite("slime_pop", sprite_box_size, frame=pop_frame)
            if s_pop:
                pop_alpha = int(255 * max(0.0, 1.0 - pop_t))
                if pop_alpha < 255:
                    faded_pop = s_pop.copy()
                    faded_pop.set_alpha(pop_alpha)
                    self.screen.blit(faded_pop, faded_pop.get_rect(center=(int(d_px), int(d_py))))
                else:
                    self.screen.blit(s_pop, s_pop.get_rect(center=(int(d_px), int(d_py))))

        # 6. Mouse Hover Preview
        hover_coord = pixel_to_hex((mx, my), center_x, center_y, hex_radius)
        h_px = hex_radius * (SQRT3 * hover_coord[0] + (SQRT3 / 2.0) * hover_coord[1]) + center_x
        h_py = hex_radius * 1.5 * hover_coord[1] + center_y

        if v_min_x <= h_px <= v_max_x and v_min_y <= h_py <= v_max_y:
            node = g.get_node(hover_coord)
            h_blit_x = int(h_px) - sprite_half_box
            h_blit_y = int(h_py) - sprite_half_box

            if node and node.type == NodeType.DEFENSE:
                s = self._get_scaled_sprite("overlay_selection", sprite_box_size)
                if s: self.screen.blit(s, (h_blit_x, h_blit_y))
            elif node and node.type == NodeType.GROUND:
                s = self._get_scaled_sprite("overlay_hover_valid", sprite_box_size)
                if s: self.screen.blit(s, (h_blit_x, h_blit_y))
            elif node and node.type in (NodeType.PATH, NodeType.CORE, NodeType.SPAWNER):
                s = self._get_scaled_sprite("overlay_hover_invalid", sprite_box_size)
                if s: self.screen.blit(s, (h_blit_x, h_blit_y))

        # 7. UI Overlay (Pure Graph data)
        mode_names = {1: "1 Spawner", 2: "2 Spawners", 3: "3 Spawners"}
        spawners_count = len(g.spawners)
        stuck_count = len(g.stuck_spawners)
        active_cnt = spawners_count - stuck_count
        cap = g.max_spawners_cap

        title_txt = self.header_font.render("PROCEDURAL HEX DEFENSE: PERIMETER FILL & TIP-ONLY FORKING", True, (241, 245, 249))
        mode_txt = self.font.render(
            f"Mode: {mode_names.get(self.current_mode, '')}  |  Core HP: {self.core_hp}/{self.max_core_hp}  |  Slimes: {len(self.enemies)}  |  Step: {g.step_count}  |  Spawners: {spawners_count}/{cap} (Active: {active_cnt})  |  Splits: {'ON' if self.allow_splits else 'OFF'}",
            True, (148, 163, 184)
        )
        help_txt = self.font.render("[Click] Place/Recall Defense  |  [SPACE] Step (+Shift: 10, +Ctrl: 100, +Ctrl+Shift: 1000)  |  [S] Splits  |  [Drag] Pan  |  [Scroll] Zoom", True, (100, 116, 139))

        self.screen.blit(title_txt, (25, 15))
        self.screen.blit(mode_txt, (25, 42))
        self.screen.blit(help_txt, (25, 66))

        # Defense Type Selection Bar: [T] Turret  [A] Artillery  [P] Pylon
        bar_x = 25
        bar_y = 92
        selector_label = self.font.render("Active Defense [T/A/P or TAB]: ", True, (148, 163, 184))
        self.screen.blit(selector_label, (bar_x, bar_y))
        bar_x += selector_label.get_width() + 6

        for dtype in self.defense_types:
            cfg = DEFENSE_CONFIG[dtype]
            is_active = (dtype == self.selected_defense_type)
            badge_text = f" [{cfg['key']}] {cfg['name']} "
            col = cfg["border"] if is_active else (80, 90, 110)
            bg_col = (24, 30, 44) if is_active else (15, 18, 26)
            
            btn_surf = self.font.render(badge_text, True, col)
            btn_rect = pygame.Rect(bar_x, bar_y - 2, btn_surf.get_width() + 4, btn_surf.get_height() + 4)
            pygame.draw.rect(self.screen, bg_col, btn_rect, border_radius=4)
            if is_active:
                pygame.draw.rect(self.screen, cfg["color"], btn_rect, 1, border_radius=4)
            self.screen.blit(btn_surf, (bar_x + 2, bar_y))
            bar_x += btn_rect.width + 10

        pygame.display.flip()

def main():
    game = Game()
    game.run()

if __name__ == "__main__":
    main()
