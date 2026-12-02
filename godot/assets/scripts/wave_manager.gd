class_name WaveManager
extends RefCounted

## WaveManager:
## Manages convergent wave generation where frontier Spawners release Level 1 slimes
## directed inward towards the Core at (0,0).
##
## Allocates threat budget (N level 1 slimes) across frontier spawners weighted by distance from core.
## Schedules arrival-aligned launches so slimes from distant and nearby spawners converge
## at intermediate branch junctions over an arrival window, creating dynamic collision/fusion opportunities.

class SpawnEvent extends RefCounted:
	var spawner_coord: Vector2i
	var slime_type: String
	var launch_tick: int
	var level: int = 1
	var spawn_seed: int = 0

var dag: HexDAG
var current_wave: int = 1
var is_wave_active: bool = false
var scheduled_spawns: Array[SpawnEvent] = []
var wave_tick_timer: int = 0
var spawn_cursor: int = 0

func _init(p_dag: HexDAG):
	dag = p_dag

## Prepares wave threat: apportion total level budget across spawners based on distance.
## Each spawner partitions its allocated budget into archetype-appropriate swarm counts
## (Magma = 1-4 heavyweights, Acid = 4-9 troopers, Void = 8-16 swarmers) scheduled periodically.
##
## Caller must re-seed the wave RNG immediately before this call, e.g.:
##   wave_rng.seed = RunRng.hash_seed(run_seed, "wave", wave_num)
func prepare_wave(wave_num: int, wave_rng: RandomNumberGenerator = null) -> void:
	current_wave = wave_num
	is_wave_active = true
	wave_tick_timer = 0
	scheduled_spawns.clear()
	spawn_cursor = 0

	if dag.spawners.is_empty():
		return

	var total_threat = GameBalance.get_total_threat(wave_num, dag.spawners.size())
	var spawner_budgets = GameBalance.distribute_spawner_threat(dag.spawners, dag.dist_from_core, dag.core, total_threat)

	for sp in dag.spawners:
		var sp_type_idx = dag.spawner_types.get(sp, 0)
		var slime_type_name = GameBalance.SPAWNER_TYPE_NAMES.get(sp_type_idx, "slime_acid")
		var budget = spawner_budgets.get(sp, 3)
		var slime_levels = GameBalance.partition_spawner_threat(sp_type_idx, budget, wave_rng)

		# Group slimes into clusters for natural pack emergence
		var cluster_range = GameBalance.CLUSTER_SIZE_RANGE.get(sp_type_idx, Vector2i(2, 3))
		var cluster_groups: Array[Array] = []
		var cur_group: Array[int] = []
		var group_target_size = wave_rng.randi_range(cluster_range.x, cluster_range.y) if wave_rng else randi_range(cluster_range.x, cluster_range.y)

		for lvl in slime_levels:
			cur_group.append(lvl)
			if cur_group.size() >= group_target_size:
				cluster_groups.append(cur_group)
				cur_group = []
				group_target_size = wave_rng.randi_range(cluster_range.x, cluster_range.y) if wave_rng else randi_range(cluster_range.x, cluster_range.y)
		if not cur_group.is_empty():
			cluster_groups.append(cur_group)

		var num_clusters = cluster_groups.size()
		var last_cluster_base_time: float = -GameBalance.MIN_CLUSTER_INTERVAL_SECONDS

		for c_idx in range(num_clusters):
			var frac = float(c_idx) / float(maxi(1, num_clusters))
			var cluster_base_time = frac * GameBalance.WAVE_SPAWN_DURATION_SECONDS
			if c_idx > 0 and num_clusters > 1:
				var jitter = (GameBalance.WAVE_SPAWN_DURATION_SECONDS / float(num_clusters)) * 0.25
				var jitter_offset = wave_rng.randf_range(-jitter, jitter) if wave_rng else randf_range(-jitter, jitter)
				cluster_base_time += jitter_offset

			cluster_base_time = maxf(cluster_base_time, last_cluster_base_time + GameBalance.MIN_CLUSTER_INTERVAL_SECONDS)
			last_cluster_base_time = cluster_base_time

			var group = cluster_groups[c_idx]
			for member_idx in range(group.size()):
				var spawn_time = cluster_base_time + float(member_idx) * GameBalance.IN_CLUSTER_SPACING_SECONDS
				var launch_tick = TickManager.seconds_to_ticks(maxf(0.0, spawn_time))

				var event = SpawnEvent.new()
				event.spawner_coord = sp
				event.slime_type = slime_type_name
				event.launch_tick = launch_tick
				event.level = group[member_idx]
				event.spawn_seed = wave_rng.randi() if wave_rng else (c_idx * 1000 + member_idx)
				scheduled_spawns.append(event)


	# Sort by launch tick ascending
	scheduled_spawns.sort_custom(func(a, b): return a.launch_tick < b.launch_tick)


## Advance 1 tick in simulation: returns any slimes that should be spawned this tick
func advance_tick() -> Array[SpawnEvent]:
	var due_spawns: Array[SpawnEvent] = []
	if not is_wave_active:
		return due_spawns

	while spawn_cursor < scheduled_spawns.size() and scheduled_spawns[spawn_cursor].launch_tick <= wave_tick_timer:
		due_spawns.append(scheduled_spawns[spawn_cursor])
		spawn_cursor += 1

	wave_tick_timer += 1
	return due_spawns

func is_spawning_complete() -> bool:
	return spawn_cursor >= scheduled_spawns.size()

func get_remaining_spawns_count() -> int:
	return maxi(0, scheduled_spawns.size() - spawn_cursor)

func stop() -> void:
	is_wave_active = false
	scheduled_spawns.clear()
	spawn_cursor = 0
	wave_tick_timer = 0


func reset() -> void:
	current_wave = 1
	is_wave_active = false
	scheduled_spawns.clear()
	spawn_cursor = 0
	wave_tick_timer = 0

func serialize() -> Dictionary:
	var spawns_data: Array = []
	for ev in scheduled_spawns.slice(spawn_cursor):
		spawns_data.append({
			"spawner_x": ev.spawner_coord.x,
			"spawner_y": ev.spawner_coord.y,
			"slime_type": ev.slime_type,
			"launch_tick": ev.launch_tick,
			"level": ev.level,
			"spawn_seed": ev.spawn_seed,
		})
	return {
		"current_wave": current_wave,
		"is_wave_active": is_wave_active,
		"wave_tick_timer": wave_tick_timer,
		"scheduled_spawns": spawns_data,
	}

func deserialize(data: Dictionary) -> void:
	current_wave = int(data.get("current_wave", 1))
	is_wave_active = bool(data.get("is_wave_active", false))
	wave_tick_timer = int(data.get("wave_tick_timer", 0))
	scheduled_spawns.clear()
	spawn_cursor = 0
	var spawns_data = data.get("scheduled_spawns", [])
	for entry in spawns_data:
		var ev = SpawnEvent.new()
		ev.spawner_coord = Vector2i(int(entry.get("spawner_x", 0)), int(entry.get("spawner_y", 0)))
		ev.slime_type = str(entry.get("slime_type", "slime_acid"))
		ev.launch_tick = int(entry.get("launch_tick", 0))
		ev.level = int(entry.get("level", 1))
		ev.spawn_seed = int(entry.get("spawn_seed", 0))
		scheduled_spawns.append(ev)


func get_core_damage(slime_type: String, level: int) -> int:
	return GameBalance.get_enemy_core_damage(slime_type, level)


func get_scheduled_core_damage() -> int:
	var damage := 0
	for event in scheduled_spawns.slice(spawn_cursor):
		damage += get_core_damage(event.slime_type, event.level)
	return damage
