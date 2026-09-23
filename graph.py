import math
import random
from enum import Enum

# Pointy-topped hex directions (dq, dr)
HEX_DIRECTIONS = [
    (1, 0), (0, 1), (-1, 1), (-1, 0), (0, -1), (1, -1)
]
SQRT3 = 1.7320508075688772
HALF_SQRT3 = SQRT3 / 2.0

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
        self.spawners = set()
        self.active_spawners = set()
        self.stuck_spawners = set()
        self.open_path_tiles = set()

    def clear(self):
        """Clears all nodes and indexed sets."""
        self.nodes.clear()
        self.dag.clear()
        self.dist_to_core.clear()
        self.path_tiles.clear()
        self.ground_tiles.clear()
        self.defense_tiles.clear()
        self.spawners.clear()
        self.active_spawners.clear()
        self.stuck_spawners.clear()
        self.open_path_tiles.clear()
        self.cached_boundary.clear()

    @property
    def revealed_tiles(self):
        return self.nodes.keys()

    def set_node(self, coord, node):
        prev = self.nodes.get(coord)
        if prev:
            pt = prev.type
            if pt in (NodeType.PATH, NodeType.CORE):
                self.path_tiles.discard(coord)
                self.open_path_tiles.discard(coord)
            elif pt == NodeType.GROUND: self.ground_tiles.discard(coord)
            elif pt == NodeType.DEFENSE: self.defense_tiles.discard(coord)
            elif pt == NodeType.SPAWNER:
                self.spawners.discard(coord)
                self.active_spawners.discard(coord)
                self.stuck_spawners.discard(coord)

        self.nodes[coord] = node
        nt = node.type
        if nt in (NodeType.PATH, NodeType.CORE):
            self.path_tiles.add(coord)
            if nt == NodeType.PATH and coord != self.core:
                self.open_path_tiles.add(coord)
        elif nt == NodeType.GROUND: self.ground_tiles.add(coord)
        elif nt == NodeType.DEFENSE: self.defense_tiles.add(coord)
        elif nt == NodeType.SPAWNER:
            self.spawners.add(coord)
            if getattr(node, 'is_stuck', False):
                self.stuck_spawners.add(coord)
                self.active_spawners.discard(coord)
            else:
                self.active_spawners.add(coord)
                self.stuck_spawners.discard(coord)
        return node

    def get_node(self, coord):
        return self.nodes.get(coord)

    def add_edge(self, from_coord, to_coord):
        """Adds a directed DAG route edge (from_coord -> to_coord)."""
        edge_list = self.dag.setdefault(from_coord, [])
        if to_coord not in edge_list:
            edge_list.append(to_coord)

    def pave_path(self, coord):
        """Paves a path tile at coord."""
        if coord != self.core:
            self.open_path_tiles.add(coord)
        return self.set_node(coord, PathNode(coord))

    def update_boundary(self, new_hexes):
        """Incrementally updates boundary and camera bounding box in O(|new_hexes|)."""
        nodes = self.nodes
        boundary = self.cached_boundary
        cam = self.cached_camera
        min_x, max_x, min_y, max_y = cam[0], cam[1], cam[2], cam[3]

        for tq, tr in new_hexes:
            boundary.discard((tq, tr))
            for dq, dr in HEX_DIRECTIONS:
                n = (tq + dq, tr + dr)
                if n not in nodes:
                    boundary.add(n)
                    nx = SQRT3 * n[0] + HALF_SQRT3 * n[1]
                    ny = 1.5 * n[1]
                    if nx < min_x: min_x = nx
                    elif nx > max_x: max_x = nx
                    if ny < min_y: min_y = ny
                    elif ny > max_y: max_y = ny

        cam[0], cam[1], cam[2], cam[3] = min_x, max_x, min_y, max_y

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
        all_vis = set(g.revealed_tiles) | g.cached_boundary
        xs = [SQRT3 * q + HALF_SQRT3 * r for q, r in all_vis]
        ys = [1.5 * r for q, r in all_vis]
        g.cached_camera = [min(xs), max(xs), min(ys), max(ys)]

    def _score_candidate(self, c, old_sp):
        """
        Scores candidates:
        - Contour moves (r == cur_r) have highest weight (5.0) to encourage filling the area.
        - Expanding moves (r > cur_r) decrease in weight the further out they are, preventing sparse sprawl.
        - Inward moves (r < cur_r) increase in weight with distance, encouraging filling empty pockets.
        """
        cur_r = hex_distance(old_sp, self.graph.core)
        cand_r = hex_distance(c, self.graph.core)

        if cand_r == cur_r:
            base = 5.0
        elif cand_r > cur_r:
            # Expansion weight scales down with distance to keep the board dense
            base = max(0.25, 8.0 / (6.0 + cur_r))
        else:
            # Inward weight scales up with distance to promote back-filling internal gaps
            base = min(1.0, 0.3 + 0.02 * cur_r)

        if c not in self.graph.nodes:
            base *= 1.3
        return base

    def _has_future_exit(self, cand, old_sp):
        """
        1-step lookahead: checks if stepping to `cand` leaves at least 1 valid unrevealed
        fog or unoccupied neutral ground neighbor to move to next turn (distance >= 2, not a path/defense/core/old_sp).
        """
        g = self.graph
        nodes = g.nodes
        core = g.core
        ground_set = g.ground_tiles
        defense_set = g.defense_tiles
        cq, cr = cand
        for dq, dr in HEX_DIRECTIONS:
            nbr = (cq + dq, cr + dr)
            if nbr != old_sp and nbr != core and hex_distance(nbr, core) >= 2:
                if (nbr not in nodes) or (nbr in ground_set and nbr not in defense_set):
                    return True
        return False

    def _get_move_candidates(self, old_sp):
        """
        Finds valid frontier candidates in unrevealed fog OR unoccupied neutral ground (at least distance 2 from core).
        Avoids dead-end pockets by filtering out tiles that have no future exit.
        Enforces anti-parallel rule by strictly prioritizing isolated candidates that do not run adjacent to other paths.
        """
        g = self.graph
        nodes = g.nodes
        core = g.core
        path_set = g.path_tiles
        ground_set = g.ground_tiles
        defense_set = g.defense_tiles
        oq, or_ = old_sp

        raw = []
        for dq, dr in HEX_DIRECTIONS:
            n = (oq + dq, or_ + dr)
            if n != core and hex_distance(n, core) >= 2:
                if (n not in nodes) or (n in ground_set and n not in defense_set):
                    raw.append(n)

        if not raw:
            return []

        # Filter out dead-ends (tiles that have zero future exits once stepped into)
        viable = [c for c in raw if self._has_future_exit(c, old_sp)]
        candidates_to_filter = viable if viable else raw

        # Anti-parallel rule: candidates must NOT be adjacent to any other existing path tile
        isolated = []
        for c in candidates_to_filter:
            cq, cr = c
            has_path_neighbor = False
            for dq, dr in HEX_DIRECTIONS:
                nbr = (cq + dq, cr + dr)
                if nbr in path_set and nbr != old_sp:
                    has_path_neighbor = True
                    break
            if not has_path_neighbor:
                isolated.append(c)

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
            sq, sr = s
            adjacent = [(sq + dq, sr + dr) for dq, dr in HEX_DIRECTIONS if (sq + dq, sr + dr) in consolidated]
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

    def _spawn_branch_from_path(self):
        """
        Spawns a new active spawner budding off an existing PathNode into adjacent unoccupied ground or fog.
        Prefers path nodes closer to the core or middle lanes.
        """
        g = self.graph
        if not g.open_path_tiles:
            return False

        eligible = []
        exhausted = []
        for p in list(g.open_path_tiles):
            if p == g.core:
                exhausted.append(p)
                continue
            cands = self._get_move_candidates(p)
            if cands:
                dist = g.dist_to_core.get(p, hex_distance(p, g.core))
                weight = 10.0 / (2.0 + dist)
                eligible.append((p, cands, dist, weight))
            else:
                exhausted.append(p)

        for p in exhausted:
            g.open_path_tiles.discard(p)

        if not eligible:
            return False

        weights = [e[3] for e in eligible]
        chosen_p, cands, p_dist, _ = random.choices(eligible, weights=weights, k=1)[0]

        c_weights = [self._score_candidate(c, chosen_p) for c in cands]
        new_sp = random.choices(cands, weights=c_weights, k=1)[0]

        sp_type = random.randint(0, 2)
        node = SpawnerNode(new_sp, sub_type=sp_type)
        g.set_node(new_sp, node)
        g.add_edge(new_sp, chosen_p)
        g.dist_to_core[new_sp] = p_dist + 1

        newly_revealed = set()
        for ref in [chosen_p, new_sp]:
            rq, rr = ref
            for dq, dr in HEX_DIRECTIONS:
                n = (rq + dq, rr + dr)
                if n not in g.nodes and n not in g.spawners and n != g.core:
                    g.set_node(n, GroundNode(n))
                    newly_revealed.add(n)

        if newly_revealed:
            g.update_boundary(newly_revealed)

        return True

    def step(self):
        """Advances spawners one wave forward."""
        g = self.graph
        if not g.active_spawners:
            if not self._spawn_branch_from_path():
                return False

        self.step_count += 1
        g.step_count = self.step_count
        
        current_active = list(g.active_spawners)
        active_cnt = len(current_active)
        max_allowed_active = max(self.num_spawners, int(round(self.step_count ** (2.0 / 3.0))))
        g.max_spawners_cap = max_allowed_active

        new_paths_paved = set()
        newly_revealed = set()
        new_spawner_candidates = []

        # 1. Advance spawners, fork at tip, or bridge-merge
        for old_sp in current_active:
            sp_node = g.nodes.get(old_sp)
            sp_type = sp_node.sub_type if (sp_node and sp_node.sub_type is not None) else 0
            old_dist = g.dist_to_core.get(old_sp, 1)

            valid_cands = self._get_move_candidates(old_sp)

            if not valid_cands:
                if sp_node:
                    sp_node.is_stuck = True
                g.stuck_spawners.add(old_sp)
                g.active_spawners.discard(old_sp)
                continue

            # Distance weight: gentle falloff so outer branches can still fork frequently
            # Preserve a baseline split chance if active spawner count falls low to keep the front alive
            cur_dist = hex_distance(old_sp, g.core)
            dist_factor = 6.0 / (3.0 + cur_dist)
            base_split = self.split_chance if active_cnt <= self.num_spawners else self.split_chance * dist_factor
            sp_split_chance = min(0.85, base_split)
            fork_pair = None
            if self.allow_splits and (active_cnt < max_allowed_active) and (random.random() < sp_split_chance):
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
                active_cnt += 1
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
            g.set_node(s, node)

        # 4. Reveal neutral ground adjacent to newly paved path ends
        active_sp_set = set(consolidated.keys())
        for p in new_paths_paved:
            pq, pr = p
            for dq, dr in HEX_DIRECTIONS:
                n = (pq + dq, pr + dr)
                if n not in g.nodes and n not in active_sp_set and n != g.core:
                    g.set_node(n, GroundNode(n))
                    newly_revealed.add(n)

        # 5. Liveness & Arterial Branching:
        # Guarantee active count never drops to 0 while open paths exist
        while len(g.active_spawners) < self.num_spawners:
            if not self._spawn_branch_from_path():
                break

        # Periodic organic arterial branch off existing paths
        if self.allow_splits and len(g.active_spawners) < max_allowed_active and random.random() < 0.08:
            self._spawn_branch_from_path()

        if newly_revealed:
            g.update_boundary(newly_revealed)

        return True
