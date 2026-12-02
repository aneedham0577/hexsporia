class_name Defense
extends Node2D

signal projectile_fired(origin: Vector2, target: Vector2, defense_type: int, damage_amount: int, target_ref: Node2D, attr: DefenseAttributes)

enum Type {
	TURRET = 0,
	ARTILLERY = 1,
	PYLON = 2,
	TESLA = 3,
	FLAK = 4
}

@export var defense_type: int = Type.TURRET
@export var range_tiles: float = 3.5
@export var min_range_tiles: float = 0.0
@export var damage: int = 25
@export var rotation_speed: float = 12.0 # Angular lerp speed (rad/sec)

var range_px: float = 97.0
var min_range_px: float = 0.0
var coord: Vector2i
var attributes: DefenseAttributes = null

@onready var base_sprite: Sprite2D = get_node_or_null("BaseSprite")
@onready var head_sprite: AnimatedSprite2D = get_node_or_null("HeadSprite")
var range_sprite: RangeRingDrawer = null
var min_range_sprite: RangeRingDrawer = null

# In-World Level & Archetype Visual Indicators
var tier_pips_node: Node2D = null

# Modular Visual Component Slots
var is_preview: bool = false
var head_pivot: Node2D = null
var slot_sprites: Dictionary = {} # slot (int) -> Sprite2D
var current_barrel_recoil: float = 0.0

var target_entity: Node2D = null
var target_angle_rad: float = 0.0
## Authoritative aiming advances only on simulation ticks, never render frames.
var simulation_aim_rad: float = 0.0

# Discrete Burst Timing Simulation State
var current_inter_burst_cooldown: int = 0
var current_lock_on_ticks: int = 0
var shots_fired_in_burst: int = 0
var current_intra_burst_delay: int = 0
var is_in_active_burst: bool = false
var is_attacking: bool = false
var combat_rng: RandomNumberGenerator = null
var seed_burst_anchor: Node2D = null
var _route_cache_key: Array = []
var _route_candidates: Array[Vector2i] = []

func invalidate_route_cache() -> void:
	_route_cache_key.clear()

## Ambient life: modular part sheets are horizontal strips (hframes); cycle them as idle.
const IDLE_PART_FPS: float = 10.0
const IDLE_SCAN_MIN_SEC: float = 3.0
const IDLE_SCAN_MAX_SEC: float = 6.5
const AIM_ALIGN_RAD: float = 0.18 # ~10° — fire once the barrel is close enough
var _part_anim_accum: float = 0.0
var _idle_scan_cd: float = 0.0
## Visual track subject (may be inside inner deadzone). Firing uses engagement band only.
var track_entity: Node2D = null

func _process(delta: float) -> void:
	_update_idle_presence(delta)

	# Smooth visual interpolation towards aim / idle heading
	var turning_to_track := is_instance_valid(track_entity) or is_instance_valid(target_entity) or is_attacking
	var turn_rate := 18.0
	if defense_type == Type.FLAK and turning_to_track:
		turn_rate = 7.5 # Deliberate slew onto path seeds / enemies
	elif not turning_to_track:
		turn_rate = 3.2
	if head_pivot:
		head_pivot.rotation = lerp_angle(head_pivot.rotation, target_angle_rad, clampf(turn_rate * delta, 0.0, 1.0))
	elif head_sprite:
		head_sprite.rotation = lerp_angle(head_sprite.rotation, target_angle_rad, clampf(turn_rate * delta, 0.0, 1.0))

	# Smooth recoil decay across the entire rotating head assembly (turret head + outrigger modules)
	if current_barrel_recoil > 0.0:
		current_barrel_recoil = maxf(0.0, current_barrel_recoil - 25.0 * delta)
		if head_pivot:
			# Push the entire head pivot backwards along its local reverse-aim axis (positive local Y is down/back)
			head_pivot.position = Vector2(0.0, current_barrel_recoil).rotated(head_pivot.rotation)
	elif head_pivot and head_pivot.position != Vector2.ZERO:
		head_pivot.position = Vector2.ZERO

func _is_combat_engaged() -> bool:
	return is_attacking or is_instance_valid(target_entity) or is_instance_valid(track_entity)

func _in_outer_range_sq(distance_sq: float) -> bool:
	return distance_sq <= (range_px + 0.01) * (range_px + 0.01)

func _in_engagement_band_sq(distance_sq: float) -> bool:
	var inner := maxf(0.0, min_range_px - 0.01)
	return _in_outer_range_sq(distance_sq) and distance_sq >= inner * inner

func _in_outer_range(d: float) -> bool:
	return d <= range_px + 0.01

func _in_engagement_band(d: float) -> bool:
	## Outside inner deadzone, inside outer reach — the only band that may open fire.
	return d <= range_px + 0.01 and d >= min_range_px - 0.01

func _target_radius_px(target: Node2D) -> float:
	return HexMath.tiles_to_pixel_dist(GameBalance.RESOURCE_BLOB_TARGET_RADIUS_TILES) if target is ResourceBlob else 0.0


func _target_in_outer_range(target: Node2D) -> bool:
	var outer := range_px + _target_radius_px(target) + 0.01
	return global_position.distance_squared_to(target.global_position) <= outer * outer


func _target_in_engagement_band(target: Node2D) -> bool:
	var distance_sq := global_position.distance_squared_to(target.global_position)
	var radius := _target_radius_px(target)
	var outer := range_px + radius + 0.01
	var inner := maxf(0.0, min_range_px - radius - 0.01)
	return distance_sq <= outer * outer and distance_sq >= inner * inner

func _aim_aligned() -> bool:
	return absf(angle_difference(simulation_aim_rad, target_angle_rad)) <= AIM_ALIGN_RAD


func _advance_combat_aim(target: Node2D) -> void:
	target_angle_rad = (target.global_position - global_position).angle() + PI / 2.0
	var slew_rate := 7.5 if defense_type == Type.FLAK else 18.0
	simulation_aim_rad = lerp_angle(simulation_aim_rad, target_angle_rad, minf(1.0, slew_rate * TickManager.TICK_DURATION))

func _update_idle_presence(delta: float) -> void:
	# Only the center head pulses. Foundations / modules stay frozen.
	_part_anim_accum += delta
	var frame_dur := 1.0 / IDLE_PART_FPS
	if _part_anim_accum >= frame_dur:
		var steps := int(_part_anim_accum / frame_dur)
		_part_anim_accum = fmod(_part_anim_accum, frame_dur)
		var head_spr: Sprite2D = slot_sprites.get(DefensePartRegistry.Slot.CENTER_HEAD)
		if is_instance_valid(head_spr) and head_spr.hframes > 1:
			head_spr.frame = (head_spr.frame + steps) % head_spr.hframes

	if _is_combat_engaged():
		_idle_scan_cd = maxf(_idle_scan_cd, IDLE_SCAN_MIN_SEC * 0.5)
		return

	# Same idle scan as every other defense: pick a random heading every few seconds.
	_idle_scan_cd -= delta
	if _idle_scan_cd > 0.0:
		return
	_idle_scan_cd = randf_range(IDLE_SCAN_MIN_SEC, IDLE_SCAN_MAX_SEC)
	target_angle_rad = randf() * TAU

func setup(p_coord: Vector2i, p_type: int, p_attr: DefenseAttributes = null) -> void:
	coord = p_coord
	defense_type = p_type
	position = HexMath.hex_to_pixel(coord)
	simulation_aim_rad = 0.0

	if p_attr != null:
		attributes = p_attr
	elif attributes == null:
		attributes = DefenseAttributes.create_default(defense_type)

	_sync_attributes_to_local()

	if head_sprite:
		target_angle_rad = head_sprite.rotation

	if head_sprite and head_sprite.sprite_frames:
		if head_sprite.sprite_frames.has_animation("idle"):
			head_sprite.play("idle")
		elif head_sprite.sprite_frames.has_animation("default"):
			head_sprite.frame = 15
			head_sprite.stop()

	# Stagger idle scans so a field of defenses doesn't twitch in lockstep.
	_idle_scan_cd = randf_range(0.4, IDLE_SCAN_MAX_SEC)
	_part_anim_accum = randf() * (1.0 / IDLE_PART_FPS)

	_setup_range_indicator()
	_update_merge_visuals()

func _sync_attributes_to_local() -> void:
	if attributes == null:
		return
	range_tiles = attributes.range_tiles
	min_range_tiles = attributes.min_range_tiles
	damage = attributes.damage
	rotation_speed = attributes.rotation_speed

	min_range_px = HexMath.tiles_to_pixel_dist(min_range_tiles) if min_range_tiles > 0.0 else 0.0
	range_px = HexMath.tiles_to_pixel_dist(range_tiles)

## Absorb another defense's attribute vector into this defense
func merge_with(donor_attr: DefenseAttributes, animate: bool = true) -> bool:
	set_merge_preview(null)
	if attributes == null:
		attributes = DefenseAttributes.create_default(defense_type)
	var success = attributes.merge_donor(donor_attr)
	if not success:
		return false

	_sync_attributes_to_local()
	_setup_range_indicator()
	_update_merge_visuals()

	if not animate:
		return true
	# Visual pop / flash celebrating the fusion
	var t = create_tween().set_parallel(true)
	modulate = Color(2.5, 2.2, 1.2, 1.0)
	t.tween_property(self, "modulate", Color.WHITE, 0.35)
	t.tween_property(self, "scale", Vector2(1.25, 1.25), 0.12).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	t.chain().tween_property(self, "scale", Vector2.ONE, 0.20).set_trans(Tween.TRANS_ELASTIC).set_ease(Tween.EASE_OUT)
	return true

# Render-only preview; live attributes must never be swapped by selection.
var _preview_attributes: DefenseAttributes = null

func set_merge_preview(preview_attrs: DefenseAttributes) -> void:
	if _preview_attributes == preview_attrs:
		return
	_preview_attributes = preview_attrs
	_update_merge_visuals()
	modulate = Color(1.15, 1.15, 1.15, 0.85) if preview_attrs != null else Color.WHITE

func _update_merge_visuals() -> void:
	if attributes == null:
		return

	# Ensure HeadPivot exists for clean rotation of all turret parts together
	if not head_pivot:
		head_pivot = Node2D.new()
		head_pivot.name = "HeadPivot"
		head_pivot.z_as_relative = true
		head_pivot.z_index = 2
		add_child(head_pivot)

	# Hide legacy monolithic HeadSprite if present so it doesn't double-draw
	if head_sprite:
		head_sprite.visible = false

	# Resolve modular parts from the extensible registry
	var resolved_parts = DefensePartRegistry.resolve_composite(_preview_attributes if _preview_attributes != null else attributes)

	for slot_idx in [
		DefensePartRegistry.Slot.BASE_MOUNT,
		DefensePartRegistry.Slot.CENTER_HEAD,
		DefensePartRegistry.Slot.MODULE_LEFT,
		DefensePartRegistry.Slot.MODULE_RIGHT
	]:
		var def = resolved_parts.get(slot_idx)
		var existing_spr: Sprite2D = slot_sprites.get(slot_idx)

		if def == null:
			if is_instance_valid(existing_spr):
				existing_spr.hide()
				existing_spr.queue_free()
				slot_sprites.erase(slot_idx)
			continue

		if is_instance_valid(existing_spr) and existing_spr.get_meta("part_id", "") == def["id"]:
			existing_spr.hframes = def["hframes"]
			if existing_spr.hframes <= 1:
				existing_spr.frame = 0
			continue

		if is_instance_valid(existing_spr):
			existing_spr.hide()
			existing_spr.queue_free()

		if ResourceLoader.exists(def["path"]):
			var spr = Sprite2D.new()
			spr.name = "Part_" + def["id"]
			spr.texture = load(def["path"])
			spr.hframes = def["hframes"]
			spr.frame = (randi() % def["hframes"]) if def["hframes"] > 1 else 0
			HexMath.apply_art_scale(spr)
			spr.z_index = def["z_index"]
			spr.set_meta("part_id", def["id"])

			if slot_idx == DefensePartRegistry.Slot.BASE_MOUNT:
				add_child(spr)
				if base_sprite:
					base_sprite.visible = false
			else:
				head_pivot.add_child(spr)

			slot_sprites[slot_idx] = spr

func _archetype_range_color() -> Color:
	match defense_type:
		Type.TURRET:
			return Color(1.0, 0.85, 0.2, 0.9)
		Type.ARTILLERY:
			return Color(1.0, 0.4, 0.15, 0.9)
		Type.PYLON:
			return Color(0.05, 0.9, 0.55, 0.9)
		Type.TESLA:
			return Color(0.75, 0.45, 1.0, 0.9)
		Type.FLAK:
			return Color(0.96, 0.62, 0.04, 0.9)
	return Color(0.4, 0.85, 1.0, 0.9)

func _setup_range_indicator() -> void:
	if has_node("RangeIndicator"):
		var old_line = get_node("RangeIndicator")
		if old_line is Line2D:
			old_line.visible = false

	if not range_sprite:
		range_sprite = RangeRingDrawer.new()
		range_sprite.z_as_relative = false
		range_sprite.z_index = 28
		add_child(range_sprite)

	var indicator_radius = HexMath.range_to_indicator_radius(range_tiles)
	var inner_radius := 0.0
	if min_range_tiles > 0.0:
		inner_radius = HexMath.range_to_indicator_radius(min_range_tiles)
	# Built defense range ring: solid outline with subtle transparency
	range_sprite.configure(indicator_radius, _archetype_range_color(), false, inner_radius, false)
	range_sprite.visible = false

	# Legacy min-range sprite unused (kept null / hidden)
	if min_range_sprite:
		min_range_sprite.visible = false

func set_highlight(active: bool) -> void:
	if range_sprite:
		range_sprite.visible = active
	if min_range_sprite:
		min_range_sprite.visible = false

func is_targeting_blob() -> bool:
	return is_instance_valid(target_entity) and target_entity is ResourceBlob and target_entity.health > 0

func can_reach_any_blob(blobs: Array) -> bool:
	for b in blobs:
		if is_instance_valid(b) and not b.is_queued_for_deletion() and b.health > 0:
			if _target_in_engagement_band(b):
				return true
	return false

func _transition_to_idle() -> void:
	is_attacking = false
	is_in_active_burst = false
	shots_fired_in_burst = 0
	current_intra_burst_delay = 0
	_release_seed_burst_anchor()

func _is_target_valid(tgt) -> bool:
	if not is_instance_valid(tgt):
		return false
	if tgt is Object and tgt.is_queued_for_deletion():
		return false
	if seed_burst_anchor != null and tgt == seed_burst_anchor:
		return true
	if tgt is Enemy:
		return tgt.is_damageable() and tgt.health > 0
	if tgt is ResourceBlob:
		return tgt.health > 0 and not tgt.is_harvesting
	return false

func update_combat(_delta: float, enemies: Array, blobs: Array = [], dag: HexDAG = null, is_wave_active: bool = true, enemy_index = null, blob_index = null) -> void:
	if is_preview or attributes == null or is_queued_for_deletion():
		return
	# 1. Intra-burst firing progression
	if is_in_active_burst:
		if _is_target_valid(target_entity):
			_advance_combat_aim(target_entity)
		if current_intra_burst_delay > 0:
			current_intra_burst_delay -= 1

		if current_intra_burst_delay <= 0:
			if _is_target_valid(target_entity) and _target_in_engagement_band(target_entity):
				_dispatch_single_shot(target_entity)
				shots_fired_in_burst += 1
				if shots_fired_in_burst >= attributes.burst_count:
					# Burst complete! Begin inter-burst reload
					is_in_active_burst = false
					current_inter_burst_cooldown = attributes.inter_burst_cooldown_ticks
					shots_fired_in_burst = 0
					_release_seed_burst_anchor()
				else:
					current_intra_burst_delay = attributes.intra_burst_ticks
			else:
				# Target died mid-burst; acquire new target or end burst
				is_in_active_burst = false
				current_inter_burst_cooldown = attributes.inter_burst_cooldown_ticks
				_release_seed_burst_anchor()
		return

	# 2. Inter-burst cooldown recovery
	if current_inter_burst_cooldown > 0:
		current_inter_burst_cooldown -= 1

	# 3. Visual track (outer range) vs fire target (engagement band only).
	# Keep following units inside the inner deadzone; do not open fire on them.
	# A sticky enemy needs no acquisition scan. Blob/seed tracking must still yield to enemies.
	if not _is_target_valid(track_entity) or not (track_entity is Enemy) or not _target_in_outer_range(track_entity):
		var nearby_enemies: Array = enemy_index.query_radius(global_position, range_px + 0.01) if enemy_index != null else enemies
		var nearby_blobs: Array = blob_index.query_radius(global_position, range_px + HexMath.tiles_to_pixel_dist(GameBalance.RESOURCE_BLOB_TARGET_RADIUS_TILES) + 0.01) if blob_index != null else blobs
		_refresh_track_and_fire_targets(nearby_enemies, nearby_blobs)
	else:
		target_entity = track_entity

	# Flak Area-Denial: pick a path seed and slew onto it (fires after aim+lock, not instantly).
	if not is_instance_valid(track_entity) and not is_instance_valid(target_entity) \
	and defense_type == Type.FLAK and is_wave_active and current_inter_burst_cooldown <= 0:
		_seed_area_denial_spikes(dag)

	# 4. Stay aimed/locked on track through the inner deadzone; only the shot is gated.
	if is_instance_valid(track_entity):
		_advance_combat_aim(track_entity)
		current_lock_on_ticks += 1

		var can_fire := _target_in_engagement_band(track_entity)
		if can_fire \
		and current_lock_on_ticks >= attributes.targeting_ticks \
		and current_inter_burst_cooldown <= 0 \
		and _aim_aligned():
			_start_burst(track_entity)
	else:
		current_lock_on_ticks = 0
		if is_attacking:
			_transition_to_idle()

func _refresh_track_and_fire_targets(enemies: Array, blobs: Array) -> void:
	# Sticky track: keep the current subject while they remain valid inside outer range,
	# even when they cross into the inner deadzone (aim holds; fire stays gated).
	if is_instance_valid(track_entity):
		if track_entity == seed_burst_anchor:
			for e in enemies:
				if not _is_target_valid(e):
					continue
				if _in_outer_range_sq(global_position.distance_squared_to(e.global_position)):
					_release_seed_burst_anchor()
					break
		else:
			if not _is_target_valid(track_entity) or not _target_in_outer_range(track_entity):
				track_entity = null
				target_entity = null
				current_lock_on_ticks = 0
			elif track_entity is ResourceBlob:
				for e in enemies:
					if not _is_target_valid(e):
						continue
					if _in_outer_range_sq(global_position.distance_squared_to(e.global_position)):
						track_entity = null
						target_entity = null
						current_lock_on_ticks = 0
						break

	if not is_instance_valid(track_entity):
		current_lock_on_ticks = 0
		# Prefer a fireable (engagement-band) contact; otherwise track closest in outer range.
		var best_engage: Node2D = null
		var best_engage_d := INF
		var best_outer: Node2D = null
		var best_outer_d := INF
		for e in enemies:
			if not _is_target_valid(e):
				continue
			var d = global_position.distance_squared_to(e.global_position)
			if not _in_outer_range_sq(d):
				continue
			if d < best_outer_d:
				best_outer_d = d
				best_outer = e
			if _in_engagement_band_sq(d) and d < best_engage_d:
				best_engage_d = d
				best_engage = e

		if best_engage == null and not blobs.is_empty():
			for b in blobs:
				if not _is_target_valid(b):
					continue
				var d = global_position.distance_squared_to(b.global_position)
				if not _target_in_outer_range(b):
					continue
				if d < best_outer_d:
					best_outer_d = d
					best_outer = b
				if _target_in_engagement_band(b) and d < best_engage_d:
					best_engage_d = d
					best_engage = b

		track_entity = best_engage if best_engage != null else best_outer

	# Stay "targeted" on the track subject for the whole outer reach.
	# Firing is separately gated by engagement band in update_combat.
	target_entity = track_entity if is_instance_valid(track_entity) else null

func _start_burst(target: Node2D) -> void:
	is_attacking = true
	is_in_active_burst = true
	shots_fired_in_burst = 0
	current_intra_burst_delay = 0

	# First shot of burst fires immediately
	_dispatch_single_shot(target)
	shots_fired_in_burst += 1

	if shots_fired_in_burst >= attributes.burst_count:
		is_in_active_burst = false
		current_inter_burst_cooldown = attributes.inter_burst_cooldown_ticks
		shots_fired_in_burst = 0
		_release_seed_burst_anchor()
	else:
		current_intra_burst_delay = attributes.intra_burst_ticks

func _dispatch_single_shot(target: Node2D) -> void:
	current_barrel_recoil = 3.5

	var forward_dir = Vector2.UP.rotated(target_angle_rad)
	var shoot_origin = global_position + forward_dir * 14.0

	var target_ref: Node2D = target if not (target == seed_burst_anchor) else null
	projectile_fired.emit(shoot_origin, target.global_position, defense_type, damage, target_ref, attributes)

func _rng_unit() -> float:
	if combat_rng != null:
		return combat_rng.randf()
	return randf()

func _route_perpendicular_jitter(dag: HexDAG, coord_key: Vector2i, node_px: Vector2) -> Vector2:
	var along: Vector2 = HexMath.hex_to_pixel(dag.core) - node_px
	if dag.dag.has(coord_key):
		var kids: Array = dag.dag[coord_key]
		if not kids.is_empty():
			along = HexMath.hex_to_pixel(kids[0]) - node_px
	if along.length_squared() < 0.01:
		along = global_position - node_px
	if along.length_squared() < 0.01:
		along = Vector2.RIGHT
	var perp := Vector2(-along.y, along.x).normalized()
	var jitter_mag := _rng_unit() * 3.0 - 1.5
	return perp * jitter_mag

func _pick_weighted_route_seed(candidates: Array) -> Vector2:
	var total_w: float = 0.0
	for c in candidates:
		total_w += c["weight"]
	var roll: float = _rng_unit() * total_w
	for c in candidates:
		roll -= c["weight"]
		if roll <= 0.0:
			return c["pos"]
	return candidates[candidates.size() - 1]["pos"]

func _release_seed_burst_anchor() -> void:
	if target_entity == seed_burst_anchor:
		target_entity = null
	if track_entity == seed_burst_anchor:
		track_entity = null
	if is_instance_valid(seed_burst_anchor):
		seed_burst_anchor.queue_free()
	seed_burst_anchor = null

func _seed_area_denial_spikes(dag: HexDAG = null) -> void:
	if dag == null or dag.nodes.is_empty() or is_in_active_burst:
		return
	if is_instance_valid(seed_burst_anchor):
		return # Already slewing onto / holding a seed aim point.

	var cache_key := [dag.get_instance_id(), dag.step_count, range_px, min_range_px, global_position]
	if _route_cache_key != cache_key:
		_route_cache_key = cache_key
		_route_candidates.clear()
		for tile in dag.nodes:
			if dag.nodes[tile].type == HexDAG.NodeType.ROUTE and _in_engagement_band(global_position.distance_to(HexMath.hex_to_pixel(tile))):
				_route_candidates.append(tile)
	var candidates: Array = []
	for coord_key in _route_candidates:
		var node_px = HexMath.hex_to_pixel(coord_key)
		var dist_core: int = dag.dist_from_core.get(coord_key, 999)
		var jitter = _route_perpendicular_jitter(dag, coord_key, node_px)
		candidates.append({
			"pos": node_px + jitter,
			"weight": 1.0 / float(dist_core + 1)
		})

	if candidates.is_empty():
		return

	var spike_target_pos: Vector2 = _pick_weighted_route_seed(candidates)

	# Soft aim only — barrel eases toward the seed; fire waits for lock + alignment.
	var aim_angle = (spike_target_pos - global_position).angle()
	target_angle_rad = aim_angle + PI / 2.0

	seed_burst_anchor = Node2D.new()
	seed_burst_anchor.top_level = true
	seed_burst_anchor.name = "FlakSeedBurstAnchor"
	add_child(seed_burst_anchor)
	seed_burst_anchor.global_position = spike_target_pos
	track_entity = seed_burst_anchor
	target_entity = seed_burst_anchor
	current_lock_on_ticks = 0

func serialize() -> Dictionary:
	var target_type := "none"
	var target_id := -1
	var target_pos := Vector2.ZERO
	if is_instance_valid(target_entity):
		if target_entity is Enemy:
			target_type = "enemy"
			target_id = target_entity.get_instance_id()
		elif target_entity is ResourceBlob:
			target_type = "blob"
			target_id = target_entity.get_instance_id()
		elif target_entity == seed_burst_anchor:
			target_type = "seed_anchor"
			target_pos = seed_burst_anchor.global_position

	var track_pos := Vector2.ZERO
	if is_instance_valid(track_entity):
		track_pos = track_entity.global_position

	return {
		"coord_x": coord.x,
		"coord_y": coord.y,
		"type": defense_type,
		"merge_level": attributes.tier if attributes else 1,
		"donor_1": attributes.donor_1 if attributes else -1,
		"donor_2": attributes.donor_2 if attributes else -1,
		"head_rotation": head_pivot.rotation if head_pivot else (head_sprite.rotation if head_sprite else 0.0),
		"target_angle_rad": target_angle_rad,
		"simulation_aim_rad": simulation_aim_rad,
		"current_inter_burst_cooldown": current_inter_burst_cooldown,
		"current_lock_on_ticks": current_lock_on_ticks,
		"shots_fired_in_burst": shots_fired_in_burst,
		"current_intra_burst_delay": current_intra_burst_delay,
		"is_in_active_burst": is_in_active_burst,
		"is_attacking": is_attacking,
		"current_barrel_recoil": current_barrel_recoil,
		"target_type": target_type,
		"target_id": target_id,
		"target_pos_x": target_pos.x,
		"target_pos_y": target_pos.y,
		"track_pos_x": track_pos.x,
		"track_pos_y": track_pos.y,
	}

func restore_simulation_state(data: Dictionary) -> void:
	target_angle_rad = float(data.get("target_angle_rad", 0.0))
	simulation_aim_rad = float(data.get("simulation_aim_rad", target_angle_rad))
	var rot = float(data.get("head_rotation", target_angle_rad))
	if head_pivot:
		head_pivot.rotation = rot
	elif head_sprite:
		head_sprite.rotation = rot

	current_inter_burst_cooldown = int(data.get("current_inter_burst_cooldown", 0))
	current_lock_on_ticks = int(data.get("current_lock_on_ticks", 0))
	shots_fired_in_burst = int(data.get("shots_fired_in_burst", 0))
	current_intra_burst_delay = int(data.get("current_intra_burst_delay", 0))
	is_in_active_burst = bool(data.get("is_in_active_burst", false))
	is_attacking = bool(data.get("is_attacking", false))
	current_barrel_recoil = float(data.get("current_barrel_recoil", 0.0))

	if str(data.get("target_type", "")) == "seed_anchor":
		var t_pos = Vector2(float(data.get("target_pos_x", 0.0)), float(data.get("target_pos_y", 0.0)))
		seed_burst_anchor = Node2D.new()
		seed_burst_anchor.top_level = true
		seed_burst_anchor.name = "FlakSeedBurstAnchor"
		add_child(seed_burst_anchor)
		seed_burst_anchor.global_position = t_pos
		track_entity = seed_burst_anchor
		target_entity = seed_burst_anchor
