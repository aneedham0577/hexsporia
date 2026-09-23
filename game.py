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

        # Sprite cache and directional mapping
        self.dir_to_seg_name = {
            (1, 0): "path_seg_e",
            (0, 1): "path_seg_se",
            (-1, 1): "path_seg_sw",
            (-1, 0): "path_seg_w",
            (0, -1): "path_seg_nw",
            (1, -1): "path_seg_ne",
        }
        self.raw_sprites = {}
        self.scaled_sprite_cache = {}
        self.last_cache_radius = -1
        self._load_sprites()

    def _load_sprites(self):
        sprites_dir = Path("sprites")
        sprite_names = [
            "tile_ground", "tile_fog", "tile_path", "core_nucleus",
            "spawner_acid", "spawner_magma", "spawner_void",
            "tower_turret", "tower_artillery", "tower_pylon",
            "slime_acid", "slime_magma", "slime_void",
            "path_seg_e", "path_seg_se", "path_seg_sw",
            "path_seg_w", "path_seg_nw", "path_seg_ne",
            "overlay_hover_valid", "overlay_hover_invalid",
            "overlay_selection", "overlay_danger_zone",
        ]
        for name in sprite_names:
            img_path = sprites_dir / f"{name}.png"
            if img_path.exists():
                self.raw_sprites[name] = pygame.image.load(str(img_path)).convert_alpha()

    def _get_scaled_sprite(self, name: str, size: int):
        key = (name, size)
        if key not in self.scaled_sprite_cache:
            raw = self.raw_sprites.get(name)
            if raw:
                self.scaled_sprite_cache[key] = pygame.transform.smoothscale(raw, (size, size))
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

        draw_r = max(1.0, hex_radius - 1.0)
        hex_offsets = [(draw_r * ox, draw_r * oy) for ox, oy in self.unit_offsets]
        draw_borders = hex_radius > 8
        is_subpixel = hex_radius <= 3.0

        # Precompute scaled inner offsets
        core_inner_offsets = [(ox * 0.75, oy * 0.75) for ox, oy in hex_offsets] if hex_radius > 10 else None
        spawner_inner_offsets = [(ox * 0.70, oy * 0.70) for ox, oy in hex_offsets] if hex_radius > 8 else None
        road_inner_offsets = [(ox * 0.72, oy * 0.72) for ox, oy in hex_offsets] if hex_radius > 8 else None
        facet_inner_offsets = [(ox * 0.65, oy * 0.65) for ox, oy in hex_offsets] if hex_radius > 16 else None

        # Precompute sprite rendering parameters
        use_sprites = hex_radius >= 12.0
        sprite_box_size = int(hex_radius * 2.0)
        sprite_half_box = sprite_box_size // 2

        # 1. Fog of War boundary tiles (only visible)
        pt_size = max(1, int(hex_radius))
        fog_sprite = self._get_scaled_sprite("tile_fog", sprite_box_size) if use_sprites else None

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

            if fog_sprite:
                self.screen.blit(fog_sprite, (int(px) - sprite_half_box, int(py) - sprite_half_box))
            elif is_subpixel:
                pygame.draw.circle(self.screen, COLOR_UNREVEALED, (int(px), int(py)), pt_size)
            else:
                poly = [(px + ox, py + oy) for ox, oy in hex_offsets]
                pygame.draw.polygon(self.screen, COLOR_UNREVEALED, poly)
                if draw_borders:
                    pygame.draw.polygon(self.screen, COLOR_UNREVEALED_BORDER, poly, 1)

        # 2. Revealed board tiles (only visible)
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

            poly = [(px + ox, py + oy) for ox, oy in hex_offsets]
            ntype = node.type

            if use_sprites:
                blit_x = int(px) - sprite_half_box
                blit_y = int(py) - sprite_half_box

                if coord == core_pos:
                    s = self._get_scaled_sprite("core_nucleus", sprite_box_size)
                    if s: self.screen.blit(s, (blit_x, blit_y))
                elif ntype == NodeType.SPAWNER:
                    spawner_sprite_name = {
                        0: "spawner_acid",
                        1: "spawner_magma",
                        2: "spawner_void",
                    }.get(getattr(node, "sub_type", 0) % 3, "spawner_acid")
                    s = self._get_scaled_sprite(spawner_sprite_name, sprite_box_size)
                    if s: self.screen.blit(s, (blit_x, blit_y))
                elif ntype == NodeType.PATH:
                    s = self._get_scaled_sprite("tile_path", sprite_box_size)
                    if s: self.screen.blit(s, (blit_x, blit_y))
                elif ntype == NodeType.DEFENSE:
                    # Ground base tile underneath defense
                    g_s = self._get_scaled_sprite("tile_ground", sprite_box_size)
                    if g_s: self.screen.blit(g_s, (blit_x, blit_y))

                    defense_sprite_name = {
                        DefenseType.TURRET: "tower_turret",
                        DefenseType.ARTILLERY: "tower_artillery",
                        DefenseType.PYLON: "tower_pylon",
                    }.get(node.sub_type, "tower_turret")
                    d_s = self._get_scaled_sprite(defense_sprite_name, sprite_box_size)
                    if d_s: self.screen.blit(d_s, (blit_x, blit_y))
                else: # Ground tile
                    s = self._get_scaled_sprite("tile_ground", sprite_box_size)
                    if s: self.screen.blit(s, (blit_x, blit_y))

            elif coord == core_pos:
                pygame.draw.polygon(self.screen, (30, 58, 138), poly)
                if core_inner_offsets:
                    inner_poly = [(px + ox, py + oy) for ox, oy in core_inner_offsets]
                    pygame.draw.polygon(self.screen, COLOR_CORE, inner_poly)
                    pygame.draw.polygon(self.screen, COLOR_CORE_BORDER, poly, max(1, int(hex_radius * 0.08)))
                    pygame.draw.circle(self.screen, (255, 255, 255), (int(px), int(py)), max(3, int(hex_radius * 0.25)))
            elif ntype == NodeType.SPAWNER:
                c_info = LANE_COLORS[node.color_idx % len(LANE_COLORS)]
                pygame.draw.polygon(self.screen, c_info["glow"], poly)
                if spawner_inner_offsets:
                    inner_poly = [(px + ox, py + oy) for ox, oy in spawner_inner_offsets]
                    pygame.draw.polygon(self.screen, c_info["portal"], inner_poly)
                    pygame.draw.polygon(self.screen, (255, 255, 255), inner_poly, 1)
            elif ntype == NodeType.PATH:
                if is_subpixel:
                    pygame.draw.circle(self.screen, COLOR_GROUND, (int(px), int(py)), pt_size)
                else:
                    pygame.draw.polygon(self.screen, COLOR_GROUND, poly)
                    if draw_borders:
                        pygame.draw.polygon(self.screen, COLOR_GROUND_BORDER, poly, 1)
                    if road_inner_offsets:
                        inner_road = [(px + ox, py + oy) for ox, oy in road_inner_offsets]
                        pygame.draw.polygon(self.screen, COLOR_PATH_INNER, inner_road)
                        pygame.draw.polygon(self.screen, COLOR_PATH_BORDER, inner_road, 1)
            elif ntype == NodeType.DEFENSE:
                d_cfg = DEFENSE_CONFIG.get(node.sub_type, DEFENSE_CONFIG[DefenseType.TURRET])
                d_col = d_cfg["color"]
                d_bdr = d_cfg["border"]
                d_core = d_cfg["core"]
                d_shape = d_cfg["shape"]

                if is_subpixel:
                    pygame.draw.circle(self.screen, d_col, (int(px), int(py)), pt_size)
                else:
                    pygame.draw.polygon(self.screen, d_col, poly)
                    if draw_borders:
                        pygame.draw.polygon(self.screen, d_bdr, poly, max(1, int(hex_radius * 0.08)))

                    if hex_radius > 8:
                        c_rad = max(3, int(hex_radius * 0.28))
                        if d_shape == "triangle":
                            tri_pts = [
                                (px, py - c_rad * 1.2),
                                (px - c_rad, py + c_rad * 0.8),
                                (px + c_rad, py + c_rad * 0.8)
                            ]
                            pygame.draw.polygon(self.screen, d_core, tri_pts)
                            pygame.draw.polygon(self.screen, (255, 255, 255), tri_pts, 1)
                        elif d_shape == "diamond":
                            dia_pts = [
                                (px, py - c_rad * 1.1),
                                (px + c_rad * 1.1, py),
                                (px, py + c_rad * 1.1),
                                (px - c_rad * 1.1, py)
                            ]
                            pygame.draw.polygon(self.screen, d_core, dia_pts)
                            pygame.draw.polygon(self.screen, (255, 255, 255), dia_pts, 1)
                        else: # circle (turret)
                            pygame.draw.circle(self.screen, d_core, (int(px), int(py)), c_rad)
                            pygame.draw.circle(self.screen, (255, 255, 255), (int(px), int(py)), c_rad, 1)

            else:
                if is_subpixel:
                    pygame.draw.circle(self.screen, COLOR_GROUND, (int(px), int(py)), pt_size)
                else:
                    pygame.draw.polygon(self.screen, COLOR_GROUND, poly)
                    if draw_borders:
                        pygame.draw.polygon(self.screen, COLOR_GROUND_BORDER, poly, 1)
                        if facet_inner_offsets:
                            facet_poly = [(px + ox, py + oy) for ox, oy in facet_inner_offsets]
                            pygame.draw.polygon(self.screen, COLOR_GROUND_INNER, facet_poly)

        # 3. Continuous Road Ribbons / Directional Path Segments
        if hex_radius >= 4:
            draw_arrows = hex_radius >= 14
            road_bed_w = max(4, int(hex_radius * 0.46))
            curb_w = max(2, int(hex_radius * 0.28))
            laser_w = max(1, int(hex_radius * 0.08))
            c_info = LANE_COLORS[0]
            arrow_sz = max(5, int(hex_radius * 0.20)) if draw_arrows else 0

            # Single combined pass for visible edges
            for u, targets in g.dag.items():
                p1_x = hex_radius * (SQRT3 * u[0] + (SQRT3 / 2.0) * u[1]) + center_x
                p1_y = hex_radius * 1.5 * u[1] + center_y
                u_in_view = (v_min_x <= p1_x <= v_max_x and v_min_y <= p1_y <= v_max_y)

                for v in targets:
                    p2_x = hex_radius * (SQRT3 * v[0] + (SQRT3 / 2.0) * v[1]) + center_x
                    p2_y = hex_radius * 1.5 * v[1] + center_y
                    if not (u_in_view or (v_min_x <= p2_x <= v_max_x and v_min_y <= p2_y <= v_max_y)):
                        continue

                    p1 = (p1_x, p1_y)
                    p2 = (p2_x, p2_y)

                    if use_sprites:
                        # Blit directional path segment sprites connecting u to v
                        du = (v[0] - u[0], v[1] - u[1])
                        dv = (u[0] - v[0], u[1] - v[1])

                        seg_u = self.dir_to_seg_name.get(du)
                        if seg_u:
                            s = self._get_scaled_sprite(seg_u, sprite_box_size)
                            if s:
                                self.screen.blit(s, (int(p1_x) - sprite_half_box, int(p1_y) - sprite_half_box))

                        seg_v = self.dir_to_seg_name.get(dv)
                        if seg_v:
                            s = self._get_scaled_sprite(seg_v, sprite_box_size)
                            if s:
                                self.screen.blit(s, (int(p2_x) - sprite_half_box, int(p2_y) - sprite_half_box))

                        if draw_arrows:
                            draw_arrow(self.screen, (255, 255, 255), p1, p2, arrow_size=arrow_sz)
                    else:
                        pygame.draw.line(self.screen, COLOR_PATH_BASE, p1, p2, road_bed_w)
                        pygame.draw.line(self.screen, c_info["glow"], p1, p2, curb_w)
                        pygame.draw.line(self.screen, c_info["path"], p1, p2, laser_w)
                        if draw_arrows:
                            draw_arrow(self.screen, (255, 255, 255), p1, p2, arrow_size=arrow_sz)

        # 4. Spawner Portals & Waypoints (queried from Graph directly; skipped if sprites are drawn)
        if not use_sprites:
            portal_r = max(4, int(hex_radius * 0.32))
            ring_w = max(2, int(hex_radius * 0.06))
            for node_coord in g.spawners:
                node = g.get_node(node_coord)
                if not node or node.type != NodeType.SPAWNER:
                    continue
                pt_x = hex_radius * (SQRT3 * node_coord[0] + (SQRT3 / 2.0) * node_coord[1]) + center_x
                pt_y = hex_radius * 1.5 * node_coord[1] + center_y
                if v_min_x <= pt_x <= v_max_x and v_min_y <= pt_y <= v_max_y:
                    c_idx = getattr(node, "color_idx", 0)
                    c_info = LANE_COLORS[c_idx % len(LANE_COLORS)]
                    pos = (int(pt_x), int(pt_y))
                    pygame.draw.circle(self.screen, c_info["portal"], pos, portal_r, ring_w)
                    pygame.draw.circle(self.screen, (255, 255, 255), pos, max(2, portal_r // 2))

        # 5. Mouse Hover Preview
        mx, my = pygame.mouse.get_pos()
        hover_coord = pixel_to_hex((mx, my), center_x, center_y, hex_radius)
        h_px = hex_radius * (SQRT3 * hover_coord[0] + (SQRT3 / 2.0) * hover_coord[1]) + center_x
        h_py = hex_radius * 1.5 * hover_coord[1] + center_y

        if v_min_x <= h_px <= v_max_x and v_min_y <= h_py <= v_max_y and hex_radius > 6:
            h_poly = [(h_px + ox, h_py + oy) for ox, oy in hex_offsets]
            node = g.get_node(hover_coord)
            h_blit_x = int(h_px) - sprite_half_box
            h_blit_y = int(h_py) - sprite_half_box

            if node and node.type == NodeType.DEFENSE:
                if use_sprites:
                    s = self._get_scaled_sprite("overlay_selection", sprite_box_size)
                    if s: self.screen.blit(s, (h_blit_x, h_blit_y))
                else:
                    pygame.draw.polygon(self.screen, (245, 158, 11), h_poly, 2)
            elif node and node.type == NodeType.GROUND:
                if use_sprites:
                    s = self._get_scaled_sprite("overlay_hover_valid", sprite_box_size)
                    if s: self.screen.blit(s, (h_blit_x, h_blit_y))
                else:
                    cur_cfg = DEFENSE_CONFIG[self.selected_defense_type]
                    pygame.draw.polygon(self.screen, cur_cfg["border"], h_poly, 2)
                    pygame.draw.circle(self.screen, cur_cfg["color"], (int(h_px), int(h_py)), max(2, int(hex_radius * 0.20)))
            elif node and node.type in (NodeType.PATH, NodeType.CORE, NodeType.SPAWNER):
                if use_sprites:
                    s = self._get_scaled_sprite("overlay_hover_invalid", sprite_box_size)
                    if s: self.screen.blit(s, (h_blit_x, h_blit_y))
                else:
                    pygame.draw.polygon(self.screen, (239, 68, 68), h_poly, 1)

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
        help_txt = self.font.render("[Click] Place/Recall Defense  |  [SPACE] Step  |  [S] Splits  |  [Drag] Pan  |  [Scroll] Zoom", True, (100, 116, 139))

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
