class_name CombatSystem
extends Node2D

## CombatSystem:
## Manages all in-flight projectiles, damage resolution, piercing laser beams,
## splash AoE detonations, and cosmetic projectile rendering.

class SimProjectile extends RefCounted:
	var def_type: int
	var ticks_remaining: int
	var origin_pos: Vector2
	var target_pos: Vector2
	var target_ref: Node2D
	var damage: int
	var attr: DefenseAttributes
	var pierce_remaining: int = 1
	var ground_hazard_ticks: int = 0
	var already_hit: Dictionary = {} # Entity instance_id -> bool to prevent double-hitting with pierce

const SF_POPS: Dictionary = {
	"slime_acid": preload("res://assets/animations/slime_acid_pop.tres"),
	"slime_magma": preload("res://assets/animations/slime_magma_pop.tres"),
	"slime_void": preload("res://assets/animations/slime_void_pop.tres"),
	"slime_pop": preload("res://assets/animations/slime_pop.tres"),
}
const SF_EXPLOSION: SpriteFrames = preload("res://assets/animations/explosion.tres")
const TEX_BULLET: Texture2D = preload("res://assets/sprites/projectile_bullet/sheet.png")
const TEX_SHELL: Texture2D = preload("res://assets/sprites/projectile_shell/sheet.png")
const TEX_SHADOW: Texture2D = preload("res://assets/sprites/shadow_ellipse/sheet.png")

var effects_node: Node2D
var active_projectiles: Array[SimProjectile] = []
var time_scale: float = 1.0

func setup(p_effects_node: Node2D) -> void:
	effects_node = p_effects_node

func clear() -> void:
	active_projectiles.clear()

func advance_tick(active_enemies: Array[Enemy], active_resource_blobs: Array[ResourceBlob]) -> void:
	var remaining: Array[SimProjectile] = []
	for p in active_projectiles:
		if p.ticks_remaining > 0:
			p.ticks_remaining -= 1
			if p.ticks_remaining <= 0:
				_resolve_projectile_impact(p, active_enemies, active_resource_blobs)
				# Check if projectile transitions into a lingering ground hazard
				if p.ground_hazard_ticks > 0 and (p.pierce_remaining > 0 or p.def_type == Defense.Type.ARTILLERY):
					remaining.append(p)
			else:
				remaining.append(p)
		elif p.ground_hazard_ticks > 0:
			# Processing lingering ground hazard / spikes
			p.ground_hazard_ticks -= 1
			_resolve_ground_hazard_tick(p, active_enemies)
			if p.ground_hazard_ticks > 0 and p.pierce_remaining > 0:
				remaining.append(p)
	active_projectiles = remaining

func on_defense_projectile_fired(origin: Vector2, target: Vector2, def_type: int, dmg: int, target_ref: Node2D, active_enemies: Array[Enemy], active_resource_blobs: Array[ResourceBlob], attr: DefenseAttributes = null) -> void:
	var effective_attr: DefenseAttributes = attr
	if effective_attr == null:
		effective_attr = DefenseAttributes.create_default(def_type)

	var flight_ticks = effective_attr.projectile_ticks

	match def_type:
		Defense.Type.TURRET:
			AudioManager.play_sfx("turret_fire", 0.08, 0.0, origin)
			var sim_p = SimProjectile.new()
			sim_p.def_type = def_type
			sim_p.ticks_remaining = flight_ticks
			sim_p.origin_pos = origin
			sim_p.target_pos = target
			sim_p.target_ref = target_ref
			sim_p.damage = dmg
			sim_p.attr = effective_attr
			sim_p.pierce_remaining = effective_attr.pierce_count
			sim_p.ground_hazard_ticks = effective_attr.lifetime_after_landing_ticks
			active_projectiles.append(sim_p)

			_spawn_turret_bullet(origin, target, flight_ticks, effective_attr)

		Defense.Type.PYLON:
			AudioManager.play_sfx("pylon_beam", 0.05, 0.0, origin)
			_spawn_pylon_laser(origin, target, dmg, active_enemies, active_resource_blobs, effective_attr)

		Defense.Type.ARTILLERY:
			AudioManager.play_sfx("artillery_launch", 0.06, 0.0, origin)
			var sim_p = SimProjectile.new()
			sim_p.def_type = def_type
			sim_p.ticks_remaining = flight_ticks
			sim_p.origin_pos = origin
			sim_p.target_pos = target
			sim_p.target_ref = target_ref
			sim_p.damage = dmg
			sim_p.attr = effective_attr
			sim_p.pierce_remaining = effective_attr.pierce_count
			sim_p.ground_hazard_ticks = effective_attr.lifetime_after_landing_ticks
			active_projectiles.append(sim_p)

			_spawn_artillery_shell(origin, target, flight_ticks, effective_attr)

func _resolve_projectile_impact(p: SimProjectile, active_enemies: Array[Enemy], active_resource_blobs: Array[ResourceBlob]) -> void:
	match p.def_type:
		Defense.Type.TURRET:
			# Piercing kinetic or single-target hit
			var hit_any = false
			# 1. Check primary locked target
			if is_instance_valid(p.target_ref) and not p.target_ref.is_queued_for_deletion():
				if not p.already_hit.has(p.target_ref.get_instance_id()):
					p.already_hit[p.target_ref.get_instance_id()] = true
					_apply_damage_and_status(p.target_ref, p.damage, p.attr)
					p.pierce_remaining -= 1
					hit_any = true

			# 2. Check enemies near impact point
			if p.pierce_remaining > 0:
				for e in active_enemies:
					if is_instance_valid(e) and not e.is_queued_for_deletion() and not p.already_hit.has(e.get_instance_id()):
						if e.global_position.distance_to(p.target_pos) < 14.0:
							p.already_hit[e.get_instance_id()] = true
							_apply_damage_and_status(e, p.damage, p.attr)
							p.pierce_remaining -= 1
							hit_any = true
							if p.pierce_remaining <= 0:
								break

			# 3. Check resource blobs if no enemy hit
			if not hit_any and p.pierce_remaining > 0:
				for b in active_resource_blobs:
					if is_instance_valid(b) and not b.is_queued_for_deletion() and not p.already_hit.has(b.get_instance_id()):
						if b.global_position.distance_to(p.target_pos) < 16.0:
							p.already_hit[b.get_instance_id()] = true
							b.take_damage(p.damage)
							p.pierce_remaining -= 1
							break

			# AoE secondary explosion if merged with Artillery traits
			if p.attr and p.attr.aoe_radius_tiles > 0.0:
				_resolve_aoe_blast(p.target_pos, p.attr, active_enemies, active_resource_blobs)

		Defense.Type.ARTILLERY:
			AudioManager.play_sfx("artillery_impact", 0.08, 0.0, p.target_pos)

			var blast_radius_tiles: float = p.attr.aoe_radius_tiles if (p.attr and p.attr.aoe_radius_tiles > 0.0) else 1.40
			var blast_radius: float = HexMath.tiles_to_pixel_dist(blast_radius_tiles)
			var aoe_dmg = p.attr.aoe_damage if (p.attr and p.attr.aoe_damage > 0) else p.damage

			_spawn_explosion(p.target_pos, blast_radius_tiles)

			for e in active_enemies:
				if is_instance_valid(e) and not e.is_queued_for_deletion():
					var d = e.global_position.distance_to(p.target_pos)
					if d <= blast_radius:
						var factor = 1.0 - (d / blast_radius) * 0.4
						_apply_damage_and_status(e, int(aoe_dmg * factor), p.attr)

			for b in active_resource_blobs:
				if is_instance_valid(b) and not b.is_queued_for_deletion():
					var d = b.global_position.distance_to(p.target_pos)
					if d <= blast_radius:
						var factor = 1.0 - (d / blast_radius) * 0.4
						b.take_damage(int(aoe_dmg * factor))

func _resolve_aoe_blast(pos: Vector2, attr: DefenseAttributes, active_enemies: Array[Enemy], active_resource_blobs: Array[ResourceBlob]) -> void:
	_spawn_explosion(pos, attr.aoe_radius_tiles)
	var blast_radius = HexMath.tiles_to_pixel_dist(attr.aoe_radius_tiles)
	for e in active_enemies:
		if is_instance_valid(e) and not e.is_queued_for_deletion():
			var d = e.global_position.distance_to(pos)
			if d <= blast_radius:
				_apply_damage_and_status(e, attr.aoe_damage, attr)
	for b in active_resource_blobs:
		if is_instance_valid(b) and not b.is_queued_for_deletion():
			if b.global_position.distance_to(pos) <= blast_radius:
				b.take_damage(attr.aoe_damage)

func _resolve_ground_hazard_tick(p: SimProjectile, active_enemies: Array[Enemy]) -> void:
	var hazard_radius: float = HexMath.tiles_to_pixel_dist(0.55)
	for e in active_enemies:
		if is_instance_valid(e) and not e.is_queued_for_deletion():
			if e.global_position.distance_to(p.target_pos) <= hazard_radius:
				_apply_damage_and_status(e, maxi(1, int(round(float(p.damage) * 0.25))), p.attr)

func _apply_damage_and_status(target: Node2D, dmg: int, attr: DefenseAttributes) -> void:
	if not is_instance_valid(target) or target.is_queued_for_deletion():
		return
	if target.has_method("take_damage"):
		target.take_damage(dmg)
	if target is Enemy and attr != null:
		if attr.slowdown_percent > 0.0:
			target.apply_slowdown(attr.slowdown_percent, attr.slowdown_duration_ticks)
		if attr.poison_damage_per_tick > 0:
			target.apply_poison(attr.poison_damage_per_tick, attr.poison_duration_ticks)

func _spawn_turret_bullet(origin: Vector2, target: Vector2, flight_ticks: int, attr: DefenseAttributes = null) -> void:
	var bullet = Sprite2D.new()
	bullet.texture = TEX_BULLET
	bullet.position = origin
	var flight_dir = (target - origin).normalized()
	bullet.rotation = flight_dir.angle() + PI / 2.0
	bullet.z_as_relative = false
	bullet.z_index = 42

	# Dynamic projectile tint based on active attributes
	if attr != null:
		if attr.poison_damage_per_tick > 0:
			bullet.modulate = Color(0.3, 2.2, 0.4, 1.0) # Toxic emerald
		elif attr.slowdown_percent > 0.0:
			bullet.modulate = Color(0.4, 1.4, 2.5, 1.0) # Cryo cyan
		elif attr.pierce_count >= 2:
			bullet.modulate = Color(1.8, 0.6, 2.5, 1.0) # Rail violet
			bullet.scale = Vector2(0.8, 1.8) # Needle streak for piercing rail
		elif attr.merge_level > 1:
			bullet.modulate = Color(2.0, 1.5, 0.5, 1.0) # Overcharged amber kinetic

	effects_node.add_child(bullet)

	var duration = float(flight_ticks) * GameBalance.TICK_DELTA
	if time_scale > 0.0:
		duration /= time_scale

	var tween = create_tween().bind_node(bullet)
	tween.tween_property(bullet, "position", target, duration).set_trans(Tween.TRANS_LINEAR)
	tween.tween_callback(func():
		if is_instance_valid(bullet):
			bullet.queue_free()
	)

func _spawn_artillery_shell(origin: Vector2, target: Vector2, flight_ticks: int, attr: DefenseAttributes = null) -> void:
	var shadow = Sprite2D.new()
	shadow.texture = TEX_SHADOW
	shadow.position = origin
	shadow.z_as_relative = false
	shadow.z_index = 21 # Ground level shadow (above connectors, below defense structures)
	effects_node.add_child(shadow)

	var shell = Sprite2D.new()
	shell.texture = TEX_SHELL
	shell.position = origin
	var flight_dir = (target - origin).normalized()
	shell.rotation = flight_dir.angle() + PI / 2.0
	shell.z_as_relative = false
	shell.z_index = 50 # High in the air, flying above all defenses and enemies

	if attr != null:
		if attr.poison_damage_per_tick > 0:
			shell.modulate = Color(0.4, 2.0, 0.4, 1.0)
		elif attr.slowdown_percent > 0.0:
			shell.modulate = Color(0.5, 1.2, 2.2, 1.0)
		elif attr.merge_level > 1:
			shell.modulate = Color(2.0, 1.2, 0.6, 1.0)

	effects_node.add_child(shell)

	var flight_duration: float = float(flight_ticks) * GameBalance.TICK_DELTA
	if time_scale > 0.0:
		flight_duration /= time_scale
	var arc_elevation: float = attr.arc_elevation if (attr != null and attr.arc_elevation > 0.0) else GameBalance.get_defense_stat(Defense.Type.ARTILLERY, "arc_elevation", 30.0)

	var tween = create_tween().bind_node(shell)
	tween.tween_method(func(t: float):
		if not is_instance_valid(shell) or not is_instance_valid(shadow):
			return
		var ground_pos = origin.lerp(target, t)
		shadow.position = ground_pos

		var altitude_curve = sin(t * PI)
		var shadow_scale = (1.0 - altitude_curve * 0.3) * 0.7
		shadow.scale = Vector2(shadow_scale, shadow_scale)
		shadow.modulate.a = 0.65 - altitude_curve * 0.25

		shell.position = Vector2(ground_pos.x, ground_pos.y - altitude_curve * arc_elevation)
		var shell_scale = 0.75 + altitude_curve * 0.50
		shell.scale = Vector2(shell_scale, shell_scale)
	, 0.0, 1.0, flight_duration).set_trans(Tween.TRANS_LINEAR)

	tween.tween_callback(func():
		if is_instance_valid(shell):
			shell.queue_free()
		if is_instance_valid(shadow):
			shadow.queue_free()
	)

func _spawn_pylon_laser(origin: Vector2, target: Vector2, dmg: int, active_enemies: Array[Enemy], active_resource_blobs: Array[ResourceBlob], attr: DefenseAttributes = null) -> void:
	var dir = (target - origin).normalized()
	if dir.length_squared() < 0.001:
		dir = Vector2.UP
	var max_range: float = HexMath.tiles_to_pixel_dist(attr.range_tiles + 4.0 if attr != null else 6.5)
	var end_pt = origin + dir * max_range

	var taper_curve = Curve.new()
	taper_curve.add_point(Vector2(0.0, 1.0))
	taper_curve.add_point(Vector2(0.90, 1.0))
	taper_curve.add_point(Vector2(1.0, 0.0))

	var outer_color = Color(0.1, 0.75, 1.0, 0.9)
	if attr != null:
		if attr.poison_damage_per_tick > 0:
			outer_color = Color(0.2, 1.0, 0.4, 0.9)
		elif attr.merge_level > 1:
			outer_color = Color(0.8, 0.4, 1.2, 0.9) # Prismatic violet

	var outer_grad = Gradient.new()
	outer_grad.colors = PackedColorArray([outer_color, outer_color, Color(outer_color.r, outer_color.g, outer_color.b, 0.0)])
	outer_grad.offsets = PackedFloat32Array([0.0, 0.80, 1.0])

	var white_grad = Gradient.new()
	white_grad.colors = PackedColorArray([Color(1.0, 1.0, 1.0, 1.0), Color(1.0, 1.0, 1.0, 1.0), Color(1.0, 1.0, 1.0, 0.0)])
	white_grad.offsets = PackedFloat32Array([0.0, 0.80, 1.0])

	var beam_outer = Line2D.new()
	beam_outer.width = 4.5 + (float(attr.merge_level - 1) * 0.75 if attr != null else 0.0)
	beam_outer.width_curve = taper_curve
	beam_outer.gradient = outer_grad
	beam_outer.begin_cap_mode = Line2D.LINE_CAP_ROUND
	beam_outer.end_cap_mode = Line2D.LINE_CAP_ROUND
	beam_outer.z_as_relative = false
	beam_outer.z_index = 43
	beam_outer.add_point(origin)
	beam_outer.add_point(end_pt)
	effects_node.add_child(beam_outer)

	var beam_inner = Line2D.new()
	beam_inner.width = 1.6
	beam_inner.width_curve = taper_curve
	beam_inner.gradient = white_grad
	beam_inner.begin_cap_mode = Line2D.LINE_CAP_ROUND
	beam_inner.end_cap_mode = Line2D.LINE_CAP_ROUND
	beam_inner.z_as_relative = false
	beam_inner.z_index = 44
	beam_inner.add_point(origin)
	beam_inner.add_point(end_pt)
	effects_node.add_child(beam_inner)

	# Damage along beam segment with status effects
	var hit_radius: float = HexMath.tiles_to_pixel_dist(0.4)
	for e in active_enemies:
		if is_instance_valid(e) and not e.is_queued_for_deletion():
			if _dist_point_to_segment(e.global_position, origin, end_pt) <= hit_radius:
				_apply_damage_and_status(e, dmg, attr)
	for b in active_resource_blobs:
		if is_instance_valid(b) and not b.is_queued_for_deletion():
			if _dist_point_to_segment(b.global_position, origin, end_pt) <= hit_radius:
				b.take_damage(dmg)

	var tween = create_tween().set_parallel(true).bind_node(beam_outer)
	tween.tween_property(beam_outer, "modulate:a", 0.0, 0.22).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_OUT)
	tween.tween_property(beam_inner, "modulate:a", 0.0, 0.16).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_OUT)
	tween.chain().tween_callback(func():
		if is_instance_valid(beam_outer):
			beam_outer.queue_free()
		if is_instance_valid(beam_inner):
			beam_inner.queue_free()
	)

func _spawn_explosion(impact_pos: Vector2, radius_tiles: float = 1.40) -> void:
	var exp_spr = AnimatedSprite2D.new()
	exp_spr.sprite_frames = SF_EXPLOSION
	exp_spr.animation = "default"
	exp_spr.position = impact_pos

	# Base explosion sprite is 32x32px.
	# Scale proportionally so the visual radius closely matches the damage hitbox.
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
