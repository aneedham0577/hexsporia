class_name BoardView
extends Node2D

## BoardView:
## Manages all visual tiles, connectors, center hubs, frontier spawners,
## and hover/range preview overlays for the HexDAG.

# Preloaded Tile Textures
const TEX_GROUND: Texture2D = preload("res://assets/sprites/tile_ground/sheet.png")
const TEX_PATH: Texture2D = preload("res://assets/sprites/tile_path/sheet.png")
const TEX_FOG: Texture2D = preload("res://assets/sprites/tile_fog/sheet.png")


# Preloaded Animations
const SF_CORE: SpriteFrames = preload("res://assets/animations/core_nucleus.tres")
const SF_SPAWNERS: Dictionary = {
	GameBalance.SpawnerType.ACID: preload("res://assets/animations/spawner_acid.tres"),
	GameBalance.SpawnerType.MAGMA: preload("res://assets/animations/spawner_magma.tres"),
	GameBalance.SpawnerType.VOID: preload("res://assets/animations/spawner_void.tres"),
	GameBalance.SpawnerType.CRYSTAL: preload("res://assets/animations/spawner_crystal.tres"),
	GameBalance.SpawnerType.SPORE: preload("res://assets/animations/spawner_spore.tres"),
}
const SF_CONNECTOR: SpriteFrames = preload("res://assets/animations/path_connector.tres")
const SF_CENTER: SpriteFrames = preload("res://assets/animations/path_seg_center.tres")

# Scene sub-containers
var tiles_node: Node2D
var connectors_node: Node2D

# Visual Caches
var tile_sprites: Dictionary = {}        # Vector2i -> Sprite2D
var fog_sprites: Dictionary = {}         # Vector2i -> Sprite2D
var connector_sprites: Dictionary = {}   # Vector4i -> AnimatedSprite2D
var center_sprites: Dictionary = {}      # Vector2i -> AnimatedSprite2D
var spawner_sprites: Dictionary = {}     # Vector2i -> AnimatedSprite2D
var core_sprite: AnimatedSprite2D = null

# Overlays — PNG outline sprites (no fill) + procedural range band
const TEX_HOVER: Texture2D = preload("res://assets/sprites/overlay_hover_valid/sheet.png")
const TEX_SELECT: Texture2D = preload("res://assets/sprites/overlay_selection/sheet.png")
var hover_outline: Sprite2D = null
var selection_outline: Sprite2D = null
var preview_range_sprite: RangeRingDrawer = null
var preview_ghost: Defense = null
var _previewed_defense: Defense = null
var _previewed_donor_type: int = -1
var selected_defense_coord: Vector2i = Vector2i(-999, -999)

var dag: HexDAG = null

func setup(p_dag: HexDAG, p_tiles_node: Node2D, p_connectors_node: Node2D) -> void:
	dag = p_dag
	tiles_node = p_tiles_node
	connectors_node = p_connectors_node

	_setup_overlays()

func _setup_overlays() -> void:
	# Sit between defense ground mount (~40) and head/modules (~45). Absolute z.
	z_as_relative = false
	z_index = 0
	hover_outline = Sprite2D.new()
	hover_outline.texture = TEX_HOVER
	hover_outline.visible = false
	hover_outline.z_as_relative = false
	hover_outline.z_index = 41
	HexMath.apply_art_scale(hover_outline)
	add_child(hover_outline)

	selection_outline = Sprite2D.new()
	selection_outline.texture = TEX_SELECT
	selection_outline.visible = false
	selection_outline.z_as_relative = false
	selection_outline.z_index = 42
	HexMath.apply_art_scale(selection_outline)
	add_child(selection_outline)

	preview_range_sprite = RangeRingDrawer.new()
	preview_range_sprite.visible = false
	preview_range_sprite.z_as_relative = false
	preview_range_sprite.z_index = 35
	add_child(preview_range_sprite)

	preview_ghost = Defense.new()
	preview_ghost.is_preview = true
	preview_ghost.visible = false
	preview_ghost.modulate = Color(1.0, 1.0, 1.0, 0.55)
	preview_ghost.z_as_relative = false
	preview_ghost.z_index = 40
	add_child(preview_ghost)

func clear_board() -> void:
	if tiles_node:
		for child in tiles_node.get_children():
			child.queue_free()
	if connectors_node:
		for child in connectors_node.get_children():
			child.queue_free()
	tile_sprites.clear()
	fog_sprites.clear()
	connector_sprites.clear()
	center_sprites.clear()
	spawner_sprites.clear()
	core_sprite = null

func sync_board() -> void:
	if dag == null or tiles_node == null or connectors_node == null:
		return

	# 1. Base Boundary / Fog Tiles
	for fog_c in fog_sprites.keys():
		if not dag.cached_boundary.has(fog_c):
			fog_sprites[fog_c].queue_free()
			fog_sprites.erase(fog_c)

	for fog_c in dag.cached_boundary.keys():
		if not fog_sprites.has(fog_c):
			var tile = Sprite2D.new()
			tile.texture = TEX_FOG
			HexMath.apply_art_scale(tile)
			tile.position = HexMath.hex_to_pixel(fog_c)
			tiles_node.add_child(tile)
			fog_sprites[fog_c] = tile

	# 2. Base Ground & Path Tiles (also prune stale tiles from a previous board)
	for coord in tile_sprites.keys():
		if not dag.nodes.has(coord):
			tile_sprites[coord].queue_free()
			tile_sprites.erase(coord)

	for coord in dag.nodes.keys():
		var node = dag.nodes[coord]
		var desired_tex = TEX_PATH if (node.type == HexDAG.NodeType.PATH or node.type == HexDAG.NodeType.CORE) else TEX_GROUND
		if not tile_sprites.has(coord):
			var tile = Sprite2D.new()
			tile.texture = desired_tex
			HexMath.apply_art_scale(tile)
			tile.position = HexMath.hex_to_pixel(coord)
			tiles_node.add_child(tile)
			tile_sprites[coord] = tile
		elif tile_sprites[coord].texture != desired_tex:
			tile_sprites[coord].texture = desired_tex

	# 3. Path Connectors between nodes (prune edges not in current DAG)
	var live_edges: Dictionary = {}
	for u in dag.dag.keys():
		for v in dag.dag[u]:
			live_edges[Vector4i(u.x, u.y, v.x, v.y)] = true
	for edge_key in connector_sprites.keys():
		if not live_edges.has(edge_key):
			connector_sprites[edge_key].queue_free()
			connector_sprites.erase(edge_key)

	for u in dag.dag.keys():
		for v in dag.dag[u]:
			var edge_key = Vector4i(u.x, u.y, v.x, v.y)
			if not connector_sprites.has(edge_key):
				var p1 = HexMath.hex_to_pixel(u)
				var p2 = HexMath.hex_to_pixel(v)
				var mid = (p1 + p2) / 2.0
				var angle_deg = HexMath.get_edge_angle(u, v)

				var conn = AnimatedSprite2D.new()
				conn.sprite_frames = SF_CONNECTOR
				conn.animation = "default"
				HexMath.apply_art_scale(conn)
				conn.position = mid
				conn.rotation_degrees = angle_deg
				conn.play()
				connectors_node.add_child(conn)
				connector_sprites[edge_key] = conn

	# 4. Central Core Heart Tile at (0, 0)
	if core_sprite == null and dag.nodes.has(dag.core):
		var c_spr = AnimatedSprite2D.new()
		c_spr.sprite_frames = SF_CORE
		c_spr.animation = "default"
		HexMath.apply_art_scale(c_spr)
		c_spr.position = HexMath.hex_to_pixel(dag.core)
		c_spr.z_as_relative = true
		c_spr.z_index = 2
		c_spr.play()
		connectors_node.add_child(c_spr)
		core_sprite = c_spr

	# 5. Centers (for PATH nodes) — prune centers that are no longer PATH
	for coord in center_sprites.keys():
		var keep: bool = dag.nodes.has(coord) and dag.nodes[coord].type == HexDAG.NodeType.PATH
		if not keep:
			center_sprites[coord].queue_free()
			center_sprites.erase(coord)

	for coord in dag.nodes.keys():
		var node = dag.nodes[coord]
		if node.type == HexDAG.NodeType.PATH:
			if spawner_sprites.has(coord):
				spawner_sprites[coord].queue_free()
				spawner_sprites.erase(coord)
			if not center_sprites.has(coord):
				var center_spr = AnimatedSprite2D.new()
				center_spr.sprite_frames = SF_CENTER
				center_spr.animation = "default"
				HexMath.apply_art_scale(center_spr)
				center_spr.position = HexMath.hex_to_pixel(coord)
				center_spr.z_as_relative = true
				center_spr.z_index = 2
				center_spr.play()
				connectors_node.add_child(center_spr)
				center_sprites[coord] = center_spr

	# 6. Frontier Spawner Tiles
	for coord in dag.spawners:
		var sp_type = dag.spawner_types.get(coord, GameBalance.SpawnerType.ACID)
		var sf = SF_SPAWNERS.get(sp_type, SF_SPAWNERS[GameBalance.SpawnerType.ACID])

		if not spawner_sprites.has(coord):
			var sp_spr = AnimatedSprite2D.new()
			sp_spr.sprite_frames = sf
			sp_spr.animation = "default"
			HexMath.apply_art_scale(sp_spr)
			sp_spr.position = HexMath.hex_to_pixel(coord)
			sp_spr.z_as_relative = true
			sp_spr.z_index = 2
			sp_spr.play()
			connectors_node.add_child(sp_spr)
			spawner_sprites[coord] = sp_spr
		elif spawner_sprites[coord].sprite_frames != sf:
			spawner_sprites[coord].sprite_frames = sf
			spawner_sprites[coord].play()

	for coord in spawner_sprites.keys():
		if not dag.spawners.has(coord):
			spawner_sprites[coord].queue_free()
			spawner_sprites.erase(coord)

func update_spawner_resource_states(_active_blobs: Array) -> void:
	# Keep spawners at full opacity (1.0 alpha) at all times
	for coord in spawner_sprites.keys():
		var sp = spawner_sprites[coord]
		if is_instance_valid(sp):
			sp.modulate = Color(1.0, 1.0, 1.0, 1.0)

func update_hover(coord: Vector2i, highlighted_type: int, active_defenses: Array, selected_tile: Vector2i = Vector2i(-999, -999)) -> void:
	## Dotted hover outline only. Range preview attaches to selected tile + type.
	if not hover_outline or dag == null:
		return

	hover_outline.position = HexMath.hex_to_pixel(coord)
	var node = dag.get_node(coord)
	# Hide hover outline on the already-selected tile (selection outline owns it)
	if selected_tile != Vector2i(-999, -999) and coord == selected_tile:
		hover_outline.visible = false
	elif node != null:
		hover_outline.visible = true
		hover_outline.modulate = Color(1.0, 1.0, 1.0, 1.0)
	elif dag.cached_boundary.has(coord):
		# Fog frontier is hoverable / selectable (info only)
		hover_outline.visible = true
		hover_outline.modulate = Color(0.85, 0.9, 1.0, 0.95)
	else:
		hover_outline.visible = false

	_apply_selection_range(selected_tile, highlighted_type, active_defenses)

func set_selected_defense_coord(p_coord: Vector2i, active_defenses: Array = []) -> void:
	# Deselect must clear range immediately (don't wait for context slide / next hover).
	if p_coord == Vector2i(-999, -999):
		clear_selection_overlays(active_defenses)
		return
	selected_defense_coord = p_coord
	var on_board := dag != null and (dag.nodes.has(selected_defense_coord) or dag.cached_boundary.has(selected_defense_coord))
	if selection_outline:
		if on_board:
			selection_outline.position = HexMath.hex_to_pixel(selected_defense_coord)
			selection_outline.modulate = Color(1.0, 1.0, 1.0, 1.0)
			selection_outline.visible = true
		else:
			selection_outline.visible = false
	if dag and dag.nodes.has(selected_defense_coord):
		var node = dag.get_node(selected_defense_coord)
		if node and node.type == HexDAG.NodeType.DEFENSE:
			_hide_preview_range()
			for d in active_defenses:
				if is_instance_valid(d):
					d.set_highlight(d.coord == selected_defense_coord)
		elif node and node.type == HexDAG.NodeType.GROUND:
			for d in active_defenses:
				if is_instance_valid(d):
					d.set_highlight(false)
		else:
			_hide_preview_range()
			for d in active_defenses:
				if is_instance_valid(d):
					d.set_highlight(false)
	else:
		_hide_preview_range()
		for d in active_defenses:
			if is_instance_valid(d):
				d.set_highlight(false)

func clear_selection_overlays(active_defenses: Array = []) -> void:
	## Instant clear — call on deselect/sell before any UI tween.
	selected_defense_coord = Vector2i(-999, -999)
	if selection_outline:
		selection_outline.visible = false
	_hide_preview_range()
	for d in active_defenses:
		if is_instance_valid(d):
			d.set_highlight(false)
			d.set_merge_preview(null)

func _apply_selection_range(selected_tile: Vector2i, highlighted_type: int, active_defenses: Array) -> void:
	var has_selection := selected_tile != Vector2i(-999, -999) and dag != null and dag.nodes.has(selected_tile)
	if not has_selection:
		_hide_preview_range()
		for d in active_defenses:
			if is_instance_valid(d):
				d.set_highlight(false)
		return

	var sel_node = dag.get_node(selected_tile)
	if sel_node == null:
		_hide_preview_range()
		for d in active_defenses:
			if is_instance_valid(d):
				d.set_highlight(false)
		return

	if sel_node.type == HexDAG.NodeType.GROUND and highlighted_type >= 0:
		if is_instance_valid(_previewed_defense):
			_previewed_defense.set_merge_preview(null)
			_previewed_defense = null
			_previewed_donor_type = -1
		_update_preview_range(selected_tile, highlighted_type)
		var place_attrs := DefenseAttributes.new()
		place_attrs.base_archetype = highlighted_type
		place_attrs.merge_level = 1
		_update_preview_ghost(selected_tile, place_attrs)
		for d in active_defenses:
			if is_instance_valid(d):
				d.set_highlight(false)
	elif sel_node.type == HexDAG.NodeType.DEFENSE:
		if preview_range_sprite:
			preview_range_sprite.visible = false
		if preview_ghost:
			preview_ghost.visible = false
		var target_def: Defense = null
		for d in active_defenses:
			if is_instance_valid(d):
				d.set_highlight(d.coord == selected_tile)
				if d.coord == selected_tile:
					target_def = d
				else:
					d.set_merge_preview(null)
		if target_def and target_def.attributes and target_def.attributes.merge_level < 3 and highlighted_type >= 0:
			if _previewed_defense != target_def or _previewed_donor_type != highlighted_type:
				if is_instance_valid(_previewed_defense) and _previewed_defense != target_def:
					_previewed_defense.set_merge_preview(null)
				var base_attrs: DefenseAttributes = target_def._saved_attrs_for_preview if target_def._saved_attrs_for_preview != null else target_def.attributes
				var merge_attrs := DefenseAttributes.new()
				merge_attrs.base_archetype = base_attrs.base_archetype
				merge_attrs.merge_level = base_attrs.merge_level + 1
				merge_attrs.donor_1 = base_attrs.donor_1
				merge_attrs.donor_2 = base_attrs.donor_2
				if merge_attrs.donor_1 == -1:
					merge_attrs.donor_1 = highlighted_type
				else:
					merge_attrs.donor_2 = highlighted_type
				_previewed_defense = target_def
				_previewed_donor_type = highlighted_type
				target_def.set_merge_preview(merge_attrs)
		elif target_def:
			target_def.set_merge_preview(null)
			if _previewed_defense == target_def:
				_previewed_defense = null
				_previewed_donor_type = -1
	else:
		_hide_preview_range()
		for d in active_defenses:
			if is_instance_valid(d):
				d.set_highlight(false)

func _hide_preview_range() -> void:
	if preview_range_sprite:
		preview_range_sprite.visible = false
	_hide_preview_ghost()

func _hide_preview_ghost() -> void:
	if preview_ghost:
		preview_ghost.visible = false
	if is_instance_valid(_previewed_defense):
		_previewed_defense.set_merge_preview(null)
		_previewed_defense = null
		_previewed_donor_type = -1

func get_preview_idle_state() -> Dictionary:
	if preview_ghost == null:
		return {}
	var rot := preview_ghost.head_pivot.rotation if preview_ghost.head_pivot else 0.0
	return {
		"rotation": rot,
		"target_angle_rad": preview_ghost.target_angle_rad,
	}

func _update_preview_ghost(center_coord: Vector2i, attrs: DefenseAttributes) -> void:
	if preview_ghost == null or attrs == null:
		return
	var target_pos := HexMath.hex_to_pixel(center_coord)
	if (
		preview_ghost.visible
		and preview_ghost.position == target_pos
		and preview_ghost.attributes != null
		and preview_ghost.attributes.base_archetype == attrs.base_archetype
		and preview_ghost.attributes.merge_level == attrs.merge_level
	):
		return
	preview_ghost.attributes = attrs
	preview_ghost._update_merge_visuals()
	preview_ghost.position = target_pos
	preview_ghost.visible = true

func _update_preview_range(center_coord: Vector2i, selected_defense_type: int) -> void:
	if not preview_range_sprite or selected_defense_type == -1:
		_hide_preview_range()
		return

	var range_tiles: float = GameBalance.get_defense_stat(selected_defense_type, "range_tiles", 3.5)
	var min_range_tiles: float = GameBalance.get_defense_stat(selected_defense_type, "min_range_tiles", 0.0)

	var center_pos = HexMath.hex_to_pixel(center_coord)
	var indicator_radius = HexMath.range_to_indicator_radius(range_tiles)
	var inner_radius := 0.0
	if min_range_tiles > 0.0:
		inner_radius = HexMath.range_to_indicator_radius(min_range_tiles)
	var col := Color(0.4, 0.85, 1.0, 0.9)
	match selected_defense_type:
		0:
			col = Color(1.0, 0.85, 0.2, 0.9)
		1:
			col = Color(1.0, 0.4, 0.15, 0.9)
		2:
			col = Color(0.05, 0.9, 0.55, 0.9)
		3:
			col = Color(0.75, 0.45, 1.0, 0.9)
		4:
			col = Color(0.96, 0.62, 0.04, 0.9)

	preview_range_sprite.position = center_pos
	# Annular band preview: dashed range ring with matching dash pitch
	preview_range_sprite.configure(indicator_radius, col, false, inner_radius, true)
	preview_range_sprite.visible = true

func flash_core_damage() -> void:
	if core_sprite:
		core_sprite.modulate = Color(2.5, 0.3, 0.3, 1.0)
		var t_core = create_tween()
		t_core.tween_property(core_sprite, "modulate", Color.WHITE, 0.30)
