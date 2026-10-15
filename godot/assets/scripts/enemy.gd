class_name Enemy
extends Node2D

signal reached_core(enemy: Enemy)
signal died(enemy: Enemy)

@export var slime_type: String = "slime_acid"
@export var speed: float = 1.2
@export var max_health: int = 100
@export var level: int = 1

var current_node: Vector2i
var target_node: Vector2i
var progress_subunits: int = 0 # Discrete integer millitiles (0 to 1000)
var progress: float = 0.0      # Float representation (0.0 to 1.0) for visual interpolation

var current_angle: float = 0.0
var target_angle: float = 0.0
var health: int = 100
var subunits_per_tick: int = 50 # Computed from speed: (speed * 1000) / TICKS_PER_SECOND
var step_rate: float = 1.0      # Animation playback rate based on speed

var is_emerging: bool = true
var emerge_progress: float = 0.0

var is_shrinking: bool = false
var shrink_progress: float = 0.0

var invulnerability_timer: float = 0.0
var base_scale: float = 1.0

var spawn_distance: float = 1.0
var current_distance: float = 1.0

# ==============================================================================
# MOVEMENT STRATEGY PATTERN
# ==============================================================================

## Base Movement Strategy interface
class MovementStrategy extends RefCounted:
	func advance_subunits(enemy: Enemy) -> int:
		return enemy.subunits_per_tick

	func calculate_visual_progress(_enemy: Enemy, linear_p: float) -> float:
		return linear_p

	func update_visual_fx(_enemy: Enemy) -> void:
		pass

## Default organic inchworm surge strategy with rhythmic contraction & lunging
class InchwormMovementStrategy extends MovementStrategy:
	func advance_subunits(enemy: Enemy) -> int:
		return enemy.subunits_per_tick

	func calculate_visual_progress(_enemy: Enemy, linear_p: float) -> float:
		var tile_ratio = 1.0 / maxf(0.01, GameBalance.STRIDE_DISTANCE)
		var total_cycles = linear_p * tile_ratio
		var cycle_idx = floorf(total_cycles)
		var cycle_phase = total_cycles - cycle_idx

		# Surge curve: linger/contract during the first half, explosive surge during the second
		var surge_curve = pow((1.0 + sin(2.0 * PI * cycle_phase - PI / 2.0)) / 2.0, 2.2)
		var warped_cycles = cycle_idx + surge_curve
		return warped_cycles / tile_ratio

	func update_visual_fx(enemy: Enemy) -> void:
		if not enemy.anim_sprite or (enemy.hit_tween and enemy.hit_tween.is_valid()) or enemy.is_shrinking or enemy.is_emerging:
			return
		var tile_ratio = 1.0 / maxf(0.01, GameBalance.STRIDE_DISTANCE)
		var cycle_phase = fposmod(enemy.progress * tile_ratio, 1.0)
		# Squash during contraction, stretch along motion axis during surge
		var stretch = sin(2.0 * PI * cycle_phase) * 0.18
		enemy.anim_sprite.scale = Vector2(1.0 + stretch, 1.0 - stretch)

## Void slime strategy: discrete phase pauses followed by quantum micro-blinks
class VoidBlinkMovementStrategy extends MovementStrategy:
	const BLINK_CYCLE_TICKS: int = 10 # 0.5s blink cycle (20 ticks/sec)

	func advance_subunits(enemy: Enemy) -> int:
		var phase = (enemy.progress_subunits / enemy.subunits_per_tick) % BLINK_CYCLE_TICKS
		if phase == BLINK_CYCLE_TICKS - 1:
			_play_void_blink_fx(enemy)
			return enemy.subunits_per_tick * BLINK_CYCLE_TICKS
		return 0

	func calculate_visual_progress(_enemy: Enemy, linear_p: float) -> float:
		return linear_p

	func update_visual_fx(_enemy: Enemy) -> void:
		pass

	func _play_void_blink_fx(enemy: Enemy) -> void:
		if not enemy.anim_sprite or enemy.is_shrinking:
			return
		enemy.anim_sprite.modulate = Color(2.5, 0.4, 3.0, 0.3)
		var t = enemy.create_tween().bind_node(enemy.anim_sprite)
		t.tween_property(enemy.anim_sprite, "modulate", Color.WHITE, 0.12)

var movement_strategy: MovementStrategy

func _init_movement_strategy() -> void:
	match slime_type:
		"slime_void":
			movement_strategy = VoidBlinkMovementStrategy.new()
		_:
			movement_strategy = InchwormMovementStrategy.new()

@onready var anim_sprite: AnimatedSprite2D = $Sprite
var hit_tween: Tween = null

func setup(p_type: String, p_start: Vector2i, p_target: Vector2i, p_level: int = 1, start_subunits: int = 0, is_merged_spawn: bool = false, p_spawn_dist: float = 1.0) -> void:
	slime_type = p_type
	current_node = p_start
	target_node = p_target
	level = p_level
	progress_subunits = start_subunits
	progress = float(progress_subunits) / float(GameBalance.MILLITILES_PER_TILE)
	spawn_distance = maxf(1.0, p_spawn_dist)
	current_distance = spawn_distance

	var stats = GameBalance.SLIME_BASE_STATS.get(slime_type, {"speed": 1.0, "base_hp": 60})
	speed = stats.get("speed", 1.0)
	var base_hp = stats.get("base_hp", 60)

	# Discrete integer millitiles traveled per tick: e.g. speed 1.0 * 1000 / 20 = 50 mTiles/tick
	subunits_per_tick = maxi(1, int(round((speed * float(GameBalance.MILLITILES_PER_TILE)) / float(GameBalance.TICKS_PER_SECOND))))
	step_rate = speed / GameBalance.STRIDE_DISTANCE
	_init_movement_strategy()

	# Arbitrary continuous level scaling
	max_health = GameBalance.get_enemy_max_hp(base_hp, level)
	health = max_health
	base_scale = GameBalance.get_enemy_visual_scale(health)
	scale = Vector2(base_scale, base_scale)

	if is_merged_spawn:
		is_emerging = false
		invulnerability_timer = GameBalance.SPLIT_INVULNERABILITY_TIME
		if anim_sprite:
			anim_sprite.speed_scale = step_rate
			if anim_sprite.sprite_frames and anim_sprite.sprite_frames.has_animation("default"):
				anim_sprite.play("default")
			if GameBalance.SPLIT_INVULNERABILITY_TIME > 0.0:
				var invul_tween = create_tween()
				anim_sprite.modulate = Color(1.8, 1.8, 2.2, 0.75)
				invul_tween.tween_property(anim_sprite, "modulate", Color.WHITE, GameBalance.SPLIT_INVULNERABILITY_TIME)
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

func merge_with(other: Enemy) -> void:
	# Calculate new level and dominant type
	var new_lvl = level + other.level
	var dominant_type = slime_type
	if other.level > level:
		dominant_type = other.slime_type

	# Health proportion preservation:
	var prop_self = float(health) / float(maxi(1, max_health))
	var prop_other = float(other.health) / float(maxi(1, other.max_health))
	var avg_prop = (prop_self + prop_other) / 2.0

	# Re-apply stats
	slime_type = dominant_type
	level = new_lvl
	var stats = GameBalance.SLIME_BASE_STATS.get(slime_type, {"speed": 1.0, "base_hp": 60})
	speed = stats.get("speed", 1.0)
	var base_hp = stats.get("base_hp", 60)

	max_health = GameBalance.get_enemy_max_hp(base_hp, level)
	health = maxi(1, int(round(avg_prop * float(max_health))))
	base_scale = GameBalance.get_enemy_visual_scale(health)
	step_rate = speed / GameBalance.STRIDE_DISTANCE
	_init_movement_strategy()

	# Fusion visual burst: pop squash & stretch and flash
	if anim_sprite:
		var t = create_tween().set_parallel(true)
		anim_sprite.modulate = Color(2.5, 2.5, 1.2, 1.0)
		t.tween_property(anim_sprite, "modulate", Color.WHITE, 0.22)
		t.tween_property(self, "scale", Vector2(base_scale, base_scale), 0.25).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)

func _on_animation_finished() -> void:
	if anim_sprite and anim_sprite.animation == "spawn":
		is_emerging = false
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
		died.emit(self)
		queue_free()
		return

	# Dynamically update base_scale based on remaining HP (visual shrink as HP is lost)
	base_scale = GameBalance.get_enemy_visual_scale(health)

	# Damage flash & organic gelatinous squash/stretch:
	# Immediately bulges horizontally on impact (1.35x, 0.72x), rebounds vertically, then settles
	if anim_sprite:
		if hit_tween and hit_tween.is_valid():
			hit_tween.kill()
		hit_tween = create_tween()
		
		# Flash bright red on impact
		anim_sprite.modulate = Color(2.6, 0.4, 0.4, 1.0)
		hit_tween.tween_property(anim_sprite, "modulate", Color.WHITE, 0.12)

		# Multi-phase gelatinous ripple / wobble
		anim_sprite.scale = Vector2(1.36, 0.70)
		var t_squash = create_tween()
		t_squash.tween_property(anim_sprite, "scale", Vector2(0.85, 1.18), 0.08).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_OUT)
		t_squash.tween_property(anim_sprite, "scale", Vector2.ONE, 0.12).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)

		# Scale the entire node towards its new base_scale with an overshoot punch
		var t_node = create_tween()
		t_node.tween_property(self, "scale", Vector2(base_scale * 1.15, base_scale * 0.85), 0.06).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_OUT)
		t_node.tween_property(self, "scale", Vector2(base_scale, base_scale), 0.16).set_trans(Tween.TRANS_ELASTIC).set_ease(Tween.EASE_OUT)

func start_core_shrink() -> void:
	is_shrinking = true
	shrink_progress = 0.0

# Deterministic tick update (called by TickManager at 20 ticks/sec)
func advance_tick(tick_delta: float, dag: HexDAG, sim_rng: RandomNumberGenerator = null) -> void:
	if invulnerability_timer > 0.0:
		invulnerability_timer -= tick_delta

	if is_shrinking:
		shrink_progress += tick_delta / 0.55
		var factor = max(0.0, 1.0 - pow(shrink_progress, 1.6))
		anim_sprite.scale = Vector2(factor, factor)
		anim_sprite.modulate.a = max(0.0, 1.0 - shrink_progress)
		if shrink_progress >= 1.0:
			queue_free()
		return

	if is_emerging:
		progress_subunits = 0
		progress = 0.0
		position = HexMath.hex_to_pixel(current_node)
		return

	if invulnerability_timer > 0.0:
		invulnerability_timer -= tick_delta
	elif not (hit_tween and hit_tween.is_valid()):
		anim_sprite.modulate.a = 1.0

	# Turn Banking Lerp (visual angle follows edge direction)
	var diff = fposmod(target_angle - current_angle + 180.0, 360.0) - 180.0
	current_angle = fposmod(current_angle + diff * 0.45, 360.0)
	anim_sprite.rotation_degrees = current_angle

	# Advance discrete simulation progress via MovementStrategy
	var delta_subunits: int = movement_strategy.advance_subunits(self) if movement_strategy else subunits_per_tick
	progress_subunits += delta_subunits
	progress = float(progress_subunits) / float(GameBalance.MILLITILES_PER_TILE)

	# Visual Interpolation: Strategy-driven progress calculation (inchworm surge or direct)
	var visual_p = movement_strategy.calculate_visual_progress(self, progress) if movement_strategy else progress

	var p1 = HexMath.hex_to_pixel(current_node)
	var p2 = HexMath.hex_to_pixel(target_node)
	position = p1.lerp(p2, clampf(visual_p, 0.0, 1.0))

	# Dynamic squash-and-stretch / visual accents via MovementStrategy
	if movement_strategy:
		movement_strategy.update_visual_fx(self)

	# Update continuous distance to core:
	var d1 = float(dag.dist_from_core.get(current_node, HexMath.hex_distance(current_node, dag.core)))
	var d2 = float(dag.dist_from_core.get(target_node, HexMath.hex_distance(target_node, dag.core)))
	current_distance = lerpf(d1, d2, clampf(progress, 0.0, 1.0))

	# Inward Arrival Logic
	while progress_subunits >= GameBalance.MILLITILES_PER_TILE:
		current_node = target_node
		is_emerging = false

		# Reached central core
		if current_node == dag.core:
			reached_core.emit(self)
			queue_free()
			break

		var targets = dag.dag.get(current_node, [])
		if targets.is_empty():
			if current_node != dag.core:
				target_node = dag.core
			else:
				reached_core.emit(self)
				queue_free()
				break
		else:
			if sim_rng:
				var chosen_idx = sim_rng.randi_range(0, targets.size() - 1)
				target_node = targets[chosen_idx]
			else:
				target_node = targets[0]

		progress_subunits -= GameBalance.MILLITILES_PER_TILE
		progress = float(progress_subunits) / float(GameBalance.MILLITILES_PER_TILE)
		target_angle = HexMath.get_edge_angle(current_node, target_node) - 90.0

# Legacy compatibility wrapper
func advance(delta: float, dag: HexDAG) -> void:
	advance_tick(delta, dag, null)
