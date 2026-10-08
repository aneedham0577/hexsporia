class_name Defense
extends Node2D

signal projectile_fired(origin: Vector2, target: Vector2, defense_type: int, damage_amount: int, target_ref: Node2D)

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
@onready var base_sprite: Sprite2D = $BaseSprite
@onready var head_sprite: AnimatedSprite2D = $HeadSprite
@onready var range_indicator: Line2D = $RangeIndicator
var min_range_indicator: Line2D = null

var target_entity: Node2D = null
var target_angle_rad: float = 0.0

# Animation & Combat Sync State
var frames_per_shot: int = 5
var total_shots_in_anim: int = 4
var current_shot_index: int = 0
var shot_start_frame: int = 0
var is_attacking: bool = false

func _process(delta: float) -> void:
	if is_instance_valid(target_entity) and head_sprite:
		# Smoothly lerp turret angle towards target on every frame (no stepping/snapping)
		head_sprite.rotation = lerp_angle(head_sprite.rotation, target_angle_rad, rotation_speed * delta)

func setup(p_coord: Vector2i, p_type: int) -> void:
	coord = p_coord
	defense_type = p_type
	position = HexMath.hex_to_pixel(coord)

	range_tiles = GameBalance.get_defense_stat(defense_type, "range_tiles", 3.5)
	min_range_tiles = GameBalance.get_defense_stat(defense_type, "min_range_tiles", 0.0)
	damage = GameBalance.get_defense_stat(defense_type, "damage", 25)
	cooldown_ticks = GameBalance.get_defense_stat(defense_type, "cooldown_ticks", 10)
	targeting_ticks = GameBalance.get_defense_stat(defense_type, "targeting_ticks", 5)
	rotation_speed = GameBalance.get_defense_stat(defense_type, "rotation_speed", 12.0)
	frames_per_shot = GameBalance.get_defense_stat(defense_type, "frames_per_shot", 5)
	total_shots_in_anim = GameBalance.get_defense_stat(defense_type, "total_shots_in_anim", 4)

	min_range_px = HexMath.tiles_to_pixel_dist(min_range_tiles) if min_range_tiles > 0.0 else 0.0
	range_px = HexMath.tiles_to_pixel_dist(range_tiles)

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
		return not (tgt.is_shrinking or tgt.is_emerging or tgt.health <= 0)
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

	# Aim turret: calculate target angle for smooth _process() rotation
	if target_entity and head_sprite:
		var aim_angle = (target_entity.global_position - global_position).angle()
		# Add 90 deg (PI/2) because top-down turret sprites face north by default
		target_angle_rad = aim_angle + PI / 2.0

		# Check if the turret is facing the target (within ~14 degrees) before charging lock-on
		var angle_diff = absf(angle_difference(head_sprite.rotation, target_angle_rad))
		var is_aligned = angle_diff <= deg_to_rad(14.0)

		if is_aligned:
			current_lock_on_ticks += 1
		else:
			# Not yet aligned: clamp or pause lock-on ticks so it doesn't fire prematurely while pivoting
			current_lock_on_ticks = maxi(0, current_lock_on_ticks - 1)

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

	projectile_fired.emit(shoot_origin, target.global_position, defense_type, damage, target)
