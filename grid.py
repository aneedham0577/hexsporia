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
    def __init__(self, num_spawners=1, allow_splits=True):
        self.core = (0, 0)
        self.num_spawners = num_spawners
        self.allow_splits = allow_splits
        self.reset(self.num_spawners)

    def reset(self, num_spawners=None):
        if num_spawners is not None:
            self.num_spawners = num_spawners

        self.core = (0, 0)
        self.path_tiles = {self.core}
        self.build_tiles = set()
        self.dag = {self.core: []}
        self.step_count = 0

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

        # The non-spawner neighbors of core become permanent initial green build_tiles
        for n in core_neighbors:
            if n not in self.spawners:
                self.build_tiles.add(n)

        # Connect initial spawners to core in DAG
        for sp in self.spawners:
            self.dag[sp] = [self.core]

    def get_revealed_board(self):
        """All tiles that have been revealed (core, path, spawners, and build tiles)."""
        return {self.core} | self.path_tiles | set(self.spawners) | self.build_tiles

    def get_unrevealed_boundary(self):
        """Grey frontier tiles: all unrevealed hexes adjacent to any revealed tile."""
        revealed = self.get_revealed_board()
        grey = set()
        for tile in revealed:
            for n in get_neighbors(tile):
                if n not in revealed:
                    grey.add(n)
        return grey

    def expand_build_territory(self):
        """
        Detects any grey unrevealed tiles that are TOTALLY ENCLOSED by green build tiles.
        
        Algorithm:
        1. Green build tiles are the walls.
        2. Everything else (outside world, unrevealed grey, active spawners, paths, core)
           is traversable space.
        3. Flood-fill from the outer bounding perimeter inwards through non-build tiles.
        4. Any grey tile that cannot be reached from the outside without crossing GREEN tiles
           is completely sealed in by green build tiles (an interior pocket), and gets filled.
        """
        if not self.build_tiles:
            return False

        revealed = self.get_revealed_board()
        min_q = min(t[0] for t in revealed) - 2
        max_q = max(t[0] for t in revealed) + 2
        min_r = min(t[1] for t in revealed) - 2
        max_r = max(t[1] for t in revealed) + 2

        # 1. Outer boundary seeds
        outside_seed = set()
        for q in range(min_q, max_q + 1):
            outside_seed.add((q, min_r))
            outside_seed.add((q, max_r))
        for r in range(min_r, max_r + 1):
            outside_seed.add((min_q, r))
            outside_seed.add((max_q, r))

        # 2. Flood-fill from outside:
        # Green build tiles act as solid walls.
        # Grey unrevealed, paths, and spawners are open traversable space.
        reached_from_outside = set()
        q_flood = deque()
        for pt in outside_seed:
            if pt not in self.build_tiles:
                reached_from_outside.add(pt)
                q_flood.append(pt)

        while q_flood:
            curr = q_flood.popleft()
            for n in get_neighbors(curr):
                if min_q <= n[0] <= max_q and min_r <= n[1] <= max_r:
                    if n not in self.build_tiles and n not in reached_from_outside:
                        reached_from_outside.add(n)
                        q_flood.append(n)

        # 3. Any GREY tile inside the bounding envelope that could NOT be reached
        # from the outside is completely trapped/enclosed by green build tiles!
        enclosed_lakes = set()
        for q in range(min_q + 1, max_q):
            for r in range(min_r + 1, max_r):
                pt = (q, r)
                # If it's not build_tiles, not path_tiles, not core, and not spawner -> it's grey
                if pt not in revealed and pt not in reached_from_outside:
                    enclosed_lakes.add(pt)

        if enclosed_lakes:
            self.build_tiles.update(enclosed_lakes)
            return True
        return False

    def step(self):
        """
        Advances the wave:
        1. Spawners turn into permanent path tiles.
        2. Spawners can ONLY step into grey (unrevealed) tiles (NEVER green build tiles).
        3. Adjacent unrevealed tiles around the new road become revealed green build tiles.
        4. Fills enclosed holes/pockets to give a buffer of build tiles.
        """
        self.step_count += 1
        new_spawners = []
        claimed_this_step = set()
        revealed_before_step = self.get_revealed_board()

        # Precompute current shortest path distance to core for all path tiles
        dist_to_core = {self.core: 0}
        q = deque([self.core])
        # Inverted dag: who points to node
        incoming = {}
        for u, targets in self.dag.items():
            for v in targets:
                incoming.setdefault(v, []).append(u)
        while q:
            curr = q.popleft()
            for prev in incoming.get(curr, []):
                if prev not in dist_to_core:
                    dist_to_core[prev] = dist_to_core[curr] + 1
                    q.append(prev)

        for old_sp in self.spawners:
            # 1. Candidate tiles: MUST BE DIRECTLY ADJACENT UNREVEALED (GREY) TILES ONLY!
            # Allow choosing grey tiles even if another spawner chose it this step (to enable MERGING!)
            grey_candidates = [
                n for n in get_neighbors(old_sp)
                if n not in revealed_before_step
            ]

            # If there are no adjacent grey tiles, this spawner is done!
            # It has reached its natural end and stays right here forever (no teleporting).
            if not grey_candidates:
                new_spawners.append(old_sp)
                continue

            # 3. Spawner has open grey tiles, so it advances!
            # Pave its previous position as a permanent path tile
            self.path_tiles.add(old_sp)

            # Pick outward step into an adjacent grey tile.
            # If two spawners pick the same tile, they MERGE together into one spawner!
            next_sp = random.choice(grey_candidates)
            new_spawners.append(next_sp)

            # Connect enemy directed route: next_sp -> old_sp
            # If next_sp already exists from another merging spawner, enemies can flow through both paths!
            self.dag.setdefault(next_sp, [])
            if old_sp not in self.dag[next_sp]:
                self.dag[next_sp].append(old_sp)

            # 3. Reveal green build tiles BEHIND the spawner around the paved road (old_sp)
            for n in get_neighbors(old_sp):
                if n != next_sp and n != old_sp and n not in self.path_tiles and n not in self.spawners:
                    self.build_tiles.add(n)

            # Optional split: when an advancing spawner has multiple open grey tiles,
            # it can branch into a second adjacent grey tile (provided it's not already crowded)
            if self.allow_splits and len(grey_candidates) > 1 and random.random() < 0.20:
                alt_candidates = [c for c in grey_candidates if c != next_sp]
                if alt_candidates:
                    alt_sp = random.choice(alt_candidates)
                    new_spawners.append(alt_sp)
                    self.dag.setdefault(alt_sp, [])
                    if old_sp not in self.dag[alt_sp]:
                        self.dag[alt_sp].append(old_sp)

        # Ensure active spawners are NEVER marked as build tiles
        for s in new_spawners:
            self.build_tiles.discard(s)
            # Also clear immediate neighbors of new spawners so they aren't choked by split/step buffers
            # (only the path behind old_sp was meant to be buffered)

        # Deduplicate: merging spawners that moved to the exact same tile consolidate into one
        seen = set()
        deduped = []
        for s in new_spawners:
            if s not in seen:
                seen.add(s)
                deduped.append(s)

        # Also consolidate spawners that are directly adjacent neighbors on the frontier:
        # If spawner A and spawner B are neighbors and both active, merge B into A!
        consolidated = []
        for s in deduped:
            # Check if an already consolidated spawner is immediately adjacent
            adjacent_existing = [c for c in consolidated if c in get_neighbors(s)]
            if adjacent_existing and random.random() < 0.40:
                # Merge s into adjacent spawner: transfer connections so no path is disconnected
                target = adjacent_existing[0]
                for prev in self.dag.get(s, []):
                    if prev not in self.dag.setdefault(target, []):
                        self.dag[target].append(prev)
                # Remove s from DAG leaf
                self.dag.pop(s, None)
                self.build_tiles.add(s)  # The absorbed spot becomes build space
            else:
                consolidated.append(s)

        self.spawners = consolidated

        # 4. Organically expand green build buffers and fill interior pockets
        self.expand_build_territory()
        return True

    def get_path_stats(self):
        """
        Fast DAG analysis without exponential DFS recursion (avoids frame lag).
        Returns for each spawner: (distance_to_core, number_of_distinct_routes).
        """
        # Dynamic programming count of routes to core
        # In this DAG, all paths flow node -> ... -> core
        num_routes = {self.core: 1}
        dist_to_core = {self.core: 0}

        # Topological traversal
        queue = deque([self.core])
        # Build inverted dag: who steps INTO node
        incoming = {}
        for u, targets in self.dag.items():
            for v in targets:
                incoming.setdefault(v, []).append(u)

        visited = {self.core}
        while queue:
            curr = queue.popleft()
            for prev in incoming.get(curr, []):
                num_routes[prev] = num_routes.get(prev, 0) + num_routes[curr]
                dist_to_core[prev] = dist_to_core.get(curr, 0) + 1
                if prev not in visited:
                    visited.add(prev)
                    queue.append(prev)

        stats = []
        for sp in self.spawners:
            d = dist_to_core.get(sp, hex_distance(sp, self.core))
            routes = num_routes.get(sp, 1)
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

    running = True
    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key in [pygame.K_1, pygame.K_KP1]:
                    current_mode = 1
                    generator.reset(num_spawners=1)
                elif event.key in [pygame.K_2, pygame.K_KP2]:
                    current_mode = 2
                    generator.reset(num_spawners=2)
                elif event.key in [pygame.K_3, pygame.K_KP3]:
                    current_mode = 3
                    generator.reset(num_spawners=3)
                elif event.key == pygame.K_s:
                    generator.allow_splits = not generator.allow_splits
                elif event.key == pygame.K_SPACE:
                    # Advance step: spawners turn into path tiles and extend to brand new tiles
                    generator.step()

        # --- DYNAMIC CAMERA & AUTO-ZOOM TO FIT ORGANIC SHAPE ---
        revealed_tiles = generator.get_revealed_board()
        unrevealed_boundary = generator.get_unrevealed_boundary()
        all_visible_tiles = revealed_tiles | unrevealed_boundary

        # Calculate bounding box of all visible hexes in raw unit coordinates
        xs = [math.sqrt(3) * q + (math.sqrt(3)/2) * r for q, r in all_visible_tiles]
        ys = [(3/2) * r for q, r in all_visible_tiles]
        min_x, max_x = min(xs), max(xs)
        min_y, max_y = min(ys), max(ys)

        span_w = (max_x - min_x) + 2.5
        span_h = (max_y - min_y) + 2.5

        avail_w = SCREEN_WIDTH - 80
        avail_h = SCREEN_HEIGHT - 130
        hex_radius = min(55.0, min(avail_w / max(1.0, span_w), avail_h / max(1.0, span_h)))

        # Center the organic cluster in the viewport
        mid_unit_x = (min_x + max_x) / 2.0
        mid_unit_y = (min_y + max_y) / 2.0
        center_x = (SCREEN_WIDTH // 2) - (mid_unit_x * hex_radius)
        center_y = ((SCREEN_HEIGHT // 2) + 30) - (mid_unit_y * hex_radius)

        # --- DRAWING ---
        screen.fill(COLOR_BG)

        # 1. Collect all directed edges in the DAG (u -> v where enemies walk u -> v -> core)
        dag_edges = []
        for u, targets in generator.dag.items():
            for v in targets:
                dag_edges.append((u, v))

        # 2. Draw Hex Grid Tiles
        # Draw unrevealed outer boundary tiles first (grey)
        for coord in unrevealed_boundary:
            px, py = hex_to_pixel(coord, center_x, center_y, hex_radius)
            poly = get_hex_polygon((px, py), max(1, hex_radius - 1))
            pygame.draw.polygon(screen, COLOR_UNREVEALED, poly)
            if hex_radius > 8:
                pygame.draw.polygon(screen, COLOR_UNREVEALED_BORDER, poly, 1)

        # Draw revealed board tiles
        for coord in revealed_tiles:
            px, py = hex_to_pixel(coord, center_x, center_y, hex_radius)
            poly = get_hex_polygon((px, py), max(1, hex_radius - 1))

            if coord == generator.core:
                pygame.draw.polygon(screen, COLOR_CORE, poly)
                if hex_radius > 10:
                    pygame.draw.polygon(screen, COLOR_CORE_BORDER, poly, max(1, int(hex_radius * 0.08)))
                    pygame.draw.circle(screen, (255, 255, 255), (int(px), int(py)), max(2, int(hex_radius * 0.2)))
            elif coord in generator.spawners:
                c_info = LANE_COLORS[generator.spawners.index(coord) % len(LANE_COLORS)]
                pygame.draw.polygon(screen, c_info["portal"], poly)
                if hex_radius > 10:
                    pygame.draw.polygon(screen, c_info["path"], poly, 2)
            elif coord in generator.path_tiles:
                c_info = LANE_COLORS[0]
                pygame.draw.polygon(screen, c_info["glow"], poly)
                if hex_radius > 10:
                    pygame.draw.polygon(screen, c_info["path"], poly, 1)
            else:
                # Permanent revealed buildable terrain tile (green)
                pygame.draw.polygon(screen, COLOR_BUILD_TILE, poly)
                if hex_radius > 8:
                    pygame.draw.polygon(screen, COLOR_BUILD_BORDER, poly, 1)

        # 3. Draw DAG Directed Edges & Inward-Facing Arrows
        for u, v in dag_edges:
            p1 = hex_to_pixel(u, center_x, center_y, hex_radius)
            p2 = hex_to_pixel(v, center_x, center_y, hex_radius)
            c_info = LANE_COLORS[0]

            # Glowing wide back-line
            glow_w = max(2, int(hex_radius * 0.20))
            path_w = max(1, int(hex_radius * 0.08))
            pygame.draw.line(screen, c_info["glow"], p1, p2, glow_w)
            pygame.draw.line(screen, c_info["path"], p1, p2, path_w)

            # Directional arrow pointing inward from u (spawner side) to v (core side)
            if hex_radius >= 12:
                draw_arrow(screen, (255, 255, 255), p1, p2, arrow_size=max(5, int(hex_radius * 0.22)))

        # 4. Draw Waypoints & Spawner Portals
        all_nodes = set(generator.path_tiles) | set(generator.spawners)
        for node in all_nodes:
            pt = hex_to_pixel(node, center_x, center_y, hex_radius)
            if node in generator.spawners:
                c_info = LANE_COLORS[generator.spawners.index(node) % len(LANE_COLORS)]
                portal_r = max(4, int(hex_radius * 0.28))
                pygame.draw.circle(screen, c_info["portal"], (int(pt[0]), int(pt[1])), portal_r, 2)
                pygame.draw.circle(screen, (255, 255, 255), (int(pt[0]), int(pt[1])), max(2, portal_r // 2))
            elif node != generator.core:
                # Split node indicator if path branches
                branches = [k for k, vs in generator.dag.items() if node in vs]
                if len(branches) > 1:
                    pygame.draw.circle(screen, (250, 204, 21), (int(pt[0]), int(pt[1])), max(3, int(hex_radius * 0.16)), 2)
                if hex_radius > 10:
                    pygame.draw.circle(screen, (255, 255, 255), (int(pt[0]), int(pt[1])), max(1, int(hex_radius * 0.08)))

        # 5. UI Overlay
        mode_names = {1: "1 Spawner", 2: "2 Spawners", 3: "3 Spawners"}
        title_txt = header_font.render("PROCEDURAL HEX DEFENSE: ORGANIC EXPANSION", True, (241, 245, 249))
        mode_txt = font.render(f"Step: {generator.step_count}  |  Buildable Tiles (Green): {len(generator.build_tiles)}  |  Spawners: {len(generator.spawners)}  |  Splits: {'ON' if generator.allow_splits else 'OFF'}", True, (148, 163, 184))
        help_txt = font.render("[SPACE] Step  |  [1/2/3] Reset  |  [S] Splits  |  [Green] Build Tiles  [Grey] Unrevealed", True, (100, 116, 139))

        screen.blit(title_txt, (25, 15))
        screen.blit(mode_txt, (25, 42))
        screen.blit(help_txt, (25, 66))

        # Lane / Paths stats legend (instant DP lookup, 0 lag!)
        path_stats = generator.get_path_stats()
        y_offset = 92
        for i, (sp, dist_c, routes) in enumerate(path_stats[:6]):
            c_info = LANE_COLORS[i % len(LANE_COLORS)]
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