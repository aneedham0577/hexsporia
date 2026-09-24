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

    def update_boundary(self, coords):
        """Incrementally updates camera bounding box for a collection of hex coords."""
        cam = self.cached_camera
        min_x, max_x, min_y, max_y = cam[0], cam[1], cam[2], cam[3]
        for q, r in coords:
            nx = SQRT3 * q + HALF_SQRT3 * r
            ny = 1.5 * r
            if nx < min_x: min_x = nx
            elif nx > max_x: max_x = nx
            if ny < min_y: min_y = ny
            elif ny > max_y: max_y = ny
        cam[0], cam[1], cam[2], cam[3] = min_x, max_x, min_y, max_y

    def place_defense(self, coord, sub_type=0):
        """
        Places or recalls a defense structure.
        Building can ONLY be placed on existing neutral GroundNode OR existing revealed Fog (cached_boundary).
        Placement in the unrevealed void, paths, core, or active spawners is prohibited.
        Placing converts the target into a DefenseNode and converts adjacent EXISTING fog into permanent
        neutral GroundNodes that cannot be cleared by spawners.
        Placing defenses NEVER creates new fog.
        Clicking an existing defense recalls it back to GroundNode.
        """
        node = self.get_node(coord)
        # Cannot place on path, core, or spawner
        if node and node.type in (NodeType.PATH, NodeType.CORE, NodeType.SPAWNER):
            return False

        # If already an occupied defense tile, recall it
        if node and getattr(node, 'is_occupied', False):
            node.defense_type = None
            self.defense_tiles.discard(coord)
            self.ground_tiles.add(coord)
            return True

        # Building is ONLY allowed on existing ground OR revealed fog
        is_ground = isinstance(node, GroundNode)
        is_fog = (coord in self.cached_boundary)
        if not (is_ground or is_fog):
            return False

        if is_ground:
            node.defense_type = sub_type
            self.ground_tiles.discard(coord)
            self.defense_tiles.add(coord)
        else:
            # Placed on revealed fog: remove from boundary fog, add as DefenseNode
            self.cached_boundary.discard(coord)
            self.set_node(coord, DefenseNode(coord, sub_type=sub_type))

        # Convert adjacent EXISTING fog tiles into neutral ground tiles (NEVER creates new fog!)
        # Crucial: Never overwrite a spawner tile or core!
        for dq, dr in HEX_DIRECTIONS:
            n = (coord[0] + dq, coord[1] + dr)
            if n in self.cached_boundary and n not in self.spawners and n != self.core:
                self.cached_boundary.discard(n)
                self.set_node(n, GroundNode(n))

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

        # Initial neutral ground: 2 full rings around the core (hex_distance 1 and 2)
        for q in range(-2, 3):
            for r in range(-2, 3):
                coord = (g.core[0] + q, g.core[1] + r)
                d = hex_distance(coord, g.core)
                if 1 <= d <= 2:
                    g.set_node(coord, GroundNode(coord))

        if self.num_spawners == 1:
            start_dirs = [HEX_DIRECTIONS[0]]
        elif self.num_spawners == 2:
            start_dirs = [HEX_DIRECTIONS[0], HEX_DIRECTIONS[3]]
        elif self.num_spawners == 3:
            start_dirs = [HEX_DIRECTIONS[0], HEX_DIRECTIONS[2], HEX_DIRECTIONS[4]]
        else:
            start_dirs = list(HEX_DIRECTIONS[:min(6, self.num_spawners)])

        # Initial paths cut through ring 1 (dist 1) to spawners at ring 2 (dist 2)
        for idx, (dq, dr) in enumerate(start_dirs):
            p1, p2 = (dq, dr), (dq * 2, dr * 2)
            g.pave_path(p1)
            g.set_node(p2, SpawnerNode(p2, sub_type=idx % 3))
            g.add_edge(p1, g.core)
            g.add_edge(p2, p1)
            g.dist_to_core[p1] = 1
            g.dist_to_core[p2] = 2

        # Starting set up: no fog anywhere
        g.cached_boundary.clear()

        all_vis = list(g.nodes.keys())
        xs = [SQRT3 * q + HALF_SQRT3 * r for q, r in all_vis]
        ys = [1.5 * r for q, r in all_vis]
        g.cached_camera = [min(xs), max(xs), min(ys), max(ys)]

    def _score_candidate(self, c, old_sp):
        """
        Scores candidates:
        - Merging with another spawner / existing path: weight 1.0
        - Expanding adjacent to another existing path: weight 0.1
        - Contour or inward not adjacent to anything: weight 2.0
        - Expanding outward not adjacent to anything: weight 1.0
        """
        g = self.graph
        # Merging with another spawner or existing path
        if c in g.path_tiles or c in g.active_spawners:
            return 1.0

        cur_r = hex_distance(old_sp, g.core)
        cand_r = hex_distance(c, g.core)
        is_expanding = cand_r > cur_r

        # Check if candidate is adjacent to another path (excluding old_sp)
        cq, cr = c
        is_adj_to_other_path = any(
            (cq + dq, cr + dr) in g.path_tiles and (cq + dq, cr + dr) != old_sp
            for dq, dr in HEX_DIRECTIONS
        )

        if is_adj_to_other_path:
            # Expanding adjacent to another path
            score = 0.1
        else:
            # Not adjacent to any other path:
            # Contour or inward: 2.0, Expanding outward: 1.0
            score = 1.0 if is_expanding else 2.0

        # Much larger weight on new territory (completely unrevealed) as opposed to already-revealed fog
        if c not in g.cached_boundary:
            score *= 4.0

        return score

    def _has_future_exit(self, cand, old_sp, other_spawners=None, reserved_tiles=None):
        """
        1-step lookahead: checks if stepping to `cand` leaves at least 1 valid unrevealed
        fog neighbor to move to next turn (distance >= 2, not a node/core/old_sp),
        respecting the 1-tile gap rule.
        """
        g = self.graph
        nodes = g.nodes
        core = g.core
        cq, cr = cand
        for dq, dr in HEX_DIRECTIONS:
            nbr = (cq + dq, cr + dr)
            if nbr != old_sp and nbr != core and nbr not in nodes and hex_distance(nbr, core) >= 2:
                # Must not touch any other non-connected path (cand will be its parent)
                nq, nr = nbr
                touches_other_path = any(
                    (nq + d2q, nr + d2r) in g.path_tiles and (nq + d2q, nr + d2r) != cand
                    for d2q, d2r in HEX_DIRECTIONS
                )
                if touches_other_path:
                    continue

                if other_spawners:
                    touches_other_sp = any(
                        (nq + d2q, nr + d2r) in other_spawners
                        for d2q, d2r in HEX_DIRECTIONS
                    )
                    if touches_other_sp:
                        continue

                if reserved_tiles:
                    touches_reserved = any(
                        (nq + d2q, nr + d2r) in reserved_tiles and (nq + d2q, nr + d2r) != cand
                        for d2q, d2r in HEX_DIRECTIONS
                    )
                    if touches_reserved:
                        continue

                return True
        return False

    def _get_move_candidates(self, old_sp, other_spawners=None, reserved_tiles=None):
        """
        Finds valid frontier candidates in unrevealed fog (at least distance 2 from core).
        Avoids neutral ground, existing paths, and defenses.
        Enforces a 1-tile gap between non-connected paths:
        - Candidate cannot be adjacent to any path tile other than old_sp.
        - Candidate cannot be adjacent to any other active spawner (other_spawners).
        - Candidate cannot be adjacent to any tile in reserved_tiles unless it is the exact same tile (merging).
        Avoids dead-end pockets by filtering out tiles that have no future exit.
        """
        g = self.graph
        nodes = g.nodes
        core = g.core
        path_set = g.path_tiles
        oq, or_ = old_sp

        # Frontier unrevealed fog candidates (never existing nodes/paths/defenses)
        raw = []
        for dq, dr in HEX_DIRECTIONS:
            n = (oq + dq, or_ + dr)
            if n not in nodes and n != core and hex_distance(n, core) >= 2:
                # 1-tile gap check: n cannot be adjacent to any path tile other than old_sp
                nq, nr = n
                adjacent_to_other_path = any(
                    (nq + d2q, nr + d2r) in path_set and (nq + d2q, nr + d2r) != old_sp
                    for d2q, d2r in HEX_DIRECTIONS
                )
                if adjacent_to_other_path:
                    continue

                # Cannot be adjacent to another active spawner
                if other_spawners:
                    adjacent_to_other_spawner = any(
                        (nq + d2q, nr + d2r) in other_spawners
                        for d2q, d2r in HEX_DIRECTIONS
                    )
                    if adjacent_to_other_spawner:
                        continue

                # Also cannot be adjacent to a reserved destination unless it is the exact same tile (merge)
                if reserved_tiles:
                    adjacent_to_reserved = any(
                        (nq + d2q, nr + d2r) in reserved_tiles and (nq + d2q, nr + d2r) != n
                        for d2q, d2r in HEX_DIRECTIONS
                    )
                    if adjacent_to_reserved:
                        continue

                raw.append(n)

        # Filter out dead-ends (tiles that have zero future exits once stepped into)
        viable = [c for c in raw if self._has_future_exit(c, old_sp, other_spawners, reserved_tiles)]
        return viable if viable else raw

    def _resolve_confluence(self, new_spawners, new_paths_paved, newly_revealed):
        """
        Merges spawners that advance to the exact same tile.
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

        consolidated = {s: data["type"] for s, data in by_coord.items()}
        return consolidated

    def _spawn_branch_from_path(self):
        """
        Spawns a new active spawner budding off an existing PathNode into adjacent unoccupied fog.
        Allows splitting from any arbitrary path point as long as it is not a ground tile or core.
        """
        g = self.graph
        # Consider all path tiles that are not ground tiles and not the core
        candidates_paths = [p for p in g.path_tiles if p != g.core and p not in g.ground_tiles]
        if not candidates_paths:
            return False

        eligible = []
        for p in candidates_paths:
            cands = self._get_move_candidates(p, other_spawners=g.active_spawners)
            if cands:
                dist = g.dist_to_core.get(p, hex_distance(p, g.core))
                # Scale budding weight: allow paths anywhere to bud, with a gentle weight
                weight = 1.0 + (dist / 5.0)
                eligible.append((p, cands, dist, weight))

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

        # Reveal fog adjacent to the budding path node
        newly_revealed_fog = set()
        rq, rr = chosen_p
        for dq, dr in HEX_DIRECTIONS:
            n = (rq + dq, rr + dr)
            if n not in g.nodes and n not in g.cached_boundary and n not in g.active_spawners:
                g.cached_boundary.add(n)
                newly_revealed_fog.add(n)

        g.update_boundary([chosen_p, new_sp] + list(newly_revealed_fog))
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
        max_allowed_total = max(self.num_spawners, int(round(self.step_count ** (2.0 / 3.0))))
        g.max_spawners_cap = max_allowed_total

        new_paths_paved = set()
        newly_revealed = set()
        new_spawner_candidates = []

        # Track total spawners so splits cannot exceed cap
        total_spawners_projected = len(g.spawners)

        # 1. Advance spawners, fork at tip, or bridge-merge
        reserved_destinations = set()

        for old_sp in current_active:
            sp_node = g.nodes.get(old_sp)
            sp_type = sp_node.sub_type if (sp_node and sp_node.sub_type is not None) else 0
            old_dist = g.dist_to_core.get(old_sp, 1)

            other_spawners = set(current_active) - {old_sp}
            valid_cands = self._get_move_candidates(old_sp, other_spawners=other_spawners, reserved_tiles=reserved_destinations)

            if not valid_cands:
                if sp_node:
                    sp_node.is_stuck = True
                g.stuck_spawners.add(old_sp)
                g.active_spawners.discard(old_sp)
                continue

            # Distance weight: splits become MORE likely the further out you go
            cur_dist = hex_distance(old_sp, g.core)
            dist_multiplier = 1.0 + (cur_dist / 6.0)
            sp_split_chance = min(0.85, self.split_chance * dist_multiplier)

            fork_pair = None
            if self.allow_splits and (total_spawners_projected < max_allowed_total) and (random.random() < sp_split_chance):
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

            # Pave current spawner and determine targets (fork or single move)
            g.pave_path(old_sp)
            new_paths_paved.add(old_sp)

            if fork_pair:
                targets = [(next_sp, (sp_type + idx) % 3) for idx, next_sp in enumerate(fork_pair)]
                total_spawners_projected += 1
                for cand in fork_pair:
                    reserved_destinations.add(cand)
            else:
                weights = [self._score_candidate(c, old_sp) for c in valid_cands]
                next_sp = random.choices(valid_cands, weights=weights, k=1)[0]
                targets = [(next_sp, sp_type)]
                reserved_destinations.add(next_sp)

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

        # Reveal fog adjacent to newly paved path ends (last spawner positions)
        newly_revealed_fog = set()
        for p in new_paths_paved:
            pq, pr = p
            for dq, dr in HEX_DIRECTIONS:
                n = (pq + dq, pr + dr)
                if n not in g.nodes and n not in g.cached_boundary and n not in g.active_spawners:
                    g.cached_boundary.add(n)
                    newly_revealed_fog.add(n)

        # 4. Liveness & Arterial Branching:
        # Guarantee active count never drops to 0 while open paths exist
        while len(g.active_spawners) < self.num_spawners:
            if not self._spawn_branch_from_path():
                break

        # Periodic organic arterial branch off existing non-ground paths if under cap
        if self.allow_splits and len(g.spawners) < max_allowed_total and random.random() < 0.08:
            self._spawn_branch_from_path()

        all_new = newly_revealed | newly_revealed_fog
        if all_new:
            g.update_boundary(all_new)

        return True
