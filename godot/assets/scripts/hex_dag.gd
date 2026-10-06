class_name HexDAG
extends RefCounted

enum NodeType {
	SPAWNER,
	PATH,
	SPORE,
	GROUND,
	DEFENSE
}

# Node wrapper representation
class HexNode extends RefCounted:
	var coord: Vector2i
	var type: NodeType
	var sub_type: int = 0
	var is_stuck: bool = false

	func _init(p_coord: Vector2i, p_type: NodeType, p_sub_type: int = 0):
		coord = p_coord
		type = p_type
		sub_type = p_sub_type

var spawner: Vector2i = Vector2i.ZERO      # Central Spawner Core Hive at (0, 0)
var nodes: Dictionary = {}                 # Vector2i -> HexNode
var dag: Dictionary = {}                   # Vector2i -> Array[Vector2i] (outward directed edges parent -> children)
var dist_from_spawner: Dictionary = {}     # Vector2i -> int
var spores: Array[Vector2i] = []           # Frontier active spore leaf nodes
var stuck_spores: Dictionary = {}          # Vector2i -> bool
var cached_boundary: Dictionary = {}       # Vector2i -> bool (frontier fog hexes)
var cached_bounds: Rect2 = Rect2(0, 0, 0, 0)
var step_count: int = 0
var max_spores_cap: int = 1

# Generation settings
var num_branches: int = 1
var allow_splits: bool = true
var split_chance: float = 0.30
var merge_chance: float = 0.25

func _init(p_num_branches: int = 1):
	num_branches = p_num_branches
	reset(num_branches)

func clear() -> void:
	nodes.clear()
	dag.clear()
	dist_from_spawner.clear()
	spores.clear()
	stuck_spores.clear()
	cached_boundary.clear()
	step_count = 0

func set_node(coord: Vector2i, node: HexNode) -> HexNode:
	if nodes.has(coord):
		var prev: HexNode = nodes[coord]
		if prev.type == NodeType.SPORE:
			spores.erase(coord)
			stuck_spores.erase(coord)

	nodes[coord] = node
	if node.type == NodeType.SPORE:
		if not spores.has(coord):
			spores.append(coord)
		if node.is_stuck:
			stuck_spores[coord] = true
	return node

func get_node(coord: Vector2i) -> HexNode:
	return nodes.get(coord, null)

func pave_path(coord: Vector2i) -> HexNode:
	return set_node(coord, HexNode.new(coord, NodeType.PATH))

func add_edge(from_coord: Vector2i, to_coord: Vector2i) -> void:
	if not dag.has(from_coord):
		dag[from_coord] = []
	var targets: Array = dag[from_coord]
	if not targets.has(to_coord):
		targets.append(to_coord)

func update_boundary(new_hexes: Array) -> void:
	for t in new_hexes:
		cached_boundary.erase(t)
		for n in HexMath.get_neighbors(t):
			if not nodes.has(n):
				cached_boundary[n] = true
	_recompute_bounds()

func _recompute_bounds() -> void:
	if nodes.is_empty():
		cached_bounds = Rect2(0, 0, 0, 0)
		return
	var min_p = Vector2(INF, INF)
	var max_p = Vector2(-INF, -INF)
	for c in nodes.keys():
		var p = HexMath.hex_to_pixel(c)
		min_p.x = min(min_p.x, p.x)
		min_p.y = min(min_p.y, p.y)
		max_p.x = max(max_p.x, p.x)
		max_p.y = max(max_p.y, p.y)
	for b in cached_boundary.keys():
		var p = HexMath.hex_to_pixel(b)
		min_p.x = min(min_p.x, p.x)
		min_p.y = min(min_p.y, p.y)
		max_p.x = max(max_p.x, p.x)
		max_p.y = max(max_p.y, p.y)
	cached_bounds = Rect2(min_p, max_p - min_p)

func place_defense(coord: Vector2i, sub_type: int = 0) -> bool:
	var node = get_node(coord)
	if node == null:
		return false
	if node.type == NodeType.DEFENSE:
		# Toggle off / recall
		node.type = NodeType.GROUND
		return true
	elif node.type == NodeType.GROUND:
		node.type = NodeType.DEFENSE
		node.sub_type = sub_type
		return true
	return false

func reset(p_num_branches: int = 1) -> void:
	num_branches = p_num_branches
	clear()
	spawner = Vector2i.ZERO
	dag[spawner] = []
	dist_from_spawner[spawner] = 0
	set_node(spawner, HexNode.new(spawner, NodeType.SPAWNER))

	var start_dirs: Array[Vector2i] = []
	var base_offset = randi() % 6
	if num_branches == 1:
		start_dirs = [HexMath.DIRECTIONS[base_offset]]
	elif num_branches == 2:
		# Directly opposite directions (180 degrees apart, 3 steps on hex ring)
		start_dirs = [
			HexMath.DIRECTIONS[base_offset],
			HexMath.DIRECTIONS[(base_offset + 3) % 6]
		]
	else:
		# Equilateral triad (120 degrees apart, 2 steps on hex ring)
		start_dirs = [
			HexMath.DIRECTIONS[base_offset],
			HexMath.DIRECTIONS[(base_offset + 2) % 6],
			HexMath.DIRECTIONS[(base_offset + 4) % 6]
		]

	for idx in range(start_dirs.size()):
		var dir = start_dirs[idx]
		var p1 = dir
		var p2 = dir * 2
		pave_path(p1)
		set_node(p2, HexNode.new(p2, NodeType.SPORE))
		# Outward edges: Spawner -> p1 -> p2 (Spore)
		add_edge(spawner, p1)
		add_edge(p1, p2)
		dist_from_spawner[p1] = 1
		dist_from_spawner[p2] = 2

	# Initial ground adjacent to paths & spawner
	var initial_paths: Array = []
	for c in nodes.keys():
		if nodes[c].type == NodeType.PATH or nodes[c].type == NodeType.SPAWNER:
			initial_paths.append(c)

	for p in initial_paths:
		for n in HexMath.get_neighbors(p):
			if not nodes.has(n):
				set_node(n, HexNode.new(n, NodeType.GROUND))

	var revealed_list: Array = []
	for c in nodes.keys():
		revealed_list.append(c)
	update_boundary(revealed_list)

	# Initial setup: extend steps outward without splitting or incrementing step_count
	# to create longer, uniquely curved procedural paths from the start
	for i in range(GameBalance.INITIAL_SETUP_STEPS):
		step(false, false)

func _get_explorer() -> Vector2i:
	var eligible: Array[Vector2i] = []
	for s in spores:
		if not stuck_spores.has(s):
			eligible.append(s)
	if eligible.is_empty():
		eligible = spores
	var best = eligible[0]
	var best_score = -1
	for s in eligible:
		var score = HexMath.hex_distance(s, spawner) * 100 + abs(s.x) + abs(s.y)
		if score > best_score:
			best_score = score
			best = s
	return best

func _score_candidate(c: Vector2i, cur_r: int, is_explorer: bool) -> float:
	var r = HexMath.hex_distance(c, spawner)
	var base: float
	if is_explorer:
		if r < cur_r: return 0.0
		base = 5.0 if r == cur_r else 3.0
	else:
		base = 5.0 if r == cur_r else (3.0 if r > cur_r else 2.5)
	if not nodes.has(c):
		base *= 1.3
	return base

func _get_move_candidates(old_sp: Vector2i, is_explorer: bool) -> Array[Vector2i]:
	var cur_r = HexMath.hex_distance(old_sp, spawner)
	var min_r = cur_r if is_explorer else 2
	var raw: Array[Vector2i] = []
	for n in HexMath.get_neighbors(old_sp):
		if not nodes.has(n) and n != spawner and HexMath.hex_distance(n, spawner) >= min_r:
			raw.append(n)

	# Prioritize isolated candidates not touching other existing path conduits
	var isolated: Array[Vector2i] = []
	for c in raw:
		var has_adj = false
		for nbr in HexMath.get_neighbors(c):
			if nodes.has(nbr) and (nodes[nbr].type == NodeType.PATH or nodes[nbr].type == NodeType.SPORE) and nbr != old_sp:
				has_adj = true
				break
		if not has_adj:
			isolated.append(c)
	return isolated if not isolated.is_empty() else raw

func step(count_step: bool = true, can_split: bool = true) -> bool:
	if spores.is_empty():
		return false

	if count_step:
		step_count += 1
	var max_allowed = GameBalance.get_max_spores(step_count, num_branches)
	var new_paths_paved: Array[Vector2i] = []
	var newly_revealed: Array[Vector2i] = []
	var newly_stuck: Dictionary = {}
	var explorer = _get_explorer()

	var spore_snapshot = spores.duplicate()
	var new_spore_candidates: Array[Dictionary] = [] # list of {coord, parents}

	for old_sp in spore_snapshot:
		var old_dist = dist_from_spawner.get(old_sp, 1)
		var cur_r = HexMath.hex_distance(old_sp, spawner)
		var is_explorer = (old_sp == explorer)

		if stuck_spores.has(old_sp):
			new_spore_candidates.append({"coord": old_sp, "parents": [old_sp]})
			newly_stuck[old_sp] = true
			continue

		var valid_cands = _get_move_candidates(old_sp, is_explorer)
		if valid_cands.is_empty():
			newly_stuck[old_sp] = true
			new_spore_candidates.append({"coord": old_sp, "parents": [old_sp]})
			continue

		# Fork check for explorer
		var fork_pair: Array = []
		if is_explorer and allow_splits and can_split and (spore_snapshot.size() < max_allowed) and (randf() < split_chance):
			if valid_cands.size() >= 2:
				for i in range(valid_cands.size()):
					for j in range(i + 1, valid_cands.size()):
						var nbrs = HexMath.get_neighbors(valid_cands[i])
						if not nbrs.has(valid_cands[j]):
							fork_pair = [valid_cands[i], valid_cands[j]]
							break
					if not fork_pair.is_empty():
						break

		# Pave former spore tile into path
		pave_path(old_sp)
		new_paths_paved.append(old_sp)

		var targets: Array[Vector2i] = []
		if not fork_pair.is_empty():
			targets.append(fork_pair[0])
			targets.append(fork_pair[1])
		else:
			# Weighted choice
			var total_weight = 0.0
			var weights: Array[float] = []
			for c in valid_cands:
				var w = _score_candidate(c, cur_r, is_explorer)
				weights.append(w)
				total_weight += w
			var roll = randf() * total_weight
			var chosen = valid_cands[0]
			var accum = 0.0
			for idx in range(valid_cands.size()):
				accum += weights[idx]
				if roll <= accum:
					chosen = valid_cands[idx]
					break
			targets.append(chosen)

		for next_sp in targets:
			new_spore_candidates.append({"coord": next_sp, "parents": [old_sp]})
			newly_revealed.append(next_sp)
			dist_from_spawner[next_sp] = mini(dist_from_spawner.get(next_sp, old_dist + 1), old_dist + 1)
			# Outward edge from old_sp (now PATH) to next_sp (now SPORE)
			add_edge(old_sp, next_sp)

	# Confluence resolution
	var consolidated: Dictionary = {} # coord -> true
	for cand in new_spore_candidates:
		var c = cand["coord"]
		consolidated[c] = true
		for p in cand["parents"]:
			if p != c:
				add_edge(p, c)

	# Update Spore nodes
	for s in consolidated.keys():
		var sp_node = HexNode.new(s, NodeType.SPORE)
		sp_node.is_stuck = newly_stuck.has(s)
		set_node(s, sp_node)

	# Reveal ground tiles adjacent to newly paved path tiles
	for p in new_paths_paved:
		for n in HexMath.get_neighbors(p):
			if not nodes.has(n) and not consolidated.has(n) and n != spawner:
				set_node(n, HexNode.new(n, NodeType.GROUND))
				newly_revealed.append(n)

	if not newly_revealed.is_empty():
		update_boundary(newly_revealed)

	return true

# Leaf count helper to help enemies navigate outward branches proportionally
func count_reachable_spores(start_node: Vector2i) -> int:
	var visited: Dictionary = {start_node: true}
	var queue: Array[Vector2i] = [start_node]
	var leaf_count: int = 0

	while not queue.is_empty():
		var curr = queue.pop_front()
		if spores.has(curr):
			leaf_count += 1
		for nxt in dag.get(curr, []):
			if not visited.has(nxt):
				visited[nxt] = true
				queue.append(nxt)
	return leaf_count
