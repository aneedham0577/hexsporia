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

var dag: HexDAG
var current_wave: int = 1
var is_wave_active: bool = false
var scheduled_spawns: Array[SpawnEvent] = []
var wave_tick_timer: int = 0

func _init(p_dag: HexDAG):
	dag = p_dag

## Prepares wave threat: apportion total level budget across spawners based on distance.
## Each spawner partitions its allocated budget into archetype-appropriate swarm counts
## (Magma = 1-4 heavyweights, Acid = 4-9 troopers, Void = 8-16 swarmers) scheduled periodically.
func prepare_wave(wave_num: int) -> void:
	current_wave = wave_num
	is_wave_active = true
	wave_tick_timer = 0
	scheduled_spawns.clear()

	if dag.spawners.is_empty():
		return

	var total_threat = GameBalance.get_total_threat(wave_num, dag.spawners.size())
	var spawner_budgets = GameBalance.distribute_spawner_threat(dag.spawners, dag.dist_from_core, dag.core, total_threat)

	for sp in dag.spawners:
		var sp_type_idx = dag.spawner_types.get(sp, 0)
		var slime_type_name = GameBalance.SPAWNER_TYPE_NAMES.get(sp_type_idx, "slime_acid")
		var budget = spawner_budgets.get(sp, 3)
		var slime_levels = GameBalance.partition_spawner_threat(sp_type_idx, budget)
		var count = slime_levels.size()

		var last_spawn_time: float = -GameBalance.MIN_SPAWN_INTERVAL_SECONDS
		for s_idx in range(count):
			var frac = float(s_idx) / float(maxi(1, count))
			var spawn_time = frac * GameBalance.WAVE_SPAWN_DURATION_SECONDS
			if s_idx > 0 and count > 1:
				var jitter = (GameBalance.WAVE_SPAWN_DURATION_SECONDS / float(count)) * 0.20
				spawn_time += randf_range(-jitter, jitter)
			# Enforce minimum spacing between spawns from this same spawner
			spawn_time = maxf(spawn_time, last_spawn_time + GameBalance.MIN_SPAWN_INTERVAL_SECONDS)
			last_spawn_time = spawn_time

			var launch_tick = TickManager.seconds_to_ticks(maxf(0.0, spawn_time))

			var event = SpawnEvent.new()
			event.spawner_coord = sp
			event.slime_type = slime_type_name
			event.launch_tick = launch_tick
			event.level = slime_levels[s_idx]
			scheduled_spawns.append(event)

	# Sort by launch tick ascending
	scheduled_spawns.sort_custom(func(a, b): return a.launch_tick < b.launch_tick)


## Advance 1 tick in simulation: returns any slimes that should be spawned this tick
func advance_tick() -> Array[SpawnEvent]:
	var due_spawns: Array[SpawnEvent] = []
	if not is_wave_active:
		return due_spawns

	while not scheduled_spawns.is_empty() and scheduled_spawns[0].launch_tick <= wave_tick_timer:
		due_spawns.append(scheduled_spawns.pop_front())

	wave_tick_timer += 1
	return due_spawns

func is_spawning_complete() -> bool:
	return scheduled_spawns.is_empty()

func get_remaining_spawns_count() -> int:
	return scheduled_spawns.size()

func reset() -> void:
	current_wave = 1
	is_wave_active = false
	scheduled_spawns.clear()
	wave_tick_timer = 0
