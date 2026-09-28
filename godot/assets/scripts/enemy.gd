class_name Enemy
extends Node2D

signal reached_core_target(enemy: Enemy)
signal died(enemy: Enemy)

@export var slime_type: String = "slime_acid"
@export var speed: float = 1.2
@export var max_health: int = 100

var current_node: Vector2i
var target_node: Vector2i
var progress: float = 0.0

var current_angle: float = 0.0
var target_angle: float = 0.0
var health: int = 100
var anim_phase: float = 0.0

var is_emerging: bool = true
var emerge_progress: float = 0.0

var is_shrinking: bool = false
var shrink_progress: float = 0.0

var anim_sprite: AnimatedSprite2D
var health_bar: ProgressBar

func setup(p_type: String, p_start: Vector2i, p_target: Vector2i, frames: SpriteFrames) -> void:
	slime_type = p_type
	current_node = p_start
	target_node = p_target
	anim_phase = randf_range(0.0, 5.0)

	match slime_type:
		"slime_acid":
			speed = 1.35
			max_health = 60
		"slime_magma":
			speed = 0.85
			max_health = 140
		"slime_void":
			speed = 1.10
			max_health = 90

	health = max_health

	# Animated Sprite
	anim_sprite = AnimatedSprite2D.new()
	anim_sprite.sprite_frames = frames
	anim_sprite.animation = "default"
	anim_sprite.z_as_relative = true
	anim_sprite.z_index = 0
	anim_sprite.play()
	add_child(anim_sprite)



	position = HexMath.hex_to_pixel(current_node)
	current_angle = HexMath.get_edge_angle(current_node, target_node) - 90.0
	target_angle = current_angle
	anim_sprite.rotation_degrees = current_angle

func take_damage(amount: int) -> void:
	if is_shrinking:
		return
	health -= amount
	if health <= 0:
		died.emit(self)
		queue_free()

func start_core_shrink() -> void:
	is_shrinking = true
	shrink_progress = 0.0

func advance(delta: float, dag: HexDAG) -> void:
	var now_sec = Time.get_ticks_msec() / 1000.0

	# 1. Core Shrinking Animation
	if is_shrinking:
		shrink_progress += delta / 0.55
		var factor = max(0.0, 1.0 - pow(shrink_progress, 1.6))
		anim_sprite.scale = Vector2(factor, factor)
		anim_sprite.modulate.a = max(0.0, 1.0 - shrink_progress)
		if shrink_progress >= 1.0:
			queue_free()
		return

	# 2. Stepped Surging Forward Movement
	var step_phase = fmod((now_sec + anim_phase) * 1.0, 1.0)
	var surge = pow((1.0 + sin(2.0 * PI * step_phase - PI / 2.0)) / 2.0, 1.8)
	var step_factor = 0.25 + 1.55 * surge
	progress += delta * speed * step_factor

	# 3. Spawner Emergence Fade
	if is_emerging:
		emerge_progress = min(1.0, emerge_progress + delta / 0.85)
		anim_sprite.modulate.a = emerge_progress
		if emerge_progress >= 1.0:
			is_emerging = false
	else:
		anim_sprite.modulate.a = 1.0

	# 4. Turn Banking Lerp
	var diff = fposmod(target_angle - current_angle + 180.0, 360.0) - 180.0
	current_angle = fposmod(current_angle + diff * (1.0 - exp(-12.0 * delta)), 360.0)
	anim_sprite.rotation_degrees = current_angle

	# 5. Position Interpolation
	var p1 = HexMath.hex_to_pixel(current_node)
	var p2 = HexMath.hex_to_pixel(target_node)
	position = p1.lerp(p2, progress)

	# 6. Node Arrival & Routing
	while progress >= 1.0:
		current_node = target_node
		is_emerging = false
		if current_node == dag.core:
			reached_core_target.emit(self)
			start_core_shrink()
			break

		var targets = dag.dag.get(current_node, [])
		if targets.is_empty():
			reached_core_target.emit(self)
			start_core_shrink()
			break

		var min_d = 999
		for t in targets:
			min_d = mini(min_d, dag.dist_to_core.get(t, 999))
		var best_cands: Array = []
		for t in targets:
			if dag.dist_to_core.get(t, 999) == min_d:
				best_cands.append(t)

		target_node = best_cands.pick_random()
		progress -= 1.0
		target_angle = HexMath.get_edge_angle(current_node, target_node) - 90.0
