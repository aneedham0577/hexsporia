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
	LASER_PRISM_HIT,  # Cyan/violet prismatic flash ring with particle sparks
	EXPLOSION,        # Heavy fiery shockwave detonation
	ELECTRIC_BURST,   # Multi-forked electric arc flash
	FLAK_BURST        # Shrapnel pop / caltrop embedding
}

# --- Delivery Configuration ---
var delivery: DeliveryType = DeliveryType.BALLISTIC_BULLET
var flight_ticks: int = 2
var arc_elevation: float = 0.0 # Height peak for PARABOLIC_SHELL
var projectile_modulate: Color = Color.WHITE
var projectile_scale: Vector2 = Vector2.ONE
var impact_fx: ImpactFxType = ImpactFxType.BULLET_SPARK
var impact_sound: String = "bullet_hit"

# --- Primary Hit & Pierce ---
var direct_damage: int = 25
var pierce_count: int = 1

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
			p.impact_fx = ImpactFxType.BULLET_SPARK
			p.impact_sound = "bullet_hit"

		1: # ARTILLERY (Heavy Mortar)
			p.delivery = DeliveryType.PARABOLIC_SHELL
			p.flight_ticks = 20
			p.arc_elevation = 30.0
			p.direct_damage = 140
			p.pierce_count = 1
			p.aoe_radius_tiles = 1.40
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
			p.direct_damage = 24
			p.pierce_count = 8
			p.impact_fx = ImpactFxType.LASER_PRISM_HIT
			p.impact_sound = "pylon_hit"
			p.status_slow_ratio = 0.35 # Cryo Glaze slow
			p.status_slow_ticks = 45

		3: # TESLA (Arc Lightning)
			p.delivery = DeliveryType.ELECTRIC_BOLT
			p.flight_ticks = 3
			p.direct_damage = 38
			p.pierce_count = 1
			p.chain_count = 3
			p.chain_damage = 20
			p.impact_fx = ImpactFxType.ELECTRIC_BURST
			p.impact_sound = "tesla_chain"
			p.status_shock_duration_ticks = 30 # Tesla Shock Paralysis

		4: # FLAK (Scatter Shrapnel / Caltrop Trap)
			p.delivery = DeliveryType.SCATTER_PELLET
			p.flight_ticks = 4
			p.direct_damage = 22
			p.pierce_count = 1
			p.impact_fx = ImpactFxType.FLAK_BURST
			p.impact_sound = "flak_trigger"
			p.ground_hazard_type = "caltrop_spike"
			p.ground_hazard_ticks = 60
			p.ground_hazard_damage = 22

	return p
