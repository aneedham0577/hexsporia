class_name GameBalance
extends RefCounted

## GameBalance: Centralized configuration for all balancing numbers, stats, and formulas.

## Set to true to enable debug hotkeys (F1, F10 menu capture, Alt+R, S, Ctrl+1..3), Reset Game Over, and the Debug tab in Pause/Options.
const DEBUG_TOOLS_ENABLED: bool = false
## Set to true (alongside DEBUG_TOOLS_ENABLED) to enable defense recycling.
const RECYCLE_ENABLED: bool = true

# ==============================================================================
# 1. SIMULATION & TICK ENGINE
# ==============================================================================
const TICKS_PER_SECOND: int = 20
const TICK_DELTA: float = 1.0 / float(TICKS_PER_SECOND)
const MILLITILES_PER_TILE: int = 1000 # 1000 discrete millitiles per hex tile edge

# ==============================================================================
# 2. MAP & PROCEDURAL FRONTIER GROWTH
# ==============================================================================
const INITIAL_SETUP_STEPS: int = 5
const BASE_SPLIT_CHANCE: float = 0.30
const BASE_MERGE_CHANCE: float = 0.25

## Pacing exponents:
## - THREAT_EXPONENT: dictates the growth rate of enemy threat/HP (O(w^1.6)).
## - INCOME_EXPONENT: dictates the growth rate of per-wave biomass yield (O(w^0.5)).
## Cumulative defenses grow as the integral of income O(w^1.5), so threat O(w^1.6)
## gradually tightens the pressure, making AOE, pierce, and tactical placement essential!
const THREAT_EXPONENT: float = 1.6
const INCOME_EXPONENT: float = 0.5

## Spawner expansion exponent: controls the maximum frontier spawners allowed.
## Kept separate from combat pacing because the explorer spawner drives linear
## directional expansion on the 2D hex grid.
const SPAWNER_EXPONENT: float = 0.67 # O(step^0.67) ~ O(step^(2/3))

## Maximum number of spawners allowed as map expands with step count
static func get_max_spawners(step_count: int, num_branches: int) -> int:
	return maxi(num_branches, int(round(pow(float(step_count), SPAWNER_EXPONENT))))

# ==============================================================================
# 3. WAVE & THREAT CONFIGURATION
# ==============================================================================
## Total wave threat budget (total levels across all spawners): scales as O(w^THREAT_EXPONENT)
static func get_total_threat(step_count: int, num_spawners: int) -> int:
	var w = float(maxi(1, step_count))
	var base = int(round(pow(w, THREAT_EXPONENT) * 3.0))
	# Frontier floor averages 2.5 levels per spawner.
	return maxi(ceili(num_spawners * 2.5), base)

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

	# Reserve the same minimum for every spawner, then apportion the remainder.
	# Clamping independent weighted shares can otherwise exceed the total budget.
	var minimum := mini(2, floori(float(maxi(0, total_threat)) / spawners.size()))
	var remaining := maxi(0, total_threat - minimum * spawners.size())
	var remainders: Array[Dictionary] = []
	var allocated_sum := 0
	for i in range(spawners.size()):
		var exact_share: float = remaining * sp_dists[i] / total_dist
		var units := floori(exact_share)
		result[spawners[i]] = minimum + units
		allocated_sum += minimum + units
		remainders.append({"spawner": spawners[i], "rem": exact_share - units})
	remainders.sort_custom(func(a, b): return a["rem"] > b["rem"])
	for i in range(total_threat - allocated_sum):
		result[remainders[i]["spawner"]] += 1

	return result

## Archetype swarm count bounds: Magma splits into heavyweights; Void splits into dense swarms
const ARCHETYPE_COUNT_RANGES: Dictionary = {
	SpawnerType.MAGMA: Vector2i(2, 5),   # Heavy hitters with escorts
	SpawnerType.ACID: Vector2i(6, 12),   # Solid escort squads
	SpawnerType.VOID: Vector2i(10, 20),  # High-density fast swarms
	SpawnerType.CRYSTAL: Vector2i(2, 4), # Heavy armored crystal vanguard
	SpawnerType.FISSION: Vector2i(12, 24)  # High-volume spore runners
}

## Partitions a spawner's total level budget into N slimes of uniform level
## Returns an Array of ints, each representing a slime's level (sum of levels = total_budget)
static func partition_spawner_threat(sp_type: int, total_budget: int, rng: RandomNumberGenerator = null) -> Array[int]:
	var r = ARCHETYPE_COUNT_RANGES.get(sp_type, Vector2i(6, 12))
	# Clamped by total_budget (each slime must be at least Level 1)
	var max_possible = mini(r.y, total_budget)
	var min_possible = mini(r.x, max_possible)
	var count = rng.randi_range(min_possible, max_possible) if rng else randi_range(min_possible, max_possible)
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
const MIN_CLUSTER_INTERVAL_SECONDS: float = 2.0
const IN_CLUSTER_SPACING_SECONDS: float = 0.35 # Rapid succession spacing within a group
const CLUSTER_SIZE_RANGE: Dictionary = {
	SpawnerType.MAGMA: Vector2i(1, 2),
	SpawnerType.ACID: Vector2i(2, 3),
	SpawnerType.VOID: Vector2i(3, 5),
	SpawnerType.CRYSTAL: Vector2i(1, 2),
	SpawnerType.FISSION: Vector2i(4, 6)
}

## Legacy, unused enemy-bounty formula. Active combat grants biomass only from biomass deposits.
const BASE_BOUNTY_PER_LEVEL: int = 15

## Calculate decaying biomass / bounty based on current progress towards core
static func get_enemy_current_bounty(level: int, current_dist: float, spawn_dist: float) -> int:
	if spawn_dist <= 0.0:
		return maxi(2, level * 2)
	var max_bounty = float(level * BASE_BOUNTY_PER_LEVEL)
	var ratio = clampf(current_dist / spawn_dist, 0.15, 1.0)
	return maxi(2, int(round(max_bounty * ratio)))

const SLIME_TYPES: Array[String] = ["slime_acid", "slime_magma", "slime_void", "slime_crystal", "slime_spore"]

enum SpawnerType {
	ACID = 0,
	MAGMA = 1,
	VOID = 2,
	CRYSTAL = 3,
	FISSION = 4
}

const SPAWNER_TYPE_NAMES: Dictionary = {
	SpawnerType.ACID: "slime_acid",
	SpawnerType.MAGMA: "slime_magma",
	SpawnerType.VOID: "slime_void",
	SpawnerType.CRYSTAL: "slime_crystal",
	SpawnerType.FISSION: "slime_spore"
}

const SLIME_BASE_STATS: Dictionary = {
	"slime_acid": {
		"speed": 1.0,
		"base_hp": 95,          # Slightly increased from 80
		"core_damage": 10
	},
	"slime_magma": {
		"speed": 0.90,
		"base_hp": 125,         # Slightly increased from 100
		"core_damage": 10
	},
	"slime_void": {
		"speed": 1.10,
		"base_hp": 75,          # Slightly increased from 60
		"core_damage": 10
	},
	"slime_crystal": {
		"speed": 0.65,          # Slow, heavily armored tank
		"base_hp": 180,
		"core_damage": 10,
		"flat_armor": 4         # Takes -4 damage from kinetic bullet hits
	},
	"slime_spore": {
		"speed": 1.30,          # Fast swarm runner
		"base_hp": 45,
		"core_damage": 10,
		"split_on_death": true  # Spawns two level-1 Fission slimes upon defeat
	}
}

const STRIDE_DISTANCE: float = 0.85 # Constant tile distance per visual surge
const SPLIT_INVULNERABILITY_TIME: float = 0.0
## Post-spawn grace period during which newly spawned enemies cannot be damaged or targeted
const ENEMY_SPAWN_INVULNERABILITY_TIME: float = 0.50 # 0.5s grace period upon emerging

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
const STARTING_BIOMASS: int = 250
const WAVE_CLEAR_BONUS: int = 25 # Legacy tuning value; no wave-clear payout is applied.
## Flat linear damage gained whenever a defense absorbs another defense in a merge
const MERGE_BONUS_DAMAGE: int = 15

## Core maximum hit points scaling per wave
static func get_core_max_hp(wave_num: int) -> int:
	return 25 * maxi(1, wave_num)

# ==============================================================================
# 6. RESOURCE BUDGETING & FRONTIER HARVEST
# ==============================================================================
const BASE_BIOMASS_PER_SPAWNER: int = 50
const CORE_BLOB_YIELD: int = 40
## Resource targets can overlap the engagement band by this radius.
const RESOURCE_BLOB_TARGET_RADIUS_TILES: float = 0.4

## Total resource budget per wave:
## Scales strictly with O(w^INCOME_EXPONENT). Since cumulative defenses scale as the integral
## O(w^(INCOME_EXPONENT + 1)) = O(w^1.5), threat scaling at O(w^1.6) creates an escalating
## tactical demand where single-target DPS alone will fall behind without AOE/pierce.
static func get_spawner_biomass_budget(step_count: int, _num_spawners: int = 0) -> int:
	var w = float(maxi(1, step_count))
	return int(round(50.0 + 26.0 * pow(w, INCOME_EXPONENT)))

## Minimum biomass yield required for a spawner to cultivate a biomass deposit.
## Spawners whose share falls below this threshold will not spawn blobs, concentrating biomass deposits on the frontier.
const MIN_BLOB_YIELD: int = 15

## Distributes total resource budget across spawners proportionally to distance from core.
## Spawners that do not qualify for MIN_BLOB_YIELD receive 0 (no blob), and their
## budget is consolidated into the qualifying frontier spawners, preserving 100% of the wave budget.
static func distribute_spawner_biomass(spawners: Array[Vector2i], dist_map: Dictionary, core: Vector2i, total_budget: int) -> Dictionary:
	var result: Dictionary = {}
	if spawners.is_empty() or total_budget <= 0:
		return result

	for sp in spawners:
		result[sp] = 0

	# First pass: compute distance-based weights for all spawners
	var total_dist: float = 0.0
	var sp_dists: Array[float] = []
	for sp in spawners:
		var d = float(maxi(1, dist_map.get(sp, HexMath.hex_distance(sp, core))))
		sp_dists.append(d)
		total_dist += d

	# Identify qualifying spawners (share >= MIN_BLOB_YIELD)
	var qualifying: Array[Vector2i] = []
	var qual_dists: Array[float] = []
	var qual_total_dist: float = 0.0

	for i in range(spawners.size()):
		var exact_share = (sp_dists[i] / total_dist) * float(total_budget)
		if exact_share >= float(MIN_BLOB_YIELD):
			qualifying.append(spawners[i])
			qual_dists.append(sp_dists[i])
			qual_total_dist += sp_dists[i]

	# Fallback: if no spawner reached threshold (e.g. very early wave or many spawners),
	# select the single furthest spawner from core to receive the entire budget.
	if qualifying.is_empty():
		var furthest_sp = spawners[0]
		var max_d = sp_dists[0]
		for i in range(1, spawners.size()):
			if sp_dists[i] > max_d:
				max_d = sp_dists[i]
				furthest_sp = spawners[i]
		result[furthest_sp] = total_budget
		return result

	# Second pass: distribute the full total_budget among qualifying spawners
	var remainders: Array[Dictionary] = []
	var allocated_sum: int = 0

	for i in range(qualifying.size()):
		var sp = qualifying[i]
		var exact_share = (qual_dists[i] / qual_total_dist) * float(total_budget)
		var int_part = int(floor(exact_share))
		var rem = exact_share - float(int_part)
		result[sp] = int_part
		allocated_sum += int_part
		remainders.append({"spawner": sp, "rem": rem})

	# Distribute integer remainder to highest fractional shares
	if allocated_sum < total_budget:
		remainders.sort_custom(func(a, b): return a["rem"] > b["rem"])
		var diff = total_budget - allocated_sum
		for i in range(mini(diff, remainders.size())):
			var sp = remainders[i]["spawner"]
			result[sp] += 1

	return result

## Biomass deposits HP scaling:
## Scales directly with the biomass yield contained within the blob.
## Rich frontier blooms are thick and durable, while small inner blooms are harvested quickly.
const RESOURCE_BLOB_BASE_HP: int = 60
const RESOURCE_BLOB_HP_PER_BIOMASS: float = 2.0

static func get_resource_blob_hp(biomass_yield: int) -> int:
	return RESOURCE_BLOB_BASE_HP + int(round(float(biomass_yield) * RESOURCE_BLOB_HP_PER_BIOMASS))

const DEFENSE_STATS: Dictionary = {
	0: { # Defense.Type.TURRET
		"range_tiles": 3.5,
		"min_range_tiles": 0.0,
		"damage": 25,
		"cooldown_ticks": 10,       # 10 ticks = 0.5s (2 shots per second)
		"targeting_ticks": 5,       # 5 ticks = 0.25s lock-on calibration
		"rotation_speed": 12.0,     # rad/s visual tracking speed
		"flight_ticks": 2,          # 2 ticks = 0.1s discrete projectile travel
		"frames_per_shot": 5,
		"total_shots_in_anim": 4
	},
	1: { # Defense.Type.ARTILLERY
		"range_tiles": 3.5,
		"min_range_tiles": 1.5,
		"damage": 140,              # Heavy explosive punch
		"cooldown_ticks": 35,       # 35 ticks = 1.75s cadence
		"targeting_ticks": 15,      # 15 ticks = 0.75s lock-on calibration
		"rotation_speed": 6.5,      # rad/s traverse speed
		"blast_radius_tiles": 1.40, # Wide AOE coverage
		"flight_ticks": 13,         # 13 ticks = 0.65s deliberate lobbed shell travel
		"arc_elevation": 30.0,
		"frames_per_shot": 20,
		"total_shots_in_anim": 1
	},
	2: { # Defense.Type.PYLON
		"range_tiles": 2.8,
		"min_range_tiles": 0.0,
		"damage": 24,
		"cooldown_ticks": 16,       # 16 ticks = 0.8s cadence
		"targeting_ticks": 6,       # 6 ticks = 0.3s focus calibration
		"rotation_speed": 9.5,      # rad/s tracking speed
		"beam_width_px": 30.0,
		"flight_ticks": 4,
		"frames_per_shot": 20,
		"total_shots_in_anim": 1
	},
	3: { # Defense.Type.TESLA
		"range_tiles": 2.6,
		"min_range_tiles": 0.0,
		"damage": 38,
		"cooldown_ticks": 22,       # 22 ticks = 1.1s cadence
		"targeting_ticks": 4,       # Rapid arc acquisition
		"rotation_speed": 14.0,
		"chain_count": 3,
		"flight_ticks": 3,
		"frames_per_shot": 10,
		"total_shots_in_anim": 1
	},
	4: { # Defense.Type.FLAK
		"range_tiles": 2.6,
		"min_range_tiles": 0.0,
		"damage": 14,
		"cooldown_ticks": 30,       # 30 ticks = 1.5s cadence
		"targeting_ticks": 8,
		"rotation_speed": 10.0,
		"blast_radius_tiles": 0.4,
		"flight_ticks": 4,
		"frames_per_shot": 5,
		"total_shots_in_anim": 4
	}
}

static func get_defense_stat(def_type: int, key: String, default_val = null):
	if DEFENSE_STATS.has(def_type):
		return DEFENSE_STATS[def_type].get(key, default_val)
	return default_val


static func get_enemy_core_damage(_slime_type: String, level: int) -> int:
	return 10 * maxi(1, level)
