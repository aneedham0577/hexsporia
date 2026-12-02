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
var flat_armor: int = 0
var _visual_dirty := false

func _process(_delta: float) -> void:
	if not _visual_dirty or not anim_sprite or is_emerging or is_shrinking or health <= 0:
		return
	_visual_dirty = false
	anim_sprite.rotation_degrees = current_angle
	if movement_strategy and shock_ticks <= 0:
		movement_strategy.update_visual_fx(self)

var _edge_from := Vector2i(2147483647, 2147483647)
var _edge_to := Vector2i(2147483647, 2147483647)
var _edge_start := Vector2.ZERO
var _edge_end := Vector2.ZERO
var _edge_d1 := 0.0
var _edge_d2 := 0.0

func _cache_edge(dag: HexDAG) -> void:
	if _edge_from == current_node and _edge_to == target_node:
		return
	_edge_from = current_node
	_edge_to = target_node
	_edge_start = HexMath.hex_to_pixel(current_node)
	_edge_end = HexMath.hex_to_pixel(target_node)
	_edge_d1 = float(dag.dist_from_core[current_node]) if dag.dist_from_core.has(current_node) else float(HexMath.hex_distance(current_node, dag.core))
	_edge_d2 = float(dag.dist_from_core[target_node]) if dag.dist_from_core.has(target_node) else float(HexMath.hex_distance(target_node, dag.core))
var subunits_per_tick: int = 50 # Computed from speed: (speed * 1000) / TICKS_PER_SECOND
var step_rate: float = 1.0      # Animation playback rate based on speed

var is_emerging: bool = true
var emerge_progress: float = 0.0
var emergence_ticks_remaining: int = 0

var is_shrinking: bool = false
var shrink_progress: float = 0.0

var invulnerability_timer: float = 0.0
var base_scale: float = 1.0

var spawn_distance: float = 1.0
var current_distance: float = 1.0
var spawn_seed: int = 0

# Status Effects
var slowdown_ratio: float = 0.0
var slowdown_ticks: int = 0
var shock_ticks: int = 0       # Tesla Shock Paralysis (complete stall + white flash)
var poison_dpt: int = 0        # Poison damage per tick
var poison_ticks: int = 0

func apply_slowdown(percent: float, duration_ticks: int) -> void:
	if duration_ticks <= 0:
		return
	slowdown_ratio = clampf(maxf(slowdown_ratio, percent), 0.0, 0.75)
	slowdown_ticks = maxi(slowdown_ticks, duration_ticks)

func apply_shock(duration_ticks: int) -> void:
	if duration_ticks <= 0:
		return
	# ~0.15s pause is ~3 ticks at 20 ticks/sec
	shock_ticks = maxi(shock_ticks, duration_ticks)

func apply_poison(dpt: int, duration_ticks: int) -> void:
	if duration_ticks <= 0 or dpt <= 0:
		return
	poison_dpt = maxi(poison_dpt, dpt)
	poison_ticks = maxi(poison_ticks, duration_ticks)

# ==============================================================================
# MOVEMENT STRATEGY PATTERN
# ==============================================================================

## Base Movement Strategy interface
class MovementStrategy extends RefCounted:
	func advance_subunits(enemy: Enemy) -> int:
		return enemy.subunits_per_tick

	func update_visual_fx(_enemy: Enemy) -> void:
		pass

	func is_phased() -> bool:
		return false

## Natural stepped inchworm surge strategy:
## Simulation advances deterministically using the stepped surge factor.
## Synchronizes with sprite frames: contractions coil up, surges lunge forward.
class InchwormMovementStrategy extends MovementStrategy:
	var walk_ticks: int = 0

	func advance_subunits(enemy: Enemy) -> int:
		walk_ticks += 1
		# 20 ticks per second: each step phase is tied to step_rate
		var cycle_period_ticks = maxi(1, int(round(float(GameBalance.TICKS_PER_SECOND) / maxf(0.1, enemy.step_rate))))
		var step_phase = float(walk_ticks % cycle_period_ticks) / float(cycle_period_ticks)

		# Stepped surge factor: low/lingering during coiling, bursting during expansion
		var surge = pow((1.0 + sin(2.0 * PI * step_phase - PI / 2.0)) / 2.0, 1.8)
		var step_factor = 2.55 * surge

		# Dynamic integer millitiles advanced this tick
		var delta_mTiles = int(round(float(enemy.subunits_per_tick) * step_factor))
		return delta_mTiles

	func update_visual_fx(enemy: Enemy) -> void:
		if not enemy.anim_sprite or (enemy.hit_tween and enemy.hit_tween.is_valid()) or enemy.is_shrinking or enemy.is_emerging:
			return
		var cycle_period_ticks = maxi(1, int(round(float(GameBalance.TICKS_PER_SECOND) / maxf(0.1, enemy.step_rate))))
		var step_phase = float(walk_ticks % cycle_period_ticks) / float(cycle_period_ticks)

		# Coiling squash (preparing to surge) vs elongated stretch along motion vector
		var stretch = sin(2.0 * PI * step_phase) * 0.22
		enemy._set_art_pose(1.0 + stretch, 1.0 - stretch)

## Void slime strategy:
## Frequent long-distance dimensional warps (~0.9s between warps).
## Animates over a 3-tick (0.15s) hyperspace leap phase.
## Completely phased out / intangible during the warp dash to dodge incoming artillery shells.
## Uses enemy.spawn_seed for deterministic variation so enemies don't overlap.
class VoidBlinkMovementStrategy extends MovementStrategy:
	const BASE_WARP_INTERVAL: int = 18 # ~0.9s (fast cadence to outmaneuver artillery)
	const WARP_DASH_TICKS: int = 3     # 3 ticks (0.15s) rapid hyperspace leap

	var warp_interval_ticks: int = 18
	var leap_slice_subunits: int = 0
	var tick_counter: int = 0
	var is_warping: bool = false
	var warp_phase: int = 0

	func _init(enemy: Enemy) -> void:
		# Hash spawn_seed to compute deterministic variation
		var hash_val = absi(enemy.spawn_seed)
		warp_interval_ticks = BASE_WARP_INTERVAL - 2 + (hash_val % 5) # 16 to 20 ticks (0.8s - 1.0s)
		var jitter_factor: float = 1.0 + float(-15 + ((hash_val >> 4) % 31)) / 100.0 # 0.85 to 1.15
		# Big forward warp distance (~2.2 to 2.8 tiles)
		var total_leap: float = float(enemy.subunits_per_tick * warp_interval_ticks) * jitter_factor * 1.35
		leap_slice_subunits = maxi(1, int(round(total_leap / float(WARP_DASH_TICKS))))
		# Short initial delay (3 to 6 ticks = 0.15s - 0.3s) before first warp so slime leaps away immediately
		var initial_lead_ticks = 3 + (hash_val % 4)
		tick_counter = maxi(0, warp_interval_ticks - initial_lead_ticks)

	func is_phased() -> bool:
		return is_warping

	func advance_subunits(enemy: Enemy) -> int:
		tick_counter += 1

		if is_warping:
			warp_phase += 1
			if warp_phase >= WARP_DASH_TICKS:
				is_warping = false
				warp_phase = 0
				_on_warp_arrive(enemy)
			return leap_slice_subunits

		if tick_counter >= warp_interval_ticks:
			tick_counter = 0
			is_warping = true
			warp_phase = 1
			_on_warp_start(enemy)
			return leap_slice_subunits

		# Holds stationary while dimensional energy builds up
		return 0

	func update_visual_fx(enemy: Enemy) -> void:
		if not enemy.anim_sprite or enemy.is_shrinking or enemy.is_emerging:
			return

		if is_warping:
			# Hyperspace smear: elongated along direction of travel with violet spectral trail
			var smear_t = float(warp_phase) / float(WARP_DASH_TICKS)
			var stretch_x = lerpf(0.6, 1.8, sin(PI * smear_t))
			var stretch_y = lerpf(1.3, 0.5, sin(PI * smear_t))
			enemy._set_art_pose(stretch_y, stretch_x)
			enemy.anim_sprite.modulate = Color(2.5, 0.5, 3.5, 0.75)
		else:
			# Charging idle: subtle spectral breathing / shimmer
			var charge_progress = float(tick_counter) / float(warp_interval_ticks)
			var pulse = sin(charge_progress * 16.0) * 0.08 * charge_progress
			enemy._set_art_pose(1.0 - pulse, 1.0 + pulse)
			if charge_progress > 0.75:
				enemy.anim_sprite.modulate = Color(1.5, 0.8, 2.0, 1.0)
			else:
				enemy.anim_sprite.modulate = Color.WHITE

	func _on_warp_start(enemy: Enemy) -> void:
		if enemy.shock_ticks <= 0 and not enemy.is_emerging and not enemy.is_shrinking:
			AudioManager.play_enemy_movement("slime_void", enemy.global_position)

	func _on_warp_arrive(enemy: Enemy) -> void:
		if enemy.shock_ticks <= 0 and not enemy.is_emerging and not enemy.is_shrinking:
			AudioManager.play_sfx("void_arrive", 0.025, 0.0, enemy.global_position)
		if not enemy.anim_sprite:
			return
		enemy.anim_sprite.modulate = Color(3.0, 1.5, 4.0, 1.0)
		var t = enemy.create_tween().bind_node(enemy.anim_sprite)
		t.tween_property(enemy.anim_sprite, "modulate", Color.WHITE, 0.15)
		t.tween_property(enemy.anim_sprite, "scale", enemy._art_base_scale, 0.15).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)

var _movement_audio_distance: int = 0
var movement_strategy: MovementStrategy

func _init_movement_strategy() -> void:
	match slime_type:
		"slime_void":
			movement_strategy = VoidBlinkMovementStrategy.new(self)
		_:
			movement_strategy = InchwormMovementStrategy.new()

@onready var anim_sprite: AnimatedSprite2D = $Sprite
var hit_tween: Tween = null
## Hex-fit scale measured from texture frame size (independent of authored px / DPI).
var _art_base_scale: Vector2 = Vector2.ONE

func _set_art_pose(sx: float = 1.0, sy: float = 1.0) -> void:
	if anim_sprite:
		anim_sprite.scale = Vector2(_art_base_scale.x * sx, _art_base_scale.y * sy)

func setup(p_type: String, p_start: Vector2i, p_target: Vector2i, p_level: int = 1, start_subunits: int = 0, is_merged_spawn: bool = false, p_spawn_dist: float = 1.0, p_spawn_seed: int = 0) -> void:
	slime_type = p_type
	current_node = p_start
	target_node = p_target
	level = p_level
	progress_subunits = start_subunits
	progress = float(progress_subunits) / float(GameBalance.MILLITILES_PER_TILE)
	spawn_distance = maxf(1.0, p_spawn_dist)
	current_distance = spawn_distance
	spawn_seed = p_spawn_seed

	var stats = GameBalance.SLIME_BASE_STATS.get(slime_type, {"speed": 1.0, "base_hp": 60})
	speed = stats.get("speed", 1.0)
	var base_hp = stats.get("base_hp", 60)
	flat_armor = stats.get("flat_armor", 0)

	# Discrete integer millitiles traveled per tick: e.g. speed 1.0 * 1000 / 20 = 50 mTiles/tick
	subunits_per_tick = maxi(1, int(round(speed * GameBalance.MILLITILES_PER_TILE / float(GameBalance.TICKS_PER_SECOND))))
	step_rate = speed / GameBalance.STRIDE_DISTANCE
	_init_movement_strategy()

	# Arbitrary continuous level scaling
	max_health = GameBalance.get_enemy_max_hp(base_hp, level)
	health = max_health
	base_scale = GameBalance.get_enemy_visual_scale(health)
	scale = Vector2(base_scale, base_scale)
	if anim_sprite:
		_art_base_scale = HexMath.apply_art_scale(anim_sprite)

	emergence_ticks_remaining = 0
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
			var frames := anim_sprite.sprite_frames
			var duration := 0.0
			for frame_index in range(frames.get_frame_count("spawn")):
				duration += frames.get_frame_duration("spawn", frame_index) / maxf(0.001, frames.get_animation_speed("spawn"))
			emergence_ticks_remaining = maxi(1, int(ceil(duration / TickManager.TICK_DURATION)))
			anim_sprite.speed_scale = 1.0
			anim_sprite.play("spawn")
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

func can_merge_with(other: Enemy) -> bool:
	if not is_instance_valid(other) or other == self or is_queued_for_deletion() or other.is_queued_for_deletion() or health <= 0 or other.health <= 0:
		return false
	return not (slime_type == "slime_spore" and other.slime_type == "slime_spore")


func merge_with(other: Enemy) -> bool:
	if not can_merge_with(other):
		return false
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
	flat_armor = stats.get("flat_armor", 0)

	max_health = GameBalance.get_enemy_max_hp(base_hp, level)
	health = maxi(1, int(round(avg_prop * float(max_health))))
	base_scale = GameBalance.get_enemy_visual_scale(health)
	subunits_per_tick = maxi(1, int(round(speed * GameBalance.MILLITILES_PER_TILE / float(GameBalance.TICKS_PER_SECOND))))
	step_rate = speed / GameBalance.STRIDE_DISTANCE
	_init_movement_strategy()

	# Fusion visual burst: pop squash & stretch and flash
	if anim_sprite:
		var t = create_tween().set_parallel(true)
		anim_sprite.modulate = Color(2.5, 2.5, 1.2, 1.0)
		t.tween_property(anim_sprite, "modulate", Color.WHITE, 0.22)
		t.tween_property(self, "scale", Vector2(base_scale, base_scale), 0.25).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)

	return true

func _finish_emergence() -> void:
	is_emerging = false
	if anim_sprite:
		anim_sprite.speed_scale = step_rate
		anim_sprite.play("default")
		anim_sprite.frame = 0
		if GameBalance.ENEMY_SPAWN_INVULNERABILITY_TIME > 0.0:
			invulnerability_timer = GameBalance.ENEMY_SPAWN_INVULNERABILITY_TIME
			var invul_tween = create_tween()
			anim_sprite.modulate = Color(1.6, 1.6, 2.0, 0.75)
			invul_tween.tween_property(anim_sprite, "modulate", Color.WHITE, GameBalance.ENEMY_SPAWN_INVULNERABILITY_TIME)

func is_damageable() -> bool:
	if health <= 0 or is_queued_for_deletion() or is_shrinking or is_emerging or invulnerability_timer > 0.0:
		return false
	if movement_strategy and movement_strategy.is_phased():
		return false
	return true

func take_damage(amount: int, is_kinetic: bool = false) -> void:
	if amount <= 0 or not is_damageable():
		return

	var final_amount: int = amount
	if is_kinetic and flat_armor > 0:
		final_amount = maxi(1, amount - flat_armor)

	health -= final_amount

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

		# Multi-phase gelatinous ripple / wobble (poses are relative to hex-fit _art_base_scale)
		_set_art_pose(1.36, 0.70)
		var t_squash = create_tween()
		t_squash.tween_property(anim_sprite, "scale", Vector2(_art_base_scale.x * 0.85, _art_base_scale.y * 1.18), 0.08).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_OUT)
		t_squash.tween_property(anim_sprite, "scale", _art_base_scale, 0.12).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)

		# Scale the entire node towards its new base_scale with an overshoot punch
		var t_node = create_tween()
		t_node.tween_property(self, "scale", Vector2(base_scale * 1.15, base_scale * 0.85), 0.06).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_OUT)
		t_node.tween_property(self, "scale", Vector2(base_scale, base_scale), 0.16).set_trans(Tween.TRANS_ELASTIC).set_ease(Tween.EASE_OUT)

func start_core_shrink() -> void:
	is_shrinking = true
	shrink_progress = 0.0

# Deterministic tick update (called by TickManager at 20 ticks/sec)
func advance_tick(tick_delta: float, dag: HexDAG, sim_rng: RandomNumberGenerator = null) -> void:
	if is_queued_for_deletion() or health <= 0:
		return
	if is_shrinking:
		shrink_progress += tick_delta / 0.55
		var factor = max(0.0, 1.0 - pow(shrink_progress, 1.6))
		_set_art_pose(factor, factor)
		anim_sprite.modulate.a = max(0.0, 1.0 - shrink_progress)
		if shrink_progress >= 1.0:
			queue_free()
		return

	if is_emerging:
		progress_subunits = 0
		progress = 0.0
		position = HexMath.hex_to_pixel(current_node)
		emergence_ticks_remaining -= 1
		if emergence_ticks_remaining <= 0:
			_finish_emergence()
		return

	if invulnerability_timer > 0.0:
		invulnerability_timer = maxf(0.0, invulnerability_timer - tick_delta)
	elif not (hit_tween and hit_tween.is_valid()):
		if shock_ticks > 0:
			# Tesla Shock Paralysis: bright pure white flash
			anim_sprite.modulate = Color(3.0, 3.0, 3.0, 1.0)
		elif poison_ticks > 0:
			anim_sprite.modulate = Color(0.4, 1.8, 0.4, 1.0) # Toxic green tint
		elif slowdown_ticks > 0:
			anim_sprite.modulate = Color(0.5, 0.9, 2.0, 1.0)
		else:
			anim_sprite.modulate = Color.WHITE

	if anim_sprite:
		if shock_ticks > 0:
			anim_sprite.speed_scale = 0.0 # Completely freeze animation during shock
		elif slowdown_ticks > 0:
			anim_sprite.speed_scale = clampf(1.0 - slowdown_ratio, 0.25, 1.0)
		else:
			anim_sprite.speed_scale = 1.0

	# Process Poison DoT tick
	if poison_ticks > 0:
		poison_ticks -= 1
		take_damage(poison_dpt)
		if health <= 0 or not is_instance_valid(self) or is_queued_for_deletion():
			return

	# Turn Banking Lerp (visual angle follows edge direction)
	var diff = fposmod(target_angle - current_angle + 180.0, 360.0) - 180.0
	current_angle = fposmod(current_angle + diff * 0.45, 360.0)
	_visual_dirty = true

	# Advance discrete simulation progress via MovementStrategy, modulated by slowdown and shock
	var delta_subunits: int = 0
	if shock_ticks > 0:
		shock_ticks -= 1
		delta_subunits = 0 # Completely freeze movement during shock
	else:
		delta_subunits = movement_strategy.advance_subunits(self) if movement_strategy else subunits_per_tick

	if slowdown_ticks > 0:
		slowdown_ticks -= 1
		delta_subunits = int(round(float(delta_subunits) * (1.0 - slowdown_ratio)))
		if slowdown_ticks <= 0:
			slowdown_ratio = 0.0

	# Motion-triggered optional texture, never one sound per simulation tick.
	if delta_subunits > 0 and shock_ticks <= 0 and not is_emerging and not is_shrinking and slime_type != "slime_void":
		_movement_audio_distance += delta_subunits
		if _movement_audio_distance >= GameBalance.MILLITILES_PER_TILE:
			_movement_audio_distance %= GameBalance.MILLITILES_PER_TILE
			AudioManager.play_enemy_movement(slime_type, global_position)
	progress_subunits += delta_subunits
	progress = float(progress_subunits) / float(GameBalance.MILLITILES_PER_TILE)

	# Position Interpolation
	_cache_edge(dag)

	# Cosmetic movement accents are published once per rendered frame.

	# Update continuous distance to core:
	var d1 := _edge_d1
	var d2 := _edge_d2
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

	# Resolve the final edge before publishing position to targeting/collision.
	if not is_queued_for_deletion():
		_cache_edge(dag)
		position = _edge_start.lerp(_edge_end, clampf(progress, 0.0, 1.0))

# Legacy compatibility wrapper
func advance(delta: float, dag: HexDAG) -> void:
	advance_tick(delta, dag, null)

func serialize() -> Dictionary:
	return {
		"id": get_instance_id(),
		"slime_type": slime_type,
		"current_node_x": current_node.x,
		"current_node_y": current_node.y,
		"target_node_x": target_node.x,
		"target_node_y": target_node.y,
		"level": level,
		"progress_subunits": progress_subunits,
		"health": health,
		"max_health": max_health,
		"spawn_distance": spawn_distance,
		"spawn_seed": spawn_seed,
		"slowdown_ratio": slowdown_ratio,
		"slowdown_ticks": slowdown_ticks,
		"shock_ticks": shock_ticks,
		"poison_dpt": poison_dpt,
		"poison_ticks": poison_ticks,
	}

static func deserialize_to(node: Enemy, data: Dictionary) -> void:
	var st = str(data.get("slime_type", "slime_acid"))
	var start = Vector2i(int(data.get("current_node_x", 0)), int(data.get("current_node_y", 0)))
	var target = Vector2i(int(data.get("target_node_x", 0)), int(data.get("target_node_y", 0)))
	var lvl = int(data.get("level", 1))
	var prog = int(data.get("progress_subunits", 0))
	var spawn_dist = float(data.get("spawn_distance", 1.0))
	var s_seed = int(data.get("spawn_seed", 0))
	node.setup(st, start, target, lvl, prog, false, spawn_dist, s_seed)
	node.health = int(data.get("health", node.max_health))
	node.max_health = int(data.get("max_health", node.max_health))
	node.slowdown_ratio = float(data.get("slowdown_ratio", 0.0))
	node.slowdown_ticks = int(data.get("slowdown_ticks", 0))
	node.shock_ticks = int(data.get("shock_ticks", 0))
	node.poison_dpt = int(data.get("poison_dpt", 0))
	node.poison_ticks = int(data.get("poison_ticks", 0))
