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

# --- NODE HIERARCHY & GENERIC TYPES ---

class NodeType(Enum):
    CORE = "core"
    PATH = "path"
    SPAWNER = "spawner"
    GROUND = "ground"
    DEFENSE = "defense"

class Node:
    """Base class for any cell/tile on the hex grid. Stores only spatial coordinates."""
    def __init__(self, coord):
        self.coord = coord

    @property
    def q(self):
        return self.coord[0]

    @property
    def r(self):
        return self.coord[1]

    @property
    def type(self):
        raise NotImplementedError

    @property
    def sub_type(self):
        return None

    def __repr__(self):
        return f"{self.__class__.__name__}({self.coord})"

class PathNode(Node):
    """Traversable road tile along the DAG."""
    @property
    def type(self):
        return NodeType.PATH

class CoreNode(PathNode):
    """Destination sink of the DAG."""
    @property
    def type(self):
        return NodeType.CORE

class SpawnerNode(PathNode):
    """Active frontier leaf/portal of the DAG. sub_type is a generic integer type index."""
    def __init__(self, coord, sub_type=0):
        super().__init__(coord)
        self._sub_type = sub_type
        self.is_stuck = False

    @property
    def type(self):
        return NodeType.SPAWNER

    @property
    def sub_type(self):
        return self._sub_type

    @property
    def color_idx(self):
        return self._sub_type

class GroundNode(Node):
    """
    Buildable neutral terrain tile.
    If occupied, defense_type is a generic integer index (0, 1, 2, ...).
    """
    def __init__(self, coord, defense_type=None):
        super().__init__(coord)
        self.defense_type = defense_type

    @property
    def is_occupied(self):
        return self.defense_type is not None

    @property
    def type(self):
        return NodeType.DEFENSE if self.is_occupied else NodeType.GROUND

    @property
    def sub_type(self):
        return self.defense_type

class DefenseNode(GroundNode):
    """Semantic alias/convenience subclass for an occupied ground tile."""
    def __init__(self, coord, sub_type=0):
        super().__init__(coord, defense_type=sub_type)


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

    def place_defense(self, coord, sub_type=0):
        """Places or recalls a defense structure on a neutral ground node."""
        node = self.get_node(coord)
        if not node or not isinstance(node, GroundNode):
            return False

        if node.is_occupied:
            node.defense_type = None
            self.defense_tiles.discard(coord)
            self.ground_tiles.add(coord)
            return True

        node.defense_type = sub_type
        self.ground_tiles.discard(coord)
        self.defense_tiles.add(coord)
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
        elif self.num_spawners == 3:
            start_dirs = [HEX_DIRECTIONS[0], HEX_DIRECTIONS[2], HEX_DIRECTIONS[4]]
        else:
            start_dirs = list(HEX_DIRECTIONS[:min(6, self.num_spawners)])

        for idx, (dq, dr) in enumerate(start_dirs):
            p1, p2 = (dq, dr), (dq * 2, dr * 2)
            g.pave_path(p1)
            g.set_node(p2, SpawnerNode(p2, sub_type=idx % 3))
            g.add_edge(p1, g.core)
            g.add_edge(p2, p1)
            g.dist_to_core[p1] = 1
            g.dist_to_core[p2] = 2

        # Initial neutral ground adjacent to initial paved paths, leaving neighboring core sectors open
        for idx, (dq, dr) in enumerate(start_dirs):
            p1 = (dq, dr)
            for n in get_neighbors(p1):
                if n not in g.nodes and hex_distance(n, g.core) > 1:
                    g.set_node(n, GroundNode(n))

        g.cached_boundary = {n for t in g.revealed_tiles for n in get_neighbors(t) if n not in g.nodes}
        all_vis = g.revealed_tiles | g.cached_boundary
        xs = [math.sqrt(3) * q + (math.sqrt(3)/2) * r for q, r in all_vis]
        ys = [(3/2) * r for q, r in all_vis]
        g.cached_camera = [min(xs), max(xs), min(ys), max(ys)]

    def _score_candidate(self, c, old_sp):
        """
        Scores candidates:
        - Contour moves (r == cur_r) have high weight (e.g. 5.0) to encourage filling the area.
        - Expanding moves (r > cur_r) have low weight (e.g. 1.0) so branches can split outward and avoid infinite spirals.
        - Inward moves (r < cur_r) have minimal weight (0.1).
        """
        cur_r = hex_distance(old_sp, self.graph.core)
        cand_r = hex_distance(c, self.graph.core)

        if cand_r == cur_r:
            base = 5.0
        elif cand_r > cur_r:
            base = 1.0  # Low weight to expand outward
        else:
            base = 0.1

        if c not in self.graph.nodes:
            base *= 1.3
        return base

    def _has_future_exit(self, cand, old_sp):
        """
        1-step lookahead: checks if stepping to `cand` leaves at least 1 valid unrevealed
        fog neighbor to move to next turn (distance >= 2, not a node/core/old_sp).
        """
        g = self.graph
        for nbr in get_neighbors(cand):
            if nbr != old_sp and nbr != g.core and nbr not in g.nodes and hex_distance(nbr, g.core) >= 2:
                return True
        return False

    def _get_move_candidates(self, old_sp):
        """
        Finds valid frontier candidates in unrevealed fog (at least distance 2 from core).
        Avoids dead-end pockets by filtering out tiles that have no future exit.
        """
        g = self.graph
        path_set = g.path_tiles

        raw = [
            n for n in get_neighbors(old_sp)
            if n not in g.nodes and n != g.core and hex_distance(n, g.core) >= 2
        ]

        if not raw:
            return []

        # Filter out dead-ends (tiles that have zero future exits once stepped into)
        viable = [c for c in raw if self._has_future_exit(c, old_sp)]
        candidates_to_filter = viable if viable else raw

        # Prioritize candidates not adjacent to other existing paths
        isolated = [
            c for c in candidates_to_filter
            if not [nbr for nbr in get_neighbors(c) if nbr in path_set and nbr != old_sp]
        ]
        return isolated if isolated else candidates_to_filter

    def _resolve_confluence(self, new_spawners, new_paths_paved, newly_revealed):
        """
        Merges spawners that advance to the same tile or into adjacent tips.
        Surviving spawner splits DAG edges to all upstream parent paths.
        """
        g = self.graph
        by_coord = {}
        for s, s_type, parents in new_spawners:
            if s not in by_coord:
                by_coord[s] = {"type": s_type, "parents": set(parents)}
            else:
                by_coord[s]["parents"].update(parents)
            for p in parents:
                if p != s:
                    g.add_edge(s, p)

        # Consolidate adjacent frontier tips
        consolidated = {}
        for s, data in by_coord.items():
            s_type = data["type"]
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
        
        stuck_set = g.stuck_spawners
        active_spawners_count = len([s for s in current_spawners if s not in stuck_set])
        max_allowed_active = max(self.num_spawners, int(round(self.step_count ** (2.0 / 3.0))))
        g.max_spawners_cap = max_allowed_active

        new_paths_paved = set()
        newly_revealed = set()
        newly_stuck = set()

        spawner_nodes = {s: g.get_node(s) for s in current_spawners}
        path_set = g.path_tiles
        new_spawner_candidates = []

        # 1. Advance spawners, fork at tip, or bridge-merge
        for old_sp in current_spawners:
            sp_node = spawner_nodes.get(old_sp)
            sp_type = sp_node.sub_type if (sp_node and sp_node.sub_type is not None) else 0
            old_dist = g.dist_to_core.get(old_sp, 1)

            if old_sp in stuck_set:
                new_spawner_candidates.append((old_sp, sp_type, [old_sp]))
                newly_stuck.add(old_sp)
                continue

            valid_cands = self._get_move_candidates(old_sp)

            if not valid_cands:
                newly_stuck.add(old_sp)
                new_spawner_candidates.append((old_sp, sp_type, [old_sp]))
                continue

            # Fork check: any active spawner can fork, with higher probability for spawners closer to the core
            fork_pair = None
            cur_dist = hex_distance(old_sp, g.core)
            # Distance weight: gentle falloff so outer branches can still fork frequently
            # Near core (d <= 3): ~1.3x - 1.5x base chance. Far out (d=20): ~0.6x base chance.
            dist_factor = 6.0 / (3.0 + cur_dist)
            sp_split_chance = min(0.85, self.split_chance * dist_factor)

            if self.allow_splits and (active_spawners_count < max_allowed_active) and (random.random() < sp_split_chance):
                if len(valid_cands) >= 2:
                    # Sort by score (contour moves first, expanding moves second)
                    sorted_c = sorted(valid_cands, key=lambda c: self._score_candidate(c, old_sp), reverse=True)
                    # Pick diverging non-adjacent candidates if available
                    for i in range(len(sorted_c)):
                        for j in range(i + 1, len(sorted_c)):
                            if sorted_c[j] not in get_neighbors(sorted_c[i]):
                                fork_pair = [sorted_c[i], sorted_c[j]]
                                break
                        if fork_pair:
                            break
                    if not fork_pair:
                        fork_pair = [sorted_c[0], sorted_c[1]]

            # Pave current spawner and determine targets (fork or single move)
            g.pave_path(old_sp)
            new_paths_paved.add(old_sp)

            if fork_pair:
                targets = [(next_sp, (sp_type + idx) % 3) for idx, next_sp in enumerate(fork_pair)]
                active_spawners_count += 1
            else:
                weights = [self._score_candidate(c, old_sp) for c in valid_cands]
                next_sp = random.choices(valid_cands, weights=weights, k=1)[0]
                targets = [(next_sp, sp_type)]

            for next_sp, b_type in targets:
                new_spawner_candidates.append((next_sp, b_type, [old_sp]))
                newly_revealed.add(next_sp)
                g.dist_to_core[next_sp] = min(g.dist_to_core.get(next_sp, old_dist + 1), old_dist + 1)
                g.add_edge(next_sp, old_sp)


        # 2. Confluence resolution: consolidate multiple spawners moving to the same tile or touching tips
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
