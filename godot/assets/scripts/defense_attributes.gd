class_name DefenseAttributes
extends RefCounted

## Universal 3-Slot Modular Defense Attribute Model
## Slot 0: Base Tower Chassis
## Slot 1: Left Module (First Merge)
## Slot 2: Right Module (Second Merge)

var base_archetype: int = 0
var donor_1: int = -1 # -1 if not merged
var donor_2: int = -1 # -1 if not merged
var merge_level: int = 1
var hybrid_title: String = "TURRET"

# Firing & Burst Cadence
var damage: int = 25
var burst_count: int = 1
var intra_burst_ticks: int = 0
var inter_burst_cooldown_ticks: int = 10
var targeting_ticks: int = 5
var rotation_speed: float = 12.0
var range_tiles: float = 3.5
var min_range_tiles: float = 0.0

# Projectile Transit
var projectile_type: String = "bullet" # "bullet", "shell", "laser", "arc"
var projectile_ticks: int = 2
var arc_elevation: float = 0.0

# Area of Effect, Pierce & Chains
var pierce_count: int = 1
var aoe_radius_tiles: float = 0.0
var aoe_damage: int = 0
var chain_count: int = 0

# Status Effects & Lingering Ground Hazards
var lifetime_after_landing_ticks: int = 0
var slowdown_percent: float = 0.0
var slowdown_duration_ticks: int = 0
var poison_damage_per_tick: int = 0
var poison_duration_ticks: int = 0

# Compatibility accessor
var cooldown_ticks: int:
	get:
		return inter_burst_cooldown_ticks
	set(val):
		inter_burst_cooldown_ticks = val

static func create_default(def_type: int) -> DefenseAttributes:
	var attr = DefenseAttributes.new()
	attr.base_archetype = def_type
	attr.donor_1 = -1
	attr.donor_2 = -1
	attr.merge_level = 1
	attr.recalculate()
	return attr

## Recalculates all combat stats and procedural title directly from Base + Donor 1 + Donor 2
func recalculate() -> void:
	# 1. Base Archetype Foundation
	match base_archetype:
		0: # TURRET (Rapid Kinetic)
			hybrid_title = "VULCAN"
			damage = 25
			range_tiles = 3.5
			min_range_tiles = 0.0
			burst_count = 1
			intra_burst_ticks = 0
			inter_burst_cooldown_ticks = 10
			targeting_ticks = 5
			rotation_speed = 12.0
			projectile_type = "bullet"
			projectile_ticks = 2
			pierce_count = 1
			aoe_radius_tiles = 0.0
			aoe_damage = 0

		1: # ARTILLERY (Heavy Siege)
			hybrid_title = "MORTAR"
			damage = 140
			range_tiles = 3.5
			min_range_tiles = 1.5
			burst_count = 1
			intra_burst_ticks = 0
			inter_burst_cooldown_ticks = 35
			targeting_ticks = 15
			rotation_speed = 6.5
			projectile_type = "shell"
			projectile_ticks = 20
			arc_elevation = 30.0
			pierce_count = 1
			aoe_radius_tiles = 1.40
			aoe_damage = 140

		2: # PYLON (Piercing Prism Lance)
			hybrid_title = "PRISM"
			damage = 24
			range_tiles = 2.8
			min_range_tiles = 0.0
			burst_count = 1
			intra_burst_ticks = 0
			inter_burst_cooldown_ticks = 16
			targeting_ticks = 6
			rotation_speed = 9.5
			projectile_type = "laser"
			projectile_ticks = 4
			pierce_count = 8
			aoe_radius_tiles = 0.0
			aoe_damage = 0

		3: # TESLA (Arc Lightning Discharge)
			hybrid_title = "TESLA"
			damage = 38
			range_tiles = 2.6
			min_range_tiles = 0.0
			burst_count = 1
			intra_burst_ticks = 0
			inter_burst_cooldown_ticks = 22
			targeting_ticks = 4
			rotation_speed = 14.0
			projectile_type = "arc"
			projectile_ticks = 3
			pierce_count = 1
			chain_count = 3
			aoe_radius_tiles = 0.0
			aoe_damage = 0

		4: # FLAK (Scatter Shrapnel Spikes / Area Denial Caltrops)
			hybrid_title = "FLAK"
			damage = 22 # per spike pellet
			range_tiles = 2.6
			min_range_tiles = 0.0
			burst_count = 3
			intra_burst_ticks = 2
			inter_burst_cooldown_ticks = 30
			targeting_ticks = 8
			rotation_speed = 10.0
			projectile_type = "flak"
			projectile_ticks = 4
			pierce_count = 1
			aoe_radius_tiles = 0.0
			aoe_damage = 0
			lifetime_after_landing_ticks = 60 # Lingers on the path as a sharp spike trap!

	# 2. Apply Donor 1 Perks (Left Module)
	if donor_1 != -1:
		_apply_donor_perk(donor_1)

	# 3. Apply Donor 2 Perks (Right Module)
	if donor_2 != -1:
		_apply_donor_perk(donor_2)

	# 4. Generate Procedural Hybrid Title
	_generate_title()

func _apply_donor_perk(donor_type: int) -> void:
	match donor_type:
		0: # Donor is TURRET: +Burst Volley, faster reload cadence, snappier targeting
			burst_count += 1
			intra_burst_ticks = maxi(1, 3 - burst_count)
			inter_burst_cooldown_ticks = maxi(6, int(float(inter_burst_cooldown_ticks) * 0.82))
			targeting_ticks = maxi(2, targeting_ticks - 1)
			damage += 12

		1: # Donor is ARTILLERY: +AoE Blast, +Damage, Crater Hazard
			if aoe_radius_tiles <= 0.0:
				aoe_radius_tiles = 0.85
				aoe_damage = int(round(float(damage) * 0.70))
			else:
				aoe_radius_tiles += 0.35
				aoe_damage += 30
			damage += 20
			lifetime_after_landing_ticks = maxi(lifetime_after_landing_ticks, 25)

		2: # Donor is PYLON: +Pierce, +Range, Laser Ionization
			pierce_count += 3
			range_tiles += 0.40
			damage += 14
			if projectile_type == "laser":
				slowdown_percent = clampf(slowdown_percent + 0.25, 0.0, 0.60)
				slowdown_duration_ticks = 45
			elif base_archetype == 0:
				projectile_type = "bullet"
			elif base_archetype == 2 and (donor_1 == 0 or donor_2 == 0):
				chain_count += 2

		3: # Donor is TESLA: +Chain Lightning, +Stun/Slow shock
			chain_count += 2
			damage += 16
			slowdown_percent = clampf(slowdown_percent + 0.35, 0.0, 0.75)
			slowdown_duration_ticks = 30

		4: # Donor is FLAK: +Pellet Burst & Shrapnel AoE
			burst_count += 2
			damage += 10
			if aoe_radius_tiles <= 0.0:
				aoe_radius_tiles = 0.50
				aoe_damage = 15
			else:
				aoe_radius_tiles += 0.20
				aoe_damage += 15

func _generate_title() -> void:
	var prefix = ""
	var core_name = ""
	var suffix = ""

	match base_archetype:
		0: core_name = "VULCAN"
		1: core_name = "MORTAR"
		2: core_name = "PYLON"
		3: core_name = "TESLA"
		4: core_name = "FLAK"

	if merge_level == 1:
		hybrid_title = core_name
		return

	# First donor prefix
	match donor_1:
		0: prefix = "RAPID"
		1: prefix = "HEAVY"
		2: prefix = "ION"
		3: prefix = "VOLTAIC"
		4: prefix = "SHRAPNEL"

	# Second donor suffix
	if donor_2 != -1:
		match donor_2:
			0: suffix = "STORM"
			1: suffix = "SEISMIC"
			2: suffix = "PRISMATIC"
			3: suffix = "TEMPEST"
			4: suffix = "BARRAGE"

	if suffix != "":
		hybrid_title = "%s %s %s" % [prefix, core_name, suffix]
	else:
		hybrid_title = "%s %s" % [prefix, core_name]

func merge_donor(donor: DefenseAttributes) -> bool:
	if merge_level >= 3:
		return false

	if donor_1 == -1:
		donor_1 = donor.base_archetype
	elif donor_2 == -1:
		donor_2 = donor.base_archetype

	merge_level += 1
	recalculate()
	return true
