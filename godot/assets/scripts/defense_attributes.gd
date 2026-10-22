class_name DefenseAttributes
extends RefCounted

## Universal defense attribute vector supporting endless procedural merging.

# 1. Base Archetype & Merge Level
var base_archetype: int = 0 # Defense.Type.TURRET
var merge_level: int = 1

# 2. Combat Cadence & Aim
var damage: int = 25
var cooldown_ticks: int = 10 # 20 TPS
var targeting_ticks: int = 5
var rotation_speed: float = 12.0
var range_tiles: float = 3.5
var min_range_tiles: float = 0.0

# 3. Projectile Transit
var projectile_ticks: int = 2 # Discrete flight duration
var arc_elevation: float = 0.0 # Vertical pixel displacement for lobbed shells

# 4. Penetration & Area of Effect
var pierce_count: int = 1 # Number of enemies pierced (1 = single target)
var aoe_radius_tiles: float = 0.0
var aoe_damage: int = 0
var chain_count: int = 0

# 5. Ground Hazard / Lingering Entity
var lifetime_after_landing_ticks: int = 0 # Remaining ground life (e.g. spikes, sludge)
var speed_after_landing_tiles: float = 0.0 # Forward drift velocity across ground

# 6. Status Effects
var slowdown_percent: float = 0.0 # 0.0 to 1.0 (e.g. 0.30 = 30% slower)
var slowdown_duration_ticks: int = 0
var poison_damage_per_tick: int = 0
var poison_duration_ticks: int = 0

## Creates a default attribute vector for a given base defense type
static func create_default(def_type: int) -> DefenseAttributes:
	var attr = DefenseAttributes.new()
	attr.base_archetype = def_type
	attr.merge_level = 1

	match def_type:
		0: # Defense.Type.TURRET (Rapid Kinetic)
			attr.damage = 25
			attr.cooldown_ticks = 10
			attr.targeting_ticks = 5
			attr.rotation_speed = 12.0
			attr.range_tiles = 3.5
			attr.min_range_tiles = 0.0
			attr.projectile_ticks = 2
			attr.pierce_count = 1
			attr.aoe_radius_tiles = 0.0
			attr.aoe_damage = 0

		1: # Defense.Type.ARTILLERY (Heavy Lobbed AoE)
			attr.damage = 140
			attr.cooldown_ticks = 35
			attr.targeting_ticks = 16
			attr.rotation_speed = 6.5
			attr.range_tiles = 3.5
			attr.min_range_tiles = 1.5
			attr.projectile_ticks = 20
			attr.arc_elevation = 30.0
			attr.pierce_count = 1
			attr.aoe_radius_tiles = 1.40
			attr.aoe_damage = 140

		2: # Defense.Type.PYLON (Piercing Beam)
			attr.damage = 22
			attr.cooldown_ticks = 18
			attr.targeting_ticks = 8
			attr.rotation_speed = 9.5
			attr.range_tiles = 2.5
			attr.min_range_tiles = 0.0
			attr.projectile_ticks = 0 # Instant beam
			attr.pierce_count = 10    # Carves through multiple enemies
			attr.aoe_radius_tiles = 0.40 # Beam width
			attr.aoe_damage = 22

	return attr

## Merges another defense attribute vector into this one.
## Base archetype and delivery mode are preserved from the original base defense.
## All other attributes are combined with additive progression and donor-specific perks.
func merge_donor(donor: DefenseAttributes) -> void:
	merge_level += 1

	# 1. Constant linear damage scaling (prevents runaway exponential growth)
	damage += GameBalance.MERGE_BONUS_DAMAGE

	# 2. Donor archetype trait inheritance
	match donor.base_archetype:
		0: # Donor is TURRET: grants rate-of-fire cadence, faster lock-on, snappier projectile transit
			cooldown_ticks = maxi(3, cooldown_ticks - 1)
			targeting_ticks = maxi(2, targeting_ticks - 1)
			if projectile_ticks > 2:
				projectile_ticks = maxi(2, projectile_ticks - 2)

		1: # Donor is ARTILLERY: grants AoE blast or expands existing blast radius, adds ground hazard
			if aoe_radius_tiles <= 0.0:
				aoe_radius_tiles = 0.75
				aoe_damage = int(round(float(damage) * 0.65))
			else:
				aoe_radius_tiles += 0.25
				aoe_damage = maxi(aoe_damage, int(round(float(damage) * 0.75)))
			# Repeat merges introduce lingering ground hazard
			if merge_level >= 3:
				lifetime_after_landing_ticks = maxi(lifetime_after_landing_ticks, 25) # 1.25s hazard

		2: # Donor is PYLON: grants penetration / piercing lines, increases range, adds beam energy
			pierce_count += 2
			range_tiles += 0.35

	# 3. Inherit donor's specialized status / secondary attributes if donor had them
	if donor.slowdown_percent > 0.0:
		slowdown_percent = clampf(maxf(slowdown_percent, donor.slowdown_percent) + 0.05, 0.0, 0.75)
		slowdown_duration_ticks = maxi(slowdown_duration_ticks, donor.slowdown_duration_ticks)

	if donor.poison_damage_per_tick > 0:
		poison_damage_per_tick += donor.poison_damage_per_tick
		poison_duration_ticks = maxi(poison_duration_ticks, donor.poison_duration_ticks)

	if donor.chain_count > 0:
		chain_count += donor.chain_count

	if donor.lifetime_after_landing_ticks > 0:
		lifetime_after_landing_ticks = maxi(lifetime_after_landing_ticks, donor.lifetime_after_landing_ticks)
		speed_after_landing_tiles = maxf(speed_after_landing_tiles, donor.speed_after_landing_tiles)
