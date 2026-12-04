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
const SF_SPORES: Dictionary = {
	GameBalance.SpawnerType.ACID: preload("res://assets/animations/spawner_acid.tres"),
	GameBalance.SpawnerType.MAGMA: preload("res://assets/animations/spawner_magma.tres"),
	GameBalance.SpawnerType.VOID: preload("res://assets/animations/spawner_void.tres"),
	GameBalance.SpawnerType.CRYSTAL: preload("res://assets/animations/spawner_crystal.tres"),
	GameBalance.SpawnerType.FISSION: preload("res://assets/animations/spawner_spore.tres"),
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
var preview: BoardPreview = null
var selected_defense_coord: Vector2i = Vector2i.ZERO
var _has_selected_defense: bool = false

var dag: HexDAG = null
var selection_ranges_enabled: bool = true
var build_preview_enabled: bool = true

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

	preview = BoardPreview.new()
	add_child(preview)

func clear_board() -> void:
	clear_selection_overlays()
	if hover_outline:
		hover_outline.hide()
	if tiles_node:
		for child in tiles_node.get_children():
			if child is CanvasItem:
				child.hide()
			child.queue_free()
	if connectors_node:
		for child in connectors_node.get_children():
			if child is CanvasItem:
				child.hide()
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
		var desired_tex = TEX_PATH if (node.type == HexDAG.NodeType.ROUTE or node.type == HexDAG.NodeType.CORE) else TEX_GROUND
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
		var keep: bool = dag.nodes.has(coord) and dag.nodes[coord].type == HexDAG.NodeType.ROUTE
		if not keep:
			center_sprites[coord].queue_free()
			center_sprites.erase(coord)

	for coord in dag.nodes.keys():
		var node = dag.nodes[coord]
		if node.type == HexDAG.NodeType.ROUTE:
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
	for coord in spawner_sprites.keys():
		if not dag.spawners.has(coord):
			spawner_sprites[coord].queue_free()
			spawner_sprites.erase(coord)
	for coord in dag.spawners:
		var sp_type = dag.spawner_types.get(coord, GameBalance.SpawnerType.ACID)
		var sf = SF_SPORES.get(sp_type, SF_SPORES[GameBalance.SpawnerType.ACID])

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

func clear_hover() -> void:
	if hover_outline:
		hover_outline.visible = false

func update_hover(coord: Vector2i, highlighted_type: int, active_defenses: Array, selected_tile: Vector2i = Vector2i.ZERO, has_selection: bool = false) -> void:
	## Dotted hover outline only. Range preview attaches to selected tile + type.
	if not hover_outline or dag == null:
		return

	hover_outline.position = HexMath.hex_to_pixel(coord)
	var node = dag.get_node(coord)
	# Hide hover outline on the already-selected tile (selection outline owns it)
	if has_selection and coord == selected_tile:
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
	if dag == null or not dag.nodes.has(p_coord):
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
					d.set_highlight(selection_ranges_enabled and d.coord == selected_defense_coord)
		elif node and node.type == HexDAG.NodeType.FOUNDATION:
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
	## Instant clear — call on deselect/recycle before any UI tween.
	selected_defense_coord = Vector2i.ZERO
	_has_selected_defense = false
	if selection_outline:
		selection_outline.visible = false
	_hide_preview_range()
	for d in active_defenses:
		if is_instance_valid(d):
			d.set_highlight(false)
			d.set_merge_preview(null)

func _apply_selection_range(selected_tile: Vector2i, highlighted_type: int, active_defenses: Array) -> void:
	if not selection_ranges_enabled:
		_hide_preview_range()
		for defense in active_defenses:
			if is_instance_valid(defense):
				defense.set_highlight(false)
		return
	if preview:
		preview.update_selection(dag, selected_tile, highlighted_type, active_defenses, build_preview_enabled)

func _hide_preview_range() -> void:
	if preview:
		preview.clear()

func get_preview_idle_state(coord: Vector2i, defense_type: int) -> Dictionary:
	return preview.get_ghost_idle_state(coord, defense_type) if preview else {}

func flash_core_damage() -> void:
	if core_sprite:
		core_sprite.modulate = Color(2.5, 0.3, 0.3, 1.0)
		var t_core = create_tween()
		t_core.tween_property(core_sprite, "modulate", Color.WHITE, 0.30)
