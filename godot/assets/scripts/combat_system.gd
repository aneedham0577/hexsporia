class_name CombatSystem
extends Node2D

## CombatSystem:
## Manages in-flight projectiles, declarative impact resolution, piercing sweeps,
## modular area-of-effect detonations, procedural Tesla lightning, and impact VFX.

class SimProjectile extends RefCounted:
	var payload: ProjectilePayload
	var ticks_remaining: int
	var origin_pos: Vector2
	var target_pos: Vector2
	var target_ref: Node2D
	var pierce_remaining: int = 1
	var ground_hazard_ticks: int = 0
	var visual_node: Node2D = null # In-world sprite (e.g. Flak spikes or ground traps)
	var already_hit: Dictionary = {} # Entity instance_id -> bool

const SF_POPS: Dictionary = {
	"slime_acid": preload("res://assets/animations/slime_acid_pop.tres"),
	"slime_magma": preload("res://assets/animations/slime_magma_pop.tres"),
	"slime_void": preload("res://assets/animations/slime_void_pop.tres"),
	"slime_pop": preload("res://assets/animations/slime_pop.tres"),
}
const SF_EXPLOSION: SpriteFrames = preload("res://assets/animations/explosion.tres")
const TEX_BULLET: Texture2D = preload("res://assets/sprites/projectile_bullet/sheet.png")
const TEX_SHELL: Texture2D = preload("res://assets/sprites/projectile_shell/sheet.png")
const TEX_LASER: Texture2D = preload("res://assets/sprites/projectile_laser/sheet.png")
const TEX_TESLA: Texture2D = preload("res://assets/sprites/projectile_tesla/sheet.png")
const TEX_FLAK: Texture2D = preload("res://assets/sprites/projectile_flak/sheet.png")
const TEX_SHADOW: Texture2D = preload("res://assets/sprites/shadow_ellipse/sheet.png")

var effects_node: Node2D
var active_projectiles: Array[SimProjectile] = []
var time_scale: float = 1.0

func setup(p_effects_node: Node2D) -> void:
	effects_node = p_effects_node

func clear() -> void:
	for p in active_projectiles:
		if is_instance_valid(p.visual_node):
			p.visual_node.queue_free()
	active_projectiles.clear()

func advance_tick(active_enemies: Array[Enemy], active_resource_blobs: Array[ResourceBlob]) -> void:
	var remaining: Array[SimProjectile] = []
	for p in active_projectiles:
		if p.ticks_remaining > 0:
			p.ticks_remaining -= 1
			# Continuous pierce sweep for piercing beams / high-velocity needle shots
			if p.pierce_remaining > 1 and p.ticks_remaining > 0:
				_resolve_pierce_sweep(p, active_enemies, active_resource_blobs)

			if p.ticks_remaining <= 0:
				_resolve_projectile_impact(p, active_enemies, active_resource_blobs)
				if p.ground_hazard_ticks > 0 and p.pierce_remaining > 0:
					remaining.append(p)
			else:
				remaining.append(p)
		elif p.ground_hazard_ticks > 0:
			p.ground_hazard_ticks -= 1
			_resolve_ground_hazard_tick(p, active_enemies)
			if p.ground_hazard_ticks > 0 and p.pierce_remaining > 0:
				remaining.append(p)
			else:
				if is_instance_valid(p.visual_node):
					p.visual_node.queue_free()
					p.visual_node = null
	active_projectiles = remaining

func on_defense_projectile_fired(origin: Vector2, target: Vector2, def_type: int, dmg: int, target_ref: Node2D, _active_enemies: Array[Enemy], _active_resource_blobs: Array[ResourceBlob], attr: DefenseAttributes = null) -> void:
	var payload: ProjectilePayload
	if attr != null:
		payload = attr.create_projectile_payload()
		payload.direct_damage = dmg
	else:
		payload = ProjectilePayload.create_default(def_type)
		payload.direct_damage = dmg

	AudioManager.play_weapon_fire(def_type, attr, origin)

	var sim_p = SimProjectile.new()
	sim_p.payload = payload
	sim_p.ticks_remaining = payload.flight_ticks
	sim_p.origin_pos = origin
	sim_p.target_pos = target
	sim_p.target_ref = target_ref
	sim_p.pierce_remaining = payload.pierce_count
	sim_p.ground_hazard_ticks = payload.ground_hazard_ticks

	match payload.delivery:
		ProjectilePayload.DeliveryType.BALLISTIC_BULLET:
			_spawn_ballistic_bullet(origin, target, payload)

		ProjectilePayload.DeliveryType.PARABOLIC_SHELL:
			_spawn_parabolic_shell(origin, target, payload)

		ProjectilePayload.DeliveryType.PIERCING_LANCE:
			_spawn_piercing_lance(origin, target, payload, attr)

		ProjectilePayload.DeliveryType.ELECTRIC_BOLT:
			_spawn_electric_bolt(origin, target, payload)

		ProjectilePayload.DeliveryType.SCATTER_PELLET:
			var spread = Vector2(randf_range(-10.0, 10.0), randf_range(-10.0, 10.0))
			sim_p.target_pos = target + spread
			sim_p.visual_node = _spawn_scatter_pellet(origin, sim_p.target_pos, payload)

	active_projectiles.append(sim_p)

# ==============================================================================
# DECLARATIVE IMPACT & TRANSIT RESOLUTION
# ==============================================================================

func _resolve_pierce_sweep(p: SimProjectile, active_enemies: Array[Enemy], active_resource_blobs: Array[ResourceBlob]) -> void:
	var sweep_radius = 14.0
	for e in active_enemies:
		if is_instance_valid(e) and not e.is_queued_for_deletion() and not p.already_hit.has(e.get_instance_id()):
			if _dist_point_to_segment(e.global_position, p.origin_pos, p.target_pos) <= sweep_radius:
				p.already_hit[e.get_instance_id()] = true
				_apply_hit_to_target(e, p.payload, e.global_position)
				p.pierce_remaining -= 1
				if p.pierce_remaining <= 0:
					return

	for b in active_resource_blobs:
		if is_instance_valid(b) and not b.is_queued_for_deletion() and not p.already_hit.has(b.get_instance_id()):
			if _dist_point_to_segment(b.global_position, p.origin_pos, p.target_pos) <= sweep_radius:
				p.already_hit[b.get_instance_id()] = true
				b.take_damage(p.payload.direct_damage)
				_spawn_impact_fx(b.global_position, p.payload.impact_fx)
				p.pierce_remaining -= 1
				if p.pierce_remaining <= 0:
					return

func _resolve_projectile_impact(p: SimProjectile, active_enemies: Array[Enemy], active_resource_blobs: Array[ResourceBlob]) -> void:
	var hit_target: Node2D = null
	var hit_pos: Vector2 = p.target_pos

	# 1. Check direct target reference or proximity enemies
	if is_instance_valid(p.target_ref) and not p.target_ref.is_queued_for_deletion():
		if not p.already_hit.has(p.target_ref.get_instance_id()):
			hit_target = p.target_ref
			hit_pos = hit_target.global_position

	if hit_target == null and p.pierce_remaining > 0:
		for e in active_enemies:
			if is_instance_valid(e) and not e.is_queued_for_deletion() and not p.already_hit.has(e.get_instance_id()):
				if e.global_position.distance_to(p.target_pos) < 14.0:
					hit_target = e
					hit_pos = e.global_position
					break

	if hit_target == null and p.pierce_remaining > 0:
		for b in active_resource_blobs:
			if is_instance_valid(b) and not b.is_queued_for_deletion() and not p.already_hit.has(b.get_instance_id()):
				if b.global_position.distance_to(p.target_pos) < 16.0:
					hit_target = b
					hit_pos = b.global_position
					break

	# 2. Execute Declarative Payload Pipeline
	if hit_target != null:
		p.already_hit[hit_target.get_instance_id()] = true
		_apply_hit_to_target(hit_target, p.payload, hit_pos)
		p.pierce_remaining -= 1
		# Clean up ground visuals if direct hit
		if is_instance_valid(p.visual_node):
			p.visual_node.queue_free()
			p.visual_node = null
	else:
		# Shot reached ground target location without direct unit collision
		_spawn_impact_fx(hit_pos, p.payload.impact_fx)
		if p.payload.impact_sound != "":
			AudioManager.play_sfx(p.payload.impact_sound, 0.03, -7.0, hit_pos)

		if p.payload.delivery == ProjectilePayload.DeliveryType.SCATTER_PELLET and p.ground_hazard_ticks > 0:
			# Embed on path as a caltrop spike trap
			if is_instance_valid(p.visual_node):
				p.visual_node.z_index = 22
				var t = create_tween().bind_node(p.visual_node)
				t.tween_property(p.visual_node, "scale", Vector2(0.85, 0.85), 0.1)

	# 3. Area of Effect (Explosion) Resolution
	if p.payload.aoe_radius_tiles > 0.0:
		_spawn_explosion(hit_pos, p.payload.aoe_radius_tiles)
		_apply_aoe_damage(hit_pos, p.payload, active_enemies, active_resource_blobs)

	# 4. Chain Lightning Arcs from Impact Location
	if p.payload.chain_count > 0:
		_resolve_chain_lightning(hit_pos, p.payload.chain_damage, p.payload.chain_count, p.payload, active_enemies)

func _apply_hit_to_target(target: Node2D, payload: ProjectilePayload, hit_pos: Vector2) -> void:
	if not is_instance_valid(target) or target.is_queued_for_deletion():
		return
	if target.has_method("take_damage"):
		target.take_damage(payload.direct_damage)

	_spawn_impact_fx(hit_pos, payload.impact_fx)
	if payload.impact_sound != "":
		AudioManager.play_sfx(payload.impact_sound, 0.025, -7.0, hit_pos)

	if target is Enemy:
		if payload.status_slow_ticks > 0:
			target.apply_slowdown(payload.status_slow_ratio, payload.status_slow_ticks)
		if payload.status_shock_duration_ticks > 0:
			target.apply_shock(payload.status_shock_duration_ticks)
		if payload.status_poison_ticks > 0:
			target.apply_poison(payload.status_poison_dpt, payload.status_poison_ticks)

func _apply_aoe_damage(pos: Vector2, payload: ProjectilePayload, active_enemies: Array[Enemy], active_resource_blobs: Array[ResourceBlob]) -> void:
	var blast_radius: float = HexMath.tiles_to_pixel_dist(payload.aoe_radius_tiles)
	for e in active_enemies:
		if is_instance_valid(e) and not e.is_queued_for_deletion():
			if e.global_position.distance_to(pos) <= blast_radius:
				e.take_damage(payload.aoe_damage)
				if payload.status_slow_ticks > 0:
					e.apply_slowdown(payload.status_slow_ratio, payload.status_slow_ticks)
				if payload.status_shock_duration_ticks > 0:
					e.apply_shock(payload.status_shock_duration_ticks)

	for b in active_resource_blobs:
		if is_instance_valid(b) and not b.is_queued_for_deletion():
			if b.global_position.distance_to(pos) <= blast_radius:
				b.take_damage(payload.aoe_damage)

func _resolve_chain_lightning(origin_pos: Vector2, dmg: int, max_chains: int, payload: ProjectilePayload, active_enemies: Array[Enemy]) -> void:
	var cur_pos = origin_pos
	var hit_ids: Dictionary = {}
	var chains_left = max_chains

	while chains_left > 0:
		var best_tgt: Enemy = null
		var best_d = payload.chain_range_px
		for e in active_enemies:
			if is_instance_valid(e) and not e.is_queued_for_deletion() and not hit_ids.has(e.get_instance_id()):
				var d = e.global_position.distance_to(cur_pos)
				if d < best_d:
					best_d = d
					best_tgt = e

		if best_tgt:
			hit_ids[best_tgt.get_instance_id()] = true
			AudioManager.play_sfx("tesla_chain", 0.025, -9.0, best_tgt.global_position)
			best_tgt.take_damage(dmg)
			if payload.status_shock_duration_ticks > 0:
				best_tgt.apply_shock(payload.status_shock_duration_ticks)

			# Procedural jagged glowing lightning arc
			_spawn_procedural_lightning_arc(cur_pos, best_tgt.global_position)

			cur_pos = best_tgt.global_position
			chains_left -= 1
		else:
			break

func _resolve_ground_hazard_tick(p: SimProjectile, active_enemies: Array[Enemy]) -> void:
	if p.payload.ground_hazard_type == "caltrop_spike":
		# Caltrop trap detonates when an enemy walks over it
		var trigger_radius: float = 14.0
		for e in active_enemies:
			if is_instance_valid(e) and not e.is_queued_for_deletion():
				if e.global_position.distance_to(p.target_pos) <= trigger_radius:
					_apply_hit_to_target(e, p.payload, p.target_pos)
					AudioManager.play_sfx("flak_trigger", 0.025, -4.0, p.target_pos)
					p.pierce_remaining = 0
					p.ground_hazard_ticks = 0
					if is_instance_valid(p.visual_node):
						p.visual_node.queue_free()
						p.visual_node = null
					return
		return

	if p.payload.ground_hazard_type == "crater_scorch":
		var hazard_radius: float = HexMath.tiles_to_pixel_dist(0.65)
		for e in active_enemies:
			if is_instance_valid(e) and not e.is_queued_for_deletion():
				if e.global_position.distance_to(p.target_pos) <= hazard_radius:
					e.take_damage(maxi(1, int(round(float(p.payload.direct_damage) * 0.20))))

# ==============================================================================
# PROCEDURAL GRAPHICS & IMPACT VISUALS
# ==============================================================================

## Procedural multi-segment jagged lightning arc with glowing core
func _spawn_procedural_lightning_arc(from_pos: Vector2, to_pos: Vector2) -> void:
	var dist = from_pos.distance_to(to_pos)
	var segments = maxi(3, int(round(dist / 9.0)))
	var dir = (to_pos - from_pos).normalized()
	var normal = Vector2(-dir.y, dir.x)

	var points: Array[Vector2] = [from_pos]
	for i in range(1, segments):
		var t = float(i) / float(segments)
		var base_p = from_pos.lerp(to_pos, t)
		var displace = randf_range(-6.0, 6.0)
		points.append(base_p + normal * displace)
	points.append(to_pos)

	# 1. Outer electric violet/cyan halo glow
	var outer = Line2D.new()
	outer.width = 3.6
	outer.default_color = Color(0.7, 0.4, 2.5, 0.85)
	for pt in points:
		outer.add_point(pt)
	outer.z_index = 48
	effects_node.add_child(outer)

	# 2. Inner pure white high-voltage core
	var core = Line2D.new()
	core.width = 1.4
	core.default_color = Color(1.0, 1.0, 1.0, 1.0)
	for pt in points:
		core.add_point(pt)
	core.z_index = 49
	effects_node.add_child(core)

	var tw = create_tween()
	tw.tween_property(core, "modulate:a", 0.0, 0.12)
	tw.parallel().tween_property(outer, "modulate:a", 0.0, 0.16)
	tw.tween_callback(func():
		if is_instance_valid(core): core.queue_free()
		if is_instance_valid(outer): outer.queue_free()
	)

## Impact effects: bullet sparks, prism flash rings, explosions, electric bursts
func _spawn_impact_fx(pos: Vector2, fx_type: ProjectilePayload.ImpactFxType) -> void:
	match fx_type:
		ProjectilePayload.ImpactFxType.LASER_PRISM_HIT:
			# Prismatic flash ring expanding and fading rapidly
			var ring = Line2D.new()
			ring.width = 1.8
			ring.default_color = Color(0.4, 2.2, 2.8, 1.0)
			var num_pts = 12
			for i in range(num_pts + 1):
				var a = float(i) * TAU / float(num_pts)
				ring.add_point(pos + Vector2(cos(a), sin(a)) * 4.0)
			ring.z_index = 46
			effects_node.add_child(ring)

			var tw = create_tween().bind_node(ring)
			tw.tween_property(ring, "scale", Vector2(2.4, 2.4), 0.12).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_OUT)
			tw.parallel().tween_property(ring, "modulate:a", 0.0, 0.12)
			tw.tween_callback(ring.queue_free)

		ProjectilePayload.ImpactFxType.BULLET_SPARK:
			# Quick kinetic impact flash
			var spark = Sprite2D.new()
			spark.texture = TEX_BULLET
			spark.position = pos
			spark.scale = Vector2(0.7, 0.7)
			spark.modulate = Color(2.5, 2.0, 0.8, 1.0)
			spark.z_index = 45
			effects_node.add_child(spark)

			var tw = create_tween().bind_node(spark)
			tw.tween_property(spark, "scale", Vector2(1.5, 1.5), 0.08)
			tw.parallel().tween_property(spark, "modulate:a", 0.0, 0.08)
			tw.tween_callback(spark.queue_free)

		ProjectilePayload.ImpactFxType.ELECTRIC_BURST:
			# Multi-forked micro spark burst
			for k in range(3):
				var spark_dir = Vector2(randf_range(-1.0, 1.0), randf_range(-1.0, 1.0)).normalized()
				var zap = Line2D.new()
				zap.width = 1.6
				zap.default_color = Color(0.8, 0.5, 2.5, 1.0)
				zap.add_point(pos)
				zap.add_point(pos + spark_dir * randf_range(6.0, 14.0))
				zap.z_index = 47
				effects_node.add_child(zap)
				var tw = create_tween().bind_node(zap)
				tw.tween_property(zap, "modulate:a", 0.0, 0.10)
				tw.tween_callback(zap.queue_free)

		ProjectilePayload.ImpactFxType.EXPLOSION:
			_spawn_explosion(pos, 1.40)

		_:
			pass

func _spawn_ballistic_bullet(origin: Vector2, target: Vector2, payload: ProjectilePayload) -> void:
	var bullet = Sprite2D.new()
	bullet.texture = TEX_BULLET
	bullet.position = origin
	var flight_dir = (target - origin).normalized()
	bullet.rotation = flight_dir.angle() + PI / 2.0
	bullet.z_as_relative = false
	bullet.z_index = 42
	bullet.modulate = payload.projectile_modulate
	bullet.scale = payload.projectile_scale
	effects_node.add_child(bullet)

	var duration = float(payload.flight_ticks) * GameBalance.TICK_DELTA
	if time_scale > 0.0:
		duration /= time_scale

	var tween = create_tween().bind_node(bullet)
	tween.tween_property(bullet, "position", target, duration).set_trans(Tween.TRANS_LINEAR)
	tween.tween_callback(func():
		if is_instance_valid(bullet):
			bullet.queue_free()
	)

func _spawn_piercing_lance(origin: Vector2, target: Vector2, payload: ProjectilePayload, attr: DefenseAttributes = null) -> void:
	var lance = Sprite2D.new()
	lance.texture = TEX_LASER
	lance.position = origin
	var flight_dir = (target - origin).normalized()
	if flight_dir.length_squared() < 0.001:
		flight_dir = Vector2.UP
	lance.rotation = flight_dir.angle() + PI / 2.0
	lance.z_as_relative = false
	lance.z_index = 44
	lance.modulate = payload.projectile_modulate
	lance.scale = payload.projectile_scale

	var pierce_distance = HexMath.tiles_to_pixel_dist(attr.range_tiles + 1.2 if attr != null else 4.0)
	var end_pt = origin + flight_dir * pierce_distance
	effects_node.add_child(lance)

	var duration = float(maxi(2, payload.flight_ticks)) * GameBalance.TICK_DELTA
	if time_scale > 0.0:
		duration /= time_scale

	var tween = create_tween().bind_node(lance)
	tween.tween_property(lance, "position", end_pt, duration).set_trans(Tween.TRANS_LINEAR)
	tween.tween_callback(func():
		if is_instance_valid(lance):
			lance.queue_free()
	)

func _spawn_parabolic_shell(origin: Vector2, target: Vector2, payload: ProjectilePayload) -> void:
	var shadow = Sprite2D.new()
	shadow.texture = TEX_SHADOW
	shadow.position = origin
	shadow.z_as_relative = false
	shadow.z_index = 21
	effects_node.add_child(shadow)

	var shell = Sprite2D.new()
	shell.texture = TEX_SHELL
	shell.position = origin
	var flight_dir = (target - origin).normalized()
	shell.rotation = flight_dir.angle() + PI / 2.0
	shell.z_as_relative = false
	shell.z_index = 50
	shell.modulate = payload.projectile_modulate
	effects_node.add_child(shell)

	var duration = float(payload.flight_ticks) * GameBalance.TICK_DELTA
	if time_scale > 0.0:
		duration /= time_scale

	var peak_elevation = payload.arc_elevation

	var tween_shadow = create_tween().bind_node(shadow)
	tween_shadow.tween_property(shadow, "position", target, duration).set_trans(Tween.TRANS_LINEAR)

	var tween_shell = create_tween().bind_node(shell)
	tween_shell.tween_method(func(progress: float):
		if not is_instance_valid(shell):
			return
		var linear_pos = origin.lerp(target, progress)
		var arc_offset = 4.0 * peak_elevation * progress * (1.0 - progress)
		shell.position = Vector2(linear_pos.x, linear_pos.y - arc_offset)

		var flight_dx = target.x - origin.x
		var flight_dy = (target.y - origin.y) - 4.0 * peak_elevation * (1.0 - 2.0 * progress)
		shell.rotation = atan2(flight_dy, flight_dx) + PI / 2.0
	, 0.0, 1.0, duration).set_trans(Tween.TRANS_LINEAR)

	tween_shell.tween_callback(func():
		if is_instance_valid(shell): shell.queue_free()
		if is_instance_valid(shadow): shadow.queue_free()
	)

func _spawn_electric_bolt(origin: Vector2, target: Vector2, payload: ProjectilePayload) -> void:
	# Also spawn procedural lightning between origin and target for the main shot
	_spawn_procedural_lightning_arc(origin, target)

	var arc = Sprite2D.new()
	arc.texture = TEX_TESLA
	arc.position = origin
	var flight_dir = (target - origin).normalized()
	arc.rotation = flight_dir.angle() + PI / 2.0
	arc.z_as_relative = false
	arc.z_index = 46
	arc.modulate = payload.projectile_modulate
	effects_node.add_child(arc)

	var duration = float(maxi(1, payload.flight_ticks)) * GameBalance.TICK_DELTA
	if time_scale > 0.0:
		duration /= time_scale

	var tween = create_tween().bind_node(arc)
	tween.tween_property(arc, "position", target, duration).set_trans(Tween.TRANS_LINEAR)
	tween.tween_callback(func():
		if is_instance_valid(arc):
			arc.queue_free()
	)

func _spawn_scatter_pellet(origin: Vector2, target: Vector2, payload: ProjectilePayload) -> Node2D:
	var pellet = Sprite2D.new()
	pellet.texture = TEX_FLAK
	pellet.position = origin
	var flight_dir = (target - origin).normalized()
	pellet.rotation = flight_dir.angle() + PI / 2.0
	pellet.z_as_relative = false
	pellet.z_index = 44
	pellet.modulate = payload.projectile_modulate
	effects_node.add_child(pellet)

	var duration = float(maxi(1, payload.flight_ticks)) * GameBalance.TICK_DELTA
	if time_scale > 0.0:
		duration /= time_scale

	var tween = create_tween().bind_node(pellet)
	tween.tween_property(pellet, "position", target, duration).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_OUT)
	tween.tween_property(pellet, "rotation", randf_range(0.0, TAU), 0.05)
	return pellet

func _spawn_explosion(impact_pos: Vector2, radius_tiles: float = 1.40) -> void:
	var exp_spr = AnimatedSprite2D.new()
	exp_spr.sprite_frames = SF_EXPLOSION
	exp_spr.animation = "default"
	exp_spr.position = impact_pos
	var target_radius_px = HexMath.tiles_to_pixel_dist(radius_tiles)
	var exp_scale = maxf(0.8, (target_radius_px * 2.0) / 32.0)
	exp_spr.scale = Vector2(exp_scale, exp_scale)
	exp_spr.z_as_relative = false
	exp_spr.z_index = 45
	effects_node.add_child(exp_spr)
	exp_spr.play()
	exp_spr.animation_finished.connect(exp_spr.queue_free)

func spawn_enemy_death_fx(enemy: Enemy) -> void:
	var e_pos = enemy.global_position
	match enemy.slime_type:
		"slime_acid":
			AudioManager.play_sfx("slime_pop_acid", 0.08, 0.0, e_pos)
		"slime_magma":
			AudioManager.play_sfx("slime_pop_magma", 0.08, 0.0, e_pos)
		"slime_void":
			AudioManager.play_sfx("slime_pop_void", 0.08, 0.0, e_pos)
		_:
			AudioManager.play_sfx("slime_pop_acid", 0.08, 0.0, e_pos)

	var pop_sf = SF_POPS.get(enemy.slime_type, SF_POPS["slime_pop"])
	var pop = AnimatedSprite2D.new()
	pop.sprite_frames = pop_sf
	pop.animation = "default"
	pop.position = enemy.position
	pop.rotation_degrees = randf_range(0.0, 360.0)
	effects_node.add_child(pop)
	pop.play()
	pop.animation_finished.connect(pop.queue_free)

func _dist_point_to_segment(p: Vector2, a: Vector2, b: Vector2) -> float:
	var ab = b - a
	var ab_len_sq = ab.length_squared()
	if ab_len_sq == 0.0:
		return p.distance_to(a)
	var t = clampf((p - a).dot(ab) / ab_len_sq, 0.0, 1.0)
	var proj = a + ab * t
	return p.distance_to(proj)
