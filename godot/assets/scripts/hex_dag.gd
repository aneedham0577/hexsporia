class_name HexDAG
extends RefCounted

enum NodeType {
	CORE = 0,
	ROUTE = 1,
	SPAWNER = 2,
	FOUNDATION = 3,
	DEFENSE = 4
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

var core: Vector2i = Vector2i.ZERO          # Central defended core at (0, 0)
var nodes: Dictionary = {}                  # Vector2i -> HexNode
var dag: Dictionary = {}                    # Vector2i -> Array[Vector2i] (inward directed edges: parent -> children toward core)
var outward_dag: Dictionary = {}            # Vector2i -> Array[Vector2i] (outward directed edges: core -> outward toward spawners)
var dist_from_core: Dictionary = {}         # Vector2i -> int
var spawners: Array[Vector2i] = []          # Frontier active spawner leaf nodes
var spawner_types: Dictionary = {}          # Vector2i -> int (GameBalance.SpawnerType)
var stuck_spawners: Dictionary = {}         # Vector2i -> bool
var cached_boundary: Dictionary = {}        # Vector2i -> bool (frontier fog hexes)
var cached_bounds: Rect2 = Rect2(0, 0, 0, 0)
var step_count: int = 0
var max_spawners_cap: int = 1

# Generation settings
var num_branches: int = 1
var allow_splits: bool = true
var split_chance: float = 0.30
var merge_chance: float = 0.25
var map_rng: RandomNumberGenerator = null

func _init(p_num_branches: int = 1):
	num_branches = p_num_branches


func set_map_rng(rng: RandomNumberGenerator) -> void:
	map_rng = rng


var _fallback_map_rng: RandomNumberGenerator = null


func _map_rng() -> RandomNumberGenerator:
	if map_rng != null:
		return map_rng
	if _fallback_map_rng == null:
		_fallback_map_rng = RandomNumberGenerator.new()
		_fallback_map_rng.seed = 0
	return _fallback_map_rng

func clear() -> void:
	nodes.clear()
	dag.clear()
	outward_dag.clear()
	dist_from_core.clear()
	spawners.clear()
	spawner_types.clear()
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
	return set_node(coord, HexNode.new(coord, NodeType.ROUTE))

func add_edge(from_coord: Vector2i, to_coord: Vector2i) -> void:
	# Inward DAG
	if not dag.has(from_coord):
		dag[from_coord] = []
	var targets: Array = dag[from_coord]
	if not targets.has(to_coord):
		targets.append(to_coord)

	# Outward DAG (reverse lookup for friendly seeker navigation)
	if not outward_dag.has(to_coord):
		outward_dag[to_coord] = []
	var out_targets: Array = outward_dag[to_coord]
	if not out_targets.has(from_coord):
		out_targets.append(from_coord)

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
	if node.type == NodeType.DEFENSE and sub_type == -1:
		# Explicit recycle only; placing twice must never recycle a defense.
		node.type = NodeType.FOUNDATION
		return true
	elif node.type == NodeType.FOUNDATION and sub_type in range(5):
		node.type = NodeType.DEFENSE
		node.sub_type = sub_type
		return true
	return false

func reset(p_num_branches: int = 1) -> void:
	num_branches = p_num_branches
	clear()
	core = Vector2i.ZERO
	dist_from_core[core] = 0
	set_node(core, HexNode.new(core, NodeType.CORE))

	var start_dirs: Array[Vector2i] = []
	var base_offset = _map_rng().randi() % 6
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
		var sp_type = idx % 3 # Cycle through ACID, MAGMA, VOID
		spawner_types[p2] = sp_type
		set_node(p2, HexNode.new(p2, NodeType.SPAWNER, sp_type))
		# Inward edges: Spawner (p2) -> Path (p1) -> Core
		add_edge(p2, p1)
		add_edge(p1, core)
		dist_from_core[p1] = 1
		dist_from_core[p2] = 2

	# Initial ground adjacent to paths & core
	var initial_paths: Array = []
	for c in nodes.keys():
		if nodes[c].type == NodeType.ROUTE or nodes[c].type == NodeType.CORE:
			initial_paths.append(c)

	for p in initial_paths:
		for n in HexMath.get_neighbors(p):
			if not nodes.has(n):
				set_node(n, HexNode.new(n, NodeType.FOUNDATION))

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
			if nodes.has(nbr) and (nodes[nbr].type == NodeType.ROUTE or nodes[nbr].type == NodeType.SPAWNER) and nbr != old_sp:
				has_adj = true
				break
		if not has_adj:
			isolated.append(c)
	return isolated if not isolated.is_empty() else raw

func step(count_step: bool = true, can_split: bool = true) -> bool:
	if spawners.is_empty():
		return false

	if count_step:
		step_count += 1
	var max_allowed = GameBalance.get_max_spawners(step_count, num_branches)
	var new_paths_paved: Array[Vector2i] = []
	var newly_revealed: Array[Vector2i] = []
	var newly_stuck: Dictionary = {}
	var explorer = _get_explorer()

	var spawner_snapshot = spawners.duplicate()
	var new_spawner_candidates: Array[Dictionary] = [] # list of {coord, parents, spawner_type}

	for old_sp in spawner_snapshot:
		var old_dist = dist_from_core.get(old_sp, 1)
		var cur_r = HexMath.hex_distance(old_sp, core)
		var is_explorer = (old_sp == explorer)
		var cur_type = spawner_types.get(old_sp, _map_rng().randi() % 3)

		if stuck_spawners.has(old_sp):
			new_spawner_candidates.append({"coord": old_sp, "parents": [old_sp], "spawner_type": cur_type})
			newly_stuck[old_sp] = true
			continue

		var valid_cands = _get_move_candidates(old_sp, is_explorer)
		if valid_cands.is_empty():
			newly_stuck[old_sp] = true
			new_spawner_candidates.append({"coord": old_sp, "parents": [old_sp], "spawner_type": cur_type})
			continue

		# Fork check for explorer
		var fork_pair: Array = []
		if is_explorer and allow_splits and can_split and (spawner_snapshot.size() < max_allowed) and (_map_rng().randf() < split_chance):
			if valid_cands.size() >= 2:
				for i in range(valid_cands.size()):
					for j in range(i + 1, valid_cands.size()):
						var nbrs = HexMath.get_neighbors(valid_cands[i])
						if not nbrs.has(valid_cands[j]):
							fork_pair = [valid_cands[i], valid_cands[j]]
							break
					if not fork_pair.is_empty():
						break

		# Pave former spawner tile into path
		pave_path(old_sp)
		new_paths_paved.append(old_sp)
		spawner_types.erase(old_sp)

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
			var roll = _map_rng().randf() * total_weight
			var chosen = valid_cands[0]
			var accum = 0.0
			for idx in range(valid_cands.size()):
				accum += weights[idx]
				if roll <= accum:
					chosen = valid_cands[idx]
					break
			targets.append(chosen)

		for t_idx in range(targets.size()):
			var next_sp = targets[t_idx]
			var child_type = cur_type
			# When splitting into multiple branches, one branch keeps cur_type while the other child rolls a new type
			if targets.size() > 1 and t_idx > 0:
				var other_types = [0, 1, 2, 3, 4]
				other_types.erase(cur_type)
				child_type = other_types[_map_rng().randi() % other_types.size()]
			new_spawner_candidates.append({"coord": next_sp, "parents": [old_sp], "spawner_type": child_type})
			newly_revealed.append(next_sp)
			dist_from_core[next_sp] = maxi(dist_from_core.get(next_sp, old_dist + 1), old_dist + 1)
			# INWARD EDGE: from frontier spawner next_sp inward to old_sp (now PATH)
			add_edge(next_sp, old_sp)

	# Confluence resolution
	var consolidated: Dictionary = {} # coord -> int (spawner_type)
	for cand in new_spawner_candidates:
		var c = cand["coord"]
		consolidated[c] = cand["spawner_type"]
		for p in cand["parents"]:
			if p != c:
				add_edge(c, p)

	# Update Spawner frontier nodes
	for s in consolidated.keys():
		var st = consolidated[s]
		spawner_types[s] = st
		var sp_node = HexNode.new(s, NodeType.SPAWNER, st)
		sp_node.is_stuck = newly_stuck.has(s)
		set_node(s, sp_node)

	# Reveal ground tiles adjacent to newly paved path tiles
	for p in new_paths_paved:
		for n in HexMath.get_neighbors(p):
			if not nodes.has(n) and not consolidated.has(n) and n != core:
				set_node(n, HexNode.new(n, NodeType.FOUNDATION))
				newly_revealed.append(n)

	if not newly_revealed.is_empty():
		update_boundary(newly_revealed)

	return true


func serialize() -> Dictionary:
	var node_list: Array = []
	for coord in nodes.keys():
		var n: HexNode = nodes[coord]
		node_list.append({
			"coord_x": coord.x,
			"coord_y": coord.y,
			"type": n.type,
			"sub_type": n.sub_type,
			"is_stuck": n.is_stuck,
		})

	var edge_list: Array = []
	for from_c in dag.keys():
		for to_c in dag[from_c]:
			edge_list.append({
				"from_x": from_c.x,
				"from_y": from_c.y,
				"to_x": to_c.x,
				"to_y": to_c.y,
			})

	var st_list: Array = []
	for sp in spawner_types.keys():
		st_list.append({"coord_x": sp.x, "coord_y": sp.y, "type": spawner_types[sp]})

	var dist_list: Array = []
	for c in dist_from_core.keys():
		dist_list.append({"coord_x": c.x, "coord_y": c.y, "dist": dist_from_core[c]})

	var spawner_coords: Array = []
	for sp in spawners:
		spawner_coords.append({"coord_x": sp.x, "coord_y": sp.y})

	return {
		"core_x": core.x,
		"core_y": core.y,
		"nodes": node_list,
		"edges": edge_list,
		"spawner_types": st_list,
		"dist_from_core": dist_list,
		"spawners": spawner_coords,
		"step_count": step_count,
		"num_branches": num_branches,
	}


func deserialize(data: Dictionary) -> void:
	if not is_valid_save(data):
		push_error("Invalid saved board")
		return
	clear()
	num_branches = int(data.get("num_branches", 1))
	step_count = int(data.get("step_count", 0))
	core = Vector2i(int(data.get("core_x", 0)), int(data.get("core_y", 0)))

	for entry in data.get("nodes", []):
		var coord = Vector2i(int(entry.get("coord_x", 0)), int(entry.get("coord_y", 0)))
		var ntype: NodeType = int(entry.get("type", NodeType.FOUNDATION)) as NodeType
		var sub: int = int(entry.get("sub_type", 0))
		var node = HexNode.new(coord, ntype, sub)
		node.is_stuck = bool(entry.get("is_stuck", false))
		nodes[coord] = node
		if ntype == NodeType.SPAWNER and node.is_stuck:
			stuck_spawners[coord] = true

	for entry in data.get("spawner_types", []):
		var sp = Vector2i(int(entry.get("coord_x", 0)), int(entry.get("coord_y", 0)))
		spawner_types[sp] = int(entry.get("type", 0))

	spawners.clear()
	for entry in data.get("spawners", []):
		var sp = Vector2i(int(entry.get("coord_x", 0)), int(entry.get("coord_y", 0)))
		if not spawners.has(sp):
			spawners.append(sp)

	for entry in data.get("dist_from_core", []):
		var c = Vector2i(int(entry.get("coord_x", 0)), int(entry.get("coord_y", 0)))
		dist_from_core[c] = int(entry.get("dist", 0))

	dag.clear()
	outward_dag.clear()
	for entry in data.get("edges", []):
		var from_c = Vector2i(int(entry.get("from_x", 0)), int(entry.get("from_y", 0)))
		var to_c = Vector2i(int(entry.get("to_x", 0)), int(entry.get("to_y", 0)))
		if not dag.has(from_c):
			dag[from_c] = []
		if not dag[from_c].has(to_c):
			dag[from_c].append(to_c)
		if not outward_dag.has(to_c):
			outward_dag[to_c] = []
		if not outward_dag[to_c].has(from_c):
			outward_dag[to_c].append(from_c)

	var revealed: Array = []
	for c in nodes.keys():
		revealed.append(c)
	update_boundary(revealed)


## Validate structure before replacing the live board. Never trust JSON container types.
static func is_valid_save(data: Dictionary) -> bool:
	for key in ["core_x", "core_y", "step_count", "num_branches"]:
		if not SaveManager._number(data.get(key, 0)):
			return false
	for key in ["nodes", "edges", "spawner_types", "dist_from_core", "spawners"]:
		if not data.get(key, []) is Array or data.get(key, []).size() > 100000:
			return false
		for entry in data.get(key, []):
			if not entry is Dictionary:
				return false
			for field in entry:
				if field == "is_stuck":
					if not entry[field] is bool:
						return false
				elif not SaveManager._number(entry[field]):
					return false
	if int(data.get("step_count", 0)) < 0 or int(data.get("step_count", 0)) > 100000 or int(data.get("num_branches", 1)) not in range(1, 4):
		return false
	var saved_nodes := {}
	for entry in data.get("nodes", []):
		var c := Vector2i(int(entry.get("coord_x", 0)), int(entry.get("coord_y", 0)))
		var kind := int(entry.get("type", -1))
		if saved_nodes.has(c) or kind not in range(5) or absi(c.x) > 100000 or absi(c.y) > 100000:
			return false
		if kind == NodeType.DEFENSE and int(entry.get("sub_type", -1)) not in range(5):
			return false
		saved_nodes[c] = kind
	var saved_core := Vector2i(int(data.get("core_x", 0)), int(data.get("core_y", 0)))
	if saved_nodes.get(saved_core, -1) != NodeType.CORE:
		return false
	var incoming := {}
	var adjacency := {}
	for c in saved_nodes:
		incoming[c] = 0
	for entry in data.get("edges", []):
		var source := Vector2i(int(entry.get("from_x", 0)), int(entry.get("from_y", 0)))
		var target := Vector2i(int(entry.get("to_x", 0)), int(entry.get("to_y", 0)))
		if not saved_nodes.has(source) or not saved_nodes.has(target) or HexMath.hex_distance(source, target) != 1:
			return false
		if not adjacency.has(source):
			adjacency[source] = []
		if adjacency[source].has(target):
			return false
		adjacency[source].append(target)
		incoming[target] += 1
	# Iterative topological check avoids recursion on malicious/deep graphs.
	var ready: Array = []
	for c in incoming:
		if incoming[c] == 0:
			ready.append(c)
	var visited := 0
	while visited < ready.size():
		var c = ready[visited]
		visited += 1
		for target in adjacency.get(c, []):
			incoming[target] -= 1
			if incoming[target] == 0:
				ready.append(target)
	if visited != saved_nodes.size():
		return false
	for key in ["spawner_types", "dist_from_core"]:
		for entry in data.get(key, []):
			var c := Vector2i(int(entry.get("coord_x", 0)), int(entry.get("coord_y", 0)))
			if not saved_nodes.has(c):
				return false
			if key == "spawner_types" and int(entry.get("type", -1)) not in range(5):
				return false
			if key == "dist_from_core" and int(entry.get("dist", -1)) < 0:
				return false
	for entry in data.get("spawners", []):
		var c := Vector2i(int(entry.get("coord_x", 0)), int(entry.get("coord_y", 0)))
		if saved_nodes.get(c, -1) != NodeType.SPAWNER:
			return false
	return true
