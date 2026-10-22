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
var pedestal_ring: Line2D = null
var barrel_slot: Node2D = null
var core_slot: Node2D = null
var aura_slot: Node2D = null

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

	# 1. Base mount tint / scale slightly with merge tier
	if base_sprite:
		var glow = minf(0.50, float(attributes.merge_level - 1) * 0.08)
		base_sprite.modulate = Color(1.0 + glow * 0.8, 1.0 + glow * 0.8, 1.0 + glow * 1.2, 1.0)

	# 2. Modular Sprite Attachments on head_sprite (Barrel, Core, Flank Addons)
	if head_sprite:
		# --- A. Modular Barrel Slot ---
		if not barrel_slot:
			barrel_slot = Node2D.new()
			barrel_slot.name = "BarrelSlot"
			head_sprite.add_child(barrel_slot)
		for c in barrel_slot.get_children():
			c.queue_free()

		# Select modular barrel if higher merge level or modified cadence / pierce
		var barrel_tex_path: String = ""
		if attributes.merge_level > 1:
			if attributes.pierce_count >= 2:
				barrel_tex_path = "res://assets/sprites/part_barrel_rail/sheet.png"
			elif attributes.aoe_radius_tiles > 1.2:
				barrel_tex_path = "res://assets/sprites/part_barrel_mortar/sheet.png"
			elif attributes.cooldown_ticks <= 6:
				barrel_tex_path = "res://assets/sprites/part_barrel_twin/sheet.png"
			else:
				barrel_tex_path = "res://assets/sprites/part_barrel_single/sheet.png"

		if barrel_tex_path != "" and ResourceLoader.exists(barrel_tex_path):
			var b_spr = Sprite2D.new()
			b_spr.texture = load(barrel_tex_path)
			b_spr.hframes = 20
			b_spr.frame = 0
			b_spr.z_index = 23
			barrel_slot.add_child(b_spr)

		# --- B. Modular Core Socket ---
		if not core_slot:
			core_slot = Node2D.new()
			core_slot.name = "CoreSlot"
			head_sprite.add_child(core_slot)
		for c in core_slot.get_children():
			c.queue_free()

		var core_tex_path: String = ""
		if attributes.slowdown_percent > 0.0:
			core_tex_path = "res://assets/sprites/part_core_cyan/sheet.png"
		elif attributes.pierce_count > 1 or attributes.chain_count > 0:
			core_tex_path = "res://assets/sprites/part_core_violet/sheet.png"
		elif attributes.merge_level > 1:
			core_tex_path = "res://assets/sprites/part_core_amber/sheet.png"

		if core_tex_path != "" and ResourceLoader.exists(core_tex_path):
			var core_spr = Sprite2D.new()
			core_spr.texture = load(core_tex_path)
			core_spr.hframes = 20
			core_spr.frame = 0
			core_spr.z_index = 25
			core_slot.add_child(core_spr)

		# --- C. Modular Flank Addons ---
		if not aura_slot:
			aura_slot = Node2D.new()
			aura_slot.name = "AddonSlot"
			head_sprite.add_child(aura_slot)
		for c in aura_slot.get_children():
			c.queue_free()

		if attributes.poison_damage_per_tick > 0:
			var toxic_path = "res://assets/sprites/part_addon_toxic/sheet.png"
			if ResourceLoader.exists(toxic_path):
				var toxic_spr = Sprite2D.new()
				toxic_spr.texture = load(toxic_path)
				toxic_spr.hframes = 20
				toxic_spr.frame = 0
				toxic_spr.z_index = 24
				aura_slot.add_child(toxic_spr)

		if attributes.slowdown_percent > 0.0:
			var cryo_path = "res://assets/sprites/part_addon_cryo/sheet.png"
			if ResourceLoader.exists(cryo_path):
				var cryo_spr = Sprite2D.new()
				cryo_spr.texture = load(cryo_path)
				cryo_spr.hframes = 20
				cryo_spr.frame = 0
				cryo_spr.z_index = 24
				aura_slot.add_child(cryo_spr)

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
	if target_entity and head_sprite:
		var aim_angle = (target_entity.global_position - global_position).angle()
		# Add 90 deg (PI/2) because top-down turret sprites face north by default
		target_angle_rad = aim_angle + PI / 2.0

		current_lock_on_ticks += 1

		if current_lock_on_ticks >= targeting_ticks and current_cooldown_ticks <= 0:
			fire(target_entity)
	else:
		current_lock_on_ticks = 0
		# If no enemy is targeted while attacking, smoothly return to idle
		# after the current shot's visible firing burst has dissipated
		if is_attacking and head_sprite:
			var cur_frame = head_sprite.frame
			var frames_elapsed = (cur_frame - shot_start_frame + 20) % 20
			var active_burst_frames = 3 if defense_type != Type.ARTILLERY else 8
			if frames_elapsed >= active_burst_frames or current_cooldown_ticks <= 0:
				_transition_to_idle()

func fire(target: Node2D) -> void:
	current_cooldown_ticks = cooldown_ticks
	is_attacking = true

	var firing_shot = current_shot_index
	if head_sprite and head_sprite.sprite_frames and head_sprite.sprite_frames.has_animation("attack"):
		shot_start_frame = current_shot_index * frames_per_shot
		head_sprite.play("attack")
		head_sprite.frame = shot_start_frame
		current_shot_index = (current_shot_index + 1) % total_shots_in_anim

	# Compute origin: for Turret, fire alternating from the left and right barrels
	var shoot_origin = global_position
	if defense_type == Type.TURRET and head_sprite:
		var forward_dir = Vector2.UP.rotated(head_sprite.rotation)
		var right_dir = Vector2.RIGHT.rotated(head_sprite.rotation)
		# Shot 0 & 2 = Left barrel (-3.25px), Shot 1 & 3 = Right barrel (+3.25px)
		var is_left_barrel = (firing_shot % 2 == 0)
		var lateral_offset = -3.25 if is_left_barrel else 3.25
		shoot_origin = global_position + forward_dir * 11.5 + right_dir * lateral_offset
	elif defense_type == Type.ARTILLERY and head_sprite:
		var forward_dir = Vector2.UP.rotated(head_sprite.rotation)
		shoot_origin = global_position + forward_dir * 7.0

	projectile_fired.emit(shoot_origin, target.global_position, defense_type, damage, target, attributes)
