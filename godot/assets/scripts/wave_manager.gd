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

## Prepares wave threat: each active frontier spawner schedules exactly 1 slime
## with level allocated proportionally to its distance from the core.
func prepare_wave(wave_num: int) -> void:
	current_wave = wave_num
	is_wave_active = true
	wave_tick_timer = 0
	scheduled_spawns.clear()

	if dag.spawners.is_empty():
		return

	var total_threat = GameBalance.get_total_threat(wave_num, dag.spawners.size())
	var spawner_levels = GameBalance.distribute_spawner_threat(dag.spawners, dag.dist_from_core, dag.core, total_threat)

	for sp in dag.spawners:
		var sp_type_idx = dag.spawner_types.get(sp, 0)
		var slime_type_name = GameBalance.SPAWNER_TYPE_NAMES.get(sp_type_idx, "slime_acid")
		var assigned_level = spawner_levels.get(sp, 1)

		var event = SpawnEvent.new()
		event.spawner_coord = sp
		event.slime_type = slime_type_name
		event.launch_tick = 0
		event.level = assigned_level
		scheduled_spawns.append(event)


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
