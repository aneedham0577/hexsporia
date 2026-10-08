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
## Total wave threat budget (total levels across all spawners): scales with step/wave
static func get_total_threat(step_count: int, num_spawners: int) -> int:
	var base = int(round(pow(float(maxi(1, step_count)), 1.35) * 3.5))
	# Ensure each spawner gets at least 3 levels
	return maxi(num_spawners * 3, base)

## Distributes total threat (levels) across spawners proportionally to distance from core
static func distribute_spawner_threat(spawners: Array[Vector2i], dist_map: Dictionary, core: Vector2i, total_threat: int) -> Dictionary:
	var result: Dictionary = {}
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
		var int_part = maxi(2, int(floor(exact_share)))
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

## Archetype swarm count bounds: Magma splits into few heavyweights; Void splits into larger swarms
const ARCHETYPE_COUNT_RANGES: Dictionary = {
	SpawnerType.MAGMA: Vector2i(1, 3),   # Few, tanky juggernauts
	SpawnerType.ACID: Vector2i(3, 7),    # Balanced escort pack
	SpawnerType.VOID: Vector2i(6, 11)    # Fast, agile swarm
}

## Partitions a spawner's total level budget into N slimes of uniform level
## Returns an Array of ints, each representing a slime's level (sum of levels = total_budget)
static func partition_spawner_threat(sp_type: int, total_budget: int) -> Array[int]:
	var r = ARCHETYPE_COUNT_RANGES.get(sp_type, Vector2i(3, 6))
	# Clamped by total_budget (each slime must be at least Level 1)
	var max_possible = mini(r.y, total_budget)
	var min_possible = mini(r.x, max_possible)
	var count = randi_range(min_possible, max_possible)
	count = maxi(1, count)

	# Distribute levels evenly among the count
	var base_lvl = int(floor(float(total_budget) / float(count)))
	var rem = total_budget - (base_lvl * count)

	var levels: Array[int] = []
	for i in range(count):
		var lvl = base_lvl + (1 if i < rem else 0)
		levels.append(maxi(1, lvl))
	return levels

## Wave spawn duration over which all slimes from a spawner emerge
const WAVE_SPAWN_DURATION_SECONDS: float = 22.0
const MIN_SPAWN_INTERVAL_SECONDS: float = 1.50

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
		"speed": 0.90,
		"base_hp": 100,
		"core_damage": 25
	},
	"slime_void": {
		"speed": 1.10,
		"base_hp": 60,
		"core_damage": 15
	}
}

const STRIDE_DISTANCE: float = 0.85 # Constant tile distance per visual surge
const SPLIT_INVULNERABILITY_TIME: float = 0.0

## Linear HP scaling with level: Level 1 = base_hp, Level 2 = 2x, Level 5 = 5x
static func get_enemy_max_hp(base_hp: int, level: int) -> int:
	return base_hp * maxi(1, level)

## Asymptotic visual scale based on HP: starts at 0.75 (at low HP) and smoothly approaches 2.50
## Half-saturation constant (K = 350.0): at ~350 HP scale is 1.625 (midway), approaching 2.5 for massive bosses
static func get_enemy_visual_scale(hp: int) -> float:
	var h = float(maxi(0, hp))
	const K: float = 10000.0
	return 0.75 + 1.75 * (h / (h + K))

# ==============================================================================
# 5. DEFENSES & WEAPONS
# ==============================================================================
const DEFENSE_COST: int = 100
const STARTING_BIOMATTER: int = 150
const WAVE_CLEAR_BONUS: int = 25

# Resource Blobs (Frontier Harvest Spores)
const RESOURCE_BLOB_BOUNTY: int = 50
const RESOURCE_BLOB_BASE_HP: int = 150
const RESOURCE_BLOB_HP_PER_WAVE: int = 25

const DEFENSE_STATS: Dictionary = {
	0: { # Defense.Type.TURRET
		"range_tiles": 3.5,
		"min_range_tiles": 0.0,
		"damage": 25,
		"cooldown_ticks": 10,       # 10 ticks = 0.5s (2 shots per second)
		"targeting_ticks": 5,       # 5 ticks = 0.25s lock-on calibration
		"rotation_speed": 12.0,     # rad/s visual tracking speed
		"frames_per_shot": 5,
		"total_shots_in_anim": 4
	},
	1: { # Defense.Type.ARTILLERY
		"range_tiles": 3.5,
		"min_range_tiles": 1.5,
		"damage": 100,
		"cooldown_ticks": 40,       # 40 ticks = 2.0s (1 shot every 2 seconds)
		"targeting_ticks": 20,      # 20 ticks = 1.0s lock-on calibration
		"rotation_speed": 6.0,      # rad/s heavier, slower traverse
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
		"cooldown_ticks": 20,       # 20 ticks = 1.0s (1 pulse per second)
		"targeting_ticks": 10,      # 10 ticks = 0.5s focus calibration
		"rotation_speed": 9.0,      # rad/s tracking speed
		"beam_width_px": 28.0,
		"frames_per_shot": 20,
		"total_shots_in_anim": 1
	}
}

static func get_defense_stat(def_type: int, key: String, default_val = null):
	if DEFENSE_STATS.has(def_type):
		return DEFENSE_STATS[def_type].get(key, default_val)
	return default_val
