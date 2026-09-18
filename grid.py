import pygame
import math
import random
from collections import deque

# --- CONFIG & COLORS ---
SCREEN_WIDTH, SCREEN_HEIGHT = 900, 750
HEX_RADIUS = 55.0  # Outer radius (center to vertex)
GRID_RADIUS = 3

COLOR_BG = (15, 17, 26)
COLOR_BUILD_TILE = (34, 84, 52)         # Rich buildable green
COLOR_BUILD_BORDER = (52, 128, 80)      # Lighter green border
COLOR_UNREVEALED = (42, 46, 56)         # Subtle dark grey
COLOR_UNREVEALED_BORDER = (64, 70, 84)  # Medium grey border
COLOR_CORE = (56, 189, 248)             # Sky blue
COLOR_CORE_BORDER = (186, 230, 253)

COLOR_DEFENSE = (59, 130, 246)          # Bright defense blue
COLOR_DEFENSE_BORDER = (147, 197, 253)   # Lighter blue border
COLOR_DEFENSE_CORE = (239, 246, 255)     # Glowing white/blue center

# Distinct lane colors
LANE_COLORS = [
    {"path": (244, 63, 94),  "portal": (251, 113, 133), "glow": (159, 18, 57)},   # Rose
    {"path": (234, 179, 8),  "portal": (250, 204, 21),  "glow": (133, 77, 14)},   # Amber
    {"path": (168, 85, 247), "portal": (192, 132, 252), "glow": (88, 28, 135)}    # Violet
]

# Pointy-topped hex directions (dq, dr)
HEX_DIRECTIONS = [
    (1, 0), (0, 1), (-1, 1), (-1, 0), (0, -1), (1, -1)
]

# --- HEX MATH HELPERS ---
def hex_distance(a, b=(0, 0)):
    return (abs(a[0] - b[0]) + abs(a[0] + a[1] - (b[0] + b[1])) + abs(a[1] - b[1])) // 2

def get_neighbors(coord):
    q, r = coord
    return [(q + dq, r + dr) for dq, dr in HEX_DIRECTIONS]

def hex_to_pixel(coord, center_x, center_y, size):
    """Pointy-topped hex coordinate to 2D pixel space."""
    q, r = coord
    x = size * (math.sqrt(3) * q + math.sqrt(3)/2 * r) + center_x
    y = size * (3/2 * r) + center_y
    return (x, y)

def pixel_to_hex(pixel_pos, center_x, center_y, size):
    """Pointy-topped 2D pixel space to rounded (q, r) axial hex coordinate."""
    px, py = pixel_pos
    x = (px - center_x) / size
    y = (py - center_y) / size
    q = (math.sqrt(3) / 3 * x) - (1 / 3 * y)
    r = (2 / 3) * y
    s = -q - r
    
    # Cube rounding
    rq = round(q)
    rr = round(r)
    rs = round(s)
    
    q_diff = abs(rq - q)
    r_diff = abs(rr - r)
    s_diff = abs(rs - s)
    
    if q_diff > r_diff and q_diff > s_diff:
        rq = -rr - rs
    elif r_diff > s_diff:
        rr = -rq - rs
    return (int(rq), int(rr))

def get_hex_polygon(center, size):
    """Calculates the 6 vertices of a pointy-topped hex."""
    cx, cy = center
    points = []
    for i in range(6):
        angle_deg = 60 * i - 30  # Pointy-topped offset
        angle_rad = math.radians(angle_deg)
        points.append((
            cx + size * math.cos(angle_rad),
            cy + size * math.sin(angle_rad)
        ))
    return points

def draw_arrow(screen, color, start_pos, end_pos, arrow_size=10):
    """Draws an arrowhead on a directed edge pointing from start_pos to end_pos."""
    x1, y1 = start_pos
    x2, y2 = end_pos
    dx = x2 - x1
    dy = y2 - y1
    dist = math.hypot(dx, dy)
    if dist < 1e-4:
        return

    # Position the arrow tip along the edge (around 65% of the way to avoid hex centers/dots)
    t = 0.65
    tip_x = x1 + dx * t
    tip_y = y1 + dy * t

    angle = math.atan2(dy, dx)
    angle1 = angle + math.pi - math.radians(28)
    angle2 = angle + math.pi + math.radians(28)

    p1 = (tip_x + arrow_size * math.cos(angle1), tip_y + arrow_size * math.sin(angle1))
    p2 = (tip_x + arrow_size * math.cos(angle2), tip_y + arrow_size * math.sin(angle2))

    pygame.draw.polygon(screen, color, [(tip_x, tip_y), p1, p2])

# --- DAG-BASED PROCEDURAL PATH GENERATOR ---
def generate_hex_board(radius):
    board = set()
    for q in range(-radius, radius + 1):
        r1 = max(-radius, -q - radius)
        r2 = min(radius, -q + radius)
        for r in range(r1, r2 + 1):
            board.add((q, r))
    return board

def validate_dag(dag, spawners, core):
    """
    Validates that dag is acyclic and all spawners can reach the core.
    Returns True if valid DAG leading to core, False otherwise.
    """
    # 1. Check reachability to core from all spawners
    for sp in spawners:
        visited = set()
        queue = deque([sp])
        reached_core = False
        while queue:
            curr = queue.popleft()
            if curr == core:
                reached_core = True
                break
            for nxt in dag.get(curr, []):
                if nxt not in visited:
                    visited.add(nxt)
                    queue.append(nxt)
        if not reached_core:
            return False

    # 2. Check acyclicity (topological sort / cycle detection)
    in_degree = {node: 0 for node in dag}
    for node, neighbors in dag.items():
        for nxt in neighbors:
            in_degree[nxt] = in_degree.get(nxt, 0) + 1

    zero_in = deque([n for n, deg in in_degree.items() if deg == 0])
    visited_count = 0
    while zero_in:
        curr = zero_in.popleft()
        visited_count += 1
        for nxt in dag.get(curr, []):
            in_degree[nxt] -= 1
            if in_degree[nxt] == 0:
                zero_in.append(nxt)

    return visited_count == len(in_degree)

class PathDAGGenerator:
    """
    Manages organic procedural grid & path expansion with strict tile permanence:
    1. Tile states:
       - Core at (0, 0)
       - path_tiles: permanent road tiles (enemies walk on these)
       - build_tiles: permanent green tiles for tower building (NEVER overwritten by path or spawner)
       - spawners: active frontier portals that march OUTWARD into unrevealed (grey) tiles
       - unrevealed (grey) tiles: fog-of-war tiles surrounding the active board
    2. Each step:
       - Every active spawner turns into a permanent path_tile.
       - Each spawner chooses an adjacent UNREVEALED (grey) tile (strictly NOT a build tile or path tile).
       - When a spawner moves to a grey tile, the immediate adjacent unrevealed neighbors
         around the new path/spawner are discovered as permanent GREEN build_tiles!
       - The outer perimeter of those new tiles becomes the next ring of grey unrevealed tiles.
    """
    def __init__(self, num_spawners=1, allow_splits=True, split_chance=0.25, merge_chance=0.25):
        self.core = (0, 0)
        self.num_spawners = num_spawners
        self.allow_splits = allow_splits
        self.split_chance = split_chance          # Probability a spawner branches each step
        self.merge_chance = merge_chance          # Probability adjacent spawners consolidate
        self.reset(self.num_spawners)

    def reset(self, num_spawners=None):
        if num_spawners is not None:
            self.num_spawners = num_spawners

        self.core = (0, 0)
        self.path_tiles = {self.core}
        self.build_tiles = set()
        self.defense_tiles = set()
        self.dag = {self.core: []}
        self.step_count = 0
        self.dist_to_core = {self.core: 0}
        self.spawner_colors = {}
        self.cached_boundary = set()
        self.cached_camera = None

        # The 6 immediate neighbors of the core:
        core_neighbors = get_neighbors(self.core)
        if self.num_spawners == 1:
            self.spawners = [random.choice(core_neighbors)]
        elif self.num_spawners == 2:
            idx = random.randint(0, 5)
            self.spawners = [core_neighbors[idx], core_neighbors[(idx + 3) % 6]]
        else:
            idx = random.randint(0, 1)
            self.spawners = [
                core_neighbors[idx],
                core_neighbors[(idx + 2) % 6],
                core_neighbors[(idx + 4) % 6]
            ]

        # Initial Ring of Green: The non-spawner neighbors of core become initial green build_tiles
        for n in core_neighbors:
            if n not in self.spawners:
                self.build_tiles.add(n)

        # Connect initial spawners to core in DAG, record O(1) distance and assign persistent color
        for idx, sp in enumerate(self.spawners):
            self.dag[sp] = [self.core]
            self.dist_to_core[sp] = 1
            self.spawner_colors[sp] = idx % len(LANE_COLORS)

        # Direct tile sets
        self.revealed_tiles = {self.core} | set(self.spawners) | self.build_tiles
        self.cached_boundary = set()
        for s in self.spawners:
            for n in get_neighbors(s):
                if n not in self.revealed_tiles:
                    self.cached_boundary.add(n)
        for b in self.build_tiles:
            for n in get_neighbors(b):
                if n not in self.revealed_tiles:
                    self.cached_boundary.add(n)

        # Camera bounding box maintained incrementally
        all_vis = self.revealed_tiles | self.cached_boundary
        xs = [math.sqrt(3) * q + (math.sqrt(3)/2) * r for q, r in all_vis]
        ys = [(3/2) * r for q, r in all_vis]
        self.cached_camera = [min(xs), max(xs), min(ys), max(ys)]

    def get_revealed_board(self):
        """All tiles that have been revealed (core, path, spawners, build tiles, defenses)."""
        return self.revealed_tiles

    def get_unrevealed_boundary(self):
        """Grey frontier tiles: maintained incrementally in O(1)."""
        return self.cached_boundary

    def place_defense(self, coord, min_distance=2):
        """
        Places a blue defense on a green build_tile.
        Enforces a minimum distance (default: >= 2, non-adjacent) between defenses
        to prevent clustered deathzones and encourage balanced tactical coverage.
        """
        if coord not in self.build_tiles or coord in self.defense_tiles:
            return False

        # Minimum distance check: cannot place directly adjacent to existing defense
        if any(hex_distance(coord, d) < min_distance for d in self.defense_tiles):
            return False

        self.defense_tiles.add(coord)
        return True

    def step(self):
        """
        Advances the wave:
        - Tiles remain grey unless converted by defenses or Core ring.
        - Spawners advance along paths organically without getting trapped.
        """
        self.step_count += 1
        new_spawners = []
        new_spawner_colors = {}
        newly_revealed = set()

        # Limit spawners to sqrt(step) (never fewer than initial spawners)
        max_allowed_spawners = max(self.num_spawners, int(math.isqrt(self.step_count)))

        # Candidate scoring:
        # - Inward (r < cur_r): 10.0 (strongly pulls spawners close to Core to fill inner space)
        # - Contour (r == cur_r): 3.0 (sweeps along circular perimeter)
        # - Outward (r > cur_r): 1.0 (pushes frontier out when needed)
        # - Mild path repulsion: avoids hugging lanes, leaves room for buildable towers
        def score_candidate(c, old_sp, cur_r):
            r = hex_distance(c, self.core)
            if r < cur_r:
                base = 10.0
            elif r == cur_r:
                base = 3.0
            else:
                base = 1.0

            # Mild path spacing penalty (0.5 multiplier per adjacent path)
            adjacent_paths = sum(1 for n in get_neighbors(c) if n in self.path_tiles and n != old_sp)
            if adjacent_paths > 0:
                base *= (0.5 ** adjacent_paths)

            return base

        # Sequential move selection with immediate tile reservation
        reserved_tiles = set(self.revealed_tiles)
        chosen_spawners_this_step = set()

        for old_sp in self.spawners:
            sp_color = self.spawner_colors.get(old_sp, 0)
            old_dist = self.dist_to_core.get(old_sp, 1)
            cur_r = hex_distance(old_sp, self.core)

            # Available unrevealed, non-reserved neighbors
            grey_candidates = [
                n for n in get_neighbors(old_sp)
                if n not in reserved_tiles and n not in self.revealed_tiles
            ]

            # OPEN-HORIZON GUARANTEE:
            # - Outward or contour moves (r >= cur_r) always have access to the infinite frontier.
            # - Inward moves (r < cur_r) are allowed IF they have >= 2 unrevealed neighbors
            #   (guarantees the spawner enters an open area, never a 1-tile dead-end trap!).
            safe_candidates = []
            for c in grey_candidates:
                r = hex_distance(c, self.core)
                if r >= cur_r:
                    safe_candidates.append(c)
                else:
                    # Check open forward space: candidate must have at least 2 other unrevealed neighbors
                    open_neighbors = sum(1 for n in get_neighbors(c) if n not in self.revealed_tiles and n != old_sp)
                    if open_neighbors >= 2:
                        safe_candidates.append(c)

            valid_candidates = safe_candidates if safe_candidates else grey_candidates

            if not valid_candidates:
                # Fully surrounded by existing tiles: stays active at end of lane
                new_spawners.append(old_sp)
                new_spawner_colors[old_sp] = sp_color
                reserved_tiles.add(old_sp)
                chosen_spawners_this_step.add(old_sp)
                continue

            # Pick primary next spawner move
            weights = [score_candidate(c, old_sp, cur_r) for c in valid_candidates]
            next_sp = random.choices(valid_candidates, weights=weights, k=1)[0]

            # Old spawner moves forward: old_sp becomes path, next_sp becomes active spawner
            self.path_tiles.add(old_sp)

            # Register new spawner
            new_spawners.append(next_sp)
            newly_revealed.add(next_sp)
            reserved_tiles.add(next_sp)
            chosen_spawners_this_step.add(next_sp)
            new_spawner_colors[next_sp] = sp_color

            # DAG connection & distance
            self.dist_to_core[next_sp] = min(
                self.dist_to_core.get(next_sp, old_dist + 1),
                old_dist + 1
            )
            self.dag.setdefault(next_sp, [])
            if old_sp not in self.dag[next_sp]:
                self.dag[next_sp].append(old_sp)

            # Split chance: only allowed if total spawners does NOT exceed sqrt(step_count)
            estimated_spawners = len(new_spawners) + len(self.spawners) - (self.spawners.index(old_sp) + 1)
            can_split = (
                self.allow_splits and
                estimated_spawners < max_allowed_spawners and
                len(valid_candidates) > 1 and
                random.random() < self.split_chance
            )
            if can_split:
                alt_candidates = [c for c in valid_candidates if c != next_sp]
                if alt_candidates:
                    alt_weights = [score_candidate(c, old_sp, cur_r) for c in alt_candidates]
                    alt_sp = random.choices(alt_candidates, weights=alt_weights, k=1)[0]
                    new_spawners.append(alt_sp)
                    newly_revealed.add(alt_sp)
                    reserved_tiles.add(alt_sp)
                    chosen_spawners_this_step.add(alt_sp)
                    new_spawner_colors[alt_sp] = (sp_color + 1) % len(LANE_COLORS)
                    self.dist_to_core[alt_sp] = min(
                        self.dist_to_core.get(alt_sp, old_dist + 1),
                        old_dist + 1
                    )
                    self.dag.setdefault(alt_sp, [])
                    if old_sp not in self.dag[alt_sp]:
                        self.dag[alt_sp].append(old_sp)

            # Reveal green build tiles BEHIND the advancing spawner around old_sp
            # Invariant: Never place green tiles on or adjacent to any active spawner's chosen frontier!
            protected_frontier = set(chosen_spawners_this_step)
            for cs in chosen_spawners_this_step:
                protected_frontier.update(get_neighbors(cs))

            for n in get_neighbors(old_sp):
                if (n not in protected_frontier and 
                    n not in self.path_tiles and 
                    n not in self.spawners and 
                    n not in reserved_tiles and
                    n not in self.revealed_tiles):
                    self.build_tiles.add(n)
                    newly_revealed.add(n)
                    reserved_tiles.add(n)

        # Deduplicate spawners
        seen = set()
        deduped = []
        for s in new_spawners:
            if s not in seen:
                seen.add(s)
                deduped.append(s)

        # Consolidate adjacent active spawners (merge):
        # If live spawner A and live spawner B are neighbors and merge:
        # B's spot becomes a path tile leading into A, while A remains the active spawner at the end of the combined lane.
        consolidated = []
        for s in deduped:
            adjacent_existing = [c for c in consolidated if c in get_neighbors(s)]
            if adjacent_existing and random.random() < self.merge_chance:
                target = adjacent_existing[0]
                # Pave s as path tile connecting into target spawner
                self.path_tiles.add(s)
                newly_revealed.add(s)
                self.dag.setdefault(target, [])
                if s not in self.dag[target]:
                    self.dag[target].append(s)
            else:
                consolidated.append(s)

        # STRICT INVARIANT: The end of EVERY path must be an active spawner!
        # Find all leaf nodes in the DAG (nodes that nothing leads into, i.e., in-degree in reversed DAG = 0)
        nodes_with_parents = set()
        for u, targets in self.dag.items():
            for v in targets:
                nodes_with_parents.add(v)

        spawners_set = set(consolidated)
        for p in list(self.path_tiles):
            if p not in nodes_with_parents and p != self.core:
                spawners_set.add(p)
                self.path_tiles.discard(p)
                if p not in new_spawner_colors:
                    new_spawner_colors[p] = random.randint(0, len(LANE_COLORS) - 1)

        self.spawners = list(spawners_set)
        self.spawner_colors = {s: new_spawner_colors.get(s, self.spawner_colors.get(s, 0)) for s in self.spawners}

        # Update revealed tiles directly
        self.revealed_tiles.update(newly_revealed)
        self.revealed_tiles.update(self.spawners)

        # Incrementally update boundary: only touch newly revealed hexes
        for t in newly_revealed:
            self.cached_boundary.discard(t)
            for n in get_neighbors(t):
                if n not in self.revealed_tiles:
                    self.cached_boundary.add(n)
                    # Expand camera bounds if needed
                    nx = math.sqrt(3) * n[0] + (math.sqrt(3)/2) * n[1]
                    ny = (3/2) * n[1]
                    if nx < self.cached_camera[0]: self.cached_camera[0] = nx
                    if nx > self.cached_camera[1]: self.cached_camera[1] = nx
                    if ny < self.cached_camera[2]: self.cached_camera[2] = ny
                    if ny > self.cached_camera[3]: self.cached_camera[3] = ny

        return True

    def get_path_stats(self):
        """
        Fast DAG analysis: returns for each spawner (dist_to_core, number_of_routes).
        Uses O(1) self.dist_to_core for instant distance lookups!
        """
        stats = []
        for sp in self.spawners:
            d = self.dist_to_core.get(sp, hex_distance(sp, self.core))
            # Number of incoming paths is len(self.dag.get(sp, [])) or 1
            routes = len(self.dag.get(sp, [self.core]))
            stats.append((sp, d, routes))
        return stats

# --- MAIN PYGAME LOOP ---
def main():
    pygame.init()
    screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
    pygame.display.set_caption("Procedural Hex Defense: Organic Spawner Expansion")
    clock = pygame.time.Clock()
    font = pygame.font.SysFont("menlo", 14, bold=True)
    header_font = pygame.font.SysFont("menlo", 19, bold=True)

    current_mode = 1  # 1: 1 Spawner, 2: 2 Spawners, 3: 3 Spawners
    allow_splits = True
    generator = PathDAGGenerator(num_spawners=current_mode, allow_splits=allow_splits)

    # Camera state (pan and zoom)
    auto_fit = True
    user_hex_radius = 35.0
    user_pan_x = SCREEN_WIDTH // 2
    user_pan_y = (SCREEN_HEIGHT // 2) + 30
    is_panning = False
    last_mouse_pos = (0, 0)
    mouse_down_pos = (0, 0)
    has_dragged = False

    running = True
    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key in [pygame.K_1, pygame.K_KP1]:
                    current_mode = 1
                    generator.reset(num_spawners=1)
                    auto_fit = True
                elif event.key in [pygame.K_2, pygame.K_KP2]:
                    current_mode = 2
                    generator.reset(num_spawners=2)
                    auto_fit = True
                elif event.key in [pygame.K_3, pygame.K_KP3]:
                    current_mode = 3
                    generator.reset(num_spawners=3)
                    auto_fit = True
                elif event.key == pygame.K_s:
                    generator.allow_splits = not generator.allow_splits
                elif event.key == pygame.K_r:
                    # Reset camera back to auto-fit
                    auto_fit = True
                elif event.key == pygame.K_SPACE:
                    # Advance step
                    generator.step()

            # Mouse wheel zoom (zooms centered on cursor position)
            elif event.type == pygame.MOUSEWHEEL:
                mx, my = pygame.mouse.get_pos()
                zoom_factor = 1.15 if event.y > 0 else (1.0 / 1.15)

                if auto_fit:
                    # Break out of auto-fit to current actual screen coords
                    auto_fit = False
                    user_hex_radius = hex_radius
                    user_pan_x = center_x
                    user_pan_y = center_y

                new_radius = max(2.0, min(120.0, user_hex_radius * zoom_factor))
                ratio = new_radius / user_hex_radius
                user_pan_x = mx - (mx - user_pan_x) * ratio
                user_pan_y = my - (my - user_pan_y) * ratio
                user_hex_radius = new_radius

            # Mouse interaction: Click to place defense, drag to pan
            elif event.type == pygame.MOUSEBUTTONDOWN:
                if event.button == 1:  # Left click (could be click to place or start drag)
                    is_panning = True
                    last_mouse_pos = event.pos
                    mouse_down_pos = event.pos
                    has_dragged = False
                    if auto_fit:
                        auto_fit = False
                        user_hex_radius = hex_radius
                        user_pan_x = center_x
                        user_pan_y = center_y
                elif event.button in (2, 3):  # Middle or Right drag
                    is_panning = True
                    last_mouse_pos = event.pos
                    if auto_fit:
                        auto_fit = False
                        user_hex_radius = hex_radius
                        user_pan_x = center_x
                        user_pan_y = center_y

            elif event.type == pygame.MOUSEBUTTONUP:
                if event.button == 1:
                    is_panning = False
                    # If mouse didn't drag, treat as click to place defense!
                    if not has_dragged:
                        clicked_hex = pixel_to_hex(event.pos, center_x, center_y, hex_radius)
                        generator.place_defense(clicked_hex)
                elif event.button in (2, 3):
                    is_panning = False

            elif event.type == pygame.MOUSEMOTION:
                if is_panning:
                    dx = event.pos[0] - last_mouse_pos[0]
                    dy = event.pos[1] - last_mouse_pos[1]
                    if abs(event.pos[0] - mouse_down_pos[0]) > 4 or abs(event.pos[1] - mouse_down_pos[1]) > 4:
                        has_dragged = True
                    user_pan_x += dx
                    user_pan_y += dy
                    last_mouse_pos = event.pos

        # --- DYNAMIC CAMERA COMPUTATION ---
        revealed_tiles = generator.get_revealed_board()
        unrevealed_boundary = generator.get_unrevealed_boundary()

        if auto_fit:
            min_x, max_x, min_y, max_y = generator.cached_camera
            span_w = (max_x - min_x) + 2.5
            span_h = (max_y - min_y) + 2.5

            avail_w = SCREEN_WIDTH - 80
            avail_h = SCREEN_HEIGHT - 130
            hex_radius = min(55.0, min(avail_w / max(1.0, span_w), avail_h / max(1.0, span_h)))

            mid_unit_x = (min_x + max_x) / 2.0
            mid_unit_y = (min_y + max_y) / 2.0
            center_x = (SCREEN_WIDTH // 2) - (mid_unit_x * hex_radius)
            center_y = ((SCREEN_HEIGHT // 2) + 30) - (mid_unit_y * hex_radius)
        else:
            hex_radius = user_hex_radius
            center_x = user_pan_x
            center_y = user_pan_y

        # --- DRAWING ---
        screen.fill(COLOR_BG)

        # Frustum culling bounds with 2-tile margin
        margin = hex_radius * 2.5
        view_min_x = -margin
        view_max_x = SCREEN_WIDTH + margin
        view_min_y = -margin
        view_max_y = SCREEN_HEIGHT + margin

        # Precompute the 6 polygon vertex offsets for pointy-topped hexes (60 * i - 30 degrees)
        draw_r = max(1.0, hex_radius - 1.0)
        hex_offsets = [
            (draw_r * math.cos(math.radians(60 * i - 30)), draw_r * math.sin(math.radians(60 * i - 30)))
            for i in range(6)
        ]
        draw_borders = hex_radius > 8
        is_subpixel = hex_radius <= 3.0

        # 1. Draw unrevealed outer boundary tiles (grey) with frustum culling
        if is_subpixel:
            # When zoomed far out, draw fast 1-2px circles instead of 6-point polygons
            pt_size = max(1, int(hex_radius))
            for coord in unrevealed_boundary:
                px, py = hex_to_pixel(coord, center_x, center_y, hex_radius)
                if view_min_x <= px <= view_max_x and view_min_y <= py <= view_max_y:
                    pygame.draw.circle(screen, COLOR_UNREVEALED, (int(px), int(py)), pt_size)
        else:
            for coord in unrevealed_boundary:
                px, py = hex_to_pixel(coord, center_x, center_y, hex_radius)
                if view_min_x <= px <= view_max_x and view_min_y <= py <= view_max_y:
                    poly = [(px + ox, py + oy) for ox, oy in hex_offsets]
                    pygame.draw.polygon(screen, COLOR_UNREVEALED, poly)
                    if draw_borders:
                        pygame.draw.polygon(screen, COLOR_UNREVEALED_BORDER, poly, 1)

        # 2. Draw revealed board tiles with frustum culling
        spawners_set = set(generator.spawners)
        spawner_idx_map = {sp: idx for idx, sp in enumerate(generator.spawners)}

        for coord in revealed_tiles:
            px, py = hex_to_pixel(coord, center_x, center_y, hex_radius)
            if not (view_min_x <= px <= view_max_x and view_min_y <= py <= view_max_y):
                continue

            if coord == generator.core:
                poly = [(px + ox, py + oy) for ox, oy in hex_offsets]
                pygame.draw.polygon(screen, COLOR_CORE, poly)
                if hex_radius > 10:
                    pygame.draw.polygon(screen, COLOR_CORE_BORDER, poly, max(1, int(hex_radius * 0.08)))
                    pygame.draw.circle(screen, (255, 255, 255), (int(px), int(py)), max(2, int(hex_radius * 0.2)))
            elif coord in spawners_set:
                poly = [(px + ox, py + oy) for ox, oy in hex_offsets]
                color_idx = generator.spawner_colors.get(coord, 0)
                c_info = LANE_COLORS[color_idx % len(LANE_COLORS)]
                pygame.draw.polygon(screen, c_info["portal"], poly)
                if hex_radius > 10:
                    pygame.draw.polygon(screen, c_info["path"], poly, 2)
            elif coord in generator.path_tiles:
                if is_subpixel:
                    pygame.draw.circle(screen, LANE_COLORS[0]["glow"], (int(px), int(py)), max(1, int(hex_radius)))
                else:
                    poly = [(px + ox, py + oy) for ox, oy in hex_offsets]
                    pygame.draw.polygon(screen, LANE_COLORS[0]["glow"], poly)
                    if hex_radius > 10:
                        pygame.draw.polygon(screen, LANE_COLORS[0]["path"], poly, 1)
            elif coord in generator.defense_tiles:
                # Blue defense tower placement
                if is_subpixel:
                    pygame.draw.circle(screen, COLOR_DEFENSE, (int(px), int(py)), max(1, int(hex_radius)))
                else:
                    poly = [(px + ox, py + oy) for ox, oy in hex_offsets]
                    pygame.draw.polygon(screen, COLOR_DEFENSE, poly)
                    if draw_borders:
                        pygame.draw.polygon(screen, COLOR_DEFENSE_BORDER, poly, max(1, int(hex_radius * 0.08)))
                    # Core defense structure
                    pygame.draw.circle(screen, COLOR_DEFENSE_CORE, (int(px), int(py)), max(2, int(hex_radius * 0.28)))
            else:
                # Permanent revealed buildable terrain tile (green)
                if is_subpixel:
                    pygame.draw.circle(screen, COLOR_BUILD_TILE, (int(px), int(py)), max(1, int(hex_radius)))
                else:
                    poly = [(px + ox, py + oy) for ox, oy in hex_offsets]
                    pygame.draw.polygon(screen, COLOR_BUILD_TILE, poly)
                    if draw_borders:
                        pygame.draw.polygon(screen, COLOR_BUILD_BORDER, poly, 1)

        # 3. Draw DAG Directed Edges & Inward-Facing Arrows (culled)
        if hex_radius >= 4:
            draw_arrows = hex_radius >= 12
            glow_w = max(2, int(hex_radius * 0.20))
            path_w = max(1, int(hex_radius * 0.08))
            c_info = LANE_COLORS[0]
            arrow_sz = max(5, int(hex_radius * 0.22)) if draw_arrows else 0

            for u, targets in generator.dag.items():
                p1 = hex_to_pixel(u, center_x, center_y, hex_radius)
                for v in targets:
                    p2 = hex_to_pixel(v, center_x, center_y, hex_radius)
                    # Cull edge if both ends are off-screen
                    if (view_min_x <= p1[0] <= view_max_x and view_min_y <= p1[1] <= view_max_y) or \
                       (view_min_x <= p2[0] <= view_max_x and view_min_y <= p2[1] <= view_max_y):
                        pygame.draw.line(screen, c_info["glow"], p1, p2, glow_w)
                        pygame.draw.line(screen, c_info["path"], p1, p2, path_w)
                        if draw_arrows:
                            draw_arrow(screen, (255, 255, 255), p1, p2, arrow_size=arrow_sz)

        # 4. Draw Waypoints & Spawner Portals (culled)
        for idx, node in enumerate(generator.spawners):
            pt = hex_to_pixel(node, center_x, center_y, hex_radius)
            if view_min_x <= pt[0] <= view_max_x and view_min_y <= pt[1] <= view_max_y:
                color_idx = generator.spawner_colors.get(node, 0)
                c_info = LANE_COLORS[color_idx % len(LANE_COLORS)]
                portal_r = max(3, int(hex_radius * 0.28))
                pygame.draw.circle(screen, c_info["portal"], (int(pt[0]), int(pt[1])), portal_r, 2)
                pygame.draw.circle(screen, (255, 255, 255), (int(pt[0]), int(pt[1])), max(1, portal_r // 2))

        # Only draw interior path waypoint dots when zoomed in enough to see them
        if hex_radius >= 8:
            for node in generator.path_tiles:
                if node != generator.core:
                    pt = hex_to_pixel(node, center_x, center_y, hex_radius)
                    if view_min_x <= pt[0] <= view_max_x and view_min_y <= pt[1] <= view_max_y:
                        pygame.draw.circle(screen, (255, 255, 255), (int(pt[0]), int(pt[1])), max(1, int(hex_radius * 0.08)))

        # 5. UI Overlay
        mode_names = {1: "1 Spawner", 2: "2 Spawners", 3: "3 Spawners"}
        title_txt = header_font.render("PROCEDURAL HEX DEFENSE: ORGANIC EXPANSION", True, (241, 245, 249))
        mode_txt = font.render(f"Step: {generator.step_count}  |  Green Buildable: {len(generator.build_tiles)}  |  Blue Defenses: {len(generator.defense_tiles)}  |  Spawners: {len(generator.spawners)}  |  Splits: {'ON' if generator.allow_splits else 'OFF'}", True, (148, 163, 184))
        help_txt = font.render("[Left Click] Place Blue Defense  |  [SPACE] Step Wave  |  [Drag] Pan  |  [Scroll] Zoom  |  [R] Reset Cam", True, (100, 116, 139))

        screen.blit(title_txt, (25, 15))
        screen.blit(mode_txt, (25, 42))
        screen.blit(help_txt, (25, 66))

        # Lane / Paths stats legend (instant DP lookup, 0 lag!)
        path_stats = generator.get_path_stats()
        y_offset = 92
        for i, (sp, dist_c, routes) in enumerate(path_stats[:6]):
            color_idx = generator.spawner_colors.get(sp, 0)
            c_info = LANE_COLORS[color_idx % len(LANE_COLORS)]
            lane_str = f"Spawner {i+1} at {sp} (Dist {dist_c}): {routes} route(s) to core"
            lane_surf = font.render(lane_str, True, c_info["portal"])
            screen.blit(lane_surf, (25, y_offset))
            y_offset += 20
        if len(path_stats) > 6:
            extra_surf = font.render(f"...and {len(path_stats) - 6} more spawners", True, (148, 163, 184))
            screen.blit(extra_surf, (25, y_offset))

        pygame.display.flip()
        clock.tick(60)

    pygame.quit()

if __name__ == "__main__":
    main()