import unittest
import random
from graph import (
    Graph, GraphGenerator, NodeType,
    CoreNode, GroundNode, PathNode, SpawnerNode, DefenseNode,
    hex_distance, get_neighbors
)


class TestGraphManual(unittest.TestCase):
    """Targeted manual unit tests for Graph data structures and topology invariants."""

    def test_node_types_and_defaults(self):
        core = CoreNode((0, 0))
        self.assertEqual(core.type, NodeType.CORE)
        self.assertEqual(core.coord, (0, 0))

        ground = GroundNode((1, 0))
        self.assertEqual(ground.type, NodeType.GROUND)
        self.assertFalse(ground.is_occupied)

        path = PathNode((2, 0))
        self.assertEqual(path.type, NodeType.PATH)

        spawner = SpawnerNode((3, 0), sub_type=1)
        self.assertEqual(spawner.type, NodeType.SPAWNER)
        self.assertEqual(spawner.sub_type, 1)
        self.assertEqual(spawner.color_idx, 1)

        defense = DefenseNode((1, 1), sub_type=2)
        self.assertEqual(defense.type, NodeType.DEFENSE)
        self.assertEqual(defense.sub_type, 2)
        self.assertTrue(defense.is_occupied)

    def test_graph_set_node_and_type_sets(self):
        g = Graph(core_coord=(0, 0))
        c = (0, 0)
        g.set_node(c, CoreNode(c))
        self.assertIn(c, g.path_tiles)
        self.assertNotIn(c, g.ground_tiles)

        p = (1, 0)
        g.pave_path(p)
        self.assertIn(p, g.path_tiles)

        # Place ground
        g1 = (1, 1)
        g.set_node(g1, GroundNode(g1))
        self.assertIn(g1, g.ground_tiles)

        # Place defense on ground
        self.assertTrue(g.place_defense(g1, sub_type=1))
        self.assertIn(g1, g.defense_tiles)
        self.assertNotIn(g1, g.ground_tiles)

        # Recall defense back to ground
        self.assertTrue(g.place_defense(g1))
        self.assertIn(g1, g.ground_tiles)
        self.assertNotIn(g1, g.defense_tiles)

        # Cannot place defense on path
        self.assertFalse(g.place_defense(p))

        # Placing defense adjacent to spawner should NOT overwrite spawner
        sp = (2, 1)
        g.set_node(sp, SpawnerNode(sp, sub_type=0))
        g.cached_boundary.add(sp) # even if in cached_boundary
        adj_ground = (1, 1)
        self.assertTrue(g.place_defense(adj_ground, sub_type=0))
        self.assertIn(sp, g.spawners)
        self.assertEqual(g.nodes[sp].type, NodeType.SPAWNER)

    def test_graph_clear_resets_all_collections(self):
        gen = GraphGenerator(num_spawners=2)
        gen.step()
        g = gen.graph

        self.assertGreater(len(g.nodes), 0)
        self.assertGreater(len(g.path_tiles), 0)
        self.assertGreater(len(g.spawners), 0)

        g.clear()
        self.assertEqual(len(g.nodes), 0)
        self.assertEqual(len(g.dag), 0)
        self.assertEqual(len(g.path_tiles), 0)
        self.assertEqual(len(g.ground_tiles), 0)
        self.assertEqual(len(g.defense_tiles), 0)
        self.assertEqual(len(g.spawners), 0)
        self.assertEqual(len(g.stuck_spawners), 0)
        self.assertEqual(len(g.cached_boundary), 0)

    def test_confluence_merge_splits_to_parents(self):
        """Simulate two spawners merging into a single tile C, verifying edges C -> A and C -> B."""
        gen = GraphGenerator(num_spawners=2)
        g = gen.graph
        g.clear()
        g.core = (0, 0)
        g.set_node(g.core, CoreNode(g.core))

        parent_a = (1, 1)
        parent_b = (2, 0)
        g.pave_path(parent_a)
        g.pave_path(parent_b)
        g.add_edge(parent_a, g.core)
        g.add_edge(parent_b, g.core)

        merge_tile = (2, 1)
        new_spawners = [
            (merge_tile, 0, [parent_a]),
            (merge_tile, 1, [parent_b]),
        ]
        new_paths_paved = set()
        newly_revealed = set()


        consolidated = gen._resolve_confluence(new_spawners, new_paths_paved, newly_revealed)

        # Exactly 1 spawner created at the merge tile
        self.assertIn(merge_tile, consolidated)
        self.assertEqual(len(consolidated), 1)

        # DAG must have directed edges to both parents
        targets = g.dag.get(merge_tile, [])
        self.assertIn(parent_a, targets)
        self.assertIn(parent_b, targets)

        # Reachability from merge_tile must cover both parent branches and core
        reachable = set()
        queue = [merge_tile]
        while queue:
            curr = queue.pop(0)
            reachable.add(curr)
            for nxt in g.dag.get(curr, []):
                if nxt not in reachable:
                    queue.append(nxt)

        self.assertIn(parent_a, reachable)
        self.assertIn(parent_b, reachable)
        self.assertIn(g.core, reachable)

    def test_initial_map_rings_and_fog(self):
        """
        Verify:
        - 2 rings of neutral ground around core (hex_distance 1 and 2), except where initial paths cut through.
        - Spawners initialized at distance 3.
        - Zero fog anywhere at initialization.
        - Advancing 1 step generates fog that is strictly adjacent to PathNodes.
        """
        for num_sp in [1, 2, 3]:
            gen = GraphGenerator(num_spawners=num_sp)
            g = gen.graph

            # 0 fog initially
            self.assertEqual(len(g.cached_boundary), 0)

            # Check 2 rings around core
            for q in range(-2, 3):
                for r in range(-2, 3):
                    coord = (g.core[0] + q, g.core[1] + r)
                    d = hex_distance(coord, g.core)
                    if 1 <= d <= 2:
                        self.assertIn(coord, g.nodes)
                        # Must be ground, path, or spawner
                        self.assertIn(g.nodes[coord].type, (NodeType.GROUND, NodeType.PATH, NodeType.SPAWNER))

            # Spawners at distance 2 (on the outer edge of the 2 rings)
            self.assertEqual(len(g.spawners), num_sp)
            for sp in g.spawners:
                self.assertEqual(hex_distance(sp, g.core), 2)

            # Advance 1 step
            gen.step()
            # Invariant: Any fog tile in cached_boundary MUST be adjacent to a PathNode
            self.assertGreater(len(g.cached_boundary), 0)
            for fog_coord in g.cached_boundary:
                has_path_neighbor = any(
                    nbr in g.path_tiles for nbr in get_neighbors(fog_coord)
                )
                self.assertTrue(
                    has_path_neighbor,
                    f"Fog tile {fog_coord} is not adjacent to any PathNode!"
                )


class TestGraphSimulations(unittest.TestCase):
    """
    Parametrized & seeded stress simulations verifying topological invariants:
    - DAG Acyclicity (no infinite loops)
    - Core Reachability (every spawner can reach the core)
    - Zero Orphaned/Dead Path Tiles (every path tile is reachable from at least one spawner)
    - Active Spawner Liveness (at least one spawner remains active)
    """

    def _verify_dag_invariants(self, g):
        core = g.core
        self.assertIn(core, g.nodes)
        self.assertEqual(g.nodes[core].type, NodeType.CORE)

        # Invariant 1: At least 1 active spawner
        spawners = g.spawners
        stuck = g.stuck_spawners
        active = [s for s in spawners if s not in stuck]
        self.assertGreaterEqual(
            len(active), 1,
            f"Deadlock: 0 active spawners remaining (total={len(spawners)}, stuck={len(stuck)})"
        )

        # Invariant 2: Acyclicity (No directed cycles anywhere in DAG)
        WHITE, GRAY, BLACK = 0, 1, 2
        node_colors = {coord: WHITE for coord in g.nodes}

        for start_node in g.nodes:
            if node_colors.get(start_node, WHITE) != WHITE:
                continue
            stack = [(start_node, 0)]
            node_colors[start_node] = GRAY
            while stack:
                u, child_idx = stack[-1]
                neighbors = g.dag.get(u, [])
                if child_idx < len(neighbors):
                    stack[-1] = (u, child_idx + 1)
                    v = neighbors[child_idx]
                    v_color = node_colors.get(v, WHITE)
                    if v_color == GRAY:
                        self.fail(f"Directed cycle detected in DAG at {v}")
                    elif v_color == WHITE:
                        node_colors[v] = GRAY
                        stack.append((v, 0))
                else:
                    node_colors[u] = BLACK
                    stack.pop()

        # Invariant 3: Core Reachability (Every spawner must have a path leading to Core)
        reaches_core = {core}
        for sp in spawners:
            stack = [sp]
            seen = {sp}
            can_reach = False
            while stack:
                node = stack.pop()
                if node in reaches_core:
                    can_reach = True
                    break
                for nxt in g.dag.get(node, []):
                    if nxt not in seen:
                        seen.add(nxt)
                        stack.append(nxt)
            self.assertTrue(can_reach, f"Spawner {sp} cannot reach Core {core} via DAG edges!")
            reaches_core.update(seen)

        # Invariant 4: Core Reachability for All Path Tiles
        # Every path tile on the board must have a directed path leading to the Core
        reaches_core_from_path = {core}
        for p in g.path_tiles:
            stack = [p]
            seen = {p}
            can_reach = False
            while stack:
                node = stack.pop()
                if node in reaches_core_from_path:
                    can_reach = True
                    break
                for nxt in g.dag.get(node, []):
                    if nxt not in seen:
                        seen.add(nxt)
                        stack.append(nxt)
            self.assertTrue(can_reach, f"Path tile {p} cannot reach Core {core} via DAG edges!")
            reaches_core_from_path.update(seen)

        # Invariant 5: Zero Orphaned Paths
        # Every path tile must be reachable downstream from at least one spawner
        reachable_from_spawners = set()
        for sp in spawners:
            queue = [sp]
            visited = {sp}
            while queue:
                curr = queue.pop(0)
                reachable_from_spawners.add(curr)
                for nxt in g.dag.get(curr, []):
                    if nxt not in visited:
                        visited.add(nxt)
                        queue.append(nxt)
        orphaned = set(g.path_tiles) - reachable_from_spawners
        self.assertEqual(len(orphaned), 0, f"Found orphaned/dead path tiles: {orphaned}")

        # Invariant 6: 1-Tile Gap Between Non-Connected Paths
        # Any neighboring path tiles must be directly connected via an edge in the DAG
        for p in g.path_tiles:
            for nbr in get_neighbors(p):
                if nbr in g.path_tiles:
                    is_connected = (nbr in g.dag.get(p, [])) or (p in g.dag.get(nbr, []))
                    self.assertTrue(
                        is_connected,
                        f"1-tile gap violation: path tiles {p} and {nbr} are adjacent but not connected by a DAG edge!"
                    )

    def test_seeded_simulations_1_spawner(self):
        """Simulate single spawner mode across multiple seeds for 100 wave steps each."""
        for seed in range(10):
            random.seed(seed)
            gen = GraphGenerator(num_spawners=1, allow_splits=True)
            for step_i in range(100):
                gen.step()
                self._verify_dag_invariants(gen.graph)

    def test_seeded_simulations_2_spawners(self):
        """Simulate two spawners mode across multiple seeds for 100 wave steps each."""
        for seed in range(10):
            random.seed(seed + 100)
            gen = GraphGenerator(num_spawners=2, allow_splits=True)
            for step_i in range(100):
                gen.step()
                self._verify_dag_invariants(gen.graph)

    def test_seeded_simulations_3_spawners(self):
        """Simulate three spawners mode across multiple seeds for 100 wave steps each."""
        for seed in range(10):
            random.seed(seed + 200)
            gen = GraphGenerator(num_spawners=3, allow_splits=True)
            for step_i in range(100):
                gen.step()
                self._verify_dag_invariants(gen.graph)

    def test_stuck_persistence_invariant(self):
        """Verify that stuck spawners persist their stuck state over 80 steps and do not unstick."""
        for seed in range(10):
            random.seed(seed + 300)
            gen = GraphGenerator(num_spawners=3)
            seen_stuck = set()
            for _ in range(80):
                gen.step()
                current_stuck = gen.graph.stuck_spawners
                # Any spawner previously seen as stuck must stay stuck
                for sp in seen_stuck:
                    self.assertIn(
                        sp, current_stuck,
                        f"Spawner {sp} un-stuck itself across steps!"
                    )
                seen_stuck.update(current_stuck)

    def test_deep_long_horizon_simulation(self):
        """Stress test deep long-horizon map generation up to n expansion waves."""
        n = 1000
        for mode in [1, 2, 3]:
            random.seed(42 + mode)
            gen = GraphGenerator(num_spawners=mode, allow_splits=True)
            for step_i in range(1, n+1):
                gen.step()
                if step_i % 50 == 0 or step_i == n:
                    self._verify_dag_invariants(gen.graph)


if __name__ == "__main__":

    unittest.main()

