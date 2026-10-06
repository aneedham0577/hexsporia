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
# 3. WAVE & THREAT SYNTHESIS
# ==============================================================================
const PULSE_DELAY_SECONDS: float = 4.0

## Total threat budget for a given wave/step count:
## Step 1 = Threat 1, growing purely with step count.
static func get_total_threat(step_count: int) -> int:
	return maxi(1, int(round(pow(float(step_count), 1.25))))

## Number of subwave pulses per wave equals active spore count.
static func get_subwave_pulse_count(active_spores: int) -> int:
	return maxi(1, active_spores)

# ==============================================================================
# 4. SLIME ENEMIES (TYPES, STATS & LEVEL SCALING)
# ==============================================================================
const SLIME_TYPES: Array[String] = ["slime_acid", "slime_magma", "slime_void"]

const SLIME_BASE_STATS: Dictionary = {
	"slime_acid": {
		"speed": 1.0,
		"base_hp": 100,
		"spore_damage": 10
	},
	"slime_magma": {
		"speed": 0.5,
		"base_hp": 200,
		"spore_damage": 25
	},
	"slime_void": {
		"speed": 2.0,
		"base_hp": 50,
		"spore_damage": 15
	}
}

const STRIDE_DISTANCE: float = 0.85 # Constant tile distance per visual surge
const SPLIT_INVULNERABILITY_TIME: float = 0.0 # Protection window after mitosis split

## Continuous HP scaling across arbitrary levels:
## HP = base_hp * (1 + 0.75*(L-1) + 0.25*(L-1)^1.15)
static func get_enemy_max_hp(base_hp: int, level: int) -> int:
	if level <= 1:
		return base_hp
	var diff = float(level - 1)
	return int(round(float(base_hp) * (1.0 + diff * 0.75 + pow(diff, 1.15) * 0.25)))

## Continuous visual sprite scale based on level:
static func get_enemy_visual_scale(level: int) -> float:
	return clampf(0.75 + log(float(level)) * 0.32, 0.70, 2.25)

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
