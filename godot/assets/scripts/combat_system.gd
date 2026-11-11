class_name CombatSystem
extends Node2D

## CombatSystem:
## Manages all in-flight projectiles, damage resolution, piercing energy lances,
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
	var visual_node: Node2D = null # Persistent in-world sprite for ground traps (e.g. Flak spikes)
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
			# Check pierce hits in transit for piercing projectiles (Laser or Rail Needle)
			if p.pierce_remaining > 1 and p.ticks_remaining > 0:
				_resolve_pierce_sweep(p, active_enemies, active_resource_blobs)

			if p.ticks_remaining <= 0:
				_resolve_projectile_impact(p, active_enemies, active_resource_blobs)
				if p.ground_hazard_ticks > 0 and (p.pierce_remaining > 0 or p.def_type == Defense.Type.ARTILLERY or p.def_type == Defense.Type.FLAK):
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

			_spawn_pylon_laser(origin, target, flight_ticks, effective_attr)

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

		Defense.Type.TESLA:
			AudioManager.play_sfx("core_hit", 0.06, 1.5, origin)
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

			_spawn_tesla_arc(origin, target, flight_ticks, effective_attr)

		Defense.Type.FLAK:
			AudioManager.play_sfx("turret_fire", 0.09, -2.0, origin)
			var sim_p = SimProjectile.new()
			sim_p.def_type = def_type
			sim_p.ticks_remaining = flight_ticks
			sim_p.origin_pos = origin
			# Add scatter spread to target pos
			var spread = Vector2(randf_range(-10.0, 10.0), randf_range(-10.0, 10.0))
			sim_p.target_pos = target + spread
			sim_p.target_ref = target_ref
			sim_p.damage = dmg
			sim_p.attr = effective_attr
			sim_p.pierce_remaining = effective_attr.pierce_count
			sim_p.ground_hazard_ticks = effective_attr.lifetime_after_landing_ticks
			active_projectiles.append(sim_p)

			sim_p.visual_node = _spawn_flak_pellet(origin, target + spread, flight_ticks, effective_attr)

func _resolve_pierce_sweep(p: SimProjectile, active_enemies: Array[Enemy], active_resource_blobs: Array[ResourceBlob]) -> void:
	# Check for collisions along trajectory segment
	var sweep_radius = 14.0
	for e in active_enemies:
		if is_instance_valid(e) and not e.is_queued_for_deletion() and not p.already_hit.has(e.get_instance_id()):
			if _dist_point_to_segment(e.global_position, p.origin_pos, p.target_pos) <= sweep_radius:
				p.already_hit[e.get_instance_id()] = true
				_apply_damage_and_status(e, p.damage, p.attr)
				p.pierce_remaining -= 1
				if p.pierce_remaining <= 0:
					return

	for b in active_resource_blobs:
		if is_instance_valid(b) and not b.is_queued_for_deletion() and not p.already_hit.has(b.get_instance_id()):
			if _dist_point_to_segment(b.global_position, p.origin_pos, p.target_pos) <= sweep_radius:
				p.already_hit[b.get_instance_id()] = true
				b.take_damage(p.damage)
				p.pierce_remaining -= 1
				if p.pierce_remaining <= 0:
					return

func _resolve_projectile_impact(p: SimProjectile, active_enemies: Array[Enemy], active_resource_blobs: Array[ResourceBlob]) -> void:
	match p.def_type:
		Defense.Type.TURRET:
			var hit_any = false
			if is_instance_valid(p.target_ref) and not p.target_ref.is_queued_for_deletion():
				if not p.already_hit.has(p.target_ref.get_instance_id()):
					p.already_hit[p.target_ref.get_instance_id()] = true
					_apply_damage_and_status(p.target_ref, p.damage, p.attr)
					p.pierce_remaining -= 1
					hit_any = true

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

			if not hit_any and p.pierce_remaining > 0:
				for b in active_resource_blobs:
					if is_instance_valid(b) and not b.is_queued_for_deletion() and not p.already_hit.has(b.get_instance_id()):
						if b.global_position.distance_to(p.target_pos) < 16.0:
							p.already_hit[b.get_instance_id()] = true
							b.take_damage(p.damage)
							p.pierce_remaining -= 1
							break

			if p.attr != null and p.attr.aoe_radius_tiles > 0.0:
				_spawn_explosion(p.target_pos, p.attr.aoe_radius_tiles)
				_apply_aoe_damage(p.target_pos, p.attr, active_enemies, active_resource_blobs)

		Defense.Type.PYLON:
			_resolve_pierce_sweep(p, active_enemies, active_resource_blobs)
			if p.attr != null and p.attr.chain_count > 0:
				_resolve_chain_lightning(p.target_pos, p.damage, p.attr.chain_count, active_enemies)

		Defense.Type.ARTILLERY:
			_spawn_explosion(p.target_pos, p.attr.aoe_radius_tiles if p.attr else 1.40)
			AudioManager.play_sfx("artillery_impact", 0.08, 0.0, p.target_pos)
			_apply_aoe_damage(p.target_pos, p.attr, active_enemies, active_resource_blobs)

		Defense.Type.TESLA:
			if is_instance_valid(p.target_ref) and not p.target_ref.is_queued_for_deletion():
				_apply_damage_and_status(p.target_ref, p.damage, p.attr)
			var chains = p.attr.chain_count if p.attr else 3
			_resolve_chain_lightning(p.target_pos, p.damage, chains, active_enemies)

		Defense.Type.FLAK:
			var hit_direct = false
			for e in active_enemies:
				if is_instance_valid(e) and not e.is_queued_for_deletion():
					if e.global_position.distance_to(p.target_pos) < 14.0:
						_apply_damage_and_status(e, p.damage, p.attr)
						p.pierce_remaining = 0
						hit_direct = true
						break
			if not hit_direct:
				for b in active_resource_blobs:
					if is_instance_valid(b) and not b.is_queued_for_deletion():
						if b.global_position.distance_to(p.target_pos) < 16.0:
							b.take_damage(p.damage)
							p.pierce_remaining = 0
							hit_direct = true
							break

			# If it didn't hit directly, it lands on the path as a sharp caltrop / spike trap!
			if not hit_direct and p.pierce_remaining > 0:
				if is_instance_valid(p.visual_node):
					p.visual_node.z_index = 22 # ground layer
					# subtle embed tween
					var t = create_tween().bind_node(p.visual_node)
					t.tween_property(p.visual_node, "scale", Vector2(0.9, 0.9), 0.1)
			else:
				if is_instance_valid(p.visual_node):
					p.visual_node.queue_free()
					p.visual_node = null

			if p.attr != null and p.attr.aoe_radius_tiles > 0.0:
				_apply_aoe_damage(p.target_pos, p.attr, active_enemies, active_resource_blobs)

func _resolve_chain_lightning(origin_pos: Vector2, dmg: int, max_chains: int, active_enemies: Array[Enemy]) -> void:
	var cur_pos = origin_pos
	var hit_ids: Dictionary = {}
	var chains_left = max_chains

	while chains_left > 0:
		var best_tgt: Enemy = null
		var best_d = 45.0 # Max arc jump in pixels
		for e in active_enemies:
			if is_instance_valid(e) and not e.is_queued_for_deletion() and not hit_ids.has(e.get_instance_id()):
				var d = e.global_position.distance_to(cur_pos)
				if d < best_d:
					best_d = d
					best_tgt = e

		if best_tgt:
			hit_ids[best_tgt.get_instance_id()] = true
			best_tgt.take_damage(int(dmg * 0.5))

			# Draw cosmetic lightning line
			var zap = Line2D.new()
			zap.width = 2.0
			zap.default_color = Color(0.4, 0.9, 1.0, 0.9)
			zap.add_point(cur_pos)
			zap.add_point(best_tgt.global_position)
			effects_node.add_child(zap)
			var tw = create_tween()
			tw.tween_property(zap, "modulate:a", 0.0, 0.15)
			tw.tween_callback(zap.queue_free)

			cur_pos = best_tgt.global_position
			chains_left -= 1
		else:
			break

func _apply_aoe_damage(pos: Vector2, attr: DefenseAttributes, active_enemies: Array[Enemy], active_resource_blobs: Array[ResourceBlob]) -> void:
	if attr == null:
		return
	var blast_radius: float = HexMath.tiles_to_pixel_dist(attr.aoe_radius_tiles)
	for e in active_enemies:
		if is_instance_valid(e) and not e.is_queued_for_deletion():
			if e.global_position.distance_to(pos) <= blast_radius:
				_apply_damage_and_status(e, attr.aoe_damage, attr)
	for b in active_resource_blobs:
		if is_instance_valid(b) and not b.is_queued_for_deletion():
			if b.global_position.distance_to(pos) <= blast_radius:
				b.take_damage(attr.aoe_damage)

func _resolve_ground_hazard_tick(p: SimProjectile, active_enemies: Array[Enemy]) -> void:
	if p.def_type == Defense.Type.FLAK:
		# Flak Caltrop / Spike Trap: Triggers when an enemy steps within radius
		var trigger_radius: float = 14.0
		for e in active_enemies:
			if is_instance_valid(e) and not e.is_queued_for_deletion():
				if e.global_position.distance_to(p.target_pos) <= trigger_radius:
					_apply_damage_and_status(e, p.damage, p.attr)
					# Play crunch/shred sound effect and pop the spike
					AudioManager.play_sfx("slime_pop_acid", 0.06, 4.0, p.target_pos)
					p.pierce_remaining = 0
					p.ground_hazard_ticks = 0
					if is_instance_valid(p.visual_node):
						p.visual_node.queue_free()
						p.visual_node = null
					return
		return

	# Artillery Crater Burn Hazard
	var hazard_radius: float = HexMath.tiles_to_pixel_dist(0.65)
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

	if attr != null:
		if attr.pierce_count >= 3:
			bullet.modulate = Color(1.8, 0.6, 2.5, 1.0) # Rail violet
			bullet.scale = Vector2(0.8, 2.0)
		elif attr.aoe_radius_tiles > 0.0:
			bullet.modulate = Color(2.5, 1.2, 0.4, 1.0) # Flak orange
		elif attr.merge_level >= 2:
			bullet.modulate = Color(2.0, 1.6, 0.5, 1.0)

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

func _spawn_pylon_laser(origin: Vector2, target: Vector2, flight_ticks: int, attr: DefenseAttributes = null) -> void:
	# Visual tangible piercing laser lance bolt
	var lance = Sprite2D.new()
	lance.texture = TEX_LASER
	lance.position = origin
	var flight_dir = (target - origin).normalized()
	if flight_dir.length_squared() < 0.001:
		flight_dir = Vector2.UP
	lance.rotation = flight_dir.angle() + PI / 2.0
	lance.z_as_relative = false
	lance.z_index = 44

	# Extend destination beyond target to represent high-velocity piercing lance
	var pierce_distance = HexMath.tiles_to_pixel_dist(attr.range_tiles + 1.2 if attr != null else 4.0)
	var end_pt = origin + flight_dir * pierce_distance

	if attr != null:
		if attr.slowdown_percent > 0.0:
			lance.modulate = Color(0.4, 1.8, 2.5, 1.0) # Glacial cyan
		elif attr.chain_count > 0:
			lance.modulate = Color(1.8, 0.7, 2.5, 1.0) # Tesla violet
		elif attr.merge_level >= 2:
			lance.modulate = Color(0.8, 1.4, 2.5, 1.0)

	effects_node.add_child(lance)

	var duration = float(maxi(2, flight_ticks)) * GameBalance.TICK_DELTA
	if time_scale > 0.0:
		duration /= time_scale

	var tween = create_tween().bind_node(lance)
	tween.tween_property(lance, "position", end_pt, duration).set_trans(Tween.TRANS_LINEAR)
	tween.tween_callback(func():
		if is_instance_valid(lance):
			lance.queue_free()
	)

func _spawn_artillery_shell(origin: Vector2, target: Vector2, flight_ticks: int, attr: DefenseAttributes = null) -> void:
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

	if attr != null:
		if attr.slowdown_percent > 0.0:
			shell.modulate = Color(0.4, 1.5, 2.2, 1.0) # Ion plasma
		elif attr.burst_count >= 3:
			shell.modulate = Color(1.8, 1.4, 0.4, 1.0) # Rocket yellow
		elif attr.merge_level >= 2:
			shell.modulate = Color(2.2, 0.8, 0.3, 1.0)

	effects_node.add_child(shell)

	var duration = float(flight_ticks) * GameBalance.TICK_DELTA
	if time_scale > 0.0:
		duration /= time_scale

	var peak_elevation = attr.arc_elevation if attr != null else 30.0

	# Shadow stays flat on the ground plane (linear interpolation from origin to target)
	var tween_shadow = create_tween().bind_node(shadow)
	tween_shadow.tween_property(shadow, "position", target, duration).set_trans(Tween.TRANS_LINEAR)

	# Shell moves along a true parabolic vertical trajectory:
	# p(t) = lerp(origin, target, t) - Vector2(0, 4 * peak_elevation * t * (1 - t))
	var tween_shell = create_tween().bind_node(shell)
	tween_shell.tween_method(func(progress: float):
		if not is_instance_valid(shell):
			return
		var linear_pos = origin.lerp(target, progress)
		var arc_offset = 4.0 * peak_elevation * progress * (1.0 - progress)
		shell.position = Vector2(linear_pos.x, linear_pos.y - arc_offset)

		# Tangent direction of motion for realistic in-flight shell orientation
		var flight_dx = target.x - origin.x
		var flight_dy = (target.y - origin.y) - 4.0 * peak_elevation * (1.0 - 2.0 * progress)
		shell.rotation = atan2(flight_dy, flight_dx) + PI / 2.0
	, 0.0, 1.0, duration).set_trans(Tween.TRANS_LINEAR)

	tween_shell.tween_callback(func():
		if is_instance_valid(shell):
			shell.queue_free()
		if is_instance_valid(shadow):
			shadow.queue_free()
	)

func _spawn_tesla_arc(origin: Vector2, target: Vector2, flight_ticks: int, _attr: DefenseAttributes = null) -> void:
	var arc = Sprite2D.new()
	arc.texture = TEX_TESLA
	arc.position = origin
	var flight_dir = (target - origin).normalized()
	arc.rotation = flight_dir.angle() + PI / 2.0
	arc.z_as_relative = false
	arc.z_index = 46
	effects_node.add_child(arc)

	var duration = float(maxi(1, flight_ticks)) * GameBalance.TICK_DELTA
	if time_scale > 0.0:
		duration /= time_scale

	var tween = create_tween().bind_node(arc)
	tween.tween_property(arc, "position", target, duration).set_trans(Tween.TRANS_LINEAR)
	tween.tween_callback(func():
		if is_instance_valid(arc):
			arc.queue_free()
	)

func _spawn_flak_pellet(origin: Vector2, target: Vector2, flight_ticks: int, _attr: DefenseAttributes = null) -> Node2D:
	var pellet = Sprite2D.new()
	pellet.texture = TEX_FLAK
	pellet.position = origin
	var flight_dir = (target - origin).normalized()
	pellet.rotation = flight_dir.angle() + PI / 2.0
	pellet.z_as_relative = false
	pellet.z_index = 44
	effects_node.add_child(pellet)

	var duration = float(maxi(1, flight_ticks)) * GameBalance.TICK_DELTA
	if time_scale > 0.0:
		duration /= time_scale

	var tween = create_tween().bind_node(pellet)
	tween.tween_property(pellet, "position", target, duration).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_OUT)
	# Rotate randomly on landing to look like embedded shrapnel caltrops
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
