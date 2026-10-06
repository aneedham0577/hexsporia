class_name WaveManager
extends RefCounted

# Wave Structure:
# Wave contains K subwaves (pulses).
# K = floor(ln(wave_number)) + 1
# Total threat budget per wave scales with wave number and spore count.

class SubwavePulse extends RefCounted:
	var slime_type: String
	var root_level: int
	# routing_tree: Dictionary mapping node_coord (Vector2i) -> Dictionary of child_coord (Vector2i) -> child_level (int)
	var routing_tree: Dictionary = {}

var dag: HexDAG
var current_wave: int = 1
var is_wave_active: bool = false
var subwaves_queue: Array[SubwavePulse] = []
var pulse_delay_ticks: int = 0
var next_pulse_timer_ticks: int = 0

const SLIME_TYPES: Array[String] = ["slime_acid", "slime_magma", "slime_void"]

func _init(p_dag: HexDAG):
	dag = p_dag

# Computes distance-weighted spore levels and backtracks down the DAG to create a SubwavePulse
func synthesize_subwave_pulse(slime_type: String, pulse_threat_budget: int) -> SubwavePulse:
	var pulse = SubwavePulse.new()
	pulse.slime_type = slime_type

	if dag.spores.is_empty():
		pulse.root_level = maxi(1, pulse_threat_budget)
		return pulse

	# 1. Calculate Distance Weights per leaf spore
	var spore_weights: Array[float] = []
	var total_weight: float = 0.0
	for sp in dag.spores:
		var d = maxf(1.0, float(HexMath.hex_distance(sp, dag.spawner)))
		spore_weights.append(d)
		total_weight += d

	# 2. Hamilton-Hare Largest-Remainder Apportionment for exact integer level distribution
	var spore_allocations: Dictionary = {} # spore (Vector2i) -> int (level)
	var remainders: Array[Dictionary] = [] # {spore, remainder}
	var allocated_sum: int = 0

	for i in range(dag.spores.size()):
		var sp = dag.spores[i]
		var exact_share = (spore_weights[i] / total_weight) * float(pulse_threat_budget)
		var int_part = int(floor(exact_share))
		var rem = exact_share - float(int_part)
		# Guarantee at least level 1 per spore if budget allows
		int_part = maxi(1, int_part)
		spore_allocations[sp] = int_part
		allocated_sum += int_part
		remainders.append({"spore": sp, "rem": rem})

	# Adjust if allocated sum exceeds or falls short of budget
	if allocated_sum < pulse_threat_budget:
		remainders.sort_custom(func(a, b): return a["rem"] > b["rem"])
		var diff = pulse_threat_budget - allocated_sum
		for i in range(mini(diff, remainders.size())):
			var sp = remainders[i]["spore"]
			spore_allocations[sp] += 1
	elif allocated_sum > pulse_threat_budget:
		# If budget was very small and min 1 pushed it over, keep allocated_sum as actual total
		pass

	# 3. Post-Order Backtrack Synthesis (Leaf Spores -> Spawner Hive)
	# Build DAG parent lookup: child -> Array[parent]
	var parents_map: Dictionary = {} # Vector2i -> Array[Vector2i]
	for parent in dag.dag.keys():
		for child in dag.dag[parent]:
			if not parents_map.has(child):
				parents_map[child] = []
			parents_map[child].append(parent)

	# Topological / Depth order from furthest nodes to $(0,0)$
	var all_nodes = dag.nodes.keys()
	all_nodes.sort_custom(func(a, b):
		return dag.dist_from_spawner.get(a, 0) > dag.dist_from_spawner.get(b, 0)
	)

	# node_demand: Vector2i -> int (total level flowing through this node)
	var node_demand: Dictionary = {}
	for sp in dag.spores:
		node_demand[sp] = spore_allocations.get(sp, 1)

	# routing_tree: parent (Vector2i) -> { child (Vector2i): child_level (int) }
	var routing: Dictionary = {}

	for u in all_nodes:
		var cur_demand = node_demand.get(u, 0)
		if cur_demand <= 0:
			continue

		# If node has parents, apportion its demand to parent(s)
		var parents: Array = parents_map.get(u, [])
		if not parents.is_empty():
			# In tree DAGs each child typically has 1 parent. If confluence (multiple parents), divide or assign to closest
			var best_parent = parents[0]
			for p in parents:
				if dag.dist_from_spawner.get(p, 0) < dag.dist_from_spawner.get(best_parent, 0):
					best_parent = p

			if not routing.has(best_parent):
				routing[best_parent] = {}
			routing[best_parent][u] = routing[best_parent].get(u, 0) + cur_demand
			node_demand[best_parent] = node_demand.get(best_parent, 0) + cur_demand

	pulse.routing_tree = routing
	pulse.root_level = node_demand.get(dag.spawner, pulse_threat_budget)
	return pulse

# Prepares and returns the queue of K subwave pulses for a given wave number
func prepare_wave(wave_num: int) -> Array[SubwavePulse]:
	current_wave = wave_num
	var k_pulses = maxi(1, dag.spores.size())

	# Total threat grows purely with step count (threat = 1 at step 1)
	# Spores only dictate how this threat budget is partitioned and distributed across branches
	var total_wave_threat = maxi(1, int(round(pow(float(wave_num), 1.25))))
	var per_pulse_threat = maxi(1, int(round(float(total_wave_threat) / float(k_pulses))))

	subwaves_queue.clear()
	# Randomize sequence of distinct slime types across the pulses
	var shuffled_types = SLIME_TYPES.duplicate()
	shuffled_types.shuffle()

	for p_idx in range(k_pulses):
		var type_name = shuffled_types[p_idx % shuffled_types.size()]
		var pulse = synthesize_subwave_pulse(type_name, per_pulse_threat)
		subwaves_queue.append(pulse)

	pulse_delay_ticks = TickManager.seconds_to_ticks(4.0) # 4 seconds between pulses
	next_pulse_timer_ticks = 0
	is_wave_active = true
	return subwaves_queue

func reset() -> void:
	current_wave = 1
	is_wave_active = false
	subwaves_queue.clear()
	next_pulse_timer_ticks = 0

