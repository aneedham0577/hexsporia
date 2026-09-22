import pygame
import math
import random
from collections import deque

# --- CONFIG & COLORS ---
SCREEN_WIDTH, SCREEN_HEIGHT = 900, 750
HEX_RADIUS = 55.0  # Outer radius (center to vertex)
GRID_RADIUS = 3

COLOR_BG = (15, 17, 26)
COLOR_UNREVEALED = (42, 46, 56)         # Fog of war dark grey
COLOR_UNREVEALED_BORDER = (64, 70, 84)  # Medium grey border
COLOR_CORE = (56, 189, 248)             # Sky blue
COLOR_CORE_BORDER = (186, 230, 253)

COLOR_GROUND = (26, 30, 42)              # Revealed neutral open land
COLOR_GROUND_BORDER = (38, 44, 60)       # Neutral border
COLOR_BUILD_PAD = (217, 119, 6)          # Golden/Amber tactical build pad (where defenses can go!)
COLOR_BUILD_PAD_BORDER = (251, 191, 36)  # Bright amber/gold pad border
COLOR_BUILD_PAD_GLOW = (180, 83, 9)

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

class RiverBranch:
    """
    Represents an active advancing branch in the River Tree system.
    Maintains heading momentum, meandering phase, branch depth, and fork timer.
    """
    def __init__(self, tip, heading, phase=0.0, depth=0, color_idx=0):
        self.tip = tip
        self.heading = heading
        self.phase = phase
        self.depth = depth
        self.steps_since_split = 0
        self.color_idx = color_idx


class PathDAGGenerator:
    """
    Option B: River Tree (Branching Delta) Procedural Generator
    - Trunks radiate outward with heading momentum and organic S-curve meandering (sinusoidal).
    - Every branch advances 1 step forward per wave.
    - Fork milestones occur at intervals (e.g. 6-8 steps) splitting into two divergent branches.
    - Nearby branches can merge (confluence) to prevent clumping.
    - Flanking neutral ground tiles are revealed around newly paved paths (1-2 hex buffer),
      giving players clear pockets to place defenses along curves and at forks.
    - Strictly preserves DAG acyclicity: newly paved tiles point inward towards their parent.
    - Blue defenses can be placed and recalled on revealed neutral ground.
    """
    def __init__(self, num_spawners=1, allow_splits=True):
        self.core = (0, 0)
        self.num_spawners = num_spawners
        self.allow_splits = allow_splits
        self.branches = []
        self.reset(self.num_spawners)

    def reset(self, num_spawners=None):
        if num_spawners is not None:
            self.num_spawners = num_spawners

        self.core = (0, 0)
        self.path_tiles = {self.core}
        self.ground_tiles = set()
        self.defense_tiles = set()
        self.dag = {self.core: []}
        self.step_count = 0
        self.dist_to_core = {self.core: 0}
        self.spawner_colors = {}
        self.cached_boundary = set()
        self.cached_camera = None
        self.branches = []

        # Direction mappings for initial trunks
        # HEX_DIRECTIONS: 0:(1, 0), 1:(0, 1), 2:(-1, 1), 3:(-1, 0), 4:(0, -1), 5:(1, -1)
        if self.num_spawners == 1:
            start_headings = [0]
        elif self.num_spawners == 2:
            start_headings = [0, 3]
        else:
            start_headings = [0, 2, 4]

        # Initial trunk paths (2 hexes out from core)
        for idx, heading in enumerate(start_headings):
            dq, dr = HEX_DIRECTIONS[heading]
            p1 = (dq, dr)
            p2 = (dq * 2, dr * 2)

            self.path_tiles.update([p1, p2])
            self.dag[p1] = [self.core]
            self.dag[p2] = [p1]
            self.dist_to_core[p1] = 1
            self.dist_to_core[p2] = 2

            branch = RiverBranch(
                tip=p2,
                heading=heading,
                phase=random.uniform(0, 2 * math.pi),
                depth=0,
                color_idx=idx % len(LANE_COLORS)
            )
            self.branches.append(branch)
            self.spawner_colors[p2] = branch.color_idx

        # Reveal initial flanking neutral ground in radius 2 around core and initial paths
        initial_revealed = set()
        for t in self.path_tiles:
            for n in get_neighbors(t):
                if n not in self.path_tiles:
                    initial_revealed.add(n)
            # Add secondary neighbors around core
            if t == self.core:
                for n1 in get_neighbors(t):
                    for n2 in get_neighbors(n1):
                        if n2 not in self.path_tiles:
                            initial_revealed.add(n2)

        self.ground_tiles = initial_revealed
        self.revealed_tiles = set(self.path_tiles | self.ground_tiles)
        self.spawners = self.get_spawners()

        # Build initial boundary cache
        for t in self.revealed_tiles:
            for n in get_neighbors(t):
                if n not in self.revealed_tiles:
                    self.cached_boundary.add(n)

        all_vis = self.revealed_tiles | self.cached_boundary
        xs = [math.sqrt(3) * q + (math.sqrt(3)/2) * r for q, r in all_vis]
        ys = [(3/2) * r for q, r in all_vis]
        self.cached_camera = [min(xs), max(xs), min(ys), max(ys)]

    def get_revealed_board(self):
        """All tiles that have been revealed (core, path, spawners, ground, defenses)."""
        return self.revealed_tiles

    def get_unrevealed_boundary(self):
        """Grey frontier tiles: maintained incrementally in O(1)."""
        return self.cached_boundary

    def get_spawners(self):
        """Returns all branch tips (the active entry portals of the River Tree)."""
        return [b.tip for b in self.branches]

    def _update_boundary(self, new_hexes):
        """Incrementally updates boundary and camera bounding box in O(|new_hexes|)."""
        for t in new_hexes:
            self.cached_boundary.discard(t)
            for n in get_neighbors(t):
                if n not in self.revealed_tiles:
                    self.cached_boundary.add(n)
                    nx = math.sqrt(3) * n[0] + (math.sqrt(3)/2) * n[1]
                    ny = (3/2) * n[1]
                    if nx < self.cached_camera[0]: self.cached_camera[0] = nx
                    if nx > self.cached_camera[1]: self.cached_camera[1] = nx
                    if ny < self.cached_camera[2]: self.cached_camera[2] = ny
                    if ny > self.cached_camera[3]: self.cached_camera[3] = ny

    def place_defense(self, coord):
        """
        Places or recalls a blue defense on neutral ground:
        - Defenses can only be placed on revealed neutral ground (ground_tiles).
        - Cannot be placed on Core, path tiles, or active spawners.
        - Clicking an occupied defense recalls it.
        - Defenses do NOT reveal fog.
        """
        if coord in self.defense_tiles:
            self.defense_tiles.remove(coord)
            return True

        if coord not in self.ground_tiles or coord in self.path_tiles or coord == self.core:
            return False

        self.defense_tiles.add(coord)
        return True

    def _pick_next_hex(self, current_tip, heading, phase):
        """
        Calculates the next hex coordinate based on heading and sinusoidal meandering bias.
        Evaluates straight, veer left, and veer right options, preferring non-occupied hexes.
        """
        curve = math.sin(phase)
        # Veering preferences based on sinusoidal oscillation
        if curve > 0.35:
            turn_order = [-1, 0, 1]  # Veer left
        elif curve < -0.35:
            turn_order = [1, 0, -1]  # Veer right
        else:
            turn_order = [0, -1, 1]  # Straight

        q, r = current_tip
        curr_dist = hex_distance(current_tip, self.core)

        # 1. Best: Unpaved neighbor strictly farther from core
        for offset in turn_order:
            h = (heading + offset) % 6
            dq, dr = HEX_DIRECTIONS[h]
            cand = (q + dq, r + dr)
            if cand not in self.path_tiles and hex_distance(cand, self.core) > curr_dist:
                return cand, h

        # 2. Good: Unpaved neighbor at equal distance from core (lateral meander)
        for offset in turn_order:
            h = (heading + offset) % 6
            dq, dr = HEX_DIRECTIONS[h]
            cand = (q + dq, r + dr)
            if cand not in self.path_tiles and hex_distance(cand, self.core) == curr_dist:
                return cand, h

        # 3. Check all 6 directions for any unpaved neighbor with dist >= curr_dist
        for offset in [0, 1, -1, 2, -2, 3]:
            h = (heading + offset) % 6
            dq, dr = HEX_DIRECTIONS[h]
            cand = (q + dq, r + dr)
            if cand not in self.path_tiles and hex_distance(cand, self.core) >= curr_dist:
                return cand, h

        # 4. Check all 6 directions for any unpaved neighbor at all
        for offset in [0, 1, -1, 2, -2, 3]:
            h = (heading + offset) % 6
            dq, dr = HEX_DIRECTIONS[h]
            cand = (q + dq, r + dr)
            if cand not in self.path_tiles:
                return cand, h

        # Completely trapped by existing paths: return None
        return None, heading

    def step(self):
        """
        RIVER TREE STEPPING:
        1. Each active branch evaluates fork milestones:
           - If steps_since_split >= 6 (interval L) and splits are allowed,
             forks into two divergent daughter branches (left & right).
        2. Branches advance 1 hex forward via _pick_next_hex (S-curve steering).
        3. DAG edge created: new_hex -> old_tip (inward flow to Core).
        4. Nearby branches landing on the same or neighboring hex can merge (confluence).
        5. Flanking neutral ground tiles are revealed around all newly paved path tiles.
        6. Updates boundary and camera cache.
        """
        self.step_count += 1
        new_branches = []
        newly_revealed = set()
        new_path_hexes = set()
        occupied_by_new_branch = {}

        # Max spawners cap based on step progress (logarithmic / square root limit)
        max_spawners = max(self.num_spawners, int(2 + math.sqrt(self.step_count * 1.5)))

        for branch in self.branches:
            branch.steps_since_split += 1
            branch.phase += 0.45  # Advance wave phase for organic meandering

            should_fork = (
                self.allow_splits and
                branch.steps_since_split >= 6 and
                len(self.branches) < max_spawners and
                branch.depth < 3 and
                random.random() < 0.65
            )

            if should_fork:
                # Fork milestone: split into left (-1) and right (+1) daughter branches
                left_h = (branch.heading - 1) % 6
                right_h = (branch.heading + 1) % 6

                left_next, left_actual_h = self._pick_next_hex(branch.tip, left_h, branch.phase)
                right_next, right_actual_h = self._pick_next_hex(branch.tip, right_h, branch.phase + math.pi)

                # If left and right chose the same hex, adjust right to maintain divergence
                if left_next is not None and left_next == right_next:
                    right_h = (branch.heading + 2) % 6
                    right_next, right_actual_h = self._pick_next_hex(branch.tip, right_h, branch.phase + math.pi)

                daughters = []
                if left_next is not None:
                    daughters.append((left_next, left_actual_h, branch.phase, branch.color_idx))
                if right_next is not None and right_next != left_next:
                    daughters.append((right_next, right_actual_h, branch.phase + math.pi, (branch.color_idx + 1) % len(LANE_COLORS)))

                if daughters:
                    for nxt_coord, nxt_h, nxt_ph, col_idx in daughters:
                        # Register DAG edge from daughter next hex to parent tip
                        self.dag.setdefault(nxt_coord, [])
                        if branch.tip not in self.dag[nxt_coord]:
                            self.dag[nxt_coord].append(branch.tip)

                        self.path_tiles.add(nxt_coord)
                        new_path_hexes.add(nxt_coord)
                        self.ground_tiles.discard(nxt_coord)
                        self.defense_tiles.discard(nxt_coord)
                        self.dist_to_core[nxt_coord] = self.dist_to_core.get(branch.tip, hex_distance(branch.tip, self.core)) + 1

                        new_b = RiverBranch(
                            tip=nxt_coord,
                            heading=nxt_h,
                            phase=nxt_ph,
                            depth=branch.depth + 1,
                            color_idx=col_idx
                        )
                        new_b.steps_since_split = 0
                        new_branches.append(new_b)
                        occupied_by_new_branch[nxt_coord] = new_b
                        self.spawner_colors[nxt_coord] = col_idx
                else:
                    # If both directions blocked, keep branch at current tip
                    new_branches.append(branch)

            else:
                # Normal forward step
                nxt_coord, nxt_h = self._pick_next_hex(branch.tip, branch.heading, branch.phase)

                if nxt_coord is None:
                    # Branch is completely trapped by paths; retire it gracefully
                    continue

                # Confluence / Merge check: if another branch already occupied this hex this step
                if nxt_coord in occupied_by_new_branch:
                    # Merge into the existing branch!
                    existing_b = occupied_by_new_branch[nxt_coord]
                    # Connect to DAG
                    if branch.tip not in self.dag.get(nxt_coord, []):
                        self.dag.setdefault(nxt_coord, []).append(branch.tip)
                    # This branch terminates/merges into existing_b
                    continue

                # Register DAG edge: nxt_coord points to branch.tip
                self.dag.setdefault(nxt_coord, [])
                if branch.tip not in self.dag[nxt_coord]:
                    self.dag[nxt_coord].append(branch.tip)

                self.path_tiles.add(nxt_coord)
                new_path_hexes.add(nxt_coord)
                self.ground_tiles.discard(nxt_coord)
                self.defense_tiles.discard(nxt_coord)
                self.dist_to_core[nxt_coord] = self.dist_to_core.get(branch.tip, hex_distance(branch.tip, self.core)) + 1

                branch.tip = nxt_coord
                branch.heading = nxt_h
                new_branches.append(branch)
                occupied_by_new_branch[nxt_coord] = branch
                self.spawner_colors[nxt_coord] = branch.color_idx

        # If all branches got merged out (rare edge case), preserve at least one
        if not new_branches and self.branches:
            new_branches = [self.branches[0]]

        self.branches = new_branches
        self.spawners = self.get_spawners()

        # Reveal flanking neutral ground around all new path hexes (1-2 hex buffer)
        for p in new_path_hexes:
            newly_revealed.add(p)
            for n in get_neighbors(p):
                if n not in self.path_tiles and n != self.core:
                    self.ground_tiles.add(n)
                    newly_revealed.add(n)
                # Outer flanking buffer (50% chance for organic natural outline)
                for n2 in get_neighbors(n):
                    if n2 not in self.path_tiles and n2 != self.core and random.random() < 0.40:
                        self.ground_tiles.add(n2)
                        newly_revealed.add(n2)

        self.revealed_tiles.update(newly_revealed)

        # Update boundary cache and dynamic camera bounding box
        if newly_revealed:
            self._update_boundary(newly_revealed)

        return True

    def get_path_stats(self):
        """
        Fast DAG analysis: returns for each spawner (dist_to_core, number_of_routes).
        Uses O(1) self.dist_to_core for instant distance lookups.
        """
        stats = []
        for sp in self.spawners:
            d = self.dist_to_core.get(sp, hex_distance(sp, self.core))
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
                    # Glowing defense core
                    pygame.draw.circle(screen, COLOR_DEFENSE_CORE, (int(px), int(py)), max(2, int(hex_radius * 0.28)))
            else:
                # Revealed neutral open terrain (slate/dark ground)
                if is_subpixel:
                    pygame.draw.circle(screen, COLOR_GROUND, (int(px), int(py)), max(1, int(hex_radius)))
                else:
                    poly = [(px + ox, py + oy) for ox, oy in hex_offsets]
                    pygame.draw.polygon(screen, COLOR_GROUND, poly)
                    if draw_borders:
                        pygame.draw.polygon(screen, COLOR_GROUND_BORDER, poly, 1)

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

        # 5. Mouse Hover Preview
        mx, my = pygame.mouse.get_pos()
        hover_coord = pixel_to_hex((mx, my), center_x, center_y, hex_radius)
        h_px, h_py = hex_to_pixel(hover_coord, center_x, center_y, hex_radius)
        if view_min_x <= h_px <= view_max_x and view_min_y <= h_py <= view_max_y and hex_radius > 6:
            h_poly = [(h_px + ox, h_py + oy) for ox, oy in hex_offsets]

            if hover_coord in generator.defense_tiles:
                # Hovering over existing defense: show orange recall outline
                pygame.draw.polygon(screen, (245, 158, 11), h_poly, 2)
            elif hover_coord in generator.ground_tiles:
                # Hovering over neutral ground: show bright cyan/blue build preview
                pygame.draw.polygon(screen, (96, 165, 250), h_poly, 2)
                pygame.draw.circle(screen, (147, 197, 253), (int(h_px), int(h_py)), max(2, int(hex_radius * 0.20)))
            elif hover_coord in generator.path_tiles or hover_coord == generator.core:
                # Path or core: cannot build
                pygame.draw.polygon(screen, (239, 68, 68), h_poly, 1)

        # 6. UI Overlay
        mode_names = {1: "1 Spawner", 2: "2 Spawners", 3: "3 Spawners"}
        title_txt = header_font.render("PROCEDURAL HEX DEFENSE: RIVER TREE (BRANCHING DELTA)", True, (241, 245, 249))
        mode_txt = font.render(f"Mode: {mode_names.get(current_mode, '')}  |  Step: {generator.step_count}  |  Board: {len(generator.revealed_tiles)}  |  Ground: {len(generator.ground_tiles)}  |  Defenses: {len(generator.defense_tiles)}  |  Spawners: {len(generator.spawners)}  |  Splits: {'ON' if generator.allow_splits else 'OFF'}", True, (148, 163, 184))
        help_txt = font.render("[Left Click] Place/Recall Defense  |  [SPACE] Step Wave  |  [S] Toggle Splits  |  [Drag] Pan  |  [Scroll] Zoom", True, (100, 116, 139))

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