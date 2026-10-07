class_name GameBalance
extends RefCounted

## GameBalance: Centralized configuration for all balancing numbers, stats, and formulas.

# ==============================================================================
# 1. SIMULATION & TICK ENGINE
# ==============================================================================
const TICKS_PER_SECOND: int = 20
const TICK_DELTA: float = 1.0 / float(TICKS_PER_SECOND)

# ==============================================================================
# 2. MAP & PROCEDURAL FRONTIER GROWTH
# ==============================================================================
const INITIAL_SETUP_STEPS: int = 5
const BASE_SPLIT_CHANCE: float = 0.30
const BASE_MERGE_CHANCE: float = 0.25

## Maximum number of spores allowed as map expands with step count: O(step^(2/3))
static func get_max_spores(step_count: int, num_branches: int) -> int:
	return maxi(num_branches, int(round(pow(float(step_count), 2.0 / 3.0))))

# ==============================================================================
# 3. WAVE & THREAT CONFIGURATION
# ==============================================================================
## Total number of Level 1 slimes to spawn in the wave across all spawners: O(step^1.25)
static func get_total_threat(step_count: int, num_spawners: int) -> int:
	var base = int(round(pow(float(maxi(1, step_count)), 1.25)))
	# Ensure each spawner gets at least 1 slime
	return maxi(num_spawners, base)

## Distributes total threat (number of level 1 slimes) across spawners
## proportionally to their distance from the core.
static func distribute_spawner_threat(spawners: Array[Vector2i], dist_map: Dictionary, core: Vector2i, total_threat: int) -> Dictionary:
	var result: Dictionary = {} # Vector2i -> int
	if spawners.is_empty():
		return result

	var total_dist: float = 0.0
	var sp_dists: Array[float] = []
	for sp in spawners:
		var d = float(maxi(1, dist_map.get(sp, HexMath.hex_distance(sp, core))))
		sp_dists.append(d)
		total_dist += d

	var remainders: Array[Dictionary] = []
	var allocated_sum: int = 0

	for i in range(spawners.size()):
		var sp = spawners[i]
		var exact_share = (sp_dists[i] / total_dist) * float(total_threat)
		var int_part = maxi(1, int(floor(exact_share)))
		var rem = exact_share - float(int_part)
		result[sp] = int_part
		allocated_sum += int_part
		remainders.append({"spawner": sp, "rem": rem})

	if allocated_sum < total_threat:
		remainders.sort_custom(func(a, b): return a["rem"] > b["rem"])
		var diff = total_threat - allocated_sum
		for i in range(mini(diff, remainders.size())):
			var sp = remainders[i]["spawner"]
			result[sp] += 1

	return result

## Pulse cadence between consecutive slime spawns from the same spawner (seconds)
## Spacing pulses by ~4.5 seconds guarantees slimes are well-separated across conduits.
const SPAWN_PULSE_INTERVAL_SECONDS: float = 4.5
const SPAWN_PULSE_JITTER_SECONDS: float = 0.6

## Base Biomatter bounty awarded per level when killed at 100% distance from core
const BASE_BOUNTY_PER_LEVEL: int = 15

## Calculate decaying biomass / bounty based on current progress towards core
static func get_enemy_current_bounty(level: int, current_dist: float, spawn_dist: float) -> int:
	if spawn_dist <= 0.0:
		return maxi(2, level * 2)
	var max_bounty = float(level * BASE_BOUNTY_PER_LEVEL)
	var ratio = clampf(current_dist / spawn_dist, 0.15, 1.0)
	return maxi(2, int(round(max_bounty * ratio)))

const SLIME_TYPES: Array[String] = ["slime_acid", "slime_magma", "slime_void"]

enum SpawnerType {
	ACID = 0,
	MAGMA = 1,
	VOID = 2
}

const SPAWNER_TYPE_NAMES: Dictionary = {
	SpawnerType.ACID: "slime_acid",
	SpawnerType.MAGMA: "slime_magma",
	SpawnerType.VOID: "slime_void"
}

const SLIME_BASE_STATS: Dictionary = {
	"slime_acid": {
		"speed": 1.0,
		"base_hp": 80,
		"core_damage": 10
	},
	"slime_magma": {
		"speed": 0.75,
		"base_hp": 160,
		"core_damage": 25
	},
	"slime_void": {
		"speed": 1.25,
		"base_hp": 50,
		"core_damage": 15
	}
}

const STRIDE_DISTANCE: float = 0.85 # Constant tile distance per visual surge
const SPLIT_INVULNERABILITY_TIME: float = 0.0

## Linear HP scaling with level: Level 1 = base_hp, Level 2 = 2x, Level 5 = 5x
static func get_enemy_max_hp(base_hp: int, level: int) -> int:
	return base_hp * maxi(1, level)

## Continuous visual sprite scale based on level:
static func get_enemy_visual_scale(level: int) -> float:
	return clampf(0.80 + log(float(maxi(1, level))) * 0.30, 0.75, 2.10)

# ==============================================================================
# 5. DEFENSES & WEAPONS
# ==============================================================================
const DEFENSE_STATS: Dictionary = {
	0: { # Defense.Type.TURRET
		"range_tiles": 3.5,
		"min_range_tiles": 0.0,
		"damage": 25,
		"fire_rate": 0.5,       # 2 shots per second
		"targeting_time": 0.25, # Quick lock-on calibration
		"frames_per_shot": 5,
		"total_shots_in_anim": 4
	},
	1: { # Defense.Type.ARTILLERY
		"range_tiles": 3.5,
		"min_range_tiles": 1.5,
		"damage": 100,
		"fire_rate": 2.0,       # 1 shot every 2 seconds
		"targeting_time": 1.0,  # Heavy lock-on calibration
		"blast_radius_tiles": 1.15,
		"flight_duration": 0.75,
		"arc_elevation": 24.0,
		"frames_per_shot": 20,
		"total_shots_in_anim": 1
	},
	2: { # Defense.Type.PYLON
		"range_tiles": 2.5,
		"min_range_tiles": 0.0,
		"damage": 15,
		"fire_rate": 1.0,       # 1 pulse per second
		"targeting_time": 0.5,  # Medium beam focus time
		"beam_width_px": 28.0,
		"frames_per_shot": 20,
		"total_shots_in_anim": 1
	}
}

static func get_defense_stat(def_type: int, key: String, default_val = null):
	if DEFENSE_STATS.has(def_type):
		return DEFENSE_STATS[def_type].get(key, default_val)
	return default_val
