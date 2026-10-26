class_name Defense
extends Node2D

signal projectile_fired(origin: Vector2, target: Vector2, defense_type: int, damage_amount: int, target_ref: Node2D, attr: DefenseAttributes)

enum Type {
	TURRET = 0,
	ARTILLERY = 1,
	PYLON = 2
}

@export var defense_type: int = Type.TURRET
@export var range_tiles: float = 3.5
@export var min_range_tiles: float = 0.0
@export var damage: int = 25
@export var cooldown_ticks: int = 10 # Ticks between shots (at 20 TPS)
@export var targeting_ticks: int = 5 # Ticks locked onto target before firing
@export var rotation_speed: float = 12.0 # Angular lerp speed (rad/sec)

var range_px: float = 97.0
var min_range_px: float = 0.0
var coord: Vector2i
var current_cooldown_ticks: int = 0
var current_lock_on_ticks: int = 0 # Discrete ticks locked on and aligned
var attributes: DefenseAttributes = null

@onready var base_sprite: Sprite2D = $BaseSprite
@onready var head_sprite: AnimatedSprite2D = $HeadSprite
@onready var range_indicator: Line2D = $RangeIndicator
var min_range_indicator: Line2D = null

# Modular Visual Component Slots
var head_pivot: Node2D = null
var slot_sprites: Dictionary = {} # slot (int) -> Sprite2D
var current_barrel_recoil: float = 0.0

var target_entity: Node2D = null
var target_angle_rad: float = 0.0

# Animation & Combat Sync State
var frames_per_shot: int = 5
var total_shots_in_anim: int = 4
var current_shot_index: int = 0
var shot_start_frame: int = 0
var is_attacking: bool = false

func _process(delta: float) -> void:
	if is_instance_valid(target_entity):
		# Smooth visual interpolation towards target angle for sub-tick frame rendering
		if head_pivot:
			head_pivot.rotation = lerp_angle(head_pivot.rotation, target_angle_rad, 18.0 * delta)
		elif head_sprite:
			head_sprite.rotation = lerp_angle(head_sprite.rotation, target_angle_rad, 18.0 * delta)

	# Smooth barrel recoil decay
	if current_barrel_recoil > 0.0:
		current_barrel_recoil = maxf(0.0, current_barrel_recoil - 25.0 * delta)
		var barrel_spr = slot_sprites.get(DefensePartRegistry.Slot.BARREL)
		if is_instance_valid(barrel_spr):
			barrel_spr.position = Vector2(0.0, current_barrel_recoil)

func setup(p_coord: Vector2i, p_type: int, p_attr: DefenseAttributes = null) -> void:
	coord = p_coord
	defense_type = p_type
	position = HexMath.hex_to_pixel(coord)

	if p_attr != null:
		attributes = p_attr
	elif attributes == null:
		attributes = DefenseAttributes.create_default(defense_type)

	_sync_attributes_to_local()

	frames_per_shot = GameBalance.get_defense_stat(defense_type, "frames_per_shot", 5)
	total_shots_in_anim = GameBalance.get_defense_stat(defense_type, "total_shots_in_anim", 4)

	if head_sprite:
		target_angle_rad = head_sprite.rotation

	if head_sprite and head_sprite.sprite_frames:
		if head_sprite.sprite_frames.has_animation("idle"):
			head_sprite.play("idle")
		elif head_sprite.sprite_frames.has_animation("default"):
			head_sprite.frame = 15
			head_sprite.stop()
		if not head_sprite.animation_finished.is_connected(_on_head_animation_finished):
			head_sprite.animation_finished.connect(_on_head_animation_finished)

	_setup_range_indicator()
	_update_merge_visuals()

func _sync_attributes_to_local() -> void:
	if attributes == null:
		return
	range_tiles = attributes.range_tiles
	min_range_tiles = attributes.min_range_tiles
	damage = attributes.damage
	cooldown_ticks = attributes.cooldown_ticks
	targeting_ticks = attributes.targeting_ticks
	rotation_speed = attributes.rotation_speed

	min_range_px = HexMath.tiles_to_pixel_dist(min_range_tiles) if min_range_tiles > 0.0 else 0.0
	range_px = HexMath.tiles_to_pixel_dist(range_tiles)

## Absorb another defense's attribute vector into this defense
func merge_with(donor_attr: DefenseAttributes) -> void:
	if attributes == null:
		attributes = DefenseAttributes.create_default(defense_type)
	attributes.merge_donor(donor_attr)
	_sync_attributes_to_local()
	_setup_range_indicator()
	_update_merge_visuals()

	# Visual pop / flash celebrating the fusion
	if head_sprite:
		var t = create_tween().set_parallel(true)
		head_sprite.modulate = Color(2.5, 2.2, 1.2, 1.0)
		t.tween_property(head_sprite, "modulate", Color.WHITE, 0.35)
		t.tween_property(self, "scale", Vector2(1.28, 1.28), 0.12).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
		t.chain().tween_property(self, "scale", Vector2.ONE, 0.20).set_trans(Tween.TRANS_ELASTIC).set_ease(Tween.EASE_OUT)

func _update_merge_visuals() -> void:
	if attributes == null:
		return

	# Ensure HeadPivot exists for clean rotation of all turret parts together
	if not head_pivot:
		head_pivot = Node2D.new()
		head_pivot.name = "HeadPivot"
		add_child(head_pivot)

	# Hide legacy monolithic HeadSprite if present so it doesn't double-draw
	if head_sprite:
		head_sprite.visible = false

	# Resolve modular parts from the extensible registry
	var resolved_parts = DefensePartRegistry.resolve_composite(attributes)

	for slot_idx in [
		DefensePartRegistry.Slot.FOUNDATION,
		DefensePartRegistry.Slot.CHASSIS,
		DefensePartRegistry.Slot.BARREL,
		DefensePartRegistry.Slot.CORE,
		DefensePartRegistry.Slot.AUX_LEFT,
		DefensePartRegistry.Slot.AUX_RIGHT
	]:
		var def: DefensePartRegistry.PartDefinition = resolved_parts.get(slot_idx)
		var existing_spr: Sprite2D = slot_sprites.get(slot_idx)

		if def == null:
			if is_instance_valid(existing_spr):
				existing_spr.queue_free()
				slot_sprites.erase(slot_idx)
			continue

		# If already holding this texture, keep it
		if is_instance_valid(existing_spr) and existing_spr.get_meta("part_id", "") == def.id:
			continue

		if is_instance_valid(existing_spr):
			existing_spr.queue_free()

		if ResourceLoader.exists(def.texture_path):
			var spr = Sprite2D.new()
			spr.name = "Part_" + def.id
			spr.texture = load(def.texture_path)
			spr.hframes = def.hframes
			spr.frame = 0
			spr.z_index = def.z_index
			spr.position = def.offset
			spr.set_meta("part_id", def.id)

			# Foundations attach to self (do not rotate); all others attach to head_pivot (rotate to aim)
			if slot_idx == DefensePartRegistry.Slot.FOUNDATION:
				add_child(spr)
				# Hide base_sprite if custom modular foundation is present
				if base_sprite:
					base_sprite.visible = false
			else:
				head_pivot.add_child(spr)

			slot_sprites[slot_idx] = spr

func _setup_range_indicator() -> void:
	if not range_indicator:
		return

	range_indicator.z_as_relative = false
	range_indicator.z_index = 28
	range_indicator.width = 1.5
	range_indicator.clear_points()

	match defense_type:
		Type.TURRET:
			range_indicator.default_color = Color(1.0, 0.85, 0.2, 0.9)
		Type.ARTILLERY:
			range_indicator.default_color = Color(1.0, 0.4, 0.15, 0.9)
		Type.PYLON:
			range_indicator.default_color = Color(0.3, 0.8, 1.0, 0.9)

	var indicator_radius = HexMath.range_to_indicator_radius(range_tiles)
	for i in range(7):
		var angle_rad = deg_to_rad(60.0 * (i % 6) - 90.0)
		var pt = Vector2(cos(angle_rad), sin(angle_rad)) * indicator_radius
		range_indicator.add_point(pt)

	range_indicator.visible = false

	if min_range_tiles > 0.0:
		if not min_range_indicator:
			min_range_indicator = Line2D.new()
			add_child(min_range_indicator)
		min_range_indicator.z_as_relative = false
		min_range_indicator.z_index = 28
		min_range_indicator.width = 1.5
		min_range_indicator.default_color = Color(1.0, 0.25, 0.2, 0.75)
		min_range_indicator.clear_points()
		var min_radius = HexMath.range_to_indicator_radius(min_range_tiles)
		for i in range(7):
			var angle_rad = deg_to_rad(60.0 * (i % 6) - 90.0)
			var pt = Vector2(cos(angle_rad), sin(angle_rad)) * min_radius
			min_range_indicator.add_point(pt)
		min_range_indicator.visible = false
	elif min_range_indicator:
		min_range_indicator.visible = false

func set_highlight(active: bool) -> void:
	if range_indicator:
		range_indicator.visible = active
	if min_range_indicator:
		min_range_indicator.visible = active and (min_range_tiles > 0.0)

func _transition_to_idle() -> void:
	is_attacking = false
	current_shot_index = 0
	if head_sprite and head_sprite.sprite_frames and head_sprite.sprite_frames.has_animation("idle"):
		if head_sprite.animation != "idle":
			head_sprite.play("idle")

func _on_head_animation_finished() -> void:
	if not target_entity:
		_transition_to_idle()
	else:
		current_shot_index = 0
		if current_cooldown_ticks <= 0:
			fire(target_entity)
		else:
			_transition_to_idle()

func is_targeting_blob() -> bool:
	return is_instance_valid(target_entity) and target_entity is ResourceBlob and target_entity.health > 0

func can_reach_any_blob(blobs: Array) -> bool:
	for b in blobs:
		if is_instance_valid(b) and not b.is_queued_for_deletion() and b.health > 0:
			var d = global_position.distance_to(b.global_position)
			if d >= min_range_px and d <= range_px:
				return true
	return false

func _is_target_valid(tgt: Node2D) -> bool:
	if not is_instance_valid(tgt) or tgt.is_queued_for_deletion():
		return false
	if tgt is Enemy:
		return tgt.is_damageable() and tgt.health > 0
	if tgt is ResourceBlob:
		return tgt.health > 0 and not tgt.is_harvesting
	return false

func update_combat(_delta: float, enemies: Array, blobs: Array = []) -> void:
	if current_cooldown_ticks > 0:
		current_cooldown_ticks -= 1

	# Maintain lock-on: check if current locked target is still valid and in range
	if target_entity:
		var cur_d = global_position.distance_to(target_entity.global_position)
		if not _is_target_valid(target_entity) \
		or cur_d > range_px \
		or cur_d < min_range_px:
			target_entity = null
			current_lock_on_ticks = 0
		elif target_entity is ResourceBlob:
			# Preempt blob targeting immediately if any enemy has entered range
			for e in enemies:
				if _is_target_valid(e):
					var ed = global_position.distance_to(e.global_position)
					if ed >= min_range_px and ed <= range_px:
						target_entity = null
						current_lock_on_ticks = 0
						break

	# Acquire target: Enemies have priority over resource blobs
	if not target_entity:
		current_lock_on_ticks = 0
		var best_dist = range_px

		# 1. First priority: Enemies
		for e in enemies:
			if not _is_target_valid(e):
				continue
			var d = global_position.distance_to(e.global_position)
			if d >= min_range_px and d <= best_dist:
				best_dist = d
				target_entity = e

		# 2. Second priority: Resource blobs (if no enemy in range)
		if not target_entity and not blobs.is_empty():
			best_dist = range_px
			for b in blobs:
				if not _is_target_valid(b):
					continue
				var d = global_position.distance_to(b.global_position)
				if d >= min_range_px and d <= best_dist:
					best_dist = d
					target_entity = b

	# Aim turret: calculate target angle and advance lock-on strictly in simulation ticks
	if target_entity:
		var aim_angle = (target_entity.global_position - global_position).angle()
		# Add 90 deg (PI/2) because top-down turret sprites face north by default
		target_angle_rad = aim_angle + PI / 2.0

		current_lock_on_ticks += 1

		if current_lock_on_ticks >= targeting_ticks and current_cooldown_ticks <= 0:
			fire(target_entity)
	else:
		current_lock_on_ticks = 0
		if is_attacking:
			_transition_to_idle()

func fire(target: Node2D) -> void:
	current_cooldown_ticks = cooldown_ticks
	is_attacking = true

	# Trigger modular barrel recoil
	current_barrel_recoil = 3.5

	# Muzzle flash / pulse on active core
	var core_spr = slot_sprites.get(DefensePartRegistry.Slot.CORE)
	if is_instance_valid(core_spr):
		core_spr.modulate = Color(2.5, 2.5, 2.5, 1.0)
		var t_core = create_tween()
		t_core.tween_property(core_spr, "modulate", Color.WHITE, 0.15)

	# Compute shoot origin along facing direction
	var forward_dir = Vector2.UP.rotated(target_angle_rad)
	var shoot_origin = global_position + forward_dir * 14.0

	projectile_fired.emit(shoot_origin, target.global_position, defense_type, damage, target, attributes)
