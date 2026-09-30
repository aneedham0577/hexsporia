class_name Defense
extends Node2D

signal projectile_fired(origin: Vector2, target: Vector2, defense_type: int, damage_amount: int, target_ref: Enemy)

enum Type {
	TURRET = 0,
	ARTILLERY = 1,
	PYLON = 2
}

@export var defense_type: int = Type.TURRET
@export var range_tiles: float = 3.5
@export var min_range_tiles: float = 0.0
@export var damage: int = 25
@export var fire_rate: float = 0.5 # Seconds between shots
@export var targeting_time: float = 0.25 # Seconds locked onto target before firing first shot

var range_px: float = 97.0
var min_range_px: float = 0.0
var coord: Vector2i
var cooldown: float = 0.0
var lock_on_timer: float = 0.0 # Time spent aiming at current target
@onready var base_sprite: Sprite2D = $BaseSprite
@onready var head_sprite: AnimatedSprite2D = $HeadSprite
@onready var range_indicator: Line2D = $RangeIndicator
var min_range_indicator: Line2D = null

var target_enemy: Enemy = null

# Animation & Combat Sync State
var frames_per_shot: int = 5
var total_shots_in_anim: int = 4
var current_shot_index: int = 0
var shot_start_frame: int = 0
var is_attacking: bool = false

func setup(p_coord: Vector2i, p_type: int) -> void:
	coord = p_coord
	defense_type = p_type
	position = HexMath.hex_to_pixel(coord)

	match defense_type:
		Type.TURRET:
			range_tiles = 3.5
			damage = 25
			fire_rate = 0.5  # 2 attacks per second (4 attacks over 2.0s)
			targeting_time = 0.25 # 0.25s lock-on tracking time
			frames_per_shot = 5
			total_shots_in_anim = 4
		Type.ARTILLERY:
			min_range_tiles = 1.5
			range_tiles = 3.5
			damage = 100
			fire_rate = 2.0  # 0.5 attack per second (1 attack over 2.0s)
			targeting_time = 1.0  # 1.0s heavy lock-on calibration time
			frames_per_shot = 20
			total_shots_in_anim = 1
		Type.PYLON:
			min_range_tiles = 0.0
			range_tiles = 2.5
			damage = 25
			fire_rate = 1.0  # 1 attack per second (2 attacks over 2.0s)
			targeting_time = 0.5  # 0.5s beam charge/focus time
			frames_per_shot = 10
			total_shots_in_anim = 2

	min_range_px = HexMath.tiles_to_pixel_dist(min_range_tiles) if min_range_tiles > 0.0 else 0.0
	range_px = HexMath.tiles_to_pixel_dist(range_tiles)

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
	if not target_enemy:
		_transition_to_idle()
	else:
		current_shot_index = 0
		if cooldown <= 0.0:
			fire(target_enemy)
		else:
			_transition_to_idle()

func update_combat(delta: float, enemies: Array) -> void:
	if cooldown > 0.0:
		cooldown -= delta

	# Maintain lock-on: check if current locked target is still valid and in range
	if target_enemy:
		var cur_d = global_position.distance_to(target_enemy.global_position)
		if not is_instance_valid(target_enemy) \
		or target_enemy.is_queued_for_deletion() \
		or target_enemy.is_shrinking \
		or target_enemy.is_emerging \
		or target_enemy.health <= 0 \
		or cur_d > range_px \
		or cur_d < min_range_px:
			target_enemy = null
			lock_on_timer = 0.0

	# If no current target (died or went out of range), acquire new closest target in range
	if not target_enemy:
		lock_on_timer = 0.0
		var best_dist = range_px
		for e in enemies:
			if not is_instance_valid(e) \
			or e.is_queued_for_deletion() \
			or e.is_shrinking \
			or e.is_emerging \
			or e.health <= 0:
				continue
			var d = global_position.distance_to(e.global_position)
			if d >= min_range_px and d <= best_dist:
				best_dist = d
				target_enemy = e

	# Aim turret: rotation tracks smoothly, and timer counts up to targeting_time before firing
	if target_enemy and head_sprite:
		var aim_angle = (target_enemy.global_position - global_position).angle()
		# Add 90 deg because top-down turret sprites face north by default
		head_sprite.rotation = lerp_angle(head_sprite.rotation, aim_angle + PI / 2.0, 18.0 * delta)

		lock_on_timer += delta
		if lock_on_timer >= targeting_time and cooldown <= 0.0:
			fire(target_enemy)
	else:
		lock_on_timer = 0.0
		# If no enemy is targeted while attacking, smoothly return to idle
		# after the current shot's visible firing burst has dissipated
		if is_attacking and head_sprite:
			var cur_frame = head_sprite.frame
			var frames_elapsed = (cur_frame - shot_start_frame + 20) % 20
			var active_burst_frames = 3 if defense_type != Type.ARTILLERY else 8
			if frames_elapsed >= active_burst_frames or cooldown <= 0.0:
				_transition_to_idle()

func fire(target: Enemy) -> void:
	cooldown = fire_rate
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
