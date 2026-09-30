class_name Enemy
extends Node2D

signal reached_spore_target(enemy: Enemy, spore_coord: Vector2i)
signal died(enemy: Enemy)
signal split(parent_enemy: Enemy, level: int, spawn_pos: Vector2, current_node: Vector2i, target_node: Vector2i, progress: float)

@export var slime_type: String = "slime_acid"
@export var speed: float = 1.2
@export var max_health: int = 100
@export var level: int = 1

var current_node: Vector2i
var target_node: Vector2i
var progress: float = 0.0

var current_angle: float = 0.0
var target_angle: float = 0.0
var health: int = 100
const STRIDE_DISTANCE: float = 0.85 # Constant natural distance (in hex tiles) moved per surge

var walk_time: float = 0.0
var step_rate: float = 1.0

var is_emerging: bool = true
var emerge_progress: float = 0.0

var is_shrinking: bool = false
var shrink_progress: float = 0.0

var invulnerability_timer: float = 0.0
var base_scale: float = 1.0

@onready var anim_sprite: AnimatedSprite2D = $Sprite
var hit_tween: Tween = null

func setup(p_type: String, p_start: Vector2i, p_target: Vector2i, p_level: int = 1, start_progress: float = 0.0, is_split_spawn: bool = false) -> void:
	slime_type = p_type
	current_node = p_start
	target_node = p_target
	level = p_level
	progress = start_progress
	walk_time = 0.0

	var base_hp = 60
	match slime_type:
		"slime_acid":
			speed = 1.35
			base_hp = 60
		"slime_magma":
			speed = 0.85
			base_hp = 140
		"slime_void":
			speed = 2.40
			base_hp = 80

	# Arbitrary level scaling (supports level 1 up to level 100+)
	# Health scales steadily with level (e.g. lv 1 = base, lv 2 = 1.7x, lv 5 = 4.4x, lv 10 = 10x, lv 100 = ~200x)
	max_health = int(round(base_hp * (1.0 + (level - 1) * 0.75 + pow(float(level - 1), 1.15) * 0.25)))

	# Visual scale grows logarithmically so level 100 remains readable on a hex grid (~0.75x at lv 1 up to ~2.2x at lv 100)
	base_scale = clampf(0.75 + log(float(level)) * 0.32, 0.70, 2.25)

	health = max_health

	# Faster slimes surge more frequently with a natural constant stride distance!
	step_rate = speed / STRIDE_DISTANCE

	# Initial scale
	scale = Vector2(base_scale, base_scale)

	if is_split_spawn:
		is_emerging = false
		invulnerability_timer = 0.45 # Grace period against lasers/piercing and splash wipes
		if anim_sprite:
			anim_sprite.speed_scale = step_rate
			if anim_sprite.sprite_frames and anim_sprite.sprite_frames.has_animation("default"):
				anim_sprite.play("default")
			# Brief shimmering invulnerability tween
			var invul_tween = create_tween()
			anim_sprite.modulate = Color(1.8, 1.8, 2.2, 0.75)
			invul_tween.tween_property(anim_sprite, "modulate", Color.WHITE, 0.45)
	else:
		if anim_sprite and anim_sprite.sprite_frames and anim_sprite.sprite_frames.has_animation("spawn"):
			is_emerging = true
			anim_sprite.speed_scale = 1.0
			anim_sprite.play("spawn")
			if not anim_sprite.animation_finished.is_connected(_on_animation_finished):
				anim_sprite.animation_finished.connect(_on_animation_finished)
		else:
			is_emerging = false
			if anim_sprite:
				anim_sprite.speed_scale = step_rate
				if anim_sprite.sprite_frames and anim_sprite.sprite_frames.has_animation("default"):
					anim_sprite.play("default")

	var p1 = HexMath.hex_to_pixel(current_node)
	var p2 = HexMath.hex_to_pixel(target_node)
	position = p1.lerp(p2, progress)
	current_angle = HexMath.get_edge_angle(current_node, target_node) - 90.0
	target_angle = current_angle
	if anim_sprite:
		anim_sprite.rotation_degrees = current_angle

func _on_animation_finished() -> void:
	if anim_sprite and anim_sprite.animation == "spawn":
		is_emerging = false
		walk_time = 0.0
		anim_sprite.speed_scale = step_rate
		anim_sprite.play("default")
		anim_sprite.frame = 0

func is_damageable() -> bool:
	return not (is_shrinking or is_emerging or invulnerability_timer > 0.0)

func take_damage(amount: int) -> void:
	if not is_damageable():
		return
	health -= amount

	if health <= 0:
		if level > 1:
			split.emit(self, level - 1, position, current_node, target_node, progress)
		died.emit(self)
		queue_free()
		return

	# Snappy Damage Flash & Squash/Stretch Hit Reaction
	if anim_sprite:
		if hit_tween and hit_tween.is_valid():
			hit_tween.kill()
		hit_tween = create_tween()
		hit_tween.set_parallel(true)
		# Red/White impact flash
		anim_sprite.modulate = Color(2.5, 0.4, 0.4, 1.0)
		hit_tween.tween_property(anim_sprite, "modulate", Color.WHITE, 0.08)
		# Subtle impact squash and stretch
		anim_sprite.scale = Vector2(1.22, 0.82)
		hit_tween.tween_property(anim_sprite, "scale", Vector2.ONE, 0.12).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)

func start_core_shrink() -> void:
	is_shrinking = true
	shrink_progress = 0.0

func advance(delta: float, dag: HexDAG) -> void:
	if invulnerability_timer > 0.0:
		invulnerability_timer -= delta

	# 1. Spore Infestation Shrinking Animation
	if is_shrinking:
		shrink_progress += delta / 0.55
		var factor = max(0.0, 1.0 - pow(shrink_progress, 1.6))
		anim_sprite.scale = Vector2(factor, factor)
		anim_sprite.modulate.a = max(0.0, 1.0 - shrink_progress)
		if shrink_progress >= 1.0:
			queue_free()
		return

	# 2. Spawning Emergence Hold: Stay completely stationary while spawning
	if is_emerging:
		progress = 0.0
		walk_time = 0.0
		position = HexMath.hex_to_pixel(current_node)
		return

	if invulnerability_timer <= 0.0:
		anim_sprite.modulate.a = 1.0

	# 3. Stepped Surging Forward Movement
	walk_time += delta
	var step_phase = fmod(walk_time * step_rate, 1.0)
	var surge = pow((1.0 + sin(2.0 * PI * step_phase - PI / 2.0)) / 2.0, 1.8)
	var step_factor = 2.55 * surge
	progress += delta * (STRIDE_DISTANCE * step_rate) * step_factor

	# 4. Turn Banking Lerp
	var diff = fposmod(target_angle - current_angle + 180.0, 360.0) - 180.0
	current_angle = fposmod(current_angle + diff * (1.0 - exp(-12.0 * delta)), 360.0)
	anim_sprite.rotation_degrees = current_angle

	# 5. Position Interpolation
	var p1 = HexMath.hex_to_pixel(current_node)
	var p2 = HexMath.hex_to_pixel(target_node)
	position = p1.lerp(p2, progress)

	# 6. Node Arrival & Outward Routing
	while progress >= 1.0:
		current_node = target_node
		is_emerging = false

		# If we have reached a spore (or a leaf node with no outward branches)
		var targets = dag.dag.get(current_node, [])
		if targets.is_empty() or dag.spores.has(current_node):
			reached_spore_target.emit(self, current_node)
			queue_free()
			break

		# When choosing among outward targets, weight by reachable spores and outward distance
		var weights: Array[float] = []
		var total_w: float = 0.0
		for t in targets:
			var leaf_cnt = dag.count_reachable_spores(t)
			var out_dist = dag.dist_from_spawner.get(t, 1)
			# Weight formula: each reachable leaf spore adds substantial weight; further outward tiles get a bonus
			var w = maxf(1.0, float(leaf_cnt) * 3.0 + float(out_dist) * 0.5)
			weights.append(w)
			total_w += w

		var roll = randf() * total_w
		var chosen = targets[0]
		var acc = 0.0
		for idx in range(targets.size()):
			acc += weights[idx]
			if roll <= acc:
				chosen = targets[idx]
				break

		target_node = chosen
		progress -= 1.0
		target_angle = HexMath.get_edge_angle(current_node, target_node) - 90.0
