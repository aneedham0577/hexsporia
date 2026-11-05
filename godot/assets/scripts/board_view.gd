class_name BoardView
extends Node2D

## BoardView:
## Manages all visual tiles, connectors, center hubs, frontier spawners,
## and hover/range preview overlays for the HexDAG.

# Preloaded Tile Textures
const TEX_GROUND: Texture2D = preload("res://assets/sprites/tile_ground/sheet.png")
const TEX_PATH: Texture2D = preload("res://assets/sprites/tile_path/sheet.png")
const TEX_FOG: Texture2D = preload("res://assets/sprites/tile_fog/sheet.png")

# Preloaded Overlay Textures
const TEX_HOVER_VALID: Texture2D = preload("res://assets/sprites/overlay_hover_valid/sheet.png")
const TEX_HOVER_INVALID: Texture2D = preload("res://assets/sprites/overlay_hover_invalid/sheet.png")
const TEX_SELECTION: Texture2D = preload("res://assets/sprites/overlay_selection/sheet.png")

# Preloaded Animations
const SF_CORE: SpriteFrames = preload("res://assets/animations/core_nucleus.tres")
const SF_SPAWNERS: Dictionary = {
	GameBalance.SpawnerType.ACID: preload("res://assets/animations/spawner_acid.tres"),
	GameBalance.SpawnerType.MAGMA: preload("res://assets/animations/spawner_magma.tres"),
	GameBalance.SpawnerType.VOID: preload("res://assets/animations/spawner_void.tres"),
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

# Overlays
var hover_overlay: Sprite2D = null
var preview_range_line: Line2D = null
var preview_min_range_line: Line2D = null

var dag: HexDAG = null

func setup(p_dag: HexDAG, p_tiles_node: Node2D, p_connectors_node: Node2D) -> void:
	dag = p_dag
	tiles_node = p_tiles_node
	connectors_node = p_connectors_node

	_setup_overlays()

func _setup_overlays() -> void:
	hover_overlay = Sprite2D.new()
	hover_overlay.texture = TEX_HOVER_VALID
	hover_overlay.visible = false
	hover_overlay.z_as_relative = false
	hover_overlay.z_index = 28
	add_child(hover_overlay)

	preview_range_line = Line2D.new()
	preview_range_line.width = 1.5
	preview_range_line.default_color = Color(1.0, 1.0, 1.0, 0.4)
	preview_range_line.z_as_relative = false
	preview_range_line.z_index = 28
	preview_range_line.visible = false
	add_child(preview_range_line)

	preview_min_range_line = Line2D.new()
	preview_min_range_line.width = 1.5
	preview_min_range_line.default_color = Color(1.0, 0.25, 0.2, 0.4)
	preview_min_range_line.z_as_relative = false
	preview_min_range_line.z_index = 28
	preview_min_range_line.visible = false
	add_child(preview_min_range_line)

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
			tile.position = HexMath.hex_to_pixel(fog_c)
			tiles_node.add_child(tile)
			fog_sprites[fog_c] = tile

	# 2. Base Ground & Path Tiles
	for coord in dag.nodes.keys():
		var node = dag.nodes[coord]
		var desired_tex = TEX_PATH if (node.type == HexDAG.NodeType.PATH or node.type == HexDAG.NodeType.CORE) else TEX_GROUND
		if not tile_sprites.has(coord):
			var tile = Sprite2D.new()
			tile.texture = desired_tex
			tile.position = HexMath.hex_to_pixel(coord)
			tiles_node.add_child(tile)
			tile_sprites[coord] = tile
		elif tile_sprites[coord].texture != desired_tex:
			tile_sprites[coord].texture = desired_tex

	# 3. Path Connectors between nodes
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
		c_spr.position = HexMath.hex_to_pixel(dag.core)
		c_spr.z_as_relative = true
		c_spr.z_index = 2
		c_spr.play()
		connectors_node.add_child(c_spr)
		core_sprite = c_spr

	# 5. Centers (for PATH nodes)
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

func update_hover(coord: Vector2i, selected_defense_type: int, active_defenses: Array) -> void:
	if not hover_overlay or dag == null:
		return

	# If no defense is selected, hide all overlays and preview ranges
	if selected_defense_type == -1:
		hover_overlay.visible = false
		_hide_preview_range()
		for d in active_defenses:
			if is_instance_valid(d):
				d.set_highlight(false)
		return

	hover_overlay.position = HexMath.hex_to_pixel(coord)
	var node = dag.get_node(coord)

	if node != null:
		hover_overlay.visible = true
		if node.type == HexDAG.NodeType.GROUND:
			hover_overlay.texture = TEX_HOVER_VALID
			_update_preview_range(coord, selected_defense_type)
		elif node.type == HexDAG.NodeType.DEFENSE:
			hover_overlay.texture = TEX_SELECTION
			_hide_preview_range()
		else:
			hover_overlay.texture = TEX_HOVER_INVALID
			_hide_preview_range()
	elif dag.cached_boundary.has(coord):
		hover_overlay.visible = true
		hover_overlay.texture = TEX_HOVER_INVALID
		_hide_preview_range()
	else:
		hover_overlay.visible = false
		_hide_preview_range()

	# Show range indicator when hovering an existing defense while in build/merge mode
	for d in active_defenses:
		if is_instance_valid(d):
			d.set_highlight(d.coord == coord)

func _hide_preview_range() -> void:
	if preview_range_line:
		preview_range_line.visible = false
	if preview_min_range_line:
		preview_min_range_line.visible = false

func _update_preview_range(center_coord: Vector2i, selected_defense_type: int) -> void:
	if not preview_range_line or selected_defense_type == -1:
		_hide_preview_range()
		return

	var range_tiles: float = GameBalance.get_defense_stat(selected_defense_type, "range_tiles", 3.5)
	var min_range_tiles: float = GameBalance.get_defense_stat(selected_defense_type, "min_range_tiles", 0.0)

	var center_pos = HexMath.hex_to_pixel(center_coord)
	var indicator_radius = HexMath.range_to_indicator_radius(range_tiles)

	preview_range_line.clear_points()
	for i in range(7):
		var angle_rad = deg_to_rad(60.0 * (i % 6) - 90.0)
		var pt = center_pos + Vector2(cos(angle_rad), sin(angle_rad)) * indicator_radius
		preview_range_line.add_point(pt)
	preview_range_line.visible = true

	if min_range_tiles > 0.0 and preview_min_range_line:
		var min_radius = HexMath.range_to_indicator_radius(min_range_tiles)
		preview_min_range_line.clear_points()
		for i in range(7):
			var angle_rad = deg_to_rad(60.0 * (i % 6) - 90.0)
			var pt = center_pos + Vector2(cos(angle_rad), sin(angle_rad)) * min_radius
			preview_min_range_line.add_point(pt)
		preview_min_range_line.visible = true
	elif preview_min_range_line:
		preview_min_range_line.visible = false

func flash_core_damage() -> void:
	if core_sprite:
		core_sprite.modulate = Color(2.5, 0.3, 0.3, 1.0)
		var t_core = create_tween()
		t_core.tween_property(core_sprite, "modulate", Color.WHITE, 0.30)
