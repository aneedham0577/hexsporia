class_name Defense
extends Node2D

signal projectile_fired(origin: Vector2, target: Vector2, defense_type: int)

enum Type {
	TURRET = 0,
	ARTILLERY = 1,
	PYLON = 2
}

@export var defense_type: int = Type.TURRET
@export var range_px: float = 120.0
@export var damage: int = 25
@export var fire_rate: float = 0.5 # Seconds between shots

var coord: Vector2i
var cooldown: float = 0.0
@onready var base_sprite: Sprite2D = get_node_or_null("BaseSprite")
@onready var head_sprite: AnimatedSprite2D = get_node_or_null("HeadSprite")
@onready var range_indicator: Line2D = get_node_or_null("RangeIndicator")

var shoot_anim_time: float = 0.0
var target_enemy: Enemy = null

func setup(p_coord: Vector2i, p_type: int, base_tex: Texture2D = null, head_frames: SpriteFrames = null) -> void:
	coord = p_coord
	defense_type = p_type
	position = HexMath.hex_to_pixel(coord)

	match defense_type:
		Type.TURRET:
			range_px = 110.0
			damage = 25
			fire_rate = 0.5  # 2 attacks per second (4 attacks over 2.0s)
		Type.ARTILLERY:
			range_px = 160.0
			damage = 110
			fire_rate = 2.0  # 0.5 attack per second (1 attack over 2.0s)
		Type.PYLON:
			range_px = 100.0
			damage = 50
			fire_rate = 1.0  # 1 attack per second (2 attacks over 2.0s)

	# Base sprite (ground mount)
	if not base_sprite:
		base_sprite = get_node_or_null("BaseSprite")
	if not base_sprite and base_tex:
		base_sprite = Sprite2D.new()
		base_sprite.name = "BaseSprite"
		base_sprite.z_as_relative = true
		base_sprite.z_index = 0
		add_child(base_sprite)
	if base_sprite and base_tex:
		base_sprite.texture = base_tex

	# Head sprite (rotating turret)
	if not head_sprite:
		head_sprite = get_node_or_null("HeadSprite")
	if not head_sprite and head_frames:
		head_sprite = AnimatedSprite2D.new()
		head_sprite.name = "HeadSprite"
		head_sprite.z_as_relative = true
		head_sprite.z_index = 1
		add_child(head_sprite)
	if head_sprite:
		if head_frames:
			head_sprite.sprite_frames = head_frames
		if head_sprite.sprite_frames:
			if head_sprite.sprite_frames.has_animation("idle"):
				head_sprite.play("idle")
			elif head_sprite.sprite_frames.has_animation("default"):
				head_sprite.frame = 15
				head_sprite.stop()
		if not head_sprite.animation_finished.is_connected(_on_head_animation_finished):
			head_sprite.animation_finished.connect(_on_head_animation_finished)

	# Pointy-topped hexagon range indicator
	_setup_range_indicator()

func _setup_range_indicator() -> void:
	if not range_indicator:
		range_indicator = get_node_or_null("RangeIndicator")
	if not range_indicator:
		range_indicator = Line2D.new()
		range_indicator.name = "RangeIndicator"
		add_child(range_indicator)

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

	# Pointy-topped regular hexagon: 6 vertices around center closed with 7th point
	for i in range(7):
		var angle_rad = deg_to_rad(60.0 * (i % 6) - 90.0)
		var pt = Vector2(cos(angle_rad), sin(angle_rad)) * range_px
		range_indicator.add_point(pt)

	range_indicator.visible = false

func set_highlight(active: bool) -> void:
	if range_indicator:
		range_indicator.visible = active

func _on_head_animation_finished() -> void:
	if head_sprite and head_sprite.sprite_frames and head_sprite.sprite_frames.has_animation("idle"):
		head_sprite.play("idle")

func update_combat(delta: float, enemies: Array) -> void:
	if cooldown > 0.0:
		cooldown -= delta

	# Find closest valid enemy in range
	target_enemy = null
	var best_dist = range_px
	for e in enemies:
		if not is_instance_valid(e) or e.is_shrinking:
			continue
		var d = global_position.distance_to(e.global_position)
		if d <= best_dist:
			best_dist = d
			target_enemy = e

	# Aim turret: rotation is never reset when no target is present
	if target_enemy and head_sprite:
		var aim_angle = (target_enemy.global_position - global_position).angle()
		# Add 90 deg because top-down turret sprites face north by default
		head_sprite.rotation = lerp_angle(head_sprite.rotation, aim_angle + PI / 2.0, 18.0 * delta)

		if cooldown <= 0.0:
			fire(target_enemy)

func fire(target: Enemy) -> void:
	cooldown = fire_rate
	if head_sprite and head_sprite.sprite_frames and head_sprite.sprite_frames.has_animation("attack"):
		head_sprite.frame = 0
		head_sprite.play("attack")

	target.take_damage(damage)
	projectile_fired.emit(global_position, target.global_position, defense_type)
