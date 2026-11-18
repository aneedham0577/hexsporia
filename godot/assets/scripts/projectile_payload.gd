class_name ProjectilePayload
extends RefCounted

## Declarative Projectile Specification:
## Cleanly decouples transit delivery physics and impact behavior from Defense chassis stats.

enum DeliveryType {
	BALLISTIC_BULLET, # Direct linear flight to target
	PARABOLIC_SHELL,  # Arcing 3D parabolic trajectory with ground shadow
	PIERCING_LANCE,   # High-speed beam lance that sweeps through all entities in line
	ELECTRIC_BOLT,    # High-energy crackling electrical charge
	SCATTER_PELLET    # High-spread pellet that embeds on ground if missing
}

enum ImpactFxType {
	NONE,
	BULLET_SPARK,     # Small kinetic impact sparks
	LASER_CROSS_FLASH,# Focused high-energy cyan/violet cross glint
	EXPLOSION,        # Compact fiery blast shockwave
	ELECTRIC_BURST,   # Multi-forked electric arc flash
	FLAK_BURST        # Shrapnel pop / caltrop embedding
}

# --- Delivery Configuration ---
var delivery: DeliveryType = DeliveryType.BALLISTIC_BULLET
var can_pierce: bool = true # If false (e.g. PARABOLIC_SHELL mortar), pierce attributes convert to blast amplification
var flight_ticks: int = 2
var arc_elevation: float = 0.0 # Height peak for PARABOLIC_SHELL
var projectile_modulate: Color = Color.WHITE
var projectile_scale: Vector2 = Vector2.ONE
var impact_fx: ImpactFxType = ImpactFxType.BULLET_SPARK
var impact_sound: String = "bullet_hit"

# --- Primary Hit & Pierce ---
var direct_damage: int = 25
var pierce_count: int = 1
var pierce_travel_distance_tiles: float = 0.0 # Distance projectile continues forward along vector after hitting target

## Declarative modifier method: Adds pierce capabilities to the payload.
## If the delivery cannot pierce (e.g. explosive mortar shell), it generically translates
## the piercing energy into expanded blast pressure without hardcoding any specific combination.
func add_pierce(extra_pierce: int, extra_travel_tiles: float) -> void:
	if can_pierce:
		pierce_count += extra_pierce
		pierce_travel_distance_tiles = maxf(pierce_travel_distance_tiles, extra_travel_tiles)
	else:
		# Universal rule: Pierce energy converts to shockwave propagation
		if aoe_radius_tiles <= 0.0:
			aoe_radius_tiles = 0.85
			aoe_damage = int(round(float(direct_damage) * 0.70))
		else:
			aoe_radius_tiles += float(extra_pierce) * 0.12
			aoe_damage += extra_pierce * 8

# --- Area of Effect (AoE) Detonation ---
var aoe_radius_tiles: float = 0.0
var aoe_damage: int = 0
var aoe_fx: ImpactFxType = ImpactFxType.NONE

# --- Chain Arc Discharge ---
var chain_count: int = 0
var chain_damage: int = 0
var chain_range_px: float = 48.0

# --- Ground Hazards (Deploy on impact or miss) ---
var ground_hazard_type: String = "" # "caltrop_spike", "crater_scorch", "cryo_field"
var ground_hazard_ticks: int = 0
var ground_hazard_damage: int = 0

# --- Status Effects Applied on Hit / Blast ---
var status_slow_ratio: float = 0.0
var status_slow_ticks: int = 0
var status_shock_duration_ticks: int = 0
var status_poison_dpt: int = 0
var status_poison_ticks: int = 0

static func create_default(base_archetype: int) -> ProjectilePayload:
	var p = ProjectilePayload.new()
	match base_archetype:
		0: # TURRET (Kinetic Vulcan)
			p.delivery = DeliveryType.BALLISTIC_BULLET
			p.flight_ticks = 2
			p.direct_damage = 25
			p.pierce_count = 1
			p.impact_fx = ImpactFxType.NONE
			p.impact_sound = "bullet_hit"

		1: # ARTILLERY (Heavy Mortar)
			p.delivery = DeliveryType.PARABOLIC_SHELL
			p.can_pierce = false # Parabolic siege ordnance impacts the ground and detonates
			p.flight_ticks = 13
			p.arc_elevation = 30.0
			p.direct_damage = 140
			p.pierce_count = 1
			p.aoe_radius_tiles = 1.05 # Tighter, punchier tactical explosion
			p.aoe_damage = 140
			p.impact_fx = ImpactFxType.EXPLOSION
			p.aoe_fx = ImpactFxType.EXPLOSION
			p.impact_sound = "artillery_impact"
			p.ground_hazard_type = "crater_scorch"
			p.ground_hazard_ticks = 25
			p.ground_hazard_damage = 15

		2: # PYLON (Piercing Prism Lance)
			p.delivery = DeliveryType.PIERCING_LANCE
			p.flight_ticks = 4
			p.direct_damage = 28
			p.pierce_count = 8
			p.pierce_travel_distance_tiles = 4.2 # Pierces right through the line
			p.impact_fx = ImpactFxType.NONE
			p.impact_sound = "" # Laser identity comes from the shot, not each pierced target.

		3: # TESLA (Arc Lightning)
			p.delivery = DeliveryType.ELECTRIC_BOLT
			p.flight_ticks = 3
			p.direct_damage = 38
			p.pierce_count = 1
			p.chain_count = 3
			p.chain_damage = 20
			p.impact_fx = ImpactFxType.NONE
			p.impact_sound = "" # One electrical zap per shot; no repeated target-hit noise.
			p.status_shock_duration_ticks = 3 # ~0.15s stun stall + white flash

		4: # FLAK (Area Denial Spike Dispenser)
			p.delivery = DeliveryType.SCATTER_PELLET
			p.flight_ticks = 4
			p.direct_damage = 22
			p.pierce_count = 1
			p.impact_fx = ImpactFxType.NONE
			p.impact_sound = "flak_land"
			p.ground_hazard_type = "caltrop_spike"
			p.ground_hazard_ticks = -1 # -1 = Lingers indefinitely until an enemy steps on it!
			p.ground_hazard_damage = 22

	return p

func serialize() -> Dictionary:
	return {
		"delivery": delivery,
		"can_pierce": can_pierce,
		"flight_ticks": flight_ticks,
		"arc_elevation": arc_elevation,
		"projectile_modulate": [projectile_modulate.r, projectile_modulate.g, projectile_modulate.b, projectile_modulate.a],
		"projectile_scale": [projectile_scale.x, projectile_scale.y],
		"impact_fx": impact_fx,
		"impact_sound": impact_sound,
		"direct_damage": direct_damage,
		"pierce_count": pierce_count,
		"pierce_travel_distance_tiles": pierce_travel_distance_tiles,
		"aoe_radius_tiles": aoe_radius_tiles,
		"aoe_damage": aoe_damage,
		"aoe_fx": aoe_fx,
		"chain_count": chain_count,
		"chain_damage": chain_damage,
		"chain_range_px": chain_range_px,
		"ground_hazard_type": ground_hazard_type,
		"ground_hazard_ticks": ground_hazard_ticks,
		"ground_hazard_damage": ground_hazard_damage,
		"status_slow_ratio": status_slow_ratio,
		"status_slow_ticks": status_slow_ticks,
		"status_shock_duration_ticks": status_shock_duration_ticks,
		"status_poison_dpt": status_poison_dpt,
		"status_poison_ticks": status_poison_ticks,
	}

static func deserialize(data: Dictionary) -> ProjectilePayload:
	var p = ProjectilePayload.new()
	p.delivery = int(data.get("delivery", DeliveryType.BALLISTIC_BULLET))
	p.can_pierce = bool(data.get("can_pierce", true))
	p.flight_ticks = int(data.get("flight_ticks", 2))
	p.arc_elevation = float(data.get("arc_elevation", 0.0))
	var mod_arr = data.get("projectile_modulate", [1.0, 1.0, 1.0, 1.0])
	p.projectile_modulate = Color(mod_arr[0], mod_arr[1], mod_arr[2], mod_arr[3])
	var sc_arr = data.get("projectile_scale", [1.0, 1.0])
	p.projectile_scale = Vector2(sc_arr[0], sc_arr[1])
	p.impact_fx = int(data.get("impact_fx", ImpactFxType.NONE))
	p.impact_sound = str(data.get("impact_sound", ""))
	p.direct_damage = int(data.get("direct_damage", 25))
	p.pierce_count = int(data.get("pierce_count", 1))
	p.pierce_travel_distance_tiles = float(data.get("pierce_travel_distance_tiles", 0.0))
	p.aoe_radius_tiles = float(data.get("aoe_radius_tiles", 0.0))
	p.aoe_damage = int(data.get("aoe_damage", 0))
	p.aoe_fx = int(data.get("aoe_fx", ImpactFxType.NONE))
	p.chain_count = int(data.get("chain_count", 0))
	p.chain_damage = int(data.get("chain_damage", 0))
	p.chain_range_px = float(data.get("chain_range_px", 48.0))
	p.ground_hazard_type = str(data.get("ground_hazard_type", ""))
	p.ground_hazard_ticks = int(data.get("ground_hazard_ticks", 0))
	p.ground_hazard_damage = int(data.get("ground_hazard_damage", 0))
	p.status_slow_ratio = float(data.get("status_slow_ratio", 0.0))
	p.status_slow_ticks = int(data.get("status_slow_ticks", 0))
	p.status_shock_duration_ticks = int(data.get("status_shock_duration_ticks", 0))
	p.status_poison_dpt = int(data.get("status_poison_dpt", 0))
	p.status_poison_ticks = int(data.get("status_poison_ticks", 0))
	return p
