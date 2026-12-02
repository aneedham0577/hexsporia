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

# Firing & Burst Cadence (Tower properties)
var damage: int = 25
var burst_count: int = 1
var intra_burst_ticks: int = 0
var inter_burst_cooldown_ticks: int = 10
var targeting_ticks: int = 5
var rotation_speed: float = 12.0
var range_tiles: float = 3.5
var min_range_tiles: float = 0.0

# Backward compatibility accessors
var cooldown_ticks: int:
	get:
		return inter_burst_cooldown_ticks
	set(val):
		inter_burst_cooldown_ticks = val

var projectile_ticks: int:
	get:
		var p = create_projectile_payload()
		return p.flight_ticks

var arc_elevation: float:
	get:
		var p = create_projectile_payload()
		return p.arc_elevation

var pierce_count: int:
	get:
		var p = create_projectile_payload()
		return p.pierce_count

var aoe_radius_tiles: float:
	get:
		var p = create_projectile_payload()
		return p.aoe_radius_tiles

var aoe_damage: int:
	get:
		var p = create_projectile_payload()
		return p.aoe_damage

var chain_count: int:
	get:
		var p = create_projectile_payload()
		return p.chain_count

var lifetime_after_landing_ticks: int:
	get:
		var p = create_projectile_payload()
		return p.ground_hazard_ticks

var slowdown_percent: float:
	get:
		var p = create_projectile_payload()
		return p.status_slow_ratio

var slowdown_duration_ticks: int:
	get:
		var p = create_projectile_payload()
		return p.status_slow_ticks

var poison_damage_per_tick: int:
	get:
		var p = create_projectile_payload()
		return p.status_poison_dpt

var poison_duration_ticks: int:
	get:
		var p = create_projectile_payload()
		return p.status_poison_ticks

static func create_default(def_type: int) -> DefenseAttributes:
	var attr = DefenseAttributes.new()
	attr.base_archetype = def_type
	attr.donor_1 = -1
	attr.donor_2 = -1
	attr.merge_level = 1
	attr.recalculate()
	return attr

## Recalculates all chassis stats and procedural title directly from Base + Donor 1 + Donor 2
func recalculate() -> void:
	# 1. Base Archetype Chassis Foundation
	match base_archetype:
		0: # TURRET (Rapid Kinetic)
			damage = 25
			range_tiles = 3.5
			min_range_tiles = 0.0
			burst_count = 1
			intra_burst_ticks = 0
			inter_burst_cooldown_ticks = 10
			targeting_ticks = 5
			rotation_speed = 12.0

		1: # ARTILLERY (Heavy Siege)
			damage = 140
			range_tiles = 3.5
			min_range_tiles = 1.5
			burst_count = 1
			intra_burst_ticks = 0
			inter_burst_cooldown_ticks = 35
			targeting_ticks = 15
			rotation_speed = 6.5

		2: # PYLON (Piercing Prism Lance)
			damage = 24
			range_tiles = 2.8
			min_range_tiles = 0.0
			burst_count = 1
			intra_burst_ticks = 0
			inter_burst_cooldown_ticks = 16
			targeting_ticks = 6
			rotation_speed = 9.5

		3: # TESLA (Arc Lightning Discharge)
			damage = 38
			range_tiles = 2.6
			min_range_tiles = 0.0
			burst_count = 1
			intra_burst_ticks = 0
			inter_burst_cooldown_ticks = 22
			targeting_ticks = 4
			rotation_speed = 14.0

		4: # FLAK (Scatter Shrapnel Spikes / Caltrops)
			damage = 14
			range_tiles = 2.6
			min_range_tiles = 0.0
			burst_count = 3
			intra_burst_ticks = 2
			inter_burst_cooldown_ticks = 30
			targeting_ticks = 8
			rotation_speed = 10.0

	# 2. Chassis Modifiers from Donors
	if donor_1 != -1:
		_apply_chassis_donor(donor_1)
	if donor_2 != -1:
		_apply_chassis_donor(donor_2)

	# 3. Generate Procedural Hybrid Title
	_generate_title()

func _apply_chassis_donor(donor_type: int) -> void:
	match donor_type:
		0: # TURRET: +Burst Volley, faster cadence, snappier swivel
			burst_count += 1
			intra_burst_ticks = maxi(1, 3 - burst_count)
			inter_burst_cooldown_ticks = maxi(6, int(float(inter_burst_cooldown_ticks) * 0.82))
			targeting_ticks = maxi(2, targeting_ticks - 1)
			damage += 12
		1: # ARTILLERY: Heavy siege reinforcement
			damage += 20
			inter_burst_cooldown_ticks = int(float(inter_burst_cooldown_ticks) * 1.05)
		2: # PYLON: Optics amplification
			range_tiles += 0.40
			damage += 14
		3: # TESLA: Capacitor coils
			damage += 16
			rotation_speed += 1.5
		4: # FLAK: Multiplex chambers — add +1 burst volley with modest damage increase
			burst_count += 1
			damage += 6
			if intra_burst_ticks <= 0:
				intra_burst_ticks = 2

## Creates the complete declarative ProjectilePayload for a shot fired by this defense.
## Base defines delivery physics & core payload; donors declaratively enrich the payload.
var _payload_key: Array = []
var _cached_payload: ProjectilePayload

func create_projectile_payload() -> ProjectilePayload:
	var key := [base_archetype, donor_1, donor_2, merge_level, damage]
	if key == _payload_key and _cached_payload != null:
		return _cached_payload
	_payload_key = key
	var payload = ProjectilePayload.create_default(base_archetype)
	payload.direct_damage = damage

	if donor_1 != -1:
		_contribute_projectile_payload(donor_1, payload)
	if donor_2 != -1:
		_contribute_projectile_payload(donor_2, payload)

	# Cosmestic tinting based on active attributes
	if payload.aoe_radius_tiles > 0.0 and payload.chain_count > 0:
		payload.projectile_modulate = Color(1.8, 1.2, 2.8, 1.0) # Violet shock-explosion
	elif payload.aoe_radius_tiles > 0.0:
		payload.projectile_modulate = Color(2.4, 1.2, 0.4, 1.0) # Amber explosion
	elif payload.chain_count > 0:
		payload.projectile_modulate = Color(1.2, 0.7, 2.5, 1.0) # Electric violet
	elif payload.status_slow_ratio > 0.0:
		payload.projectile_modulate = Color(0.4, 1.8, 2.5, 1.0) # Glacial cyan
	elif merge_level >= 2:
		payload.projectile_modulate = Color(2.0, 1.8, 0.6, 1.0) # High-energy gold

	# Combat has always used final chassis damage for the direct hit. Keep that
	# value authoritative in the payload too, so UI and projectiles agree.
	payload.direct_damage = damage
	_cached_payload = payload
	return payload

func _contribute_projectile_payload(donor_type: int, p: ProjectilePayload) -> void:
	match donor_type:
		0: # TURRET donor: High-velocity kinetic punch
			p.flight_ticks = maxi(1, int(float(p.flight_ticks) * 0.85))
			p.direct_damage += 12

		1: # ARTILLERY donor: Explosive ordnance & crater hazard
			if p.aoe_radius_tiles <= 0.0:
				p.aoe_radius_tiles = 0.85
				p.aoe_damage = int(round(float(damage) * 0.70))
			else:
				p.aoe_radius_tiles += 0.35
				p.aoe_damage += 35
			p.aoe_fx = ProjectilePayload.ImpactFxType.EXPLOSION
			p.ground_hazard_type = "crater_scorch"
			p.ground_hazard_ticks = maxi(p.ground_hazard_ticks, 25)
			p.ground_hazard_damage = maxi(p.ground_hazard_damage, 15)

		2: # PYLON donor: Optical focus & piercing
			p.add_pierce(3, 2.2)
			p.direct_damage += 15
			if p.delivery == ProjectilePayload.DeliveryType.BALLISTIC_BULLET:
				p.projectile_scale = Vector2(0.9, 1.8) # Elongated into kinetic lance

		3: # TESLA donor: Branching chain lightning & Shock stun
			p.chain_count += 2
			p.chain_damage = maxi(p.chain_damage, int(round(float(damage) * 0.50)))
			p.status_shock_duration_ticks = maxi(p.status_shock_duration_ticks, 3)

		4: # FLAK donor: Deploys persistent caltrop spike traps
			p.ground_hazard_type = "caltrop_spike"
			p.ground_hazard_ticks = -1 # Lingers indefinitely until detonated!
			p.ground_hazard_damage = maxi(p.ground_hazard_damage, 25)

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
	damage += GameBalance.MERGE_BONUS_DAMAGE
	return true


func get_display_stats() -> Dictionary:
	var payload := create_projectile_payload()
	var cycle_ticks := inter_burst_cooldown_ticks + maxi(0, burst_count - 1) * maxi(1, intra_burst_ticks)
	var shots_per_second := float(burst_count * GameBalance.TICKS_PER_SECOND) / maxi(1, cycle_ticks)
	return {
		"DAMAGE": float(payload.direct_damage),
		"BURSTS": float(burst_count),
		"FIRE RATE": shots_per_second,
		"RANGE": range_tiles,
		"MIN RANGE": min_range_tiles,
		"PIERCE": float(maxi(0, payload.pierce_count - 1)),
		"CHAIN": float(payload.chain_count),
		"BLAST": payload.aoe_radius_tiles,
		"CALTROPS": float(payload.ground_hazard_damage) if payload.ground_hazard_type == "caltrop_spike" else 0.0,
	}


static var _display_stat_bounds: Dictionary = {}

static func get_display_stat_bounds() -> Dictionary:
	if not _display_stat_bounds.is_empty():
		return _display_stat_bounds
	for base in range(5):
		for first in range(-1, 5):
			for second in range(-1, 5):
				if first == -1 and second != -1:
					continue
				var build := create_default(base)
				if first >= 0:
					build.merge_donor(create_default(first))
				if second >= 0:
					build.merge_donor(create_default(second))
				var stats := build.get_display_stats()
				for key in stats:
					if not _display_stat_bounds.has(key):
						_display_stat_bounds[key] = {"min": 0.0, "max": 0.0, "observed_min": float(stats[key])}
					_display_stat_bounds[key]["max"] = maxf(_display_stat_bounds[key]["max"], stats[key])
					_display_stat_bounds[key]["observed_min"] = minf(_display_stat_bounds[key]["observed_min"], stats[key])
	return _display_stat_bounds
