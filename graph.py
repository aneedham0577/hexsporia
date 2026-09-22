import math
import random
from collections import deque
from enum import Enum

# Pointy-topped hex directions (dq, dr)
HEX_DIRECTIONS = [
    (1, 0), (0, 1), (-1, 1), (-1, 0), (0, -1), (1, -1)
]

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

class NodeType(Enum):
    CORE = "core"
    PATH = "path"
    SPAWNER = "spawner"
    GROUND = "ground"
    DEFENSE = "defense"

class Node:
    """Represents a discrete tile/cell on the hex graph."""
    def __init__(self, coord, node_type=NodeType.GROUND):
        self.coord = coord
        self.type = node_type
        self.dist_to_core = 0
        self.color_idx = 0
        self.is_stuck = False

    @property
    def q(self):
        return self.coord[0]

    @property
    def r(self):
        return self.coord[1]

    def __repr__(self):
        return f"Node({self.coord}, type={self.type.value})"

class Graph:
    """
    Maintains graph topology, tile sets, and DAG edges leading to the Core.
    """
    def __init__(self, core_coord=(0, 0)):
        self.core = core_coord
        self.nodes = {}                 # coord -> Node
        self.path_tiles = set()         # coords of paved paths (including core)
        self.ground_tiles = set()       # revealed neutral open land
        self.defense_tiles = set()      # placed blue defense towers
        self.spawners = []              # list of spawner coords
        self.spawner_colors = {}        # spawner_coord -> int
        self.stuck_spawners = set()     # set of dormant/stuck spawner coords
        self.dag = {}                   # node_coord -> list of target_coords (directed toward core)
        self.dist_to_core = {}          # coord -> int
        self.revealed_tiles = set()     # all revealed tiles
        self.cached_boundary = set()    # unrevealed frontier tiles
        self.cached_camera = [0, 0, 0, 0]

    def add_node(self, coord, node_type=NodeType.GROUND):
        if coord not in self.nodes:
            self.nodes[coord] = Node(coord, node_type)
        else:
            self.nodes[coord].type = node_type
        return self.nodes[coord]

    def remove_node(self, coord):
        if coord in self.nodes:
            del self.nodes[coord]
        self.path_tiles.discard(coord)
        self.ground_tiles.discard(coord)
        self.defense_tiles.discard(coord)
        if coord in self.spawners:
            self.spawners.remove(coord)
        self.stuck_spawners.discard(coord)
        self.dag.pop(coord, None)
        self.dist_to_core.pop(coord, None)
        self.revealed_tiles.discard(coord)

    def get_node(self, coord):
        return self.nodes.get(coord)

    def update_boundary(self, new_hexes):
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
        """Places or recalls a blue defense tower."""
        if coord in self.defense_tiles:
            self.defense_tiles.remove(coord)
            node = self.get_node(coord)
            if node:
                node.type = NodeType.GROUND
            return True

        if coord not in self.ground_tiles or coord in self.path_tiles or coord in self.spawners or coord == self.core:
            return False

        self.defense_tiles.add(coord)
        node = self.add_node(coord, NodeType.DEFENSE)
        return True

    def get_path_stats(self):
        """Fast DAG analysis: returns for each spawner (coord, dist_to_core, number_of_routes)."""
        stats = []
        for sp in self.spawners:
            d = self.dist_to_core.get(sp, hex_distance(sp, self.core))
            routes = len(self.dag.get(sp, [self.core]))
            stats.append((sp, d, routes))
        return stats

class GraphGenerator:
    """
    Procedural organic expansion engine with Circumferential filling,
    Tip-Only forking, Explorer pioneering, and clean Confluence merges.
    """
    def __init__(self, graph=None, num_spawners=1, allow_splits=True, split_chance=0.30, merge_chance=0.25):
        self.num_spawners = num_spawners
        self.allow_splits = allow_splits
        self.split_chance = split_chance
        self.merge_chance = merge_chance
        self.step_count = 0
        self.graph = graph if graph is not None else Graph()
        self.reset(self.num_spawners)

    def reset(self, num_spawners=None):
        if num_spawners is not None:
            self.num_spawners = num_spawners

        self.step_count = 0
        if self.graph is None:
            self.graph = Graph(core_coord=(0, 0))
        g = self.graph

        # Clear existing graph data
        g.core = (0, 0)
        g.nodes.clear()
        g.path_tiles = {g.core}
        g.ground_tiles.clear()
        g.defense_tiles.clear()
        g.spawners.clear()
        g.spawner_colors.clear()
        g.stuck_spawners.clear()
        g.dag = {g.core: []}
        g.dist_to_core = {g.core: 0}
        g.add_node(g.core, NodeType.CORE)

        # Initial spokes
        if self.num_spawners == 1:
            start_dirs = [HEX_DIRECTIONS[0]]
        elif self.num_spawners == 2:
            start_dirs = [HEX_DIRECTIONS[0], HEX_DIRECTIONS[3]]
        else:
            start_dirs = [HEX_DIRECTIONS[0], HEX_DIRECTIONS[2], HEX_DIRECTIONS[4]]

        initial_spawners = []
        for idx, (dq, dr) in enumerate(start_dirs):
            p1 = (dq, dr)
            p2 = (dq * 2, dr * 2)
            g.path_tiles.add(p1)
            g.add_node(p1, NodeType.PATH)

            initial_spawners.append(p2)
            sp_node = g.add_node(p2, NodeType.SPAWNER)
            sp_node.color_idx = idx

            g.dag[p1] = [g.core]
            g.dag[p2] = [p1]
            g.dist_to_core[p1] = 1
            g.dist_to_core[p2] = 2
            g.spawner_colors[p2] = idx

        g.spawners = initial_spawners

        # Initial ground adjacent to core and p1
        initial_ground = set()
        for t in g.path_tiles:
            for n in get_neighbors(t):
                if n not in g.path_tiles and n not in g.spawners and n != g.core:
                    initial_ground.add(n)
                    g.add_node(n, NodeType.GROUND)

        g.ground_tiles = initial_ground
        g.revealed_tiles = {g.core} | set(g.spawners) | g.path_tiles | g.ground_tiles

        g.cached_boundary = set()
        for t in g.revealed_tiles:
            for n in get_neighbors(t):
                if n not in g.revealed_tiles:
                    g.cached_boundary.add(n)

        all_vis = g.revealed_tiles | g.cached_boundary
        xs = [math.sqrt(3) * q + (math.sqrt(3)/2) * r for q, r in all_vis]
        ys = [(3/2) * r for q, r in all_vis]
        g.cached_camera = [min(xs), max(xs), min(ys), max(ys)]

    def step(self):
        """Advances spawners one wave forward."""
        g = self.graph
        if not g.spawners:
            return False

        self.step_count += 1
        new_spawners = []
        new_spawner_colors = {}
        newly_revealed = set()
        new_paths_paved = set()
        newly_stuck = set()

        total_spawners_count = len(g.spawners)
        max_allowed_total_spawners = max(self.num_spawners, int(round(self.step_count ** (2.0 / 3.0))))

        path_angles = []
        for p in g.path_tiles:
            if p != g.core:
                px = math.sqrt(3) * p[0] + (math.sqrt(3)/2) * p[1]
                py = (3/2) * p[1]
                path_angles.append(math.atan2(py, px))

        def score_candidate(c, source_sp, cur_r, is_explorer):
            r = hex_distance(c, g.core)
            if is_explorer:
                if r < cur_r:
                    return 0.0
                if r == cur_r:
                    base = 5.0
                else:
                    base = 3.0
            else:
                if r == cur_r:
                    base = 5.0
                elif r > cur_r:
                    base = 3.0
                else:
                    base = 2.5

            cx = math.sqrt(3) * c[0] + (math.sqrt(3)/2) * c[1]
            cy = (3/2) * c[1]
            c_ang = math.atan2(cy, cx)

            if path_angles:
                nearby_paths = sum(1 for a in path_angles if abs((a - c_ang + math.pi) % (2 * math.pi) - math.pi) < 0.75)
                base *= (1.0 / (1.0 + 0.15 * nearby_paths))

            if c not in g.revealed_tiles:
                base *= 1.3

            return base

        chosen_this_step = set()

        # Designate Explorer spawner
        explorer_spawner = None
        eligible_for_explorer = [s for s in g.spawners if s not in g.stuck_spawners]
        if not eligible_for_explorer and g.spawners:
            eligible_for_explorer = g.spawners
        if eligible_for_explorer:
            explorer_spawner = max(eligible_for_explorer, key=lambda s: (hex_distance(s, g.core), abs(s[0]) + abs(s[1])))

        # 1. Advance existing spawners or fork at tip
        for old_sp in g.spawners:
            sp_color = g.spawner_colors.get(old_sp, 0)
            old_dist = g.dist_to_core.get(old_sp, 1)
            cur_r = hex_distance(old_sp, g.core)
            is_explorer = (old_sp == explorer_spawner)

            if old_sp in g.stuck_spawners:
                new_spawners.append(old_sp)
                new_spawner_colors[old_sp] = sp_color
                chosen_this_step.add(old_sp)
                continue

            min_r = cur_r if is_explorer else 2
            raw_candidates = [
                n for n in get_neighbors(old_sp)
                if n not in chosen_this_step
                and n not in g.path_tiles
                and n not in g.ground_tiles
                and n not in g.defense_tiles
                and n != g.core
                and hex_distance(n, g.core) >= min_r
            ]

            valid_candidates = []
            for c in raw_candidates:
                other_adj_paths = [
                    nbr for nbr in get_neighbors(c)
                    if (nbr in g.path_tiles or nbr in g.spawners or nbr in chosen_this_step) and nbr != old_sp
                ]
                if not other_adj_paths:
                    valid_candidates.append(c)

            is_merge_step = False
            merge_target = None

            if not valid_candidates and raw_candidates:
                bridge_candidates = []
                for c in raw_candidates:
                    adj_paths = [nbr for nbr in get_neighbors(c) if nbr in g.path_tiles and nbr != old_sp]
                    if adj_paths:
                        bridge_candidates.append((c, adj_paths[0]))
                if bridge_candidates:
                    bridge_candidates.sort(key=lambda item: hex_distance(item[0], g.core), reverse=True)
                    c_pick, target_p = bridge_candidates[0]
                    valid_candidates = [c_pick]
                    is_merge_step = True
                    merge_target = target_p

            if not valid_candidates:
                adj_paths = [nbr for nbr in get_neighbors(old_sp) if nbr in g.path_tiles and nbr != old_sp and nbr not in g.dag.get(old_sp, [])]
                if adj_paths:
                    target_p = adj_paths[0]
                    g.dag.setdefault(old_sp, [])
                    g.dag[old_sp].append(target_p)
                    g.path_tiles.add(old_sp)
                    g.add_node(old_sp, NodeType.PATH)
                    new_paths_paved.add(old_sp)
                    continue

                newly_stuck.add(old_sp)
                new_spawners.append(old_sp)
                new_spawner_colors[old_sp] = sp_color
                chosen_this_step.add(old_sp)
                continue

            fork_pair = None
            if is_explorer and not is_merge_step and self.allow_splits and (total_spawners_count < max_allowed_total_spawners) and (random.random() < self.split_chance):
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
                g.path_tiles.add(old_sp)
                g.add_node(old_sp, NodeType.PATH)
                new_paths_paved.add(old_sp)

                for idx, next_sp in enumerate(fork_pair):
                    new_spawners.append(next_sp)
                    newly_revealed.add(next_sp)
                    chosen_this_step.add(next_sp)
                    branch_color = (sp_color + idx) % 3
                    new_spawner_colors[next_sp] = branch_color
                    sp_node = g.add_node(next_sp, NodeType.SPAWNER)
                    sp_node.color_idx = branch_color

                    g.dist_to_core[next_sp] = old_dist + 1
                    g.dag.setdefault(next_sp, [])
                    if old_sp not in g.dag[next_sp]:
                        g.dag[next_sp].append(old_sp)
            elif is_merge_step:
                next_p = valid_candidates[0]
                g.path_tiles.add(old_sp)
                g.add_node(old_sp, NodeType.PATH)
                new_paths_paved.add(old_sp)

                g.path_tiles.add(next_p)
                g.add_node(next_p, NodeType.PATH)
                new_paths_paved.add(next_p)
                newly_revealed.add(next_p)
                chosen_this_step.add(next_p)

                g.dag.setdefault(next_p, [])
                if old_sp not in g.dag[next_p]:
                    g.dag[next_p].append(old_sp)
                if merge_target not in g.dag[next_p]:
                    g.dag[next_p].append(merge_target)
            else:
                weights = [score_candidate(c, old_sp, cur_r, is_explorer) for c in valid_candidates]
                next_sp = random.choices(valid_candidates, weights=weights, k=1)[0]

                g.path_tiles.add(old_sp)
                g.add_node(old_sp, NodeType.PATH)
                new_paths_paved.add(old_sp)

                new_spawners.append(next_sp)
                newly_revealed.add(next_sp)
                chosen_this_step.add(next_sp)
                new_spawner_colors[next_sp] = sp_color
                sp_node = g.add_node(next_sp, NodeType.SPAWNER)
                sp_node.color_idx = sp_color

                g.dist_to_core[next_sp] = min(
                    g.dist_to_core.get(next_sp, old_dist + 1),
                    old_dist + 1
                )
                g.dag.setdefault(next_sp, [])
                if old_sp not in g.dag[next_sp]:
                    g.dag[next_sp].append(old_sp)

        # 2. Deduplicate & Merge adjacent spawners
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
                r_s = hex_distance(s, g.core)
                r_target = hex_distance(target, g.core)
                if r_s >= r_target:
                    consolidated.remove(target)
                    consolidated.append(s)
                    g.path_tiles.add(target)
                    g.add_node(target, NodeType.PATH)
                    new_paths_paved.add(target)
                    newly_revealed.add(target)
                    g.dag.setdefault(s, [])
                    if target not in g.dag[s]:
                        g.dag[s].append(target)
                else:
                    g.path_tiles.add(s)
                    g.add_node(s, NodeType.PATH)
                    new_paths_paved.add(s)
                    newly_revealed.add(s)
                    g.dag.setdefault(target, [])
                    if s not in g.dag[target]:
                        g.dag[target].append(s)
            else:
                consolidated.append(s)

        # 3. Set active spawners
        g.spawners = list(consolidated)
        g.spawner_colors = {s: new_spawner_colors.get(s, g.spawner_colors.get(s, 0)) for s in g.spawners}
        g.stuck_spawners.update(newly_stuck)
        g.stuck_spawners = {s for s in g.stuck_spawners if s in consolidated}

        for s in g.spawners:
            g.path_tiles.discard(s)
            node = g.get_node(s)
            if node:
                node.type = NodeType.SPAWNER
                node.is_stuck = (s in g.stuck_spawners)

        # 4. Reveal neutral ground strictly adjacent to newly paved path ends
        spawners_current = set(g.spawners)
        for p in new_paths_paved:
            for n in get_neighbors(p):
                if n not in g.path_tiles and n not in spawners_current and n != g.core:
                    g.ground_tiles.add(n)
                    g.add_node(n, NodeType.GROUND)
                    newly_revealed.add(n)

        g.revealed_tiles.update(newly_revealed)
        g.revealed_tiles.update(g.spawners)
        if newly_revealed:
            g.update_boundary(newly_revealed)

        return True
