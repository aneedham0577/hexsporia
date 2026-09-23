import os
os.environ["PYGAME_HIDE_SUPPORT_PROMPT"] = "1"
import pygame
import math
from pathlib import Path
from enum import IntEnum
from graph import Graph, GraphGenerator, NodeType

class DefenseType(IntEnum):
    TURRET = 0
    ARTILLERY = 1
    PYLON = 2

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
        "name": "Turret",
        "key": "T",
        "color": (59, 130, 246),       # Bright blue
        "border": (147, 197, 253),     # Light blue
        "core": (239, 246, 255),       # White-blue glow
        "shape": "circle",
    },
    DefenseType.ARTILLERY: {
        "name": "Artillery",
        "key": "A",
        "color": (234, 88, 12),        # Fiery orange
        "border": (253, 186, 116),     # Light peach
        "core": (255, 237, 213),       # Warm core glow
        "shape": "triangle",
    },
    DefenseType.PYLON: {
        "name": "Pylon",
        "key": "P",
        "color": (16, 185, 129),       # Emerald green
        "border": (110, 231, 183),     # Mint green
        "core": (209, 250, 229),       # Bright mint core
        "shape": "diamond",
    },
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
        self.raw_sprites = {}  # name -> surface
        self.scaled_sprite_cache = {}
        self.last_cache_radius = -1
        self._load_sprites()

    def _load_sprites(self):
        sprites_dir = Path("sprites")

        # 1. Load static sprites from sprites/static/ or sprites/
        static_dirs = [sprites_dir / "static", sprites_dir]
        for s_dir in static_dirs:
            if s_dir.exists():
                for p in s_dir.glob("*.png"):
                    name = p.stem
                    if name not in self.raw_sprites:
                        self.raw_sprites[name] = pygame.image.load(str(p)).convert_alpha()

        # 2. Load animated object folders (sprites/<object_name>/<frame_idx>.png)
        for item in sprites_dir.iterdir():
            if item.is_dir() and item.name != "static":
                frames = []
                frame_files = sorted(
                    item.glob("*.png"),
                    key=lambda f: int(f.stem) if f.stem.isdigit() else f.stem
                )
                for f_path in frame_files:
                    frames.append(pygame.image.load(str(f_path)).convert_alpha())
                if frames:
                    self.animations[item.name] = frames
                    # Default base frame
                    self.raw_sprites[item.name] = frames[0]

    def _get_scaled_sprite(self, name: str, size: int, angle: int = 0, frame: int = -1):
        size = max(1, int(size))
        actual_frame = -1
        if frame >= 0 and name in self.animations:
            actual_frame = frame % len(self.animations[name])

        key = (name, actual_frame, size, angle)
        if key not in self.scaled_sprite_cache:
            raw = None
            if actual_frame >= 0 and name in self.animations:
                raw = self.animations[name][actual_frame]
            elif name in self.raw_sprites:
                raw = self.raw_sprites[name]

            if raw:
                scaled = pygame.transform.scale(raw, (size, size)) # Use scale for pixel-perfect scaling
                # scaled = pygame.transform.smoothscale(raw, (size, size)) # Use smoothscale for better quality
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
            running = self.handle_events()
            self.render()
            self.clock.tick(60)
        pygame.quit()

    def handle_events(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return False
            elif event.type == pygame.KEYDOWN:
                if event.key in [pygame.K_1, pygame.K_KP1]:
                    self.current_mode = 1
                    self.generator.reset(num_spawners=1)
                    self.auto_fit = True
                elif event.key in [pygame.K_2, pygame.K_KP2]:
                    self.current_mode = 2
                    self.generator.reset(num_spawners=2)
                    self.auto_fit = True
                elif event.key in [pygame.K_3, pygame.K_KP3]:
                    self.current_mode = 3
                    self.generator.reset(num_spawners=3)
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
                        if not self.generator.step():
                            break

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
        mx, my = pygame.mouse.get_pos()
        sprite_box_size = max(2, int(hex_radius * 2.0))
        sprite_half_box = sprite_box_size // 2

        # 1. Fog of War boundary tiles
        # When zoomed way out (tiny hex radius < 4px), skip expensive animated fog boundary
        draw_fog = hex_radius >= 3.5
        if draw_fog:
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

                fog_frame = (now // 300 + q * 2 + r * 3) % 10
                fog_sprite = self._get_scaled_sprite("tile_fog", sprite_box_size, frame=fog_frame)
                if fog_sprite:
                    self.screen.blit(fog_sprite, (int(px) - sprite_half_box, int(py) - sprite_half_box))

        # 2. Base board tiles (Ground, Path tiles underneath paths, spawners, core, defenses)
        nodes_dict = g.nodes
        core_pos = g.core
        s_path = self._get_scaled_sprite("tile_path", sprite_box_size)
        s_ground = self._get_scaled_sprite("tile_ground", sprite_box_size)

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

            if node.type in (NodeType.PATH, NodeType.SPAWNER):
                if s_path: self.screen.blit(s_path, (blit_x, blit_y))
            else:
                if s_ground: self.screen.blit(s_ground, (blit_x, blit_y))

        # 3. Path Connectors
        # When zoomed in (hex_radius >= 6.0), render animated rotated sprites.
        # When zoomed out (hex_radius < 6.0), render crisp anti-aliased green conduit lines for high FPS.
        active_path_nodes = set()
        render_sprite_connectors = hex_radius >= 6.0

        for u, targets in g.dag.items():
            p1_x = hex_radius * (SQRT3 * u[0] + (SQRT3 / 2.0) * u[1]) + center_x
            p1_y = hex_radius * 1.5 * u[1] + center_y
            u_in_view = (v_min_x <= p1_x <= v_max_x and v_min_y <= p1_y <= v_max_y)

            for v in targets:
                p2_x = hex_radius * (SQRT3 * v[0] + (SQRT3 / 2.0) * v[1]) + center_x
                p2_y = hex_radius * 1.5 * v[1] + center_y
                if not (u_in_view or (v_min_x <= p2_x <= v_max_x and v_min_y <= p2_y <= v_max_y)):
                    continue

                active_path_nodes.add(u)
                active_path_nodes.add(v)

                if render_sprite_connectors:
                    du = (v[0] - u[0], v[1] - u[1])
                    angle = self.dir_to_angle.get(du, 0)
                    mid_x = int((p1_x + p2_x) / 2.0)
                    mid_y = int((p1_y + p2_y) / 2.0)
                    flow_phase = (u[0] * 3 + u[1] * 2 + v[0] + v[1]) % 10
                    conn_frame = (now // 180 + flow_phase) % 10

                    s_conn = self._get_scaled_sprite("path_connector", sprite_box_size, angle=angle, frame=conn_frame)
                    if s_conn:
                        self.screen.blit(s_conn, s_conn.get_rect(center=(mid_x, mid_y)))
                else:
                    # High-performance LOD line
                    line_w = max(1, int(hex_radius * 0.45))
                    pygame.draw.line(self.screen, (34, 197, 94), (int(p1_x), int(p1_y)), (int(p2_x), int(p2_y)), line_w)

        # 4. Top Feature Overlays: Path Center Hubs (only when zoomed in enough)
        if hex_radius >= 6.0:
            for coord in active_path_nodes:
                if coord == core_pos:
                    continue
                q, r = coord
                if not (r_min <= r <= r_max):
                    continue
                px = hex_radius * (SQRT3 * q + (SQRT3 / 2.0) * r) + center_x
                if not (v_min_x <= px <= v_max_x):
                    continue
                py = hex_radius * 1.5 * r + center_y
                if not (v_min_y <= py <= v_max_y):
                    continue

                hub_frame = (now // 180 + q * 3 + r * 2) % 10
                center_sprite = self._get_scaled_sprite("path_seg_center", sprite_box_size, frame=hub_frame)
                if center_sprite:
                    self.screen.blit(center_sprite, (int(px) - sprite_half_box, int(py) - sprite_half_box))

        # 5. Core Nucleus
        core_px = hex_radius * (SQRT3 * core_pos[0] + (SQRT3 / 2.0) * core_pos[1]) + center_x
        core_py = hex_radius * 1.5 * core_pos[1] + center_y
        if (v_min_x <= core_px <= v_max_x and v_min_y <= core_py <= v_max_y):
            core_frame = (now // 160) % 10
            s_core = self._get_scaled_sprite("core_nucleus", sprite_box_size, frame=core_frame)
            if s_core:
                self.screen.blit(s_core, (int(core_px) - sprite_half_box, int(core_py) - sprite_half_box))

        # 6. Spawners (iterate directly over g.spawners instead of all 4,000 nodes)
        spawner_frame = (now // 160) % 10
        for coord in g.spawners:
            q, r = coord
            if not (r_min <= r <= r_max):
                continue
            px = hex_radius * (SQRT3 * q + (SQRT3 / 2.0) * r) + center_x
            if not (v_min_x <= px <= v_max_x):
                continue
            py = hex_radius * 1.5 * r + center_y
            if not (v_min_y <= py <= v_max_y):
                continue

            node = nodes_dict.get(coord)
            spawner_sprite_name = {
                0: "spawner_acid",
                1: "spawner_magma",
                2: "spawner_void",
            }.get(getattr(node, "sub_type", 0) % 3 if node else 0, "spawner_acid")

            s_frame = (spawner_frame + q * 2 + r * 4) % 10
            s = self._get_scaled_sprite(spawner_sprite_name, sprite_box_size, frame=s_frame)
            if s:
                self.screen.blit(s, (int(px) - sprite_half_box, int(py) - sprite_half_box))

        # 7. Defenses (iterate directly over g.defense_tiles)
        if g.defense_tiles:
            defense_frame = (now // 220) % 10
            for coord in g.defense_tiles:
                q, r = coord
                if not (r_min <= r <= r_max):
                    continue
                px = hex_radius * (SQRT3 * q + (SQRT3 / 2.0) * r) + center_x
                if not (v_min_x <= px <= v_max_x):
                    continue
                py = hex_radius * 1.5 * r + center_y
                if not (v_min_y <= py <= v_max_y):
                    continue

                dx = mx - px
                dy = my - py
                aim_angle = int((-math.degrees(math.atan2(dy, dx)) - 90)) % 360

                node = nodes_dict.get(coord)
                defense_sprite_name = {
                    DefenseType.TURRET: "tower_turret",
                    DefenseType.ARTILLERY: "tower_artillery",
                    DefenseType.PYLON: "tower_pylon",
                }.get(getattr(node, "sub_type", 0) if node else 0, "tower_turret")

                d_s = self._get_scaled_sprite(defense_sprite_name, sprite_box_size, angle=aim_angle, frame=defense_frame)
                if d_s:
                    self.screen.blit(d_s, d_s.get_rect(center=(int(px), int(py))))

        # 5. Mouse Hover Preview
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

        # 6. UI Overlay (Pure Graph data)
        mode_names = {1: "1 Spawner", 2: "2 Spawners", 3: "3 Spawners"}
        spawners_count = len(g.spawners)
        stuck_count = len(g.stuck_spawners)
        active_cnt = spawners_count - stuck_count
        cap = g.max_spawners_cap

        title_txt = self.header_font.render("PROCEDURAL HEX DEFENSE: PERIMETER FILL & TIP-ONLY FORKING", True, (241, 245, 249))
        mode_txt = self.font.render(
            f"Mode: {mode_names.get(self.current_mode, '')}  |  Step: {g.step_count}  |  Ground: {len(g.ground_tiles)}  |  Defenses: {len(g.defense_tiles)}  |  Spawners: {spawners_count}/{cap} (Active: {active_cnt})  |  Splits: {'ON' if self.allow_splits else 'OFF'}",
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
