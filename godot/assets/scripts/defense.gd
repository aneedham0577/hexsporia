class_name Defense
extends Node2D

signal projectile_fired(origin: Vector2, target: Vector2, defense_type: int, damage_amount: int, target_ref: Node2D, attr: DefenseAttributes)

enum Type {
	TURRET = 0,
	ARTILLERY = 1,
	PYLON = 2,
	TESLA = 3,
	FLAK = 4
}

@export var defense_type: int = Type.TURRET
@export var range_tiles: float = 3.5
@export var min_range_tiles: float = 0.0
@export var damage: int = 25
@export var rotation_speed: float = 12.0 # Angular lerp speed (rad/sec)

var range_px: float = 97.0
var min_range_px: float = 0.0
var coord: Vector2i
var attributes: DefenseAttributes = null

const TEX_RANGE_RING: Texture2D = preload("res://assets/sprites/ui/ui_range_ring.png")
const TEX_MIN_RANGE_HAZARD: Texture2D = preload("res://assets/sprites/ui/ui_min_range_hazard.png")

@onready var base_sprite: Sprite2D = $BaseSprite
@onready var head_sprite: AnimatedSprite2D = $HeadSprite
var range_sprite: Sprite2D = null
var min_range_sprite: Sprite2D = null

# In-World Level & Archetype Visual Indicators
var tier_pips_node: Node2D = null

# Modular Visual Component Slots
var head_pivot: Node2D = null
var slot_sprites: Dictionary = {} # slot (int) -> Sprite2D
var current_barrel_recoil: float = 0.0

var target_entity: Node2D = null
var target_angle_rad: float = 0.0

# Discrete Burst Cadence Simulation State
var current_inter_burst_cooldown: int = 0
var current_lock_on_ticks: int = 0
var shots_fired_in_burst: int = 0
var current_intra_burst_delay: int = 0
var is_in_active_burst: bool = false
var is_attacking: bool = false

func _process(delta: float) -> void:
	if is_instance_valid(target_entity) or is_attacking:
		# Smooth visual interpolation towards target angle for sub-tick frame rendering
		if head_pivot:
			head_pivot.rotation = lerp_angle(head_pivot.rotation, target_angle_rad, 18.0 * delta)
		elif head_sprite:
			head_sprite.rotation = lerp_angle(head_sprite.rotation, target_angle_rad, 18.0 * delta)

	# Smooth recoil decay across the entire rotating head assembly (turret head + outrigger modules)
	if current_barrel_recoil > 0.0:
		current_barrel_recoil = maxf(0.0, current_barrel_recoil - 25.0 * delta)
		if head_pivot:
			# Push the entire head pivot backwards along its local reverse-aim axis (positive local Y is down/back)
			head_pivot.position = Vector2(0.0, current_barrel_recoil).rotated(head_pivot.rotation)
	elif head_pivot and head_pivot.position != Vector2.ZERO:
		head_pivot.position = Vector2.ZERO

func setup(p_coord: Vector2i, p_type: int, p_attr: DefenseAttributes = null) -> void:
	coord = p_coord
	defense_type = p_type
	position = HexMath.hex_to_pixel(coord)

	if p_attr != null:
		attributes = p_attr
	elif attributes == null:
		attributes = DefenseAttributes.create_default(defense_type)

	_sync_attributes_to_local()

	if head_sprite:
		target_angle_rad = head_sprite.rotation

	if head_sprite and head_sprite.sprite_frames:
		if head_sprite.sprite_frames.has_animation("idle"):
			head_sprite.play("idle")
		elif head_sprite.sprite_frames.has_animation("default"):
			head_sprite.frame = 15
			head_sprite.stop()

	_setup_range_indicator()
	_update_merge_visuals()

func _sync_attributes_to_local() -> void:
	if attributes == null:
		return
	range_tiles = attributes.range_tiles
	min_range_tiles = attributes.min_range_tiles
	damage = attributes.damage
	rotation_speed = attributes.rotation_speed

	min_range_px = HexMath.tiles_to_pixel_dist(min_range_tiles) if min_range_tiles > 0.0 else 0.0
	range_px = HexMath.tiles_to_pixel_dist(range_tiles)

## Absorb another defense's attribute vector into this defense
func merge_with(donor_attr: DefenseAttributes) -> bool:
	if attributes == null:
		attributes = DefenseAttributes.create_default(defense_type)
	var success = attributes.merge_donor(donor_attr)
	if not success:
		return false

	_sync_attributes_to_local()
	_setup_range_indicator()
	_update_merge_visuals()

	# Visual pop / flash celebrating the fusion
	var t = create_tween().set_parallel(true)
	modulate = Color(2.5, 2.2, 1.2, 1.0)
	t.tween_property(self, "modulate", Color.WHITE, 0.35)
	t.tween_property(self, "scale", Vector2(1.25, 1.25), 0.12).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	t.chain().tween_property(self, "scale", Vector2.ONE, 0.20).set_trans(Tween.TRANS_ELASTIC).set_ease(Tween.EASE_OUT)
	return true

func _update_merge_visuals() -> void:
	if attributes == null:
		return

	# Ensure HeadPivot exists for clean rotation of all turret parts together
	if not head_pivot:
		head_pivot = Node2D.new()
		head_pivot.name = "HeadPivot"
		head_pivot.z_as_relative = true
		head_pivot.z_index = 2
		add_child(head_pivot)

	# Hide legacy monolithic HeadSprite if present so it doesn't double-draw
	if head_sprite:
		head_sprite.visible = false

	# Resolve modular parts from the extensible registry
	var resolved_parts = DefensePartRegistry.resolve_composite(attributes)

	for slot_idx in [
		DefensePartRegistry.Slot.BASE_MOUNT,
		DefensePartRegistry.Slot.CENTER_HEAD,
		DefensePartRegistry.Slot.MODULE_LEFT,
		DefensePartRegistry.Slot.MODULE_RIGHT
	]:
		var def = resolved_parts.get(slot_idx)
		var existing_spr: Sprite2D = slot_sprites.get(slot_idx)

		if def == null:
			if is_instance_valid(existing_spr):
				existing_spr.queue_free()
				slot_sprites.erase(slot_idx)
			continue

		if is_instance_valid(existing_spr) and existing_spr.get_meta("part_id", "") == def["id"]:
			continue

		if is_instance_valid(existing_spr):
			existing_spr.queue_free()

		if ResourceLoader.exists(def["path"]):
			var spr = Sprite2D.new()
			spr.name = "Part_" + def["id"]
			spr.texture = load(def["path"])
			spr.hframes = def["hframes"]
			spr.frame = 0
			spr.z_index = def["z_index"]
			spr.set_meta("part_id", def["id"])

			if slot_idx == DefensePartRegistry.Slot.BASE_MOUNT:
				add_child(spr)
				if base_sprite:
					base_sprite.visible = false
			else:
				head_pivot.add_child(spr)

			slot_sprites[slot_idx] = spr

func _setup_range_indicator() -> void:
	# Range Indicators (Tactical Sprites)
	if has_node("RangeIndicator"):
		var old_line = get_node("RangeIndicator")
		if old_line is Line2D:
			old_line.visible = false

	if not range_sprite:
		range_sprite = Sprite2D.new()
		range_sprite.texture = TEX_RANGE_RING
		range_sprite.z_as_relative = false
		range_sprite.z_index = 28
		add_child(range_sprite)

	match defense_type:
		Type.TURRET:
			range_sprite.modulate = Color(1.0, 0.85, 0.2, 0.9)
		Type.ARTILLERY:
			range_sprite.modulate = Color(1.0, 0.4, 0.15, 0.9)
		Type.PYLON:
			range_sprite.modulate = Color(0.3, 0.8, 1.0, 0.9)
		Type.TESLA:
			range_sprite.modulate = Color(0.75, 0.45, 1.0, 0.9)
		Type.FLAK:
			range_sprite.modulate = Color(1.0, 0.65, 0.2, 0.9)

	var indicator_radius = HexMath.range_to_indicator_radius(range_tiles)
	var scale_factor = indicator_radius / 120.0
	range_sprite.scale = Vector2(scale_factor, scale_factor)
	range_sprite.visible = false

	if min_range_tiles > 0.0:
		if not min_range_sprite:
			min_range_sprite = Sprite2D.new()
			min_range_sprite.texture = TEX_MIN_RANGE_HAZARD
			min_range_sprite.z_as_relative = false
			min_range_sprite.z_index = 28
			add_child(min_range_sprite)
		var min_radius = HexMath.range_to_indicator_radius(min_range_tiles)
		var min_scale = min_radius / 120.0
		min_range_sprite.scale = Vector2(min_scale, min_scale)
		min_range_sprite.visible = false
	elif min_range_sprite:
		min_range_sprite.visible = false

func set_highlight(active: bool) -> void:
	if range_sprite:
		range_sprite.visible = active
	if min_range_sprite:
		min_range_sprite.visible = active and (min_range_tiles > 0.0)

func is_targeting_blob() -> bool:
	return is_instance_valid(target_entity) and target_entity is ResourceBlob and target_entity.health > 0

func can_reach_any_blob(blobs: Array) -> bool:
	for b in blobs:
		if is_instance_valid(b) and not b.is_queued_for_deletion() and b.health > 0:
			var d = global_position.distance_to(b.global_position)
			if d >= min_range_px and d <= range_px:
				return true
	return false

func _transition_to_idle() -> void:
	is_attacking = false
	is_in_active_burst = false
	shots_fired_in_burst = 0
	current_intra_burst_delay = 0

func _is_target_valid(tgt) -> bool:
	if not is_instance_valid(tgt):
		return false
	if tgt is Object and tgt.is_queued_for_deletion():
		return false
	if tgt is Enemy:
		return tgt.is_damageable() and tgt.health > 0
	if tgt is ResourceBlob:
		return tgt.health > 0 and not tgt.is_harvesting
	return false

func update_combat(_delta: float, enemies: Array, blobs: Array = [], dag: HexDAG = null, is_wave_active: bool = true) -> void:
	# 1. Intra-burst firing progression
	if is_in_active_burst:
		if current_intra_burst_delay > 0:
			current_intra_burst_delay -= 1

		if current_intra_burst_delay <= 0:
			if _is_target_valid(target_entity):
				_dispatch_single_shot(target_entity)
				shots_fired_in_burst += 1
				if shots_fired_in_burst >= attributes.burst_count:
					# Burst complete! Begin inter-burst reload
					is_in_active_burst = false
					current_inter_burst_cooldown = attributes.inter_burst_cooldown_ticks
					shots_fired_in_burst = 0
				else:
					current_intra_burst_delay = attributes.intra_burst_ticks
			else:
				# Target died mid-burst; acquire new target or end burst
				is_in_active_burst = false
				current_inter_burst_cooldown = attributes.inter_burst_cooldown_ticks
		return

	# 2. Inter-burst cooldown recovery
	if current_inter_burst_cooldown > 0:
		current_inter_burst_cooldown -= 1

	# 3. Maintain or acquire target
	if target_entity:
		var cur_d = global_position.distance_to(target_entity.global_position)
		if not _is_target_valid(target_entity) \
		or cur_d > range_px \
		or cur_d < min_range_px:
			target_entity = null
			current_lock_on_ticks = 0
		elif target_entity is ResourceBlob:
			# Preempt blob if any enemy enters range
			for e in enemies:
				if _is_target_valid(e):
					var ed = global_position.distance_to(e.global_position)
					if ed >= min_range_px and ed <= range_px:
						target_entity = null
						current_lock_on_ticks = 0
						break

	if not target_entity:
		current_lock_on_ticks = 0
		var best_dist = range_px
		for e in enemies:
			if not _is_target_valid(e):
				continue
			var d = global_position.distance_to(e.global_position)
			if d >= min_range_px and d <= best_dist:
				best_dist = d
				target_entity = e

		if not target_entity and not blobs.is_empty():
			best_dist = range_px
			for b in blobs:
				if not _is_target_valid(b):
					continue
				var d = global_position.distance_to(b.global_position)
				if d >= min_range_px and d <= best_dist:
					best_dist = d
					target_entity = b

	# Flak Area-Denial Spike Dispenser:
	# If no enemy or blob is in range, Flak seeds path tiles around it ONLY during active combat waves!
	if not target_entity and defense_type == Type.FLAK and is_wave_active and current_inter_burst_cooldown <= 0:
		_seed_area_denial_spikes(dag)

	# 4. Aim and trigger burst
	if target_entity:
		var aim_angle = (target_entity.global_position - global_position).angle()
		target_angle_rad = aim_angle + PI / 2.0
		current_lock_on_ticks += 1

		if current_lock_on_ticks >= attributes.targeting_ticks and current_inter_burst_cooldown <= 0:
			_start_burst(target_entity)
	else:
		current_lock_on_ticks = 0
		if is_attacking:
			_transition_to_idle()

func _start_burst(target: Node2D) -> void:
	is_attacking = true
	is_in_active_burst = true
	shots_fired_in_burst = 0
	current_intra_burst_delay = 0

	# First shot of burst fires immediately
	_dispatch_single_shot(target)
	shots_fired_in_burst += 1

	if shots_fired_in_burst >= attributes.burst_count:
		is_in_active_burst = false
		current_inter_burst_cooldown = attributes.inter_burst_cooldown_ticks
		shots_fired_in_burst = 0
	else:
		current_intra_burst_delay = attributes.intra_burst_ticks

func _dispatch_single_shot(target: Node2D) -> void:
	current_barrel_recoil = 3.5

	var forward_dir = Vector2.UP.rotated(target_angle_rad)
	var shoot_origin = global_position + forward_dir * 14.0

	projectile_fired.emit(shoot_origin, target.global_position, defense_type, damage, target, attributes)

func _seed_area_denial_spikes(dag: HexDAG = null) -> void:
	var seed_target_pos: Vector2 = Vector2.ZERO
	var found_path_tile = false

	# 1. Prefer targeting active path tiles within firing radius (strictly PATH, excluding CORE and SPAWNERS)
	if dag != null and not dag.nodes.is_empty():
		var candidates: Array[Vector2] = []
		for coord_key in dag.nodes.keys():
			var node_info = dag.nodes[coord_key]
			if node_info.type == HexDAG.NodeType.PATH:
				var node_px = HexMath.hex_to_pixel(coord_key)
				var d = global_position.distance_to(node_px)
				if d >= min_range_px and d <= range_px:
					# Tightly align spikes strictly to path center (+/- 1.0px jitter)
					var jitter = Vector2(randf_range(-1.0, 1.0), randf_range(-1.0, 1.0))
					candidates.append(node_px + jitter)

		if not candidates.is_empty():
			seed_target_pos = candidates[randi() % candidates.size()]
			found_path_tile = true

	# 2. If no valid path tiles are in active range, do not shoot into empty wilderness
	if not found_path_tile:
		return

	# Aim turret head directly at the target location
	var aim_angle = (seed_target_pos - global_position).angle()
	target_angle_rad = aim_angle + PI / 2.0
	if head_pivot:
		head_pivot.rotation = target_angle_rad
	elif head_sprite:
		head_sprite.rotation = target_angle_rad

	is_attacking = true
	current_barrel_recoil = 2.5
	current_inter_burst_cooldown = attributes.inter_burst_cooldown_ticks

	var forward_dir = Vector2.UP.rotated(target_angle_rad)
	var shoot_origin = global_position + forward_dir * 14.0
	projectile_fired.emit(shoot_origin, seed_target_pos, defense_type, damage, null, attributes)
