class_name HexDAG
extends RefCounted

enum NodeType {
	CORE,
	PATH,
	SPAWNER,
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

var core: Vector2i = Vector2i.ZERO
var nodes: Dictionary = {}                 # Vector2i -> HexNode
var dag: Dictionary = {}                   # Vector2i -> Array[Vector2i] (targets toward core)
var dist_to_core: Dictionary = {}          # Vector2i -> int
var spawners: Array[Vector2i] = []
var stuck_spawners: Dictionary = {}        # Vector2i -> bool
var cached_boundary: Dictionary = {}       # Vector2i -> bool (frontier fog hexes)
var cached_bounds: Rect2 = Rect2(0, 0, 0, 0)
var step_count: int = 0
var max_spawners_cap: int = 1

# Generation settings
var num_spawners: int = 1
var allow_splits: bool = true
var split_chance: float = 0.30
var merge_chance: float = 0.25

func _init(p_num_spawners: int = 1):
	num_spawners = p_num_spawners
	reset(num_spawners)

func clear() -> void:
	nodes.clear()
	dag.clear()
	dist_to_core.clear()
	spawners.clear()
	stuck_spawners.clear()
	cached_boundary.clear()
	step_count = 0

func set_node(coord: Vector2i, node: HexNode) -> HexNode:
	if nodes.has(coord):
		var prev: HexNode = nodes[coord]
		if prev.type == NodeType.SPAWNER:
			spawners.erase(coord)
			stuck_spawners.erase(coord)

	nodes[coord] = node
	if node.type == NodeType.SPAWNER:
		if not spawners.has(coord):
			spawners.append(coord)
		if node.is_stuck:
			stuck_spawners[coord] = true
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

func reset(p_num_spawners: int = 1) -> void:
	num_spawners = p_num_spawners
	clear()
	core = Vector2i.ZERO
	dag[core] = []
	dist_to_core[core] = 0
	set_node(core, HexNode.new(core, NodeType.CORE))

	var start_dirs: Array[Vector2i] = []
	var base_offset = randi() % 6
	if num_spawners == 1:
		start_dirs = [HexMath.DIRECTIONS[base_offset]]
	elif num_spawners == 2:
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
		var random_spawner_type = randi() % 3
		pave_path(p1)
		set_node(p2, HexNode.new(p2, NodeType.SPAWNER, random_spawner_type))
		add_edge(p1, core)
		add_edge(p2, p1)
		dist_to_core[p1] = 1
		dist_to_core[p2] = 2

	# Initial ground adjacent to paths
	var initial_paths: Array = []
	for c in nodes.keys():
		if nodes[c].type == NodeType.PATH or nodes[c].type == NodeType.CORE:
			initial_paths.append(c)

	for p in initial_paths:
		for n in HexMath.get_neighbors(p):
			if not nodes.has(n):
				set_node(n, HexNode.new(n, NodeType.GROUND))

	var revealed_list: Array = []
	for c in nodes.keys():
		revealed_list.append(c)
	update_boundary(revealed_list)

func _get_explorer() -> Vector2i:
	var eligible: Array[Vector2i] = []
	for s in spawners:
		if not stuck_spawners.has(s):
			eligible.append(s)
	if eligible.is_empty():
		eligible = spawners
	var best = eligible[0]
	var best_score = -1
	for s in eligible:
		var score = HexMath.hex_distance(s, core) * 100 + abs(s.x) + abs(s.y)
		if score > best_score:
			best_score = score
			best = s
	return best

func _score_candidate(c: Vector2i, cur_r: int, is_explorer: bool) -> float:
	var r = HexMath.hex_distance(c, core)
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
	var cur_r = HexMath.hex_distance(old_sp, core)
	var min_r = cur_r if is_explorer else 2
	var raw: Array[Vector2i] = []
	for n in HexMath.get_neighbors(old_sp):
		if not nodes.has(n) and n != core and HexMath.hex_distance(n, core) >= min_r:
			raw.append(n)

	# Prioritize isolated candidates not touching other existing path conduits
	var isolated: Array[Vector2i] = []
	for c in raw:
		var has_adj = false
		for nbr in HexMath.get_neighbors(c):
			if nodes.has(nbr) and (nodes[nbr].type == NodeType.PATH or nodes[nbr].type == NodeType.SPAWNER) and nbr != old_sp:
				has_adj = true
				break
		if not has_adj:
			isolated.append(c)
	return isolated if not isolated.is_empty() else raw

func step() -> bool:
	if spawners.is_empty():
		return false

	step_count += 1
	var max_allowed = maxi(num_spawners, int(round(pow(float(step_count), 2.0 / 3.0))))
	var new_paths_paved: Array[Vector2i] = []
	var newly_revealed: Array[Vector2i] = []
	var newly_stuck: Dictionary = {}
	var explorer = _get_explorer()

	var spawner_snapshot = spawners.duplicate()
	var new_spawner_candidates: Array[Dictionary] = [] # list of {coord, type, parents}

	for old_sp in spawner_snapshot:
		var node = get_node(old_sp)
		var sp_type = node.sub_type if node else 0
		var old_dist = dist_to_core.get(old_sp, 1)
		var cur_r = HexMath.hex_distance(old_sp, core)
		var is_explorer = (old_sp == explorer)

		if stuck_spawners.has(old_sp):
			new_spawner_candidates.append({"coord": old_sp, "type": sp_type, "parents": [old_sp]})
			newly_stuck[old_sp] = true
			continue

		var valid_cands = _get_move_candidates(old_sp, is_explorer)
		if valid_cands.is_empty():
			newly_stuck[old_sp] = true
			new_spawner_candidates.append({"coord": old_sp, "type": sp_type, "parents": [old_sp]})
			continue

		# Fork check for explorer
		var fork_pair: Array = []
		if is_explorer and allow_splits and (spawner_snapshot.size() < max_allowed) and (randf() < split_chance):
			if valid_cands.size() >= 2:
				for i in range(valid_cands.size()):
					for j in range(i + 1, valid_cands.size()):
						var nbrs = HexMath.get_neighbors(valid_cands[i])
						if not nbrs.has(valid_cands[j]):
							fork_pair = [valid_cands[i], valid_cands[j]]
							break
					if not fork_pair.is_empty():
						break

		# Pave path
		pave_path(old_sp)
		new_paths_paved.append(old_sp)

		var targets: Array[Dictionary] = []
		if not fork_pair.is_empty():
			# Keep existing parent spawner type on primary branch, roll a random type for the newly spawned branch
			var fork_types = [0, 1, 2]
			fork_types.erase(sp_type)
			var new_branch_type = fork_types.pick_random()
			targets.append({"coord": fork_pair[0], "type": sp_type})
			targets.append({"coord": fork_pair[1], "type": new_branch_type})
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
			targets.append({"coord": chosen, "type": sp_type})

		for t in targets:
			var next_sp: Vector2i = t["coord"]
			var b_type: int = t["type"]
			new_spawner_candidates.append({"coord": next_sp, "type": b_type, "parents": [old_sp]})
			newly_revealed.append(next_sp)
			dist_to_core[next_sp] = mini(dist_to_core.get(next_sp, old_dist + 1), old_dist + 1)
			add_edge(next_sp, old_sp)

	# Confluence resolution
	var consolidated: Dictionary = {} # coord -> type
	for cand in new_spawner_candidates:
		var c = cand["coord"]
		consolidated[c] = cand["type"]
		for p in cand["parents"]:
			if p != c:
				add_edge(c, p)

	# Update Spawner nodes
	for s in consolidated.keys():
		var s_type = consolidated[s]
		var sp_node = HexNode.new(s, NodeType.SPAWNER, s_type)
		sp_node.is_stuck = newly_stuck.has(s)
		set_node(s, sp_node)

	# Reveal ground tiles adjacent to newly paved path tiles
	for p in new_paths_paved:
		for n in HexMath.get_neighbors(p):
			if not nodes.has(n) and not consolidated.has(n) and n != core:
				set_node(n, HexNode.new(n, NodeType.GROUND))
				newly_revealed.append(n)

	if not newly_revealed.is_empty():
		update_boundary(newly_revealed)

	return true
