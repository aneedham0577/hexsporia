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

## Projectile sprites fill most of a 256 frame — fit to a fraction of a hex, not the full tile.
const PROJ_BULLET_HEX: float = 0.35
const PROJ_SHELL_HEX: float = 0.45
const PROJ_PELLET_HEX: float = 0.35
const PROJ_SPIKE_HEX: float = 0.40

const SpatialIndex = preload("res://assets/scripts/spatial_index.gd")
var enemy_index = SpatialIndex.new()
var blob_index = SpatialIndex.new()
var spatial_queries_enabled := true
var _query_phase := false
var _projectile_buffer: Array[SimProjectile] = []
var _visual_pool: Dictionary = {}
var visual_nodes_created := 0
var visual_nodes_reused := 0
const VISUAL_POOL_LIMIT := 256

func _take_visual(kind: String) -> Node2D:
	var pool: Array = _visual_pool.get(kind, [])
	var node: Node2D
	if not pool.is_empty():
		node = pool.pop_back()
		visual_nodes_reused += 1
	else:
		match kind:
			"line":
				node = Line2D.new()
			"pop":
				node = AnimatedSprite2D.new()
			_:
				node = Sprite2D.new()
		node.set_meta("pool_kind", kind)
		visual_nodes_created += 1
	node.transform = Transform2D.IDENTITY
	node.modulate = Color.WHITE
	node.visible = true
	node.z_index = 0
	node.z_as_relative = true
	if node is Line2D:
		node.clear_points()
		node.begin_cap_mode = Line2D.LINE_CAP_NONE
		node.end_cap_mode = Line2D.LINE_CAP_NONE
	return node

func _recycle_visual(node: Node2D) -> void:
	if not is_instance_valid(node) or node.is_queued_for_deletion():
		return
	var kind: String = node.get_meta("pool_kind")
	if not _visual_pool.has(kind):
		_visual_pool[kind] = []
	if _visual_pool[kind].size() >= VISUAL_POOL_LIMIT:
		node.queue_free()
		return
	if node is AnimatedSprite2D:
		node.stop()
	node.get_parent().remove_child(node)
	_visual_pool[kind].append(node)

func _exit_tree() -> void:
	for pool in _visual_pool.values():
		for node in pool:
			if is_instance_valid(node):
				node.free()
	_visual_pool.clear()

const SPIKE_TRIGGER_RADIUS := 14.0
const ROUTE_CELL_SIZE := 64.0
var _route_segments: Array = []
var _route_segment_cells: Dictionary = {}

func set_route_graph(dag: HexDAG) -> void:
	_route_segments.clear()
	_route_segment_cells.clear()
	if dag == null:
		return
	for coord in dag.nodes:
		if dag.nodes[coord].type not in [HexDAG.NodeType.ROUTE, HexDAG.NodeType.SPAWNER, HexDAG.NodeType.CORE]:
			continue
		var start := HexMath.hex_to_pixel(coord)
		_add_route_segment(start, start)
		for target in dag.dag.get(coord, []):
			if dag.nodes.has(target) and dag.nodes[target].type in [HexDAG.NodeType.ROUTE, HexDAG.NodeType.SPAWNER, HexDAG.NodeType.CORE]:
				_add_route_segment(start, HexMath.hex_to_pixel(target))

func _add_route_segment(start: Vector2, end: Vector2) -> void:
	var index := _route_segments.size()
	_route_segments.append([start, end])
	var bounds := Rect2(start, Vector2.ZERO).expand(end)
	var first := Vector2i(floori(bounds.position.x / ROUTE_CELL_SIZE), floori(bounds.position.y / ROUTE_CELL_SIZE))
	var last := Vector2i(floori(bounds.end.x / ROUTE_CELL_SIZE), floori(bounds.end.y / ROUTE_CELL_SIZE))
	for y in range(first.y, last.y + 1):
		for x in range(first.x, last.x + 1):
			var key := Vector2i(x, y)
			if not _route_segment_cells.has(key):
				_route_segment_cells[key] = []
			_route_segment_cells[key].append(index)

func _snap_spike_to_route(pos: Vector2) -> Vector2:
	if _route_segments.is_empty():
		return pos # Standalone combat tests may not attach a board.
	var cell := Vector2i(floori(pos.x / ROUTE_CELL_SIZE), floori(pos.y / ROUTE_CELL_SIZE))
	var candidates: Dictionary = {}
	for y in range(cell.y - 1, cell.y + 2):
		for x in range(cell.x - 1, cell.x + 2):
			for index in _route_segment_cells.get(Vector2i(x, y), []):
				candidates[index] = true
	var best := pos
	var best_distance := INF
	# Stable segment order also resolves exact geometric ties deterministically.
	var ordered: Array = candidates.keys()
	ordered.sort()
	for index in ordered:
		var segment: Array = _route_segments[index]
		var point := Geometry2D.get_closest_point_to_segment(pos, segment[0], segment[1])
		var distance := point.distance_squared_to(pos)
		if distance < best_distance:
			best_distance = distance
			best = point
	if best_distance > ROUTE_CELL_SIZE * ROUTE_CELL_SIZE:
		for segment in _route_segments:
			var point := Geometry2D.get_closest_point_to_segment(pos, segment[0], segment[1])
			var distance := point.distance_squared_to(pos)
			if distance < best_distance:
				best_distance = distance
				best = point
	return best

var effects_node: Node2D
var active_projectiles: Array[SimProjectile] = []
var time_scale: float = 1.0
## Gameplay randomness must not share the global cosmetic RNG.
var combat_rng: RandomNumberGenerator = RandomNumberGenerator.new()

func setup(p_effects_node: Node2D) -> void:
	effects_node = p_effects_node

func clear() -> void:
	for p in active_projectiles:
		if is_instance_valid(p.visual_node):
			p.visual_node.queue_free()
	active_projectiles.clear()

## Remaining landed spike charges on each tile.
func get_spike_counts() -> Dictionary:
	var counts: Dictionary = {}
	for p in active_projectiles:
		if p.payload.ground_hazard_type == "caltrop_spike" and p.ground_hazard_ticks != 0 and p.ticks_remaining <= 0 and p.pierce_remaining > 0:
			var hx: Vector2i = HexMath.pixel_to_hex(p.target_pos)
			var stacks: int = int(counts.get(hx, 0)) + p.pierce_remaining
			counts[hx] = stacks
	return counts


## Wave end discards all spikes, including airborne pellets; ordinary shots may finish.
func clear_ground_hazards() -> void:
	var remaining: Array[SimProjectile] = []
	for p in active_projectiles:
		if p.payload.ground_hazard_type == "caltrop_spike":
			# Remove both airborne pellets and landed piles immediately, including
			# visuals whose render tween has not caught up with simulation time.
			p.ground_hazard_ticks = 0
			p.pierce_remaining = 0
			if is_instance_valid(p.visual_node):
				var flight_tween: Tween = p.visual_node.get_meta("flight_tween") if p.visual_node.has_meta("flight_tween") else null
				if flight_tween != null and flight_tween.is_valid():
					flight_tween.kill()
				p.visual_node.hide()
				p.visual_node.queue_free()
				p.visual_node = null
		elif p.ticks_remaining > 0:
			p.ground_hazard_ticks = 0
			remaining.append(p)
		elif is_instance_valid(p.visual_node):
			var tw = create_tween().bind_node(p.visual_node)
			tw.tween_property(p.visual_node, "modulate:a", 0.0, 0.25)
			tw.tween_callback(p.visual_node.queue_free)
	active_projectiles = remaining

func advance_tick(active_enemies: Array[Enemy], active_resource_blobs: Array[ResourceBlob]) -> void:
	if spatial_queries_enabled:
		enemy_index.rebuild(active_enemies)
		blob_index.rebuild_static(active_resource_blobs)
	_query_phase = spatial_queries_enabled
	_projectile_buffer.clear()
	var remaining := _projectile_buffer
	var initial_count := active_projectiles.size()
	# Impact-created hazards start on the next tick, rather than joining this iteration.
	for projectile_index in range(initial_count):
		var p := active_projectiles[projectile_index]
		if p.ticks_remaining > 0:
			p.ticks_remaining -= 1
			# Continuous pierce sweep for piercing beams / high-velocity needle shots
			if p.pierce_remaining > 1 and p.ticks_remaining > 0:
				_resolve_pierce_sweep(p, active_enemies, active_resource_blobs)

			if p.ticks_remaining <= 0:
				_resolve_projectile_impact(p, active_enemies, active_resource_blobs)
				if p.ground_hazard_ticks != 0 and p.pierce_remaining > 0:
					remaining.append(p)
			else:
				remaining.append(p)
		elif p.ground_hazard_ticks != 0:
			if p.ground_hazard_ticks > 0:
				p.ground_hazard_ticks -= 1
			_resolve_ground_hazard_tick(p, active_enemies)
			if p.ground_hazard_ticks != 0 and p.pierce_remaining > 0:
				remaining.append(p)
			else:
				if is_instance_valid(p.visual_node):
					p.visual_node.queue_free()
					p.visual_node = null
	for index in range(initial_count, active_projectiles.size()):
		remaining.append(active_projectiles[index])
	var previous := active_projectiles
	active_projectiles = remaining
	_projectile_buffer = previous
	_query_phase = false

func _near_enemies(enemies: Array, center: Vector2, radius: float) -> Array:
	return enemy_index.query_radius(center, radius) if _query_phase else enemies

func _near_blobs(blobs: Array, center: Vector2, radius: float) -> Array:
	return blob_index.query_radius(center, radius) if _query_phase else blobs

func on_defense_projectile_fired(origin: Vector2, target: Vector2, def_type: int, dmg: int, target_ref: Node2D, _active_enemies: Array[Enemy], _active_resource_blobs: Array[ResourceBlob], attr: DefenseAttributes = null) -> void:
	var payload: ProjectilePayload
	if attr != null:
		payload = attr.create_projectile_payload()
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

	# If the projectile pierces (e.g. Vulcan bullet upgraded with Pylon donor, or Prism lance),
	# extend its trajectory forward past the primary target so it flies through and hits units behind it!
	var effective_end_pos = target
	if payload.pierce_count > 1 and payload.pierce_travel_distance_tiles > 0.0:
		var dir = (target - origin).normalized()
		if dir.length_squared() > 0.001:
			effective_end_pos = target + dir * HexMath.tiles_to_pixel_dist(payload.pierce_travel_distance_tiles)
			sim_p.target_pos = effective_end_pos

	match payload.delivery:
		ProjectilePayload.DeliveryType.BALLISTIC_BULLET:
			_spawn_ballistic_bullet(origin, effective_end_pos, payload)

		ProjectilePayload.DeliveryType.PARABOLIC_SHELL:
			_spawn_parabolic_shell(origin, target, payload)

		ProjectilePayload.DeliveryType.PIERCING_LANCE:
			_spawn_piercing_lance(origin, effective_end_pos, payload, attr)

		ProjectilePayload.DeliveryType.ELECTRIC_BOLT:
			_spawn_electric_bolt(origin, target, payload)

		ProjectilePayload.DeliveryType.SCATTER_PELLET:
			var spread_mag: float = 10.0
			if is_instance_valid(target_ref) and not target_ref.is_queued_for_deletion():
				spread_mag = 6.0
			var spread = Vector2(combat_rng.randf_range(-spread_mag, spread_mag), combat_rng.randf_range(-spread_mag, spread_mag))
			sim_p.target_pos = _snap_spike_to_route(target + spread) if payload.ground_hazard_type == "caltrop_spike" else target + spread
			sim_p.visual_node = _spawn_scatter_pellet(origin, sim_p.target_pos, payload)

	active_projectiles.append(sim_p)

# ==============================================================================
# DECLARATIVE IMPACT & TRANSIT RESOLUTION
# ==============================================================================

func _resolve_pierce_sweep(p: SimProjectile, active_enemies: Array[Enemy], active_resource_blobs: Array[ResourceBlob]) -> void:
	var sweep_radius = 14.0
	for e in (enemy_index.query_rect(Rect2(p.origin_pos, Vector2.ZERO).expand(p.target_pos).grow(sweep_radius)) if _query_phase else active_enemies):
		if is_instance_valid(e) and not e.is_queued_for_deletion() and e.is_damageable() and not p.already_hit.has(e.get_instance_id()):
			if _dist_point_to_segment_squared(e.global_position, p.origin_pos, p.target_pos) <= sweep_radius * sweep_radius:
				p.already_hit[e.get_instance_id()] = true
				_apply_hit_to_target(e, p.payload, e.global_position, _payload_is_kinetic(p.payload))
				p.pierce_remaining -= 1

				# Trigger modular payloads (spikes, chain arcs, AoE) immediately at this enemy's hit location!
				_trigger_modular_impact_payloads(p, e.global_position, active_enemies, active_resource_blobs)

				if p.pierce_remaining <= 0:
					return

	for b in (blob_index.query_rect(Rect2(p.origin_pos, Vector2.ZERO).expand(p.target_pos).grow(sweep_radius)) if _query_phase else active_resource_blobs):
		if is_instance_valid(b) and not b.is_queued_for_deletion() and not p.already_hit.has(b.get_instance_id()):
			if _dist_point_to_segment_squared(b.global_position, p.origin_pos, p.target_pos) <= sweep_radius * sweep_radius:
				p.already_hit[b.get_instance_id()] = true
				b.take_damage(p.payload.direct_damage)
				AudioManager.play_sfx("resource_hit", 0.025, 0.0, b.global_position)
				_trigger_modular_impact_payloads(p, b.global_position, active_enemies, active_resource_blobs)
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
		for e in _near_enemies(active_enemies, p.target_pos, 14.0):
			if is_instance_valid(e) and not e.is_queued_for_deletion() and e.is_damageable() and not p.already_hit.has(e.get_instance_id()):
				if e.global_position.distance_squared_to(p.target_pos) < 196.0:
					hit_target = e
					hit_pos = e.global_position
					break

	if hit_target == null and p.pierce_remaining > 0:
		for b in _near_blobs(active_resource_blobs, p.target_pos, 16.0):
			if is_instance_valid(b) and not b.is_queued_for_deletion() and not p.already_hit.has(b.get_instance_id()):
				if b.global_position.distance_squared_to(p.target_pos) < 256.0:
					hit_target = b
					hit_pos = b.global_position
					break

	# 2. Execute Declarative Payload Pipeline
	if hit_target != null:
		p.already_hit[hit_target.get_instance_id()] = true
		_apply_hit_to_target(hit_target, p.payload, hit_pos, _payload_is_kinetic(p.payload))
		p.pierce_remaining -= 1
		# Clean up in-flight visual pellet if it hit directly
		if is_instance_valid(p.visual_node):
			p.visual_node.queue_free()
			p.visual_node = null

		_trigger_modular_impact_payloads(p, hit_pos, active_enemies, active_resource_blobs)
	else:
		# Shot reached destination without hitting an entity:
		# ONLY trigger impact effects if it's an AoE blast or a caltrop ground hazard.
		if p.payload.aoe_radius_tiles > 0.0:
			_spawn_impact_fx(hit_pos, p.payload.impact_fx)
			if p.payload.impact_sound != "":
				AudioManager.play_sfx(p.payload.impact_sound, 0.03, 0.0, hit_pos)
			_spawn_explosion(hit_pos, p.payload.aoe_radius_tiles)
			_apply_aoe_damage(hit_pos, p.payload, active_enemies, active_resource_blobs)

		if p.payload.ground_hazard_type == "caltrop_spike" and p.ground_hazard_ticks != 0:
			# Only drop a caltrop spike at the end of the line if it was an intentional scatter pellet (Flak)
			# or if an AoE ordnance detonated here. Piercing laser beams do not drop spikes at empty endpoints.
			if p.payload.delivery == ProjectilePayload.DeliveryType.SCATTER_PELLET:
				if p.payload.impact_sound != "":
					AudioManager.play_sfx("flak_land", 0.03, 0.0, hit_pos)
				if not is_instance_valid(p.visual_node):
					p.visual_node = _spawn_ground_spike(hit_pos, p.payload)
				else:
					p.visual_node.z_index = 22
					var land_scale := HexMath.art_scale_for_px(
						HexMath.canvas_item_frame_px(p.visual_node as CanvasItem), PROJ_SPIKE_HEX, PROJ_SPIKE_HEX
					)
					var t = create_tween().bind_node(p.visual_node)
					t.tween_property(p.visual_node, "scale", land_scale, 0.1)

func _trigger_modular_impact_payloads(p: SimProjectile, impact_pos: Vector2, active_enemies: Array[Enemy], active_resource_blobs: Array[ResourceBlob]) -> void:
	# 1. Area of Effect (Explosion) Resolution
	if p.payload.aoe_radius_tiles > 0.0:
		_spawn_explosion(impact_pos, p.payload.aoe_radius_tiles)
		_apply_aoe_damage(impact_pos, p.payload, active_enemies, active_resource_blobs)

		# If an AoE blast carries caltrop spikes (e.g. Artillery + Flak),
		# scatter cluster spikes in the blast crater!
		if p.payload.ground_hazard_type == "caltrop_spike" and p.ground_hazard_ticks != 0:
			_spawn_crater_caltrop_cluster(impact_pos, p.payload)

	# 2. Caltrop Spikes dropped at impact location (e.g. Laser + Flak drops spikes under pierced enemies!)
	elif p.payload.ground_hazard_type == "caltrop_spike" and p.ground_hazard_ticks != 0:
		_spawn_ground_spike_hazard(impact_pos, p.payload)

	# 3. Chain Lightning Arcs from Impact Location
	if p.payload.chain_count > 0:
		_resolve_chain_lightning(impact_pos, p.payload.chain_damage, p.payload.chain_count, p.payload, active_enemies)

func _spawn_ground_spike_hazard(pos: Vector2, payload: ProjectilePayload, play_sound: bool = true) -> void:
	# All deposits, including explosion clusters, lie on the enemy movement centerline.
	pos = _snap_spike_to_route(pos)
	# Combine nearby compatible piles without losing charges.
	var snap_radius = 12.0
	for p in active_projectiles:
		if p.payload.ground_hazard_type == "caltrop_spike" and p.ground_hazard_ticks != 0 and p.ticks_remaining <= 0 and p.pierce_remaining > 0:
			if p.target_pos.distance_squared_to(pos) <= snap_radius * snap_radius and (p.payload == payload or p.payload.serialize() == payload.serialize()):
				p.pierce_remaining += 1 # Every deposited spike adds one trigger; no capacity cap.
				return

	var hazard_sim = SimProjectile.new()
	hazard_sim.payload = payload
	hazard_sim.ticks_remaining = 0
	hazard_sim.origin_pos = pos
	hazard_sim.target_pos = pos
	hazard_sim.pierce_remaining = 1
	hazard_sim.ground_hazard_ticks = payload.ground_hazard_ticks
	hazard_sim.visual_node = _spawn_ground_spike(pos, payload)
	active_projectiles.append(hazard_sim)
	if play_sound:
		AudioManager.play_sfx("flak_land", 0.025, 0.0, pos)

func _payload_is_kinetic(payload: ProjectilePayload) -> bool:
	match payload.delivery:
		ProjectilePayload.DeliveryType.BALLISTIC_BULLET, ProjectilePayload.DeliveryType.SCATTER_PELLET:
			return true
	return false

func _apply_hit_to_target(target: Node2D, payload: ProjectilePayload, hit_pos: Vector2, is_kinetic: bool = false) -> void:
	if not is_instance_valid(target) or target.is_queued_for_deletion():
		return
	if target is Enemy and not target.is_damageable():
		return
	if target is Enemy:
		target.take_damage(payload.direct_damage, is_kinetic)
	elif target.has_method("take_damage"):
		target.take_damage(payload.direct_damage)

	_spawn_impact_fx(hit_pos, payload.impact_fx)
	if target is ResourceBlob:
		AudioManager.play_sfx("resource_hit", 0.025, 0.0, hit_pos)
	elif payload.impact_sound != "":
		var hit_sound := "flak_trigger" if payload.impact_sound == "flak_land" else payload.impact_sound
		AudioManager.play_sfx(hit_sound, 0.025, 0.0, hit_pos)

	if target is Enemy:
		if payload.status_slow_ticks > 0:
			target.apply_slowdown(payload.status_slow_ratio, payload.status_slow_ticks)
		if payload.status_shock_duration_ticks > 0:
			target.apply_shock(payload.status_shock_duration_ticks)
		if payload.status_poison_ticks > 0:
			target.apply_poison(payload.status_poison_dpt, payload.status_poison_ticks)

func _apply_aoe_damage(pos: Vector2, payload: ProjectilePayload, active_enemies: Array[Enemy], active_resource_blobs: Array[ResourceBlob]) -> void:
	var blast_radius: float = HexMath.tiles_to_pixel_dist(payload.aoe_radius_tiles)
	for e in _near_enemies(active_enemies, pos, blast_radius):
		if is_instance_valid(e) and e.is_damageable():
			if e.global_position.distance_squared_to(pos) <= blast_radius * blast_radius:
				e.take_damage(payload.aoe_damage, false)
				if payload.status_slow_ticks > 0:
					e.apply_slowdown(payload.status_slow_ratio, payload.status_slow_ticks)
				if payload.status_shock_duration_ticks > 0:
					e.apply_shock(payload.status_shock_duration_ticks)

	for b in _near_blobs(active_resource_blobs, pos, blast_radius):
		if is_instance_valid(b) and not b.is_queued_for_deletion():
			if b.global_position.distance_squared_to(pos) <= blast_radius * blast_radius:
				b.take_damage(payload.aoe_damage)

func _resolve_chain_lightning(origin_pos: Vector2, dmg: int, max_chains: int, payload: ProjectilePayload, active_enemies: Array[Enemy]) -> void:
	var cur_pos = origin_pos
	var hit_ids: Dictionary = {}
	var chains_left = max_chains

	while chains_left > 0:
		var best_tgt: Enemy = null
		var best_d = payload.chain_range_px * payload.chain_range_px
		for e in _near_enemies(active_enemies, cur_pos, payload.chain_range_px):
			if is_instance_valid(e) and not e.is_queued_for_deletion() and e.is_damageable() and not hit_ids.has(e.get_instance_id()):
				var d = e.global_position.distance_squared_to(cur_pos)
				if d < best_d:
					best_d = d
					best_tgt = e

		if best_tgt:
			hit_ids[best_tgt.get_instance_id()] = true
			best_tgt.take_damage(dmg, false)
			if payload.status_shock_duration_ticks > 0:
				best_tgt.apply_shock(payload.status_shock_duration_ticks)

			# Procedural jagged glowing lightning arc
			_spawn_procedural_lightning_arc(cur_pos, best_tgt.global_position)
			# All hops resolve together; emit one secondary snap per chain resolution.
			if chains_left == max_chains:
				AudioManager.play_sfx("tesla_chain", 0.025, -3.0, best_tgt.global_position)

			cur_pos = best_tgt.global_position
			chains_left -= 1
		else:
			break

func _resolve_ground_hazard_tick(p: SimProjectile, active_enemies: Array[Enemy]) -> void:
	if p.payload.ground_hazard_type == "caltrop_spike" and p.ground_hazard_ticks != 0:
		# Caltrop trap detonates when an enemy walks over it
		var trigger_radius: float = SPIKE_TRIGGER_RADIUS
		for e in _near_enemies(active_enemies, p.target_pos, trigger_radius):
			if is_instance_valid(e) and e.is_damageable():
				if e.global_position.distance_squared_to(p.target_pos) <= trigger_radius * trigger_radius:
					_apply_hit_to_target(e, p.payload, p.target_pos, _payload_is_kinetic(p.payload))
					AudioManager.play_sfx("flak_trigger", 0.025, 0.0, p.target_pos)
					p.pierce_remaining -= 1
					if p.pierce_remaining <= 0:
						p.ground_hazard_ticks = 0
						if is_instance_valid(p.visual_node):
							p.visual_node.queue_free()
							p.visual_node = null
					return
		return

	if p.payload.ground_hazard_type == "crater_scorch":
		var hazard_radius: float = HexMath.tiles_to_pixel_dist(0.65)
		for e in _near_enemies(active_enemies, p.target_pos, hazard_radius):
			if is_instance_valid(e) and e.is_damageable():
				if e.global_position.distance_squared_to(p.target_pos) <= hazard_radius * hazard_radius:
					e.take_damage(maxi(1, int(round(float(p.payload.direct_damage) * 0.20))), false)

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
	var outer: Line2D = _take_visual("line")
	outer.width = 5.2
	outer.default_color = Color(0.7, 0.4, 2.5, 0.9)
	outer.begin_cap_mode = Line2D.LINE_CAP_ROUND
	outer.end_cap_mode = Line2D.LINE_CAP_ROUND
	for pt in points:
		outer.add_point(pt)
	outer.z_index = 48
	effects_node.add_child(outer)

	# 2. Inner pure white high-voltage core
	var core: Line2D = _take_visual("line")
	core.width = 2.0
	core.default_color = Color(1.0, 1.0, 1.0, 1.0)
	core.begin_cap_mode = Line2D.LINE_CAP_ROUND
	core.end_cap_mode = Line2D.LINE_CAP_ROUND
	for pt in points:
		core.add_point(pt)
	core.z_index = 49
	effects_node.add_child(core)

	var duration = 0.20 / (time_scale if time_scale > 0.0 else 1.0)
	var tw = create_tween().bind_node(outer)
	tw.tween_property(core, "modulate:a", 0.0, duration * 0.75)
	tw.parallel().tween_property(outer, "modulate:a", 0.0, duration)
	tw.tween_callback(_recycle_visual.bind(core))
	tw.tween_callback(_recycle_visual.bind(outer))

## Impact effects: bullet sparks, laser flash cross, explosions, electric bursts
func _spawn_impact_fx(pos: Vector2, fx_type: ProjectilePayload.ImpactFxType) -> void:
	match fx_type:
		ProjectilePayload.ImpactFxType.LASER_CROSS_FLASH:
			# High-energy laser impact cross glint right on the hit target
			var cross_node = Node2D.new()
			cross_node.position = pos
			cross_node.z_index = 46
			effects_node.add_child(cross_node)

			var cross_h = Line2D.new()
			cross_h.width = 1.4
			cross_h.default_color = Color(0.5, 2.4, 2.8, 1.0)
			cross_h.add_point(Vector2(-6.0, 0.0))
			cross_h.add_point(Vector2(6.0, 0.0))
			cross_node.add_child(cross_h)

			var cross_v = Line2D.new()
			cross_v.width = 1.4
			cross_v.default_color = Color(0.5, 2.4, 2.8, 1.0)
			cross_v.add_point(Vector2(0.0, -6.0))
			cross_v.add_point(Vector2(0.0, 6.0))
			cross_node.add_child(cross_v)

			var tw = create_tween().bind_node(cross_node)
			tw.tween_property(cross_node, "scale", Vector2(1.5, 1.5), 0.10)
			tw.parallel().tween_property(cross_node, "modulate:a", 0.0, 0.10)
			tw.tween_callback(cross_node.queue_free)

		ProjectilePayload.ImpactFxType.BULLET_SPARK:
			# Quick kinetic impact flash
			var spark: Sprite2D = _take_visual("sprite")
			spark.texture = TEX_BULLET
			spark.position = pos
			HexMath.apply_art_scale(spark, PROJ_BULLET_HEX * 0.85, PROJ_BULLET_HEX * 0.85)
			spark.modulate = Color(2.5, 2.0, 0.8, 1.0)
			spark.z_index = 45
			effects_node.add_child(spark)

			var tw = create_tween().bind_node(spark)
			tw.tween_property(
				spark, "scale",
				HexMath.art_scale_for_px(HexMath.canvas_item_frame_px(spark), PROJ_BULLET_HEX * 1.6, PROJ_BULLET_HEX * 1.6),
				0.08
			)
			tw.parallel().tween_property(spark, "modulate:a", 0.0, 0.08)
			tw.tween_callback(_recycle_visual.bind(spark))

		ProjectilePayload.ImpactFxType.ELECTRIC_BURST:
			# Multi-forked micro spark burst
			for k in range(3):
				var spark_dir = Vector2(randf_range(-1.0, 1.0), randf_range(-1.0, 1.0)).normalized()
				var zap: Line2D = _take_visual("line")
				zap.width = 1.6
				zap.default_color = Color(0.8, 0.5, 2.5, 1.0)
				zap.add_point(pos)
				zap.add_point(pos + spark_dir * randf_range(6.0, 14.0))
				zap.z_index = 47
				effects_node.add_child(zap)
				var tw = create_tween().bind_node(zap)
				tw.tween_property(zap, "modulate:a", 0.0, 0.10)
				tw.tween_callback(_recycle_visual.bind(zap))

		ProjectilePayload.ImpactFxType.EXPLOSION:
			_spawn_explosion(pos, 0.95)

		_:
			pass

func _spawn_ballistic_bullet(origin: Vector2, target: Vector2, payload: ProjectilePayload) -> void:
	var bullet: Sprite2D = _take_visual("sprite")
	bullet.texture = TEX_BULLET
	bullet.position = origin
	var flight_dir = (target - origin).normalized()
	bullet.rotation = flight_dir.angle() + PI / 2.0
	bullet.z_as_relative = false
	bullet.z_index = 42
	bullet.modulate = payload.projectile_modulate
	var sx := (payload.projectile_scale.x if payload.projectile_scale.length_squared() > 0.0001 else 1.0) * PROJ_BULLET_HEX
	var sy := (payload.projectile_scale.y if payload.projectile_scale.length_squared() > 0.0001 else 1.0) * PROJ_BULLET_HEX
	HexMath.apply_art_scale(bullet, sx, sy)
	effects_node.add_child(bullet)

	var duration = float(payload.flight_ticks) * GameBalance.TICK_DELTA
	if time_scale > 0.0:
		duration /= time_scale

	var tween = create_tween().bind_node(bullet)
	tween.tween_property(bullet, "position", target, duration).set_trans(Tween.TRANS_LINEAR)
	tween.tween_callback(_recycle_visual.bind(bullet))

func _spawn_piercing_lance(origin: Vector2, target: Vector2, payload: ProjectilePayload, _attr: DefenseAttributes = null) -> void:
	# Continuous energy beam lance with inner core and glowing halo
	var outer_beam: Line2D = _take_visual("line")
	outer_beam.width = 5.6 * payload.projectile_scale.x
	outer_beam.default_color = Color(0.2, 0.85, 1.0, 0.9)
	outer_beam.begin_cap_mode = Line2D.LINE_CAP_ROUND
	outer_beam.end_cap_mode = Line2D.LINE_CAP_ROUND
	if payload.projectile_modulate != Color.WHITE:
		outer_beam.default_color = payload.projectile_modulate
		outer_beam.default_color.a = 0.9
	outer_beam.add_point(origin)
	outer_beam.add_point(target)
	outer_beam.z_index = 44
	effects_node.add_child(outer_beam)

	var inner_beam: Line2D = _take_visual("line")
	inner_beam.width = 2.2 * payload.projectile_scale.x
	inner_beam.default_color = Color(1.0, 1.0, 1.0, 1.0)
	inner_beam.begin_cap_mode = Line2D.LINE_CAP_ROUND
	inner_beam.end_cap_mode = Line2D.LINE_CAP_ROUND
	inner_beam.add_point(origin)
	inner_beam.add_point(target)
	inner_beam.z_index = 45
	effects_node.add_child(inner_beam)

	var duration = float(maxi(2, payload.flight_ticks)) * GameBalance.TICK_DELTA
	if time_scale > 0.0:
		duration /= time_scale

	# Beam sustains intensely, then rapidly dissolves
	var tw = create_tween().bind_node(outer_beam)
	tw.tween_interval(duration * 0.5)
	tw.parallel().tween_property(outer_beam, "modulate:a", 0.0, duration * 0.5)
	tw.parallel().tween_property(inner_beam, "modulate:a", 0.0, duration * 0.5)
	tw.tween_callback(_recycle_visual.bind(inner_beam))
	tw.tween_callback(_recycle_visual.bind(outer_beam))

func _spawn_parabolic_shell(origin: Vector2, target: Vector2, payload: ProjectilePayload) -> void:
	var shell = Sprite2D.new()
	shell.texture = TEX_SHELL
	shell.position = origin
	var flight_dir = (target - origin).normalized()
	shell.rotation = flight_dir.angle() + PI / 2.0
	shell.z_as_relative = false
	shell.z_index = 45
	shell.modulate = payload.projectile_modulate
	var sx := (payload.projectile_scale.x if payload.projectile_scale.length_squared() > 0.0001 else 1.0) * PROJ_SHELL_HEX
	var sy := (payload.projectile_scale.y if payload.projectile_scale.length_squared() > 0.0001 else 1.0) * PROJ_SHELL_HEX
	var base_scale: Vector2 = HexMath.apply_art_scale(shell, sx, sy)
	effects_node.add_child(shell)

	var shadow: Sprite2D = null
	if TEX_SHADOW != null:
		shadow = Sprite2D.new()
		shadow.texture = TEX_SHADOW
		shadow.position = origin
		HexMath.apply_art_scale(shadow, PROJ_SHELL_HEX * 0.55, PROJ_SHELL_HEX * 0.35)
		shadow.modulate = Color(0.0, 0.0, 0.0, 0.35)
		shadow.z_as_relative = false
		shadow.z_index = 21
		effects_node.add_child(shadow)

	var duration = float(payload.flight_ticks) * GameBalance.TICK_DELTA
	if time_scale > 0.0:
		duration /= time_scale

	var arc_elev: float = payload.arc_elevation if payload.arc_elevation > 0.0 else 24.0
	var peak_scale: float = 1.0 + arc_elev / 28.0
	var half_dur: float = duration * 0.5

	var xy_tween = create_tween().bind_node(shell)
	xy_tween.set_parallel(true)
	xy_tween.tween_property(shell, "position", target, duration).set_trans(Tween.TRANS_LINEAR)
	if shadow != null:
		xy_tween.tween_property(shadow, "position", target, duration).set_trans(Tween.TRANS_LINEAR)
		xy_tween.tween_callback(shadow.queue_free).set_delay(duration)
	xy_tween.tween_callback(shell.queue_free).set_delay(duration)

	var arc_tween = create_tween().bind_node(shell)
	arc_tween.tween_property(shell, "scale", base_scale * peak_scale, half_dur).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_OUT)
	arc_tween.tween_property(shell, "scale", base_scale, half_dur).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_IN)

func _spawn_electric_bolt(origin: Vector2, target: Vector2, _payload: ProjectilePayload) -> void:
	# Full-length procedural lightning discharge directly from origin to target
	_spawn_procedural_lightning_arc(origin, target)

func _spawn_scatter_pellet(origin: Vector2, target: Vector2, payload: ProjectilePayload) -> Node2D:
	var pellet = Sprite2D.new()
	pellet.texture = TEX_FLAK
	pellet.position = origin
	var flight_dir = (target - origin).normalized()
	pellet.rotation = flight_dir.angle() + PI / 2.0
	pellet.z_as_relative = false
	pellet.z_index = 44
	pellet.modulate = payload.projectile_modulate
	HexMath.apply_art_scale(pellet, PROJ_PELLET_HEX, PROJ_PELLET_HEX)
	effects_node.add_child(pellet)

	var duration = float(maxi(1, payload.flight_ticks)) * GameBalance.TICK_DELTA
	if time_scale > 0.0:
		duration /= time_scale

	var tween = create_tween().bind_node(pellet)
	pellet.set_meta("flight_tween", tween)
	tween.tween_property(pellet, "position", target, duration).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_OUT)
	tween.tween_property(pellet, "rotation", randf_range(0.0, TAU), 0.05)
	return pellet

func _spawn_ground_spike(pos: Vector2, payload: ProjectilePayload) -> Node2D:
	var spike = Sprite2D.new()
	spike.texture = TEX_FLAK
	spike.position = pos
	spike.rotation = randf_range(0.0, TAU)
	# Caltrops are small path hazards (~40% of a hex), not full-tile sprites.
	HexMath.apply_art_scale(spike, PROJ_SPIKE_HEX, PROJ_SPIKE_HEX)
	spike.z_as_relative = false
	spike.z_index = 22
	spike.modulate = payload.projectile_modulate
	effects_node.add_child(spike)
	return spike

func _spawn_crater_caltrop_cluster(center_pos: Vector2, payload: ProjectilePayload) -> void:
	# Adds two spike charges around the crater, consolidating nearby compatible piles.
	var spike_count = 2
	for i in range(spike_count):
		var offset_angle = combat_rng.randf_range(0.0, TAU)
		var offset_dist = combat_rng.randf_range(6.0, 16.0)
		var spike_pos = center_pos + Vector2(cos(offset_angle), sin(offset_angle)) * offset_dist

		_spawn_ground_spike_hazard(spike_pos, payload, false)

func _spawn_explosion(impact_pos: Vector2, radius_tiles: float = 0.95) -> void:
	var target_radius_px = HexMath.tiles_to_pixel_dist(radius_tiles)
	var blast_node = Node2D.new()
	blast_node.position = impact_pos
	blast_node.z_index = 45
	effects_node.add_child(blast_node)

	# 1. Custom Pixel-Art Explosion Animated Sprite (8-frame bespoke fireball detonation)
	var anim_spr = AnimatedSprite2D.new()
	anim_spr.sprite_frames = SF_EXPLOSION
	anim_spr.autoplay = "default"
	# Fit explosion frames to blast radius from actual texture size (not authored px density).
	var frame_px := HexMath.canvas_item_frame_px(anim_spr)
	if frame_px <= 1.0:
		frame_px = HexMath.SPRITE_FRAME_PX
	var spr_scale = (target_radius_px * 2.2) / frame_px
	anim_spr.scale = Vector2(spr_scale, spr_scale)
	HexMath.apply_art_texture_filter(anim_spr)
	anim_spr.play("default")
	blast_node.add_child(anim_spr)

	# 2. Expanding blast shockwave ring
	var ring = Line2D.new()
	ring.width = 1.8
	ring.default_color = Color(2.5, 1.2, 0.3, 0.8)
	var num_pts = 16
	for i in range(num_pts + 1):
		var a = float(i) * TAU / float(num_pts)
		ring.add_point(Vector2(cos(a), sin(a)) * (target_radius_px * 0.25))
	blast_node.add_child(ring)

	var duration = 0.35 / (time_scale if time_scale > 0.0 else 1.0)
	anim_spr.speed_scale = (8.0 / duration) / 10.0 # Match animation speed to duration

	var tw = create_tween().bind_node(blast_node)
	tw.tween_property(ring, "scale", Vector2(3.8, 3.8), duration).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_OUT)
	tw.parallel().tween_property(ring, "modulate:a", 0.0, duration)
	tw.parallel().tween_property(anim_spr, "modulate:a", 0.0, duration * 0.25).set_delay(duration * 0.75)

	tw.tween_callback(blast_node.queue_free)

func spawn_enemy_death_fx(enemy: Enemy) -> void:
	var e_pos = enemy.global_position
	match enemy.slime_type:
		"slime_acid":
			AudioManager.play_sfx("enemy_pop_acid", 0.08, 0.0, e_pos)
		"slime_magma":
			AudioManager.play_sfx("enemy_pop_magma", 0.08, 0.0, e_pos)
		"slime_void":
			AudioManager.play_sfx("enemy_pop_void", 0.08, 0.0, e_pos)
		"slime_crystal":
			AudioManager.play_sfx("enemy_pop_crystal", 0.025, 0.0, e_pos)
		"slime_spore":
			# Splitting parents get one double-pop in main, instead of two death cues.
			if enemy.level < 2:
				AudioManager.play_sfx("enemy_pop_spore", 0.025, 0.0, e_pos)
		_:
			AudioManager.play_sfx("enemy_pop", 0.025, 0.0, e_pos)

	var pop_sf = SF_POPS.get(enemy.slime_type, SF_POPS["slime_pop"])
	var pop: AnimatedSprite2D = _take_visual("pop")
	pop.sprite_frames = pop_sf
	pop.animation = "default"
	var pop_scale := HexMath.apply_art_scale(pop)
	pop.scale = Vector2(pop_scale.x * enemy.scale.x, pop_scale.y * enemy.scale.y)
	pop.position = enemy.position
	pop.rotation_degrees = randf_range(0.0, 360.0)
	effects_node.add_child(pop)
	pop.play()
	pop.animation_finished.connect(_recycle_visual.bind(pop), CONNECT_ONE_SHOT)

func _dist_point_to_segment_squared(p: Vector2, a: Vector2, b: Vector2) -> float:
	var ab := b - a
	var length_sq := ab.length_squared()
	if length_sq == 0.0:
		return p.distance_squared_to(a)
	var t := clampf((p - a).dot(ab) / length_sq, 0.0, 1.0)
	return p.distance_squared_to(a + ab * t)

func _dist_point_to_segment(p: Vector2, a: Vector2, b: Vector2) -> float:
	var ab = b - a
	var ab_len_sq = ab.length_squared()
	if ab_len_sq == 0.0:
		return p.distance_to(a)
	var t = clampf((p - a).dot(ab) / ab_len_sq, 0.0, 1.0)
	var proj = a + ab * t
	return p.distance_to(proj)

func serialize() -> Array:
	var list: Array = []
	for p in active_projectiles:
		var entry := {
			"payload": p.payload.serialize() if p.payload else {},
			"ticks_remaining": p.ticks_remaining,
			"origin_x": p.origin_pos.x,
			"origin_y": p.origin_pos.y,
			"target_x": p.target_pos.x,
			"target_y": p.target_pos.y,
			"target_id": p.target_ref.get_instance_id() if is_instance_valid(p.target_ref) else -1,
			"pierce_remaining": p.pierce_remaining,
			"ground_hazard_ticks": p.ground_hazard_ticks,
		}
		list.append(entry)
	return list

func deserialize(data: Array, entity_map: Dictionary = {}) -> void:
	clear()
	for entry in data:
		var payload_dict = entry.get("payload", {})
		if payload_dict.is_empty():
			continue
		var p = SimProjectile.new()
		p.payload = ProjectilePayload.deserialize(payload_dict)
		p.ticks_remaining = int(entry.get("ticks_remaining", 0))
		p.origin_pos = Vector2(float(entry.get("origin_x", 0.0)), float(entry.get("origin_y", 0.0)))
		p.target_pos = Vector2(float(entry.get("target_x", 0.0)), float(entry.get("target_y", 0.0)))
		var tid = int(entry.get("target_id", -1))
		if entity_map.has(tid):
			p.target_ref = entity_map[tid]
		p.pierce_remaining = int(entry.get("pierce_remaining", 1))
		p.ground_hazard_ticks = int(entry.get("ground_hazard_ticks", 0))

		# If projectile is in flight, spawn its visual node
		if p.ticks_remaining > 0:
			var remaining_frac = float(p.ticks_remaining) / float(maxi(1, p.payload.flight_ticks))
			var cur_origin = p.target_pos.lerp(p.origin_pos, remaining_frac)
			match p.payload.delivery:
				ProjectilePayload.DeliveryType.BALLISTIC_BULLET:
					_spawn_ballistic_bullet(cur_origin, p.target_pos, p.payload)
				ProjectilePayload.DeliveryType.PARABOLIC_SHELL:
					_spawn_parabolic_shell(cur_origin, p.target_pos, p.payload)
				ProjectilePayload.DeliveryType.PIERCING_LANCE:
					_spawn_piercing_lance(cur_origin, p.target_pos, p.payload)
				ProjectilePayload.DeliveryType.ELECTRIC_BOLT:
					_spawn_electric_bolt(cur_origin, p.target_pos, p.payload)
				ProjectilePayload.DeliveryType.SCATTER_PELLET:
					p.visual_node = _spawn_scatter_pellet(cur_origin, p.target_pos, p.payload)
		elif p.ground_hazard_ticks != 0:
			# If it's an active grounded hazard (e.g. spike trap), spawn its ground sprite
			_spawn_ground_hazard_visual(p)

		active_projectiles.append(p)

func _spawn_ground_hazard_visual(p: SimProjectile) -> void:
	if p.payload.ground_hazard_type == "caltrop_spike" and p.ground_hazard_ticks != 0:
		var spike = Sprite2D.new()
		spike.texture = TEX_FLAK
		spike.position = p.target_pos
		HexMath.apply_art_scale(spike, PROJ_SPIKE_HEX, PROJ_SPIKE_HEX)
		spike.rotation_degrees = randf_range(0.0, 360.0)
		spike.z_index = 8
		effects_node.add_child(spike)
		p.visual_node = spike
