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
	"slime_pop": preload("res://assets/animations/slime_pop.tres")
}

var dag: HexDAG
var camera: CameraController

# Active Entities
var active_enemies: Array[Enemy] = []
var active_defenses: Array[Defense] = []

var spawn_timer: float = 0.0
var spawn_interval: float = 2.0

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
	add_child(camera)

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
	# 1. Spawning
	spawn_timer += delta
	if spawn_timer >= spawn_interval:
		spawn_timer = 0.0
		_spawn_enemy()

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

func _spawn_enemy() -> void:
	if dag.spawners.is_empty():
		return
	var sp_coord = dag.spawners.pick_random()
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
	enemies_node.add_child(enemy)
	active_enemies.append(enemy)

func _on_enemy_died(enemy: Enemy) -> void:
	# Spawn slime_pop burst effect
	var pop = AnimatedSprite2D.new()
	pop.sprite_frames = SF_SLIMES["slime_pop"]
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

func _unhandled_input(event: InputEvent) -> void:
	# Advance DAG step forward (Space / Enter action)
	if event.is_action_pressed("space"):
		dag.step()
		rebuild_board()
		get_viewport().set_input_as_handled()
		return
	elif event is InputEventKey and event.pressed and not event.echo:
		if event.keycode in [KEY_1, KEY_KP_1]:
			dag.reset(1)
			rebuild_board()
		elif event.keycode in [KEY_2, KEY_KP_2]:
			dag.reset(2)
			rebuild_board()
		elif event.keycode in [KEY_3, KEY_KP_3]:
			dag.reset(3)
			rebuild_board()

func _on_hex_clicked(clicked_hex: Vector2i) -> void:
	# Place defense on valid open hex
	if dag.place_defense(clicked_hex, randi() % 3):
		rebuild_board()
