import math
import random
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

# --- NODE HIERARCHY & SUBTYPES ---

class NodeType(Enum):
    CORE = "core"
    PATH = "path"
    SPAWNER = "spawner"
    GROUND = "ground"
    DEFENSE = "defense"

class SpawnerType(Enum):
    SWARM = 0     # Rose / Quick wave
    ASSAULT = 1   # Amber / Heavy units
    VOID = 2      # Violet / Flying or shielded units

class DefenseType(Enum):
    TURRET = "turret"       # Standard rapid-fire defense
    ARTILLERY = "artillery" # Long-range siege defense
    PYLON = "pylon"         # Buff / support energy conduit

class Node:
    """Base class for any cell/tile on the hex grid."""
    def __init__(self, coord, node_type=NodeType.GROUND, sub_type=None):
        self.coord = coord
        self.type = node_type
        self.sub_type = sub_type
        self.dist_to_core = 0

    @property
    def q(self):
        return self.coord[0]

    @property
    def r(self):
        return self.coord[1]

    def __repr__(self):
        return f"{self.__class__.__name__}({self.coord}, sub_type={self.sub_type})"

class CoreNode(Node):
    def __init__(self, coord):
        super().__init__(coord, node_type=NodeType.CORE)

class GroundNode(Node):
    def __init__(self, coord):
        super().__init__(coord, node_type=NodeType.GROUND)

class PathNode(Node):
    def __init__(self, coord):
        super().__init__(coord, node_type=NodeType.PATH)

class SpawnerNode(Node):
    def __init__(self, coord, sub_type=SpawnerType.SWARM):
        if isinstance(sub_type, int):
            types = list(SpawnerType)
            sub_type = types[sub_type % len(types)]
        super().__init__(coord, node_type=NodeType.SPAWNER, sub_type=sub_type)
        self.is_stuck = False

    @property
    def color_idx(self):
        return self.sub_type.value if isinstance(self.sub_type, SpawnerType) else 0

class DefenseNode(Node):
    def __init__(self, coord, sub_type=DefenseType.TURRET):
        super().__init__(coord, node_type=NodeType.DEFENSE, sub_type=sub_type)

# --- GRAPH STRUCTURE ---

class Graph:
    """
    Maintains graph topology, typed nodes, and DAG routing edges.
    """
    def __init__(self, core_coord=(0, 0)):
        self.core = core_coord
        self.nodes = {}                 # coord -> Node
        self.dag = {}                   # coord -> list of target_coords (directed toward core)
        self.dist_to_core = {}          # coord -> int
        self.cached_boundary = set()    # unrevealed frontier coords
        self.cached_camera = [0, 0, 0, 0]
        self.step_count = 0
        self.max_spawners_cap = 1

        # Indexed sets for fast O(1) rendering queries on huge boards
        self.path_tiles = set()
        self.ground_tiles = set()
        self.defense_tiles = set()
        self.spawners = []
        self.stuck_spawners = set()

    def clear(self):
        """Clears all nodes and indexed sets."""
        self.nodes.clear()
        self.dag.clear()
        self.dist_to_core.clear()
        self.path_tiles.clear()
        self.ground_tiles.clear()
        self.defense_tiles.clear()
        self.spawners.clear()
        self.stuck_spawners.clear()
        self.cached_boundary.clear()

    @property
    def revealed_tiles(self):
        return self.nodes.keys()

    def set_node(self, coord, node):
        prev = self.nodes.get(coord)
        if prev:
            if prev.type in (NodeType.PATH, NodeType.CORE): self.path_tiles.discard(coord)
            elif prev.type == NodeType.GROUND: self.ground_tiles.discard(coord)
            elif prev.type == NodeType.DEFENSE: self.defense_tiles.discard(coord)
            elif prev.type == NodeType.SPAWNER:
                if coord in self.spawners: self.spawners.remove(coord)
                self.stuck_spawners.discard(coord)

        self.nodes[coord] = node
        if node.type in (NodeType.PATH, NodeType.CORE): self.path_tiles.add(coord)
        elif node.type == NodeType.GROUND: self.ground_tiles.add(coord)
        elif node.type == NodeType.DEFENSE: self.defense_tiles.add(coord)
        elif node.type == NodeType.SPAWNER:
            self.spawners.append(coord)
            if getattr(node, 'is_stuck', False):
                self.stuck_spawners.add(coord)
        return node

    def get_node(self, coord):
        return self.nodes.get(coord)

    def add_edge(self, from_coord, to_coord):
        """Adds a directed DAG route edge (from_coord -> to_coord)."""
        self.dag.setdefault(from_coord, [])
        if to_coord not in self.dag[from_coord]:
            self.dag[from_coord].append(to_coord)

    def pave_path(self, coord):
        """Paves a path tile at coord."""
        return self.set_node(coord, PathNode(coord))

    def update_boundary(self, new_hexes):
        """Incrementally updates boundary and camera bounding box in O(|new_hexes|)."""
        revealed = self.revealed_tiles
        for t in new_hexes:
            self.cached_boundary.discard(t)
            for n in get_neighbors(t):
                if n not in revealed:
                    self.cached_boundary.add(n)
                    nx = math.sqrt(3) * n[0] + (math.sqrt(3)/2) * n[1]
                    ny = (3/2) * n[1]
                    if nx < self.cached_camera[0]: self.cached_camera[0] = nx
                    if nx > self.cached_camera[1]: self.cached_camera[1] = nx
                    if ny < self.cached_camera[2]: self.cached_camera[2] = ny
                    if ny > self.cached_camera[3]: self.cached_camera[3] = ny

    def place_defense(self, coord, sub_type=DefenseType.TURRET):
        """Places or recalls a defense node."""
        node = self.get_node(coord)
        if node and node.type == NodeType.DEFENSE:
            self.set_node(coord, GroundNode(coord))
            return True

        if not node or node.type != NodeType.GROUND:
            return False

        self.set_node(coord, DefenseNode(coord, sub_type=sub_type))
        return True

    def get_path_stats(self):
        """Fast DAG analysis: returns for each spawner (coord, dist_to_core, number_of_routes)."""
        stats = []
        for sp in self.spawners:
            d = self.dist_to_core.get(sp, hex_distance(sp, self.core))
            routes = len(self.dag.get(sp, [self.core]))
            stats.append((sp, d, routes))
        return stats

# --- PROCEDURAL GENERATION ENGINE ---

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
        g.step_count = 0
        g.max_spawners_cap = self.num_spawners

        g.core = (0, 0)
        g.clear()
        g.dag = {g.core: []}
        g.dist_to_core = {g.core: 0}
        g.set_node(g.core, CoreNode(g.core))

        if self.num_spawners == 1:
            start_dirs = [HEX_DIRECTIONS[0]]
        elif self.num_spawners == 2:
            start_dirs = [HEX_DIRECTIONS[0], HEX_DIRECTIONS[3]]
        else:
            start_dirs = [HEX_DIRECTIONS[0], HEX_DIRECTIONS[2], HEX_DIRECTIONS[4]]

        spawner_types = list(SpawnerType)
        for idx, (dq, dr) in enumerate(start_dirs):
            p1, p2 = (dq, dr), (dq * 2, dr * 2)
            g.pave_path(p1)
            g.set_node(p2, SpawnerNode(p2, sub_type=spawner_types[idx % len(spawner_types)]))
            g.add_edge(p1, g.core)
            g.add_edge(p2, p1)
            g.dist_to_core[p1] = 1
            g.dist_to_core[p2] = 2

        # Initial neutral ground adjacent to paved paths
        for t in list(g.path_tiles):
            for n in get_neighbors(t):
                if n not in g.nodes:
                    g.set_node(n, GroundNode(n))

        g.cached_boundary = {n for t in g.revealed_tiles for n in get_neighbors(t) if n not in g.nodes}
        all_vis = g.revealed_tiles | g.cached_boundary
        xs = [math.sqrt(3) * q + (math.sqrt(3)/2) * r for q, r in all_vis]
        ys = [(3/2) * r for q, r in all_vis]
        g.cached_camera = [min(xs), max(xs), min(ys), max(ys)]

    def _get_explorer(self):
        """Designates the spawner pioneering the frontier."""
        stuck = self.graph.stuck_spawners
        eligible = [s for s in self.graph.spawners if s not in stuck] or self.graph.spawners
        return max(eligible, key=lambda s: (hex_distance(s, self.graph.core), abs(s[0]) + abs(s[1])))

    def _score_candidate(self, c, cur_r, is_explorer):
        r = hex_distance(c, self.graph.core)
        if is_explorer:
            if r < cur_r:
                return 0.0
            base = 5.0 if r == cur_r else 3.0
        else:
            base = 5.0 if r == cur_r else (3.0 if r > cur_r else 2.5)

        if c not in self.graph.nodes:
            base *= 1.3
        return base

    def _get_move_candidates(self, old_sp, is_explorer, chosen_this_step):
        """Finds valid buffered candidates or a bridge-merge candidate."""
        g = self.graph
        cur_r = hex_distance(old_sp, g.core)
        min_r = cur_r if is_explorer else 2
        path_set = g.path_tiles
        all_spawners = g.spawners

        raw = [
            n for n in get_neighbors(old_sp)
            if n not in chosen_this_step and n not in g.nodes and n != g.core and hex_distance(n, g.core) >= min_r
        ]

        valid = [
            c for c in raw
            if not [nbr for nbr in get_neighbors(c) if (nbr in path_set or nbr in all_spawners or nbr in chosen_this_step) and nbr != old_sp]
        ]

        # If blocked, try to find a bridge candidate that connects to an adjacent path
        if not valid and raw:
            bridge = [
                (c, [nbr for nbr in get_neighbors(c) if nbr in path_set and nbr != old_sp][0])
                for c in raw if [nbr for nbr in get_neighbors(c) if nbr in path_set and nbr != old_sp]
            ]
            if bridge:
                bridge.sort(key=lambda item: hex_distance(item[0], g.core), reverse=True)
                return [bridge[0][0]], bridge[0][1]  # candidate, merge_target

        return valid, None

    def _resolve_confluence(self, new_spawners, new_paths_paved, newly_revealed):
        """Merges adjacent spawner tips (Confluence) so overlapping lanes combine."""
        g = self.graph
        # Deduplicate
        seen, deduped = set(), []
        for s, s_type in new_spawners:
            if s not in seen:
                seen.add(s)
                deduped.append((s, s_type))

        consolidated = {}
        for s, s_type in deduped:
            adjacent = [c for c in consolidated if c in get_neighbors(s)]
            if adjacent and random.random() < self.merge_chance:
                target = adjacent[0]
                if hex_distance(s, g.core) >= hex_distance(target, g.core):
                    del consolidated[target]
                    consolidated[s] = s_type
                    g.pave_path(target)
                    g.add_edge(s, target)
                    new_paths_paved.add(target)
                    newly_revealed.add(target)
                else:
                    g.pave_path(s)
                    g.add_edge(target, s)
                    new_paths_paved.add(s)
                    newly_revealed.add(s)
            else:
                consolidated[s] = s_type

        return consolidated

    def step(self):
        """Advances spawners one wave forward."""
        g = self.graph
        current_spawners = list(g.spawners)
        if not current_spawners:
            return False

        self.step_count += 1
        g.step_count = self.step_count
        max_allowed_total = max(self.num_spawners, int(round(self.step_count ** (2.0 / 3.0))))
        g.max_spawners_cap = max_allowed_total

        new_paths_paved = set()
        newly_revealed = set()
        newly_stuck = set()
        chosen_this_step = set()

        explorer_spawner = self._get_explorer()
        stuck_set = g.stuck_spawners
        spawner_nodes = {s: g.get_node(s) for s in current_spawners}
        spawner_types = list(SpawnerType)

        path_set = g.path_tiles
        new_spawner_candidates = []

        # 1. Advance spawners, fork at tip, or bridge-merge
        for old_sp in current_spawners:
            sp_node = spawner_nodes.get(old_sp)
            sp_type = sp_node.sub_type if sp_node else SpawnerType.SWARM
            old_dist = g.dist_to_core.get(old_sp, 1)
            cur_r = hex_distance(old_sp, g.core)
            is_explorer = (old_sp == explorer_spawner)

            if old_sp in stuck_set:
                new_spawner_candidates.append((old_sp, sp_type))
                newly_stuck.add(old_sp)
                chosen_this_step.add(old_sp)
                continue

            valid_cands, merge_target = self._get_move_candidates(old_sp, is_explorer, chosen_this_step)

            if not valid_cands:
                # Check retirement into existing adjacent path
                adj_paths = [n for n in get_neighbors(old_sp) if n in g.path_tiles and n != old_sp and n not in g.dag.get(old_sp, [])]
                if adj_paths:
                    g.add_edge(old_sp, adj_paths[0])
                    g.pave_path(old_sp)
                    new_paths_paved.add(old_sp)
                    continue

                newly_stuck.add(old_sp)
                new_spawner_candidates.append((old_sp, sp_type))
                chosen_this_step.add(old_sp)
                continue

            # Fork check: explorer only
            fork_pair = None
            if is_explorer and not merge_target and self.allow_splits and (len(current_spawners) < max_allowed_total) and (random.random() < self.split_chance):
                sorted_c = sorted(valid_cands, key=lambda c: self._score_candidate(c, cur_r, is_explorer), reverse=True)
                for i in range(len(sorted_c)):
                    for j in range(i + 1, len(sorted_c)):
                        if sorted_c[j] not in get_neighbors(sorted_c[i]):
                            fork_pair = [sorted_c[i], sorted_c[j]]
                            break
                    if fork_pair:
                        break

            if fork_pair:
                g.pave_path(old_sp)
                new_paths_paved.add(old_sp)
                for idx, next_sp in enumerate(fork_pair):
                    b_type = spawner_types[(sp_type.value + idx) % len(spawner_types)]
                    new_spawner_candidates.append((next_sp, b_type))
                    newly_revealed.add(next_sp)
                    chosen_this_step.add(next_sp)
                    g.dist_to_core[next_sp] = old_dist + 1
                    g.add_edge(next_sp, old_sp)

            elif merge_target:
                next_p = valid_cands[0]
                g.pave_path(old_sp)
                g.pave_path(next_p)
                new_paths_paved.update([old_sp, next_p])
                newly_revealed.add(next_p)
                chosen_this_step.add(next_p)
                g.add_edge(next_p, old_sp)
                g.add_edge(next_p, merge_target)

            else:
                weights = [self._score_candidate(c, cur_r, is_explorer) for c in valid_cands]
                next_sp = random.choices(valid_cands, weights=weights, k=1)[0]
                g.pave_path(old_sp)
                new_paths_paved.add(old_sp)
                new_spawner_candidates.append((next_sp, sp_type))
                newly_revealed.add(next_sp)
                chosen_this_step.add(next_sp)
                g.dist_to_core[next_sp] = min(g.dist_to_core.get(next_sp, old_dist + 1), old_dist + 1)
                g.add_edge(next_sp, old_sp)

        # 2. Confluence resolution
        consolidated = self._resolve_confluence(new_spawner_candidates, new_paths_paved, newly_revealed)

        # 3. Update SpawnerNodes
        for s, s_type in consolidated.items():
            node = SpawnerNode(s, sub_type=s_type)
            node.is_stuck = (s in newly_stuck)
            g.set_node(s, node)

        # 4. Reveal neutral ground adjacent to newly paved path ends
        active_spawners = set(consolidated.keys())
        for p in new_paths_paved:
            for n in get_neighbors(p):
                if n not in g.nodes and n not in active_spawners and n != g.core:
                    g.set_node(n, GroundNode(n))
                    newly_revealed.add(n)

        if newly_revealed:
            g.update_boundary(newly_revealed)

        return True
