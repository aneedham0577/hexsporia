class_name DefensePartRegistry
extends RefCounted

## Data-Driven Registry for Modular Defense Visuals.
## Supports dozens of interchangeable components per layer using a standardized socket grid.

enum Slot {
	FOUNDATION,
	CHASSIS,
	BARREL,
	CORE,
	AUX_LEFT,
	AUX_RIGHT
}

class PartDefinition:
	var id: String
	var slot: int
	var texture_path: String
	var hframes: int = 20
	var z_index: int = 0
	var offset: Vector2 = Vector2.ZERO
	var eval_score: Callable # (attr: DefenseAttributes) -> float

static var _parts: Array[PartDefinition] = []
static var _initialized: bool = false

static func _ensure_initialized() -> void:
	if _initialized:
		return
	_initialized = true
	_register_all_parts()

static func register_part(def: PartDefinition) -> void:
	_parts.append(def)

static func _register_all_parts() -> void:
	_parts.clear()

	# =========================================================================
	# 1. FOUNDATIONS (Ground mount / base hex)
	# =========================================================================
	_reg_part("foundation_standard", Slot.FOUNDATION, "res://assets/sprites/part_foundation_standard/sheet.png", 20, 20, Vector2.ZERO,
		func(attr: DefenseAttributes) -> float:
			return 10.0 if attr.merge_level < 3 else 1.0
	)
	_reg_part("foundation_reinforced", Slot.FOUNDATION, "res://assets/sprites/part_foundation_reinforced/sheet.png", 20, 20, Vector2.ZERO,
		func(attr: DefenseAttributes) -> float:
			return 20.0 if attr.merge_level >= 3 else 0.0
	)

	# =========================================================================
	# 2. CHASSIS (Naked Swivel Dome centered at [32, 32])
	# =========================================================================
	_reg_part("chassis_turret", Slot.CHASSIS, "res://assets/sprites/part_chassis_turret/sheet.png", 20, 22, Vector2.ZERO,
		func(attr: DefenseAttributes) -> float:
			return 50.0 if attr.base_archetype == Defense.Type.TURRET else 0.0
	)
	_reg_part("chassis_artillery", Slot.CHASSIS, "res://assets/sprites/part_chassis_artillery/sheet.png", 20, 22, Vector2.ZERO,
		func(attr: DefenseAttributes) -> float:
			return 50.0 if attr.base_archetype == Defense.Type.ARTILLERY else 0.0
	)
	_reg_part("chassis_pylon", Slot.CHASSIS, "res://assets/sprites/part_chassis_pylon/sheet.png", 20, 22, Vector2.ZERO,
		func(attr: DefenseAttributes) -> float:
			return 50.0 if attr.base_archetype == Defense.Type.PYLON else 0.0
	)

	# =========================================================================
	# 3. BARRELS / EMITTERS (Forward weapon hardpoint at [32, 4]-[32, 32])
	# =========================================================================
	# Railgun / Pierce Needle: high priority if piercing
	_reg_part("barrel_rail", Slot.BARREL, "res://assets/sprites/part_barrel_rail/sheet.png", 20, 23, Vector2.ZERO,
		func(attr: DefenseAttributes) -> float:
			return 100.0 if attr.pierce_count >= 2 else 0.0
	)
	# Heavy Siege Mortar: high priority if strong AoE
	_reg_part("barrel_mortar", Slot.BARREL, "res://assets/sprites/part_barrel_mortar/sheet.png", 20, 23, Vector2.ZERO,
		func(attr: DefenseAttributes) -> float:
			return 90.0 if attr.aoe_radius_tiles >= 1.2 or attr.base_archetype == Defense.Type.ARTILLERY else 0.0
	)
	# Twin Rapid-Fire Barrels: high priority for high cadence (cooldown <= 7 ticks)
	_reg_part("barrel_twin", Slot.BARREL, "res://assets/sprites/part_barrel_twin/sheet.png", 20, 23, Vector2.ZERO,
		func(attr: DefenseAttributes) -> float:
			return 80.0 if attr.cooldown_ticks <= 7 else 0.0
	)
	# Gatling Rotary: highest cadence (< 5 ticks)
	_reg_part("barrel_gatling", Slot.BARREL, "res://assets/sprites/part_barrel_gatling/sheet.png", 20, 23, Vector2.ZERO,
		func(attr: DefenseAttributes) -> float:
			return 85.0 if attr.cooldown_ticks <= 4 else 0.0
	)
	# Energy Focus Prism / Pylon Beam:
	_reg_part("barrel_prism", Slot.BARREL, "res://assets/sprites/part_barrel_prism/sheet.png", 20, 23, Vector2.ZERO,
		func(attr: DefenseAttributes) -> float:
			return 75.0 if attr.base_archetype == Defense.Type.PYLON and attr.pierce_count < 2 else 0.0
	)
	# Standard Single Kinetic Barrel: baseline fallback
	_reg_part("barrel_single", Slot.BARREL, "res://assets/sprites/part_barrel_single/sheet.png", 20, 23, Vector2.ZERO,
		func(_attr: DefenseAttributes) -> float:
			return 10.0
	)

	# =========================================================================
	# 4. CENTRAL CORES (Reactor socket at [32, 32])
	# =========================================================================
	# Void / Singularity Core:
	_reg_part("core_violet", Slot.CORE, "res://assets/sprites/part_core_violet/sheet.png", 20, 25, Vector2.ZERO,
		func(attr: DefenseAttributes) -> float:
			return 100.0 if attr.pierce_count >= 2 or attr.chain_count > 0 else 0.0
	)
	# Cryo / Frost Diamond Core:
	_reg_part("core_cyan", Slot.CORE, "res://assets/sprites/part_core_cyan/sheet.png", 20, 25, Vector2.ZERO,
		func(attr: DefenseAttributes) -> float:
			return 90.0 if attr.slowdown_percent > 0.0 else 0.0
	)
	# Toxic Emerald Bio Core:
	_reg_part("core_emerald", Slot.CORE, "res://assets/sprites/part_core_emerald/sheet.png", 20, 25, Vector2.ZERO,
		func(attr: DefenseAttributes) -> float:
			return 95.0 if attr.poison_damage_per_tick > 0 else 0.0
	)
	# Amber Kinetic Power Core:
	_reg_part("core_amber", Slot.CORE, "res://assets/sprites/part_core_amber/sheet.png", 20, 25, Vector2.ZERO,
		func(attr: DefenseAttributes) -> float:
			return 20.0 if attr.merge_level > 1 else 5.0
	)

	# =========================================================================
	# 5. AUXILIARY / FLANK HARDPOINTS ([16, 32] and [48, 32])
	# =========================================================================
	# Cryo Radiator Cooling Fins
	_reg_part("aux_cryo_fins", Slot.AUX_LEFT, "res://assets/sprites/part_aux_cryo_fins/sheet.png", 20, 24, Vector2.ZERO,
		func(attr: DefenseAttributes) -> float:
			return 50.0 if attr.slowdown_percent > 0.0 else 0.0
	)
	# Toxic Bio-Canisters
	_reg_part("aux_toxic_vials", Slot.AUX_RIGHT, "res://assets/sprites/part_aux_toxic_vials/sheet.png", 20, 24, Vector2.ZERO,
		func(attr: DefenseAttributes) -> float:
			return 50.0 if attr.poison_damage_per_tick > 0 else 0.0
	)
	# Ammo Drum (for high cadence kinetic)
	_reg_part("aux_ammo_drum", Slot.AUX_LEFT, "res://assets/sprites/part_aux_ammo_drum/sheet.png", 20, 24, Vector2.ZERO,
		func(attr: DefenseAttributes) -> float:
			return 40.0 if attr.cooldown_ticks <= 6 and attr.slowdown_percent == 0.0 else 0.0
	)
	# Capacitor Battery (for pylon / energy resonance)
	_reg_part("aux_capacitor", Slot.AUX_RIGHT, "res://assets/sprites/part_aux_capacitor/sheet.png", 20, 24, Vector2.ZERO,
		func(attr: DefenseAttributes) -> float:
			return 45.0 if attr.base_archetype == Defense.Type.PYLON and attr.poison_damage_per_tick == 0 else 0.0
	)

static func _reg_part(id: String, slot: int, tex_path: String, hframes: int, z_idx: int, offset: Vector2, eval_fn: Callable) -> void:
	var def = PartDefinition.new()
	def.id = id
	def.slot = slot
	def.texture_path = tex_path
	def.hframes = hframes
	def.z_index = z_idx
	def.offset = offset
	def.eval_score = eval_fn
	_parts.append(def)

## Evaluates all registered parts against the defense attributes and picks the best matching part for each slot.
static func resolve_composite(attr: DefenseAttributes) -> Dictionary:
	_ensure_initialized()
	var result: Dictionary = {
		Slot.FOUNDATION: null,
		Slot.CHASSIS: null,
		Slot.BARREL: null,
		Slot.CORE: null,
		Slot.AUX_LEFT: null,
		Slot.AUX_RIGHT: null,
	}

	var best_scores: Dictionary = {
		Slot.FOUNDATION: 0.0,
		Slot.CHASSIS: 0.0,
		Slot.BARREL: 0.0,
		Slot.CORE: 0.0,
		Slot.AUX_LEFT: 0.0,
		Slot.AUX_RIGHT: 0.0,
	}

	for p in _parts:
		if p.eval_score.is_valid():
			var score: float = float(p.eval_score.call(attr))
			if score > best_scores[p.slot]:
				best_scores[p.slot] = score
				result[p.slot] = p

	return result
