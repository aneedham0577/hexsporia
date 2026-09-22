import pygame
import math
import random
from collections import deque

# --- CONFIG & COLORS ---
SCREEN_WIDTH, SCREEN_HEIGHT = 900, 750
HEX_RADIUS = 55.0  # Outer radius (center to vertex)
GRID_RADIUS = 3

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
# Shares the same terrain base as neutral ground so roads seamlessly cut through the landscape
COLOR_PATH_BASE = (28, 33, 46)          # Integrated ground road base
COLOR_PATH_BORDER = (44, 52, 70)        # Road curbing
COLOR_PATH_INNER = (22, 26, 36)         # Inset recessed road bed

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
    Manages organic procedural grid & path expansion:
    1. Circumferential & Perimeter Weighting:
       - Paths are weighted to fill in circles/rings around the Core (contour moves and
         empty-sector bias) rather than blasting out in a single straight line.
    2. Tip-Only Branching:
       - Paths can ONLY fork or branch at the active tips (spawners). No interior sprouting!
    3. Strict Disconnected Path Avoidance:
       - Candidate path moves cannot be adjacent to any existing path tile unless directly
         connected (fork junction or confluence merge). Maintains at least a 1-tile neutral gap.
    4. Non-Decreasing Path Radius:
       - Paths never step back toward the center (r >= cur_r always).
    5. Defenses on Neutral Tiles (Zero Fog/Ground Expansion):
       - Defenses can only be placed on revealed neutral ground (ground_tiles).
       - Placing or removing a defense does NOT expand fog or create new ground tiles.
    """
    def __init__(self, num_spawners=1, allow_splits=True, split_chance=0.30, merge_chance=0.25):
        self.core = (0, 0)
        self.num_spawners = num_spawners
        self.allow_splits = allow_splits
        self.split_chance = split_chance          # Probability an eligible spawner forks at its tip
        self.merge_chance = merge_chance          # Probability adjacent spawners consolidate
        self.reset(self.num_spawners)

    def reset(self, num_spawners=None):
        if num_spawners is not None:
            self.num_spawners = num_spawners

        self.core = (0, 0)
        self.path_tiles = {self.core}
        self.ground_tiles = set()       # Revealed neutral open terrain (where defenses can go)
        self.defense_tiles = set()      # Placed blue defenses
        self.dag = {self.core: []}
        self.step_count = 0
        self.dist_to_core = {self.core: 0}
        self.spawner_colors = {}
        self.stuck_spawners = set()
        self.cached_boundary = set()
        self.cached_camera = None

        # INITIAL BOARD SETUP:
        # Initial starting spokes from Core outward
        if self.num_spawners == 1:
            start_dirs = [HEX_DIRECTIONS[0]]
        elif self.num_spawners == 2:
            start_dirs = [HEX_DIRECTIONS[0], HEX_DIRECTIONS[3]]
        else:
            start_dirs = [HEX_DIRECTIONS[0], HEX_DIRECTIONS[2], HEX_DIRECTIONS[4]]

        initial_spawners = []
        for idx, (dq, dr) in enumerate(start_dirs):
            p1 = (dq, dr)              # Ring 1 path tile
            p2 = (dq * 2, dr * 2)      # Ring 2 spawner tile
            self.path_tiles.add(p1)
            initial_spawners.append(p2)
            self.dag[p1] = [self.core]
            self.dag[p2] = [p1]
            self.dist_to_core[p1] = 1
            self.dist_to_core[p2] = 2
            self.spawner_colors[p2] = idx % len(LANE_COLORS)

        self.spawners = initial_spawners

        # Initial neutral ground:
        # All neighbors of paved path tiles (core and spoke) that are not paths become neutral ground
        initial_ground = set()
        for t in self.path_tiles:
            for n in get_neighbors(t):
                if n not in self.path_tiles and n not in self.spawners and n != self.core:
                    initial_ground.add(n)

        self.ground_tiles = initial_ground

        # Direct tile sets
        self.revealed_tiles = {self.core} | set(self.spawners) | self.path_tiles | self.ground_tiles
        self.cached_boundary = set()
        for t in self.revealed_tiles:
            for n in get_neighbors(t):
                if n not in self.revealed_tiles:
                    self.cached_boundary.add(n)

        # Camera bounding box maintained incrementally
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
        Places or recalls a blue defense:
        - Defenses can ONLY be placed on revealed neutral ground (ground_tiles).
        - Cannot be placed on Core, path tiles, or active spawners.
        - Clicking an occupied defense toggles/recalls it.
        - Defenses do NOT reveal fog and do NOT expand neutral ground.
        """
        if coord in self.defense_tiles:
            self.defense_tiles.remove(coord)
            return True

        if coord not in self.ground_tiles or coord in self.path_tiles or coord in self.spawners or coord == self.core:
            return False

        self.defense_tiles.add(coord)
        return True

    def step(self):
        """
        ORGANIC EXPANSION WITH CIRCUMFERENTIAL FILLING & TIP-ONLY FORKING:
        1. Evaluates candidate moves from active spawner tips only.
        2. Strict Disconnected Path Avoidance: candidate cannot touch any other path tile
           unless directly connected to its parent.
        3. Circumferential & Perimeter Weighting: favors contour moves and empty radial sectors
           around the Core to form rings before shooting off in one direction.
        4. Tip-Only Forking: eligible spawners can bifurcate into two branch tips.
        5. Reveals flanking neutral ground around newly paved path tiles so defense space grows.
        """
        self.step_count += 1
        new_spawners = []
        new_spawner_colors = {}
        newly_revealed = set()
        new_paths_paved = set()

        # Track newly stuck spawners this step
        newly_stuck = set()

        # Dynamic cap on TOTAL spawners (including stuck/dormant ones) scaled to step^(2/3)
        # Guarantees a steady, balanced curve that naturally accommodates lane splits as the board expands
        total_spawners_count = len(self.spawners)
        max_allowed_total_spawners = max(self.num_spawners, int(round(self.step_count ** (2.0 / 3.0))))

        # Precompute angular sectors of existing paths to bias toward empty angular regions around the core
        path_angles = []
        for p in self.path_tiles:
            if p != self.core:
                px = math.sqrt(3) * p[0] + (math.sqrt(3)/2) * p[1]
                py = (3/2) * p[1]
                path_angles.append(math.atan2(py, px))

        def score_candidate(c, source_sp, cur_r, is_explorer):
            """
            Scores a candidate step:
            - Explorer: contour and outward expansion moves only (r >= cur_r).
            - Non-explorers: allowed inward turns (r >= 2) to weave around the core.
            - Sector exploration bonus: rewards moving into angles with fewer existing paths.
            """
            r = hex_distance(c, self.core)
            if is_explorer:
                if r < cur_r:
                    return 0.0
                if r == cur_r:
                    base = 5.0  # Contour wrap along same ring
                else:
                    base = 3.0  # Outward expansion
            else:
                if r == cur_r:
                    base = 5.0  # Contour wrap
                elif r > cur_r:
                    base = 3.0  # Outward move
                else:
                    base = 2.5  # Inward turn meandering back toward core

            # Sector exploration bonus: reward moving into angles with fewer paths
            cx = math.sqrt(3) * c[0] + (math.sqrt(3)/2) * c[1]
            cy = (3/2) * c[1]
            c_ang = math.atan2(cy, cx)

            # Measure angular proximity to existing paths
            if path_angles:
                nearby_paths = sum(1 for a in path_angles if abs((a - c_ang + math.pi) % (2 * math.pi) - math.pi) < 0.75)
                base *= (1.0 / (1.0 + 0.15 * nearby_paths))

            if c not in self.revealed_tiles:
                base *= 1.3  # Preference for exploring fog

            return base

        chosen_this_step = set()

        # DESIGNATE THE "EXPLORER" SPAWNER:
        # Pick the active spawner with maximum distance from Core to pioneer the frontier.
        # If all spawners are stuck (or initially), pick from any available spawner.
        explorer_spawner = None
        eligible_for_explorer = [s for s in self.spawners if s not in self.stuck_spawners]
        if not eligible_for_explorer and self.spawners:
            eligible_for_explorer = self.spawners
        if eligible_for_explorer:
            explorer_spawner = max(eligible_for_explorer, key=lambda s: (hex_distance(s, self.core), abs(s[0]) + abs(s[1])))

        # 1. ADVANCE EXISTING SPAWNERS OR FORK AT TIP
        for old_sp in self.spawners:
            sp_color = self.spawner_colors.get(old_sp, 0)
            old_dist = self.dist_to_core.get(old_sp, 1)
            cur_r = hex_distance(old_sp, self.core)
            is_explorer = (old_sp == explorer_spawner)

            # If already stuck and cannot move, keep it as a dormant spawner without spending moves
            if old_sp in self.stuck_spawners:
                new_spawners.append(old_sp)
                new_spawner_colors[old_sp] = sp_color
                chosen_this_step.add(old_sp)
                continue

            # Available candidate neighbors:
            # - Not in chosen_this_step (no collision with another move this step)
            # - Not in path_tiles, ground_tiles, defense_tiles, core
            #   (A SPAWNER CAN NEVER CONVERT A NEUTRAL TILE TO A PATH!)
            # - Explorer: strictly contour or expanding (r >= cur_r)
            # - Non-explorer: allowed interior turns as long as r >= 2
            # - STRICT DISCONNECTED PATH AVOIDANCE:
            #   No neighbor of c (except old_sp itself) can be an existing path tile or spawner!
            min_r = cur_r if is_explorer else 2
            raw_candidates = [
                n for n in get_neighbors(old_sp)
                if n not in chosen_this_step
                and n not in self.path_tiles
                and n not in self.ground_tiles
                and n not in self.defense_tiles
                and n != self.core
                and hex_distance(n, self.core) >= min_r
            ]

            valid_candidates = []
            for c in raw_candidates:
                # Check neighbors of c (excluding the parent spawner old_sp)
                other_adj_paths = [
                    nbr for nbr in get_neighbors(c)
                    if (nbr in self.path_tiles or nbr in self.spawners or nbr in chosen_this_step) and nbr != old_sp
                ]
                # If c is adjacent to an existing disconnected path or another path chosen this step, reject it!
                if not other_adj_paths:
                    valid_candidates.append(c)

            # If no buffered move, check if a raw candidate bridges/merges into an adjacent path
            is_merge_step = False
            merge_target = None

            if not valid_candidates and raw_candidates:
                bridge_candidates = []
                for c in raw_candidates:
                    adj_paths = [nbr for nbr in get_neighbors(c) if nbr in self.path_tiles and nbr != old_sp]
                    if adj_paths:
                        bridge_candidates.append((c, adj_paths[0]))
                if bridge_candidates:
                    bridge_candidates.sort(key=lambda item: hex_distance(item[0], self.core), reverse=True)
                    c_pick, target_p = bridge_candidates[0]
                    valid_candidates = [c_pick]
                    is_merge_step = True
                    merge_target = target_p

            if not valid_candidates:
                # If completely blocked, check if old_sp itself can merge into any adjacent path tile to retire
                adj_paths = [nbr for nbr in get_neighbors(old_sp) if nbr in self.path_tiles and nbr != old_sp and nbr not in self.dag.get(old_sp, [])]
                if adj_paths:
                    # Retire into adjacent path
                    target_p = adj_paths[0]
                    self.dag.setdefault(old_sp, [])
                    self.dag[old_sp].append(target_p)
                    self.path_tiles.add(old_sp)
                    new_paths_paved.add(old_sp)
                    continue

                # No valid move: mark as stuck spawner (excluded from active spawner limit)
                newly_stuck.add(old_sp)
                new_spawners.append(old_sp)
                new_spawner_colors[old_sp] = sp_color
                chosen_this_step.add(old_sp)
                continue

            # Check if this spawner should fork into two tips!
            # ONLY the explorer is allowed to split into new pioneering branches,
            # and only if total spawners < step^(2/3)!
            fork_pair = None
            if is_explorer and not is_merge_step and self.allow_splits and (total_spawners_count < max_allowed_total_spawners) and (random.random() < self.split_chance):
                # Search for any pair in valid_candidates that are not neighbors
                sorted_cands = sorted(valid_candidates, key=lambda c: score_candidate(c, old_sp, cur_r, is_explorer), reverse=True)
                for i in range(len(sorted_cands)):
                    for j in range(i + 1, len(sorted_cands)):
                        c1, c2 = sorted_cands[i], sorted_cands[j]
                        if c2 not in get_neighbors(c1):
                            fork_pair = [c1, c2]
                            break
                    if fork_pair:
                        break

            if fork_pair:
                # Tip-Only Fork: two non-adjacent divergent candidates
                self.path_tiles.add(old_sp)
                new_paths_paved.add(old_sp)

                for idx, next_sp in enumerate(fork_pair):
                    new_spawners.append(next_sp)
                    newly_revealed.add(next_sp)
                    chosen_this_step.add(next_sp)
                    branch_color = (sp_color + idx) % len(LANE_COLORS)
                    new_spawner_colors[next_sp] = branch_color

                    self.dist_to_core[next_sp] = old_dist + 1
                    self.dag.setdefault(next_sp, [])
                    if old_sp not in self.dag[next_sp]:
                        self.dag[next_sp].append(old_sp)
            elif is_merge_step:
                # Bridge-Merge: spawner steps to c and connects BOTH old_sp and merge_target in DAG!
                next_p = valid_candidates[0]
                self.path_tiles.add(old_sp)
                new_paths_paved.add(old_sp)
                self.path_tiles.add(next_p)
                new_paths_paved.add(next_p)
                newly_revealed.add(next_p)
                chosen_this_step.add(next_p)

                self.dag.setdefault(next_p, [])
                if old_sp not in self.dag[next_p]:
                    self.dag[next_p].append(old_sp)
                if merge_target not in self.dag[next_p]:
                    self.dag[next_p].append(merge_target)

                # This spawner has cleanly merged into the network, retiring gracefully!
            else:
                # Single advance
                weights = [score_candidate(c, old_sp, cur_r, is_explorer) for c in valid_candidates]
                next_sp = random.choices(valid_candidates, weights=weights, k=1)[0]

                self.path_tiles.add(old_sp)
                new_paths_paved.add(old_sp)
                new_spawners.append(next_sp)
                newly_revealed.add(next_sp)
                chosen_this_step.add(next_sp)
                new_spawner_colors[next_sp] = sp_color

                self.dist_to_core[next_sp] = min(
                    self.dist_to_core.get(next_sp, old_dist + 1),
                    old_dist + 1
                )
                self.dag.setdefault(next_sp, [])
                if old_sp not in self.dag[next_sp]:
                    self.dag[next_sp].append(old_sp)

        # 2. DEDUPLICATE & MERGE ADJACENT SPAWNERS (CONFLUENCE)
        seen = set()
        deduped = []
        for s in new_spawners:
            if s not in seen:
                seen.add(s)
                deduped.append(s)

        consolidated = []
        for s in deduped:
            adjacent_existing = [c for c in consolidated if c in get_neighbors(s)]
            if adjacent_existing and random.random() < self.merge_chance:
                target = adjacent_existing[0]
                r_s = hex_distance(s, self.core)
                r_target = hex_distance(target, self.core)
                if r_s >= r_target:
                    consolidated.remove(target)
                    consolidated.append(s)
                    self.path_tiles.add(target)
                    new_paths_paved.add(target)
                    newly_revealed.add(target)
                    self.dag.setdefault(s, [])
                    if target not in self.dag[s]:
                        self.dag[s].append(target)
                else:
                    self.path_tiles.add(s)
                    new_paths_paved.add(s)
                    newly_revealed.add(s)
                    self.dag.setdefault(target, [])
                    if s not in self.dag[target]:
                        self.dag[target].append(s)
            else:
                consolidated.append(s)

        # 3. SET ACTIVE SPAWNERS:
        self.spawners = list(consolidated)
        self.spawner_colors = {s: new_spawner_colors.get(s, self.spawner_colors.get(s, 0)) for s in self.spawners}
        # Update stuck_spawners: keep only those still present in self.spawners
        self.stuck_spawners.update(newly_stuck)
        self.stuck_spawners = {s for s in self.stuck_spawners if s in consolidated}

        # Ensure spawners are not also in path_tiles
        for s in self.spawners:
            self.path_tiles.discard(s)

        # 4. REVEAL NEUTRAL GROUND:
        # Strictly adjacent to newly paved path ends only!
        # This keeps the map corridor-focused and prevents land from sprawling into open sectors.
        spawners_current = set(self.spawners)
        for p in new_paths_paved:
            for n in get_neighbors(p):
                if n not in self.path_tiles and n not in spawners_current and n != self.core:
                    self.ground_tiles.add(n)
                    newly_revealed.add(n)

        # Update revealed tiles & boundary
        self.revealed_tiles.update(newly_revealed)
        self.revealed_tiles.update(self.spawners)
        if newly_revealed:
            self._update_boundary(newly_revealed)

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

        # 1. Draw unrevealed outer boundary tiles (Fog of War) with soft alpha / fade
        if is_subpixel:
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
                    # Soft, faded fog outline that blends toward empty void
                    if draw_borders:
                        pygame.draw.polygon(screen, COLOR_UNREVEALED_BORDER, poly, 1)

        # 2. Draw revealed board tiles with frustum culling
        spawners_set = set(generator.spawners)
        spawner_idx_map = {sp: idx for idx, sp in enumerate(generator.spawners)}

        for coord in revealed_tiles:
            px, py = hex_to_pixel(coord, center_x, center_y, hex_radius)
            if not (view_min_x <= px <= view_max_x and view_min_y <= py <= view_max_y):
                continue

            poly = [(px + ox, py + oy) for ox, oy in hex_offsets]

            if coord == generator.core:
                # Core hub: glowing generator reactor
                pygame.draw.polygon(screen, (30, 58, 138), poly)
                if hex_radius > 10:
                    inner_poly = [(px + ox * 0.75, py + oy * 0.75) for ox, oy in hex_offsets]
                    pygame.draw.polygon(screen, COLOR_CORE, inner_poly)
                    pygame.draw.polygon(screen, COLOR_CORE_BORDER, poly, max(1, int(hex_radius * 0.08)))
                    pygame.draw.circle(screen, (255, 255, 255), (int(px), int(py)), max(3, int(hex_radius * 0.25)))
            elif coord in spawners_set:
                # Spawner portal: glowing rift
                color_idx = generator.spawner_colors.get(coord, 0)
                c_info = LANE_COLORS[color_idx % len(LANE_COLORS)]
                pygame.draw.polygon(screen, c_info["glow"], poly)
                if hex_radius > 8:
                    inner_poly = [(px + ox * 0.70, py + oy * 0.70) for ox, oy in hex_offsets]
                    pygame.draw.polygon(screen, c_info["portal"], inner_poly)
                    pygame.draw.polygon(screen, (255, 255, 255), inner_poly, 1)
            elif coord in generator.path_tiles:
                # Road Tile: shares the neutral ground terrain base, with an inset roadbed
                if is_subpixel:
                    pygame.draw.circle(screen, COLOR_GROUND, (int(px), int(py)), max(1, int(hex_radius)))
                else:
                    # Ground base
                    pygame.draw.polygon(screen, COLOR_GROUND, poly)
                    if draw_borders:
                        pygame.draw.polygon(screen, COLOR_GROUND_BORDER, poly, 1)
                    # Recessed inner road bed
                    if hex_radius > 8:
                        inner_road = [(px + ox * 0.72, py + oy * 0.72) for ox, oy in hex_offsets]
                        pygame.draw.polygon(screen, COLOR_PATH_INNER, inner_road)
                        pygame.draw.polygon(screen, COLOR_PATH_BORDER, inner_road, 1)
            elif coord in generator.defense_tiles:
                # Blue defense tower placement
                if is_subpixel:
                    pygame.draw.circle(screen, COLOR_DEFENSE, (int(px), int(py)), max(1, int(hex_radius)))
                else:
                    pygame.draw.polygon(screen, COLOR_DEFENSE, poly)
                    if draw_borders:
                        pygame.draw.polygon(screen, COLOR_DEFENSE_BORDER, poly, max(1, int(hex_radius * 0.08)))
                    # Glowing defense core
                    pygame.draw.circle(screen, COLOR_DEFENSE_CORE, (int(px), int(py)), max(2, int(hex_radius * 0.28)))
            else:
                # Revealed neutral open terrain (solid slate ground with beveled interior facet)
                if is_subpixel:
                    pygame.draw.circle(screen, COLOR_GROUND, (int(px), int(py)), max(1, int(hex_radius)))
                else:
                    pygame.draw.polygon(screen, COLOR_GROUND, poly)
                    if draw_borders:
                        pygame.draw.polygon(screen, COLOR_GROUND_BORDER, poly, 1)
                        # Subtle beveled plateau center when zoomed in
                        if hex_radius > 16:
                            facet_poly = [(px + ox * 0.65, py + oy * 0.65) for ox, oy in hex_offsets]
                            pygame.draw.polygon(screen, COLOR_GROUND_INNER, facet_poly)

        # 3. Draw Continuous Road Ribbons & High-Tech Path Markings
        if hex_radius >= 4:
            draw_arrows = hex_radius >= 14
            # Multi-layer road ribbon:
            road_bed_w = max(4, int(hex_radius * 0.46))      # Wide paved asphalt road corridor
            curb_w = max(2, int(hex_radius * 0.28))          # High-contrast lane bed
            laser_w = max(1, int(hex_radius * 0.08))         # Vibrant center neon guiding track
            c_info = LANE_COLORS[0]
            arrow_sz = max(5, int(hex_radius * 0.20)) if draw_arrows else 0

            # Pass 1: Draw wide continuous road foundations across connected hexes
            for u, targets in generator.dag.items():
                p1 = hex_to_pixel(u, center_x, center_y, hex_radius)
                for v in targets:
                    p2 = hex_to_pixel(v, center_x, center_y, hex_radius)
                    if (view_min_x <= p1[0] <= view_max_x and view_min_y <= p1[1] <= view_max_y) or \
                       (view_min_x <= p2[0] <= view_max_x and view_min_y <= p2[1] <= view_max_y):
                        # Outer asphalt corridor connecting centers
                        pygame.draw.line(screen, COLOR_PATH_BASE, p1, p2, road_bed_w)
                        # Road shoulder curb edge
                        pygame.draw.line(screen, c_info["glow"], p1, p2, curb_w)

            # Pass 2: Draw glowing center line and navigational chevron arrows
            for u, targets in generator.dag.items():
                p1 = hex_to_pixel(u, center_x, center_y, hex_radius)
                for v in targets:
                    p2 = hex_to_pixel(v, center_x, center_y, hex_radius)
                    if (view_min_x <= p1[0] <= view_max_x and view_min_y <= p1[1] <= view_max_y) or \
                       (view_min_x <= p2[0] <= view_max_x and view_min_y <= p2[1] <= view_max_y):
                        # Center illuminated neon track
                        pygame.draw.line(screen, c_info["path"], p1, p2, laser_w)
                        if draw_arrows:
                            draw_arrow(screen, (255, 255, 255), p1, p2, arrow_size=arrow_sz)

        # 4. Draw Waypoints & Spawner Portals (culled)
        for idx, node in enumerate(generator.spawners):
            pt = hex_to_pixel(node, center_x, center_y, hex_radius)
            if view_min_x <= pt[0] <= view_max_x and view_min_y <= pt[1] <= view_max_y:
                color_idx = generator.spawner_colors.get(node, 0)
                c_info = LANE_COLORS[color_idx % len(LANE_COLORS)]
                portal_r = max(4, int(hex_radius * 0.32))
                # Outer pulsing portal ring
                pygame.draw.circle(screen, c_info["portal"], (int(pt[0]), int(pt[1])), portal_r, max(2, int(hex_radius * 0.06)))
                # Inner energy eye
                pygame.draw.circle(screen, (255, 255, 255), (int(pt[0]), int(pt[1])), max(2, portal_r // 2))

        # Only draw interior path waypoint dots when zoomed in enough to see them
        if hex_radius >= 12:
            for node in generator.path_tiles:
                if node != generator.core:
                    pt = hex_to_pixel(node, center_x, center_y, hex_radius)
                    if view_min_x <= pt[0] <= view_max_x and view_min_y <= pt[1] <= view_max_y:
                        # Subtle embedded road cat's-eye / marker light
                        pygame.draw.circle(screen, (255, 255, 255), (int(pt[0]), int(pt[1])), max(1, int(hex_radius * 0.06)))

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
                # Valid placement spot on neutral ground: show bright cyan/blue build preview
                pygame.draw.polygon(screen, (96, 165, 250), h_poly, 2)
                pygame.draw.circle(screen, (147, 197, 253), (int(h_px), int(h_py)), max(2, int(hex_radius * 0.20)))
            elif hover_coord in generator.path_tiles or hover_coord == generator.core or hover_coord in spawners_set:
                # Path or core: cannot build
                pygame.draw.polygon(screen, (239, 68, 68), h_poly, 1)

        # 6. UI Overlay
        mode_names = {1: "1 Spawner", 2: "2 Spawners", 3: "3 Spawners"}
        active_cnt = len(generator.spawners) - len(generator.stuck_spawners)
        cap = max(generator.num_spawners, int(round(generator.step_count ** (2.0 / 3.0))))
        title_txt = header_font.render("PROCEDURAL HEX DEFENSE: PERIMETER FILL & TIP-ONLY FORKING", True, (241, 245, 249))
        mode_txt = font.render(f"Mode: {mode_names.get(current_mode, '')}  |  Step: {generator.step_count}  |  Ground: {len(generator.ground_tiles)}  |  Defenses: {len(generator.defense_tiles)}  |  Spawners: {len(generator.spawners)}/{cap} (Active: {active_cnt})  |  Splits: {'ON' if generator.allow_splits else 'OFF'}", True, (148, 163, 184))
        help_txt = font.render("[Left Click] Place/Recall Defense (Neutral Ground)  |  [SPACE] Step Wave  |  [S] Toggle Splits  |  [Drag] Pan  |  [Scroll] Zoom", True, (100, 116, 139))

        screen.blit(title_txt, (25, 15))
        screen.blit(mode_txt, (25, 42))
        screen.blit(help_txt, (25, 66))

        # Lane / Paths stats legend (instant DP lookup, 0 lag!)
        path_stats = generator.get_path_stats()
        y_offset = 92
        for i, (sp, dist_c, routes) in enumerate(path_stats[:6]):
            color_idx = generator.spawner_colors.get(sp, 0)
            c_info = LANE_COLORS[color_idx % len(LANE_COLORS)]
            stuck_tag = " [STUCK]" if sp in generator.stuck_spawners else ""
            lane_str = f"Spawner {i+1} at {sp} (Dist {dist_c}){stuck_tag}: {routes} route(s) to core"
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