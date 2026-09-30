extends Node2D

@onready var graph_root: Node2D = $Graph
@onready var tiles_node: Node2D = $Graph/Tiles
@onready var connectors_node: Node2D = $Graph/Connectors
@onready var defenses_node: Node2D = $Graph/Defenses
@onready var enemies_node: Node2D = $Graph/Enemies
@onready var effects_node: Node2D = $Graph/Effects

# Preloaded Tile Textures
var tex_ground: Texture2D = preload("res://assets/sprites/tile_ground/sheet.png")
var tex_path: Texture2D = preload("res://assets/sprites/tile_path/sheet.png")
var tex_fog: Texture2D = preload("res://assets/sprites/tile_fog/sheet.png")

# Preloaded Tower Base Textures
var tex_turret_base: Texture2D = preload("res://assets/sprites/tower_turret_base/sheet.png")
var tex_artillery_base: Texture2D = preload("res://assets/sprites/tower_artillery_base/sheet.png")
var tex_pylon_base: Texture2D = preload("res://assets/sprites/tower_pylon_base/sheet.png")

# Preloaded Overlay Textures
var tex_hover_valid: Texture2D = preload("res://assets/sprites/overlay_hover_valid/sheet.png")
var tex_hover_invalid: Texture2D = preload("res://assets/sprites/overlay_hover_invalid/sheet.png")
var tex_selection: Texture2D = preload("res://assets/sprites/overlay_selection/sheet.png")
var hover_overlay: Sprite2D

# Preloaded SpriteFrames Resources (.tres)
const SF_CORE: SpriteFrames = preload("res://assets/animations/core_nucleus.tres")
const SF_CONNECTOR: SpriteFrames = preload("res://assets/animations/path_connector.tres")
const SF_CENTER: SpriteFrames = preload("res://assets/animations/path_seg_center.tres")

const SF_SPAWNERS: Array[SpriteFrames] = [
	preload("res://assets/animations/spawner_acid.tres"),
	preload("res://assets/animations/spawner_magma.tres"),
	preload("res://assets/animations/spawner_void.tres")
]

const SF_TOWERS: Array[SpriteFrames] = [
	preload("res://assets/animations/tower_turret.tres"),
	preload("res://assets/animations/tower_artillery.tres"),
	preload("res://assets/animations/tower_pylon.tres")
]

const SF_SLIMES: Dictionary = {
	"slime_acid": preload("res://assets/animations/slime_acid.tres"),
	"slime_magma": preload("res://assets/animations/slime_magma.tres"),
	"slime_void": preload("res://assets/animations/slime_void.tres"),
}

const SF_POPS: Dictionary = {
	"slime_acid": preload("res://assets/animations/slime_acid_pop.tres"),
	"slime_magma": preload("res://assets/animations/slime_magma_pop.tres"),
	"slime_void": preload("res://assets/animations/slime_void_pop.tres"),
	"slime_pop": preload("res://assets/animations/slime_pop.tres"),
}

var dag: HexDAG
var camera: CameraController

# Selection & Build State
var selected_defense_type: int = Defense.Type.TURRET
var preview_range_line: Line2D

# Dedicated HUD UI Instance
const HUD_SCENE: PackedScene = preload("res://assets/scenes/ui/hud.tscn")
var hud: HUD = null

# Active Entities
var active_enemies: Array[Enemy] = []
var active_defenses: Array[Defense] = []

# Core Status & VFX
var core_sprite: AnimatedSprite2D = null
var core_health: int = 100
var core_max_health: int = 100

# Per-Spawner Spawning Timers (each spawner fires every 3 to 5 seconds)
var spawner_timers: Dictionary = {}
var spawner_delays: Dictionary = {}

func _ready() -> void:
	# Enforce absolute global render layer hierarchy
	tiles_node.z_as_relative = false
	tiles_node.z_index = 0

	connectors_node.z_as_relative = false
	connectors_node.z_index = 10

	defenses_node.z_as_relative = false
	defenses_node.z_index = 20

	enemies_node.z_as_relative = false
	enemies_node.z_index = 30

	effects_node.z_as_relative = false
	effects_node.z_index = 40

	# Add dedicated CameraController
	camera = CameraController.new()
	camera.hex_clicked.connect(_on_hex_clicked)
	camera.hex_hovered.connect(_on_hex_hovered)
	add_child(camera)

	# Hover & Selection Overlay Sprite
	hover_overlay = Sprite2D.new()
	hover_overlay.texture = tex_hover_valid
	hover_overlay.z_as_relative = false
	hover_overlay.z_index = 25 # Above connectors, below projectile lines
	hover_overlay.visible = false
	add_child(hover_overlay)

	# Preview Range Indicator
	preview_range_line = Line2D.new()
	preview_range_line.z_as_relative = false
	preview_range_line.z_index = 27
	preview_range_line.width = 1.5
	preview_range_line.visible = false
	add_child(preview_range_line)

	# Dedicated HUD UI
	hud = HUD_SCENE.instantiate()
	hud.defense_selected.connect(_on_hud_defense_selected)
	add_child(hud)
	hud.update_selection(selected_defense_type)
	hud.update_core_health(core_health, core_max_health)

	# Initialize DAG
	dag = HexDAG.new(1)
	rebuild_board()

func rebuild_board() -> void:
	# Clear previous nodes
	for child in tiles_node.get_children():
		child.queue_free()
	for child in connectors_node.get_children():
		child.queue_free()
	for child in defenses_node.get_children():
		child.queue_free()
	active_defenses.clear()
	core_health = core_max_health
	_update_core_health_display()

	# Initialize per-spawner random timers (each spawner runs on a 3 to 5 second interval)
	spawner_timers.clear()
	spawner_delays.clear()
	for sp in dag.spawners:
		spawner_timers[sp] = randf_range(0.0, 2.0)
		spawner_delays[sp] = randf_range(3.0, 5.0)

	# 1. Base Boundary / Fog Tiles
	for fog_coord in dag.cached_boundary.keys():
		var tile = Sprite2D.new()
		tile.texture = tex_fog
		tile.position = HexMath.hex_to_pixel(fog_coord)
		tiles_node.add_child(tile)

	# 2. Base Ground & Path Tiles
	for coord in dag.nodes.keys():
		var node = dag.nodes[coord]
		var tile = Sprite2D.new()
		if node.type == HexDAG.NodeType.PATH or node.type == HexDAG.NodeType.SPAWNER:
			tile.texture = tex_path
		else:
			tile.texture = tex_ground
		tile.position = HexMath.hex_to_pixel(coord)
		tiles_node.add_child(tile)

	# 3. Path Connectors between nodes
	for u in dag.dag.keys():
		var p1 = HexMath.hex_to_pixel(u)
		for v in dag.dag[u]:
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

	# 4. Spawners, Centers, Core & Defenses
	for coord in dag.nodes.keys():
		var node = dag.nodes[coord]
		var pos = HexMath.hex_to_pixel(coord)

		if node.type == HexDAG.NodeType.CORE:
			var core_spr = AnimatedSprite2D.new()
			core_spr.sprite_frames = SF_CORE
			core_spr.animation = "default"
			core_spr.position = pos
			core_spr.z_as_relative = true
			core_spr.z_index = 2 # Strictly above connectors
			core_spr.play()
			connectors_node.add_child(core_spr)
			core_sprite = core_spr
		elif node.type == HexDAG.NodeType.SPAWNER:
			var sp_spr = AnimatedSprite2D.new()
			sp_spr.sprite_frames = SF_SPAWNERS[node.sub_type % SF_SPAWNERS.size()]
			sp_spr.animation = "default"
			sp_spr.position = pos
			sp_spr.z_as_relative = true
			sp_spr.z_index = 2 # Strictly above connectors
			sp_spr.play()
			connectors_node.add_child(sp_spr)
		elif node.type == HexDAG.NodeType.PATH:
			var center_spr = AnimatedSprite2D.new()
			center_spr.sprite_frames = SF_CENTER
			center_spr.animation = "default"
			center_spr.position = pos
			center_spr.z_as_relative = true
			center_spr.z_index = 2 # Strictly above connectors
			center_spr.play()
			connectors_node.add_child(center_spr)
		elif node.type == HexDAG.NodeType.DEFENSE:
			_spawn_defense_instance(coord, node.sub_type)

	if camera:
		_update_hover_overlay(camera.selector_coord)

func _spawn_defense_instance(coord: Vector2i, sub_type: int) -> void:
	var def = Defense.new()
	var base_tex = tex_turret_base
	var head_sf = SF_TOWERS[0]

	if sub_type == 1:
		base_tex = tex_artillery_base
		head_sf = SF_TOWERS[1]
	elif sub_type == 2:
		base_tex = tex_pylon_base
		head_sf = SF_TOWERS[2]

	def.setup(coord, sub_type, base_tex, head_sf)
	def.projectile_fired.connect(_on_defense_projectile_fired)
	defenses_node.add_child(def)
	active_defenses.append(def)

func _process(delta: float) -> void:
	# 1. Independent Spawner Timers (each spawner runs on its own 3.0 to 5.0 second interval)
	for sp in dag.spawners:
		var cur_t = spawner_timers.get(sp, 0.0) + delta
		var delay = spawner_delays.get(sp, 4.0)
		if cur_t >= delay:
			spawner_timers[sp] = 0.0
			spawner_delays[sp] = randf_range(3.0, 5.0)
			_spawn_enemy_from_spawner(sp)
		else:
			spawner_timers[sp] = cur_t

	# 2. Advance Enemies
	var surviving: Array[Enemy] = []
	for e in active_enemies:
		if is_instance_valid(e):
			e.advance(delta, dag)
			if is_instance_valid(e) and not e.is_queued_for_deletion():
				surviving.append(e)
	active_enemies = surviving

	# 3. Update Defenses
	for d in active_defenses:
		if is_instance_valid(d):
			d.update_combat(delta, active_enemies)

func _spawn_enemy_from_spawner(sp_coord: Vector2i) -> void:
	var targets = dag.dag.get(sp_coord, [])
	if targets.is_empty():
		return
	var next_node = targets.pick_random()

	var types = ["slime_acid", "slime_magma", "slime_void"]
	var sp_node = dag.get_node(sp_coord)
	var type_name = types[sp_node.sub_type % types.size()]

	var enemy = Enemy.new()
	enemy.setup(type_name, sp_coord, next_node, SF_SLIMES[type_name])
	enemy.died.connect(_on_enemy_died)
	enemy.reached_core_target.connect(_on_enemy_reached_core)
	enemies_node.add_child(enemy)
	active_enemies.append(enemy)

func _on_enemy_reached_core(enemy: Enemy) -> void:
	if not is_instance_valid(enemy):
		return

	var dmg = 10
	match enemy.slime_type:
		"slime_acid":
			dmg = 10
		"slime_magma":
			dmg = 25
		"slime_void":
			dmg = 15

	core_health = max(0, core_health - dmg)
	_update_core_health_display()

	var core_px = HexMath.hex_to_pixel(dag.core)

	# 1. Camera Impact Trauma Shake
	if camera:
		camera.shake(0.35 if enemy.slime_type != "slime_magma" else 0.55)

	# 2. Corrosive Splat Burst at Core Hex edge
	var pop_sf = SF_POPS.get(enemy.slime_type, SF_POPS["slime_pop"])
	var pop = AnimatedSprite2D.new()
	pop.sprite_frames = pop_sf
	pop.animation = "default"
	var impact_dir = (core_px - enemy.position).normalized()
	pop.position = enemy.position + impact_dir * 6.0
	pop.rotation_degrees = rad_to_deg(impact_dir.angle())
	pop.scale = Vector2(1.35, 1.35)
	effects_node.add_child(pop)
	pop.play()
	pop.animation_finished.connect(pop.queue_free)

	# 3. Core Nucleus Red Damage Flash
	if core_sprite:
		core_sprite.modulate = Color(2.5, 0.3, 0.3, 1.0)
		var t_core = create_tween()
		t_core.tween_property(core_sprite, "modulate", Color.WHITE, 0.30)

func _on_enemy_died(enemy: Enemy) -> void:
	# Spawn slime-specific pop burst effect
	var pop_sf = SF_POPS.get(enemy.slime_type, SF_POPS["slime_pop"])
	var pop = AnimatedSprite2D.new()
	pop.sprite_frames = pop_sf
	pop.animation = "default"
	pop.position = enemy.position
	pop.rotation_degrees = randf_range(0.0, 360.0)
	effects_node.add_child(pop)
	pop.play()
	pop.animation_finished.connect(pop.queue_free)

func _on_defense_projectile_fired(origin: Vector2, target: Vector2, def_type: int) -> void:
	# Visual firing line / tracer
	var line = Line2D.new()
	line.width = 2.0
	line.add_point(origin)
	line.add_point(target)

	match def_type:
		Defense.Type.TURRET:
			line.default_color = Color(1.0, 0.85, 0.2, 0.9)
			line.width = 1.5
		Defense.Type.ARTILLERY:
			line.default_color = Color(1.0, 0.35, 0.1, 0.9)
			line.width = 3.0
		Defense.Type.PYLON:
			line.default_color = Color(0.3, 0.8, 1.0, 0.9)
			line.width = 2.5

	effects_node.add_child(line)

	var tween = create_tween()
	tween.tween_property(line, "modulate:a", 0.0, 0.15)
	tween.tween_callback(line.queue_free)

func _on_hud_defense_selected(type_idx: int) -> void:
	selected_defense_type = type_idx
	_update_hover_overlay(camera.selector_coord if camera else Vector2i.ZERO)

func _update_core_health_display() -> void:
	if hud:
		hud.update_core_health(core_health, core_max_health)

func _update_hud_display() -> void:
	if hud:
		hud.update_selection(selected_defense_type)

func _unhandled_input(event: InputEvent) -> void:
	# Advance DAG step forward (Space / Enter action)
	if event.is_action_pressed("space"):
		dag.step()
		rebuild_board()
		get_viewport().set_input_as_handled()
		return

	# Defense selection cycling (LB / RB, Q / E)
	if event.is_action_pressed("prev_defense"):
		selected_defense_type = (selected_defense_type - 1 + 3) % 3
		_update_hud_display()
		_update_hover_overlay(camera.selector_coord if camera else Vector2i.ZERO)
		get_viewport().set_input_as_handled()
		return
	elif event.is_action_pressed("next_defense"):
		selected_defense_type = (selected_defense_type + 1) % 3
		_update_hud_display()
		_update_hover_overlay(camera.selector_coord if camera else Vector2i.ZERO)
		get_viewport().set_input_as_handled()
		return

	# Direct selection (1, 2, 3) or DAG reset (Ctrl+1, Ctrl+2, Ctrl+3)
	if event is InputEventKey and event.pressed and not event.echo:
		if event.keycode in [KEY_1, KEY_KP_1]:
			if event.ctrl_pressed:
				dag.reset(1)
				rebuild_board()
			else:
				selected_defense_type = Defense.Type.TURRET
				_update_hud_display()
				_update_hover_overlay(camera.selector_coord if camera else Vector2i.ZERO)
			get_viewport().set_input_as_handled()
			return
		elif event.keycode in [KEY_2, KEY_KP_2]:
			if event.ctrl_pressed:
				dag.reset(2)
				rebuild_board()
			else:
				selected_defense_type = Defense.Type.ARTILLERY
				_update_hud_display()
				_update_hover_overlay(camera.selector_coord if camera else Vector2i.ZERO)
			get_viewport().set_input_as_handled()
			return
		elif event.keycode in [KEY_3, KEY_KP_3]:
			if event.ctrl_pressed:
				dag.reset(3)
				rebuild_board()
			else:
				selected_defense_type = Defense.Type.PYLON
				_update_hud_display()
				_update_hover_overlay(camera.selector_coord if camera else Vector2i.ZERO)
			get_viewport().set_input_as_handled()
			return

func _on_hex_clicked(clicked_hex: Vector2i) -> void:
	# Place currently selected defense on valid open hex
	if dag.place_defense(clicked_hex, selected_defense_type):
		rebuild_board()
		_update_hover_overlay(clicked_hex)

func _on_hex_hovered(hover_hex: Vector2i) -> void:
	_update_hover_overlay(hover_hex)

func _update_hover_overlay(coord: Vector2i) -> void:
	if not hover_overlay:
		return

	hover_overlay.position = HexMath.hex_to_pixel(coord)
	var node = dag.get_node(coord)

	if node != null:
		hover_overlay.visible = true
		if node.type == HexDAG.NodeType.GROUND:
			hover_overlay.texture = tex_hover_valid
			_update_preview_range(coord)
		elif node.type == HexDAG.NodeType.DEFENSE:
			hover_overlay.texture = tex_selection
			if preview_range_line:
				preview_range_line.visible = false
		else:
			hover_overlay.texture = tex_hover_invalid
			if preview_range_line:
				preview_range_line.visible = false
	elif dag.cached_boundary.has(coord):
		hover_overlay.visible = true
		hover_overlay.texture = tex_hover_invalid
		if preview_range_line:
			preview_range_line.visible = false
	else:
		hover_overlay.visible = false
		if preview_range_line:
			preview_range_line.visible = false

	# Show pointy-topped hexagon range indicator when hovering an existing defense
	for d in active_defenses:
		if is_instance_valid(d):
			d.set_highlight(d.coord == coord)

func _update_preview_range(coord: Vector2i) -> void:
	if not preview_range_line:
		return

	preview_range_line.position = HexMath.hex_to_pixel(coord)
	preview_range_line.clear_points()

	var radius: float = 110.0
	var col = Color(1.0, 0.85, 0.2, 0.6)
	match selected_defense_type:
		Defense.Type.TURRET:
			radius = 110.0
			col = Color(1.0, 0.85, 0.2, 0.6)
		Defense.Type.ARTILLERY:
			radius = 160.0
			col = Color(1.0, 0.4, 0.15, 0.6)
		Defense.Type.PYLON:
			radius = 100.0
			col = Color(0.3, 0.8, 1.0, 0.6)

	preview_range_line.default_color = col
	for i in range(7):
		var angle_rad = deg_to_rad(60.0 * (i % 6) - 90.0)
		preview_range_line.add_point(Vector2(cos(angle_rad), sin(angle_rad)) * radius)

	preview_range_line.visible = true
