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

# Preloaded Overlay Textures
var tex_hover_valid: Texture2D = preload("res://assets/sprites/overlay_hover_valid/sheet.png")
var tex_hover_invalid: Texture2D = preload("res://assets/sprites/overlay_hover_invalid/sheet.png")
var tex_selection: Texture2D = preload("res://assets/sprites/overlay_selection/sheet.png")
var hover_overlay: Sprite2D

# Preloaded SpriteFrames Resources (.tres)
const SF_CORE: SpriteFrames = preload("res://assets/animations/core_nucleus.tres")
const SF_SPAWNERS: Dictionary = {
	GameBalance.SpawnerType.ACID: preload("res://assets/animations/spawner_acid.tres"),
	GameBalance.SpawnerType.MAGMA: preload("res://assets/animations/spawner_magma.tres"),
	GameBalance.SpawnerType.VOID: preload("res://assets/animations/spawner_void.tres"),
}
const SF_CONNECTOR: SpriteFrames = preload("res://assets/animations/path_connector.tres")
const SF_CENTER: SpriteFrames = preload("res://assets/animations/path_seg_center.tres")

# Preloaded Entity Scenes
const DEFENSE_SCENES: Array[PackedScene] = [
	preload("res://assets/scenes/entities/defenses/turret.tscn"),
	preload("res://assets/scenes/entities/defenses/artillery.tscn"),
	preload("res://assets/scenes/entities/defenses/pylon.tscn"),
]

const ENEMY_SCENES: Dictionary = {
	"slime_acid": preload("res://assets/scenes/entities/enemies/acid_slime.tscn"),
	"slime_magma": preload("res://assets/scenes/entities/enemies/magma_slime.tscn"),
	"slime_void": preload("res://assets/scenes/entities/enemies/void_slime.tscn"),
}

const SF_POPS: Dictionary = {
	"slime_acid": preload("res://assets/animations/slime_acid_pop.tres"),
	"slime_magma": preload("res://assets/animations/slime_magma_pop.tres"),
	"slime_void": preload("res://assets/animations/slime_void_pop.tres"),
	"slime_pop": preload("res://assets/animations/slime_pop.tres"),
}

const SF_EXPLOSION: SpriteFrames = preload("res://assets/animations/explosion.tres")
const SF_SPORE: SpriteFrames = preload("res://assets/animations/tile_spore.tres")
const TEX_BULLET: Texture2D = preload("res://assets/sprites/projectile_bullet/sheet.png")
const TEX_SHELL: Texture2D = preload("res://assets/sprites/projectile_shell/sheet.png")
const TEX_SHADOW: Texture2D = preload("res://assets/sprites/shadow_ellipse/sheet.png")

var dag: HexDAG
var camera: CameraController

# Selection & Build State
var selected_defense_type: int = Defense.Type.TURRET
var preview_range_line: Line2D
var preview_min_range_line: Line2D

# Dedicated HUD UI Instance
const HUD_SCENE: PackedScene = preload("res://assets/scenes/ui/hud.tscn")
var hud: HUD = null

# Active Entities
var active_enemies: Array[Enemy] = []
var active_defenses: Array[Defense] = []
var active_resource_blobs: Array[ResourceBlob] = []

# Discrete Tick Engine & Wave Manager
var tick_manager: TickManager = TickManager.new()
var wave_manager: WaveManager = null

# Wave & Core Status
var current_wave: int = 1
var is_wave_active: bool = false
var harvest_cleanup_timer: float = 0.0
const MAX_HARVEST_CLEANUP_SECONDS: float = 6.0 # Max time towers have to finish harvest after slimes are dead
var core_sprite: AnimatedSprite2D = null
var core_health: int = 100
var core_max_health: int = 100
var biomass: int = GameBalance.STARTING_BIOMATTER # Starting resource currency

# Board Visual Cache (enables O(1) incremental sync without teardown)
var tile_sprites: Dictionary = {}        # Vector2i -> Sprite2D
var fog_sprites: Dictionary = {}         # Vector2i -> Sprite2D
var connector_sprites: Dictionary = {}   # Vector4i -> AnimatedSprite2D
var center_sprites: Dictionary = {}      # Vector2i -> AnimatedSprite2D
var spawner_sprites: Dictionary = {}     # Vector2i -> AnimatedSprite2D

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
	AudioManager.register_camera(camera)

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

	preview_min_range_line = Line2D.new()
	preview_min_range_line.z_as_relative = false
	preview_min_range_line.z_index = 27
	preview_min_range_line.width = 1.5
	preview_min_range_line.visible = false
	add_child(preview_min_range_line)

	# Dedicated HUD UI
	hud = HUD_SCENE.instantiate()
	hud.defense_selected.connect(_on_hud_defense_selected)
	hud.start_wave_requested.connect(_on_start_wave_requested)
	add_child(hud)
	hud.update_selection(selected_defense_type)
	hud.update_spore_health(core_health, core_max_health, 1)

	# Initialize DAG with central spawner and outward spores
	dag = HexDAG.new(1)
	wave_manager = WaveManager.new(dag)
	if camera:
		camera.board_dag = dag
	rebuild_board()
	_update_hud_display()
	AudioManager.play_music.call_deferred("bgm_build_phase.wav", true)

func _clear_board_visuals() -> void:
	for child in tiles_node.get_children():
		child.queue_free()
	for child in connectors_node.get_children():
		child.queue_free()
	for child in defenses_node.get_children():
		child.queue_free()
	active_defenses.clear()
	tile_sprites.clear()
	fog_sprites.clear()
	connector_sprites.clear()
	center_sprites.clear()
	spawner_sprites.clear()
	core_sprite = null

func rebuild_board() -> void:
	sync_board()

func sync_board() -> void:
	# 1. Base Boundary / Fog Tiles
	for fog_c in fog_sprites.keys():
		if not dag.cached_boundary.has(fog_c):
			fog_sprites[fog_c].queue_free()
			fog_sprites.erase(fog_c)

	for fog_c in dag.cached_boundary.keys():
		if not fog_sprites.has(fog_c):
			var tile = Sprite2D.new()
			tile.texture = tex_fog
			tile.position = HexMath.hex_to_pixel(fog_c)
			tiles_node.add_child(tile)
			fog_sprites[fog_c] = tile

	# 2. Base Ground & Path Tiles
	for coord in dag.nodes.keys():
		var node = dag.nodes[coord]
		var desired_tex = tex_path if (node.type == HexDAG.NodeType.PATH or node.type == HexDAG.NodeType.CORE) else tex_ground
		if not tile_sprites.has(coord):
			var tile = Sprite2D.new()
			tile.texture = desired_tex
			tile.position = HexMath.hex_to_pixel(coord)
			tiles_node.add_child(tile)
			tile_sprites[coord] = tile
		elif tile_sprites[coord].texture != desired_tex:
			tile_sprites[coord].texture = desired_tex

	# 3. Path Connectors between nodes (oriented along edge direction inward)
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
		c_spr.z_index = 2 # Strictly above connectors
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

	# 7. Defenses (only spawn if not already active)
	var active_coords: Dictionary = {}
	for d in active_defenses:
		if is_instance_valid(d):
			active_coords[d.coord] = true

	for coord in dag.nodes.keys():
		var node = dag.nodes[coord]
		if node.type == HexDAG.NodeType.DEFENSE and not active_coords.has(coord):
			_spawn_defense_instance(coord, node.sub_type)

	_refresh_hover_overlay()
	_update_hud_display()

func reset_board(num_branches: int) -> void:
	for e in active_enemies:
		if is_instance_valid(e):
			e.queue_free()
	active_enemies.clear()

	for child in enemies_node.get_children():
		child.queue_free()

	for child in effects_node.get_children():
		child.queue_free()

	core_health = core_max_health
	biomass = GameBalance.STARTING_BIOMATTER
	_update_spore_health_display()

	current_wave = 1
	is_wave_active = false
	if wave_manager:
		wave_manager.reset()

	_clear_board_visuals()
	dag.reset(num_branches)
	if camera:
		camera.reset_camera(true)
	rebuild_board()

func _refresh_hover_overlay() -> void:
	if not camera:
		_update_hover_overlay(Vector2i.ZERO)
		return
	if camera.is_gamepad_mode:
		if camera.board_dag and not camera.board_dag.nodes.has(camera.selector_coord):
			camera.selector_coord = camera._get_nearest_valid_tile(camera.selector_coord)
	else:
		camera.selector_coord = HexMath.pixel_to_hex(camera.get_global_mouse_position())
	_update_hover_overlay(camera.selector_coord)

func _spawn_defense_instance(coord: Vector2i, sub_type: int) -> void:
	var def: Defense = null
	if sub_type >= 0 and sub_type < DEFENSE_SCENES.size():
		def = DEFENSE_SCENES[sub_type].instantiate()
	else:
		def = Defense.new()

	defenses_node.add_child(def)
	def.setup(coord, sub_type)
	def.projectile_fired.connect(_on_defense_projectile_fired)
	active_defenses.append(def)

func _process(delta: float) -> void:
	# Run fixed 20 TPS deterministic simulation ticks
	var ticks_to_run = tick_manager.update(delta)
	for t in range(ticks_to_run):
		_simulation_tick()

func _simulation_tick() -> void:
	var tick_dt = TickManager.TICK_DURATION

	# 1. Wave Manager Convergent Spawning
	if is_wave_active and wave_manager:
		var due_events = wave_manager.advance_tick()
		for ev in due_events:
			_spawn_enemy_from_frontier(ev)

		if wave_manager.is_spawning_complete() and active_enemies.is_empty():
			# Check if any remaining resource blobs can be harvested by nearby defenses
			var any_blob_harvestable: bool = false
			if not active_resource_blobs.is_empty():
				for d in active_defenses:
					if is_instance_valid(d) and (d.is_targeting_blob() or d.can_reach_any_blob(active_resource_blobs)):
						any_blob_harvestable = true
						break

			if any_blob_harvestable and harvest_cleanup_timer < MAX_HARVEST_CLEANUP_SECONDS:
				harvest_cleanup_timer += tick_dt
			else:
				_on_wave_cleared()

	# 2. Advance Enemies in discrete ticks
	var surviving: Array[Enemy] = []
	for e in active_enemies:
		if is_instance_valid(e):
			e.advance_tick(tick_dt, dag)
			if is_instance_valid(e) and not e.is_queued_for_deletion():
				surviving.append(e)
	active_enemies = surviving

	# 3. Update Defenses in discrete ticks
	for d in active_defenses:
		if is_instance_valid(d):
			d.update_combat(tick_dt, active_enemies, active_resource_blobs)

	if is_wave_active:
		var remaining_spawns = wave_manager.get_remaining_spawns_count() if wave_manager else 0
		var display_wave = maxi(1, dag.step_count) if dag else 1
		hud.update_wave_status(display_wave, true, remaining_spawns, active_enemies.size())

func _on_start_wave_requested() -> void:
	if is_wave_active:
		return
	is_wave_active = true
	harvest_cleanup_timer = 0.0
	AudioManager.play_sfx("wave_start")
	AudioManager.play_music("bgm_wave_combat.wav", true)
	var wave_num = maxi(1, dag.step_count) if dag else 1
	if wave_manager:
		wave_manager.prepare_wave(wave_num)

	# Spawn harvestable resource blobs on all active frontier spawner tiles
	_spawn_wave_resource_blobs(wave_num)

	hud.update_wave_status(wave_num, true, wave_manager.get_remaining_spawns_count() if wave_manager else 0, 0)

func _spawn_wave_resource_blobs(wave_num: int) -> void:
	# Clean up any leftover blobs
	for b in active_resource_blobs:
		if is_instance_valid(b):
			b.queue_free()
	active_resource_blobs.clear()

	if dag == null:
		return

	# Blob HP scales gently with wave number: 150 base + 25 per wave
	var blob_hp = 150 + (wave_num - 1) * 25
	# Each destroyed blob provides Biomatter (e.g. 75 per spawner node harvested)
	var bounty_per_blob = 75

	for sp in dag.spawners:
		var blob = ResourceBlob.new()
		effects_node.add_child(blob)
		blob.setup(sp, blob_hp, bounty_per_blob, SF_SPORE)
		blob.harvested.connect(_on_resource_blob_harvested)
		active_resource_blobs.append(blob)

func _on_resource_blob_harvested(blob: ResourceBlob, amount: int) -> void:
	active_resource_blobs.erase(blob)
	biomass += amount
	AudioManager.play_sfx("slime_pop_acid", 0.12, 2.0, blob.global_position)
	_update_hud_display()

func _on_wave_cleared() -> void:
	is_wave_active = false
	AudioManager.play_sfx("wave_clear")
	AudioManager.play_music("bgm_build_phase.wav", true)

	# Expire all unharvested resource blobs (shrink away without granting resources)
	for b in active_resource_blobs:
		if is_instance_valid(b):
			b.expire()
	active_resource_blobs.clear()

	# 1. Regenerate Core health after each wave
	core_health = core_max_health
	_update_spore_health_display()

	# 2. Guaranteed base wave clear stipend
	biomass += GameBalance.WAVE_CLEAR_BONUS

	# 3. Advance DAG frontier outward by exactly 1 step after each wave
	if dag:
		dag.step()
		rebuild_board()

	_update_hud_display()

func _spawn_enemy_from_frontier(ev: WaveManager.SpawnEvent) -> void:
	var sp = ev.spawner_coord
	var targets = dag.dag.get(sp, [])
	var tgt = dag.core
	if not targets.is_empty():
		tgt = targets[0]
	var spawn_dist = float(maxi(1, dag.dist_from_core.get(sp, HexMath.hex_distance(sp, dag.core))))
	_spawn_enemy_instance(ev.slime_type, sp, tgt, ev.level, 0.0, false, spawn_dist)

func _spawn_enemy_instance(type_name: String, start_node: Vector2i, target_node: Vector2i, lvl: int, start_prog: float = 0.0, is_merged: bool = false, spawn_dist: float = 1.0) -> Enemy:
	var enemy: Enemy = null
	if ENEMY_SCENES.has(type_name):
		enemy = ENEMY_SCENES[type_name].instantiate()
	else:
		enemy = Enemy.new()

	enemies_node.add_child(enemy)
	enemy.setup(type_name, start_node, target_node, lvl, start_prog, is_merged, spawn_dist)
	enemy.died.connect(_on_enemy_died)
	enemy.reached_core.connect(_on_enemy_reached_core)
	active_enemies.append(enemy)
	return enemy

func _on_enemy_reached_core(enemy: Enemy) -> void:
	if not is_instance_valid(enemy):
		return

	var stats = GameBalance.SLIME_BASE_STATS.get(enemy.slime_type, {"core_damage": 10})
	var dmg: int = stats.get("core_damage", 10) * enemy.level

	core_health = max(0, core_health - dmg)
	_update_spore_health_display()
	var core_px = HexMath.hex_to_pixel(dag.core) if dag else Vector2.ZERO
	AudioManager.play_sfx("core_hit", 0.08, 0.0, core_px)
	if core_health <= 0:
		AudioManager.play_defeat()

	# 1. Camera Impact Trauma Shake
	if camera:
		camera.shake(0.35 if enemy.slime_type != "slime_magma" else 0.55)

	# 2. Splat Burst at Core Heart
	var pop_sf = SF_POPS.get(enemy.slime_type, SF_POPS["slime_pop"])
	var pop = AnimatedSprite2D.new()
	pop.sprite_frames = pop_sf
	pop.animation = "default"
	var impact_dir = (core_px - enemy.position).normalized()
	pop.position = enemy.position + impact_dir * 6.0
	pop.rotation_degrees = rad_to_deg(impact_dir.angle())
	pop.scale = Vector2(1.35, 1.35)
	pop.z_as_relative = false
	pop.z_index = 35
	effects_node.add_child(pop)
	pop.play()
	pop.animation_finished.connect(pop.queue_free)

	# 3. Flashing visual effect on the hit core
	if core_sprite != null:
		core_sprite.modulate = Color(2.5, 0.3, 0.3, 1.0)
		var t_core = create_tween()
		t_core.tween_property(core_sprite, "modulate", Color.WHITE, 0.30)

func _on_enemy_died(enemy: Enemy) -> void:
	# Slimes no longer give bounty on death; all income comes from harvesting frontier resource blobs

	# Play elemental slime pop audio (passing world position for frustum culling and zoom volume)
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

func _on_defense_projectile_fired(origin: Vector2, target: Vector2, def_type: int, dmg: int, target_ref: Node2D) -> void:
	match def_type:
		Defense.Type.TURRET:
			AudioManager.play_sfx("turret_fire", 0.08, 0.0, origin)
			_spawn_turret_bullet(origin, target, dmg, target_ref)
		Defense.Type.PYLON:
			AudioManager.play_sfx("pylon_beam", 0.05, 0.0, origin)
			_spawn_pylon_laser(origin, target, dmg)
		Defense.Type.ARTILLERY:
			AudioManager.play_sfx("artillery_launch", 0.06, 0.0, origin)
			_spawn_artillery_shell(origin, target, dmg)

func _spawn_turret_bullet(origin: Vector2, target: Vector2, dmg: int, target_ref: Node2D) -> void:
	var bullet = Sprite2D.new()
	bullet.texture = TEX_BULLET
	bullet.position = origin
	var flight_dir = (target - origin).normalized()
	bullet.rotation = flight_dir.angle() + PI / 2.0
	bullet.z_as_relative = false
	bullet.z_index = 25
	effects_node.add_child(bullet)

	var dist = origin.distance_to(target)
	var speed = 750.0 # px/s
	var duration = clampf(dist / speed, 0.05, 0.25)
	var target_id: int = target_ref.get_instance_id() if is_instance_valid(target_ref) else 0

	var tween = create_tween().bind_node(bullet)
	tween.tween_property(bullet, "position", target, duration).set_trans(Tween.TRANS_LINEAR)
	tween.tween_callback(func():
		if is_instance_valid(bullet):
			bullet.queue_free()
		# If target entity is still valid, damage it
		var tgt_obj = instance_from_id(target_id) if target_id != 0 else null
		if is_instance_valid(tgt_obj) and not tgt_obj.is_queued_for_deletion():
			if tgt_obj.has_method("take_damage"):
				tgt_obj.take_damage(dmg)
				return

		# Otherwise check enemies or resource blobs right at impact location
		for e in active_enemies:
			if is_instance_valid(e) and not e.is_queued_for_deletion() and e.global_position.distance_to(target) < 14.0:
				e.take_damage(dmg)
				return
		for b in active_resource_blobs:
			if is_instance_valid(b) and not b.is_queued_for_deletion() and b.global_position.distance_to(target) < 16.0:
				b.take_damage(dmg)
				return
	)

func _spawn_pylon_laser(origin: Vector2, target: Vector2, dmg: int) -> void:
	# Piercing Laser: Fires a beam piercing through enemies and resource blobs extending to 6.5 tiles
	var dir = (target - origin).normalized()
	if dir.length_squared() < 0.001:
		dir = Vector2.UP
	var max_range: float = HexMath.tiles_to_pixel_dist(6.5)
	var end_pt = origin + dir * max_range

	# Width taper curve: full width (1.0) along 85% of length, then tapering to a needle tip
	var taper_curve = Curve.new()
	taper_curve.add_point(Vector2(0.0, 1.0))
	taper_curve.add_point(Vector2(0.90, 1.0))
	taper_curve.add_point(Vector2(1.0, 0.0))

	# Color gradient: stays 100% solid through 80%, fading only at the very tip (0.80 -> 1.0)
	var cyan_grad = Gradient.new()
	cyan_grad.colors = PackedColorArray([
		Color(0.1, 0.75, 1.0, 0.9),
		Color(0.1, 0.75, 1.0, 0.9),
		Color(0.1, 0.75, 1.0, 0.0)
	])
	cyan_grad.offsets = PackedFloat32Array([0.0, 0.80, 1.0])

	var white_grad = Gradient.new()
	white_grad.colors = PackedColorArray([
		Color(1.0, 1.0, 1.0, 1.0),
		Color(1.0, 1.0, 1.0, 1.0),
		Color(1.0, 1.0, 1.0, 0.0)
	])
	white_grad.offsets = PackedFloat32Array([0.0, 0.80, 1.0])

	# Outer glowing cyan beam
	var beam_outer = Line2D.new()
	beam_outer.width = 4.5
	beam_outer.width_curve = taper_curve
	beam_outer.gradient = cyan_grad
	beam_outer.begin_cap_mode = Line2D.LINE_CAP_ROUND
	beam_outer.end_cap_mode = Line2D.LINE_CAP_ROUND
	beam_outer.z_as_relative = false
	beam_outer.z_index = 24
	beam_outer.add_point(origin)
	beam_outer.add_point(end_pt)
	effects_node.add_child(beam_outer)

	# Inner bright white core beam
	var beam_inner = Line2D.new()
	beam_inner.width = 1.6
	beam_inner.width_curve = taper_curve
	beam_inner.gradient = white_grad
	beam_inner.begin_cap_mode = Line2D.LINE_CAP_ROUND
	beam_inner.end_cap_mode = Line2D.LINE_CAP_ROUND
	beam_inner.z_as_relative = false
	beam_inner.z_index = 25
	beam_inner.add_point(origin)
	beam_inner.add_point(end_pt)
	effects_node.add_child(beam_inner)

	# Hit detection: Damage all enemies and resource blobs along the piercing beam
	var hit_radius: float = HexMath.tiles_to_pixel_dist(0.4)
	for e in active_enemies:
		if is_instance_valid(e) and not e.is_queued_for_deletion():
			var dist = _dist_point_to_segment(e.global_position, origin, end_pt)
			if dist <= hit_radius:
				e.take_damage(dmg)
	for b in active_resource_blobs:
		if is_instance_valid(b) and not b.is_queued_for_deletion():
			var dist = _dist_point_to_segment(b.global_position, origin, end_pt)
			if dist <= hit_radius:
				b.take_damage(dmg)

	# Fade out lasers
	var tween = create_tween().bind_node(beam_outer).set_parallel(true)
	tween.tween_property(beam_outer, "modulate:a", 0.0, 0.16)
	tween.tween_property(beam_inner, "modulate:a", 0.0, 0.12)
	tween.chain().tween_callback(func():
		if is_instance_valid(beam_outer):
			beam_outer.queue_free()
		if is_instance_valid(beam_inner):
			beam_inner.queue_free()
	)

func _spawn_artillery_shell(origin: Vector2, target: Vector2, dmg: int) -> void:
	# 1. Ground Shadow (stays pinned to the ground along straight trajectory A -> B)
	var shadow = Sprite2D.new()
	shadow.texture = TEX_SHADOW
	shadow.position = origin
	shadow.z_as_relative = false
	shadow.z_index = 25
	effects_node.add_child(shadow)

	# 2. Elevated Shell (travels directly above the shadow, scaling up & offset along elevation vector)
	var shell = Sprite2D.new()
	shell.texture = TEX_SHELL
	shell.position = origin
	var flight_dir = (target - origin).normalized()
	shell.rotation = flight_dir.angle() + PI / 2.0
	shell.z_as_relative = false
	shell.z_index = 27
	effects_node.add_child(shell)

	var flight_duration: float = 0.75 # Lobbed flight time
	var arc_elevation: float = 24.0 # Upward altitude offset in pixels

	var tween = create_tween().bind_node(shell)
	tween.tween_method(func(t: float):
		if not is_instance_valid(shell) or not is_instance_valid(shadow):
			return
		# Ground coordinate moves linearly
		var ground_pos = origin.lerp(target, t)
		shadow.position = ground_pos

		# Height altitude curve: peaks at t=0.5
		var altitude_curve = sin(t * PI)
		# Shadow tracks directly below
		var shadow_scale = (1.0 - altitude_curve * 0.3) * 0.7
		shadow.scale = Vector2(shadow_scale, shadow_scale)
		shadow.modulate.a = 0.65 - altitude_curve * 0.25

		# Shell flies straight along ground vector + upward camera elevation offset (-Y)
		shell.position = Vector2(ground_pos.x, ground_pos.y - altitude_curve * arc_elevation)

		# Compact shell projectile scaling from 0.75x at launch to 1.25x at peak
		var shell_scale = 0.75 + altitude_curve * 0.50
		shell.scale = Vector2(shell_scale, shell_scale)
	, 0.0, 1.0, flight_duration).set_trans(Tween.TRANS_LINEAR)

	tween.tween_callback(func():
		if is_instance_valid(shell):
			shell.queue_free()
		if is_instance_valid(shadow):
			shadow.queue_free()
		_detonate_artillery_shell(target, dmg)
	)

func _detonate_artillery_shell(impact_pos: Vector2, dmg: int) -> void:
	AudioManager.play_sfx("artillery_impact", 0.08, 0.0, impact_pos)
	# 1. Spawn explosion animated sprite
	var exp_spr = AnimatedSprite2D.new()
	exp_spr.sprite_frames = SF_EXPLOSION
	exp_spr.animation = "default"
	exp_spr.position = impact_pos
	exp_spr.scale = Vector2(1.5, 1.5)
	exp_spr.z_as_relative = false
	exp_spr.z_index = 27
	effects_node.add_child(exp_spr)
	exp_spr.play()
	exp_spr.animation_finished.connect(exp_spr.queue_free)

	# 2. Area of Effect (AoE) damage to all enemies and resource blobs within blast radius
	var blast_radius_tiles: float = GameBalance.get_defense_stat(Defense.Type.ARTILLERY, "blast_radius_tiles", 1.15)
	var blast_radius: float = HexMath.tiles_to_pixel_dist(blast_radius_tiles)
	for e in active_enemies:
		if is_instance_valid(e) and not e.is_queued_for_deletion():
			var d = e.global_position.distance_to(impact_pos)
			if d <= blast_radius:
				# Full damage at center, tapered falloff towards edge
				var factor = 1.0 - (d / blast_radius) * 0.4
				var actual_dmg = int(dmg * factor)
				e.take_damage(actual_dmg)
	for b in active_resource_blobs:
		if is_instance_valid(b) and not b.is_queued_for_deletion():
			var d = b.global_position.distance_to(impact_pos)
			if d <= blast_radius:
				var factor = 1.0 - (d / blast_radius) * 0.4
				var actual_dmg = int(dmg * factor)
				b.take_damage(actual_dmg)

func _dist_point_to_segment(p: Vector2, a: Vector2, b: Vector2) -> float:
	var ab = b - a
	var ab_len_sq = ab.length_squared()
	if ab_len_sq == 0.0:
		return p.distance_to(a)
	var t = clampf((p - a).dot(ab) / ab_len_sq, 0.0, 1.0)
	var proj = a + ab * t
	return p.distance_to(proj)

func _on_hud_defense_selected(type_idx: int) -> void:
	selected_defense_type = type_idx
	_refresh_hover_overlay()

func _update_spore_health_display() -> void:
	if hud and dag:
		hud.update_spore_health(core_health, core_max_health, dag.spawners.size())

func _update_hud_display() -> void:
	if hud:
		hud.update_selection(selected_defense_type)
		if dag:
			hud.update_step_count(dag.step_count, biomass)
			hud.update_spore_health(core_health, core_max_health, dag.spawners.size())
			var display_wave = maxi(1, dag.step_count)
			var remaining_spawns = wave_manager.get_remaining_spawns_count() if wave_manager else 0
			hud.update_wave_status(display_wave, is_wave_active, remaining_spawns, active_enemies.size())

func _unhandled_input(event: InputEvent) -> void:
	# Advance DAG step / skip waves for testing (Space / Enter action with Shift/Ctrl multipliers)
	var is_step_action: bool = event.is_action_pressed("space")
	if not is_step_action and event is InputEventKey and event.pressed and not event.echo:
		if event.keycode in [KEY_SPACE, KEY_ENTER, KEY_KP_ENTER] or event.physical_keycode in [KEY_SPACE, KEY_ENTER, KEY_KP_ENTER]:
			is_step_action = true

	if is_step_action:
		var is_shift: bool = Input.is_key_pressed(KEY_SHIFT)
		var is_ctrl: bool = Input.is_key_pressed(KEY_CTRL)
		if event is InputEventWithModifiers:
			is_shift = is_shift or event.shift_pressed
			is_ctrl = is_ctrl or event.ctrl_pressed

		var step_count: int = 1
		if is_ctrl:
			step_count *= 100
		if is_shift:
			step_count *= 10

		for i in range(step_count):
			if not dag.step():
				break
		rebuild_board()
		get_viewport().set_input_as_handled()
		return

	# Defense selection cycling (LB / RB, Q / E)
	if event.is_action_pressed("prev_defense"):
		selected_defense_type = (selected_defense_type - 1 + 3) % 3
		_update_hud_display()
		_refresh_hover_overlay()
		get_viewport().set_input_as_handled()
		return
	elif event.is_action_pressed("next_defense"):
		selected_defense_type = (selected_defense_type + 1) % 3
		_update_hud_display()
		_refresh_hover_overlay()
		get_viewport().set_input_as_handled()
		return

	# Direct selection (1, 2, 3) or DAG reset (Ctrl+1, Ctrl+2, Ctrl+3)
	if event is InputEventKey and event.pressed and not event.echo:
		if event.keycode in [KEY_1, KEY_KP_1]:
			if event.ctrl_pressed:
				reset_board(1)
			else:
				selected_defense_type = Defense.Type.TURRET
				_update_hud_display()
				_refresh_hover_overlay()
			get_viewport().set_input_as_handled()
			return
		elif event.keycode in [KEY_2, KEY_KP_2]:
			if event.ctrl_pressed:
				reset_board(2)
			else:
				selected_defense_type = Defense.Type.ARTILLERY
				_update_hud_display()
				_refresh_hover_overlay()
			get_viewport().set_input_as_handled()
			return
		elif event.keycode in [KEY_3, KEY_KP_3]:
			if event.ctrl_pressed:
				reset_board(3)
			else:
				selected_defense_type = Defense.Type.PYLON
				_update_hud_display()
				_refresh_hover_overlay()
			get_viewport().set_input_as_handled()
			return
		elif event.keycode == KEY_F or event.physical_keycode == KEY_F:
			_on_start_wave_requested()
			get_viewport().set_input_as_handled()
			return

func _on_hex_clicked(clicked_hex: Vector2i) -> void:
	var node = dag.get_node(clicked_hex)
	if node == null:
		return

	# If clicking an existing defense: recall/remove and refund cost
	if node.type == HexDAG.NodeType.DEFENSE:
		if dag.place_defense(clicked_hex, selected_defense_type):
			for i in range(active_defenses.size() - 1, -1, -1):
				var d = active_defenses[i]
				if is_instance_valid(d) and d.coord == clicked_hex:
					active_defenses.remove_at(i)
					d.queue_free()
			AudioManager.play_sfx("defense_sell")
			biomass += GameBalance.DEFENSE_COST
			_update_hud_display()
			_refresh_hover_overlay()
		return

	# If clicking ground: place defense (allows negative biomass during testing)
	if node.type == HexDAG.NodeType.GROUND:
		if dag.place_defense(clicked_hex, selected_defense_type):
			biomass -= GameBalance.DEFENSE_COST
			AudioManager.play_sfx("defense_place")
			_spawn_defense_instance(clicked_hex, selected_defense_type)
			_update_hud_display()
			_refresh_hover_overlay()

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
			if preview_min_range_line:
				preview_min_range_line.visible = false
		else:
			hover_overlay.texture = tex_hover_invalid
			if preview_range_line:
				preview_range_line.visible = false
			if preview_min_range_line:
				preview_min_range_line.visible = false
	elif dag.cached_boundary.has(coord):
		hover_overlay.visible = true
		hover_overlay.texture = tex_hover_invalid
		if preview_range_line:
			preview_range_line.visible = false
		if preview_min_range_line:
			preview_min_range_line.visible = false
	else:
		hover_overlay.visible = false
		if preview_range_line:
			preview_range_line.visible = false
		if preview_min_range_line:
			preview_min_range_line.visible = false

	# Show pointy-topped hexagon range indicator when hovering an existing defense
	for d in active_defenses:
		if is_instance_valid(d):
			d.set_highlight(d.coord == coord)

func _update_preview_range(coord: Vector2i) -> void:
	if not preview_range_line:
		return

	preview_range_line.position = HexMath.hex_to_pixel(coord)
	preview_range_line.clear_points()

	var range_tiles: float = 3.5
	var min_range_tiles: float = 0.0
	var col = Color(1.0, 0.85, 0.2, 0.6)
	match selected_defense_type:
		Defense.Type.TURRET:
			range_tiles = 3.5
			col = Color(1.0, 0.85, 0.2, 0.6)
		Defense.Type.ARTILLERY:
			min_range_tiles = 1.5
			range_tiles = 3.5
			col = Color(1.0, 0.4, 0.15, 0.6)
		Defense.Type.PYLON:
			range_tiles = 2.5
			col = Color(0.3, 0.8, 1.0, 0.6)

	var indicator_radius = HexMath.range_to_indicator_radius(range_tiles)
	preview_range_line.default_color = col
	for i in range(7):
		var angle_rad = deg_to_rad(60.0 * (i % 6) - 90.0)
		preview_range_line.add_point(Vector2(cos(angle_rad), sin(angle_rad)) * indicator_radius)

	preview_range_line.visible = true

	if min_range_tiles > 0.0 and preview_min_range_line:
		preview_min_range_line.position = HexMath.hex_to_pixel(coord)
		preview_min_range_line.clear_points()
		var min_radius = HexMath.range_to_indicator_radius(min_range_tiles)
		preview_min_range_line.default_color = Color(1.0, 0.25, 0.2, 0.7)
		for i in range(7):
			var angle_rad = deg_to_rad(60.0 * (i % 6) - 90.0)
			preview_min_range_line.add_point(Vector2(cos(angle_rad), sin(angle_rad)) * min_radius)
		preview_min_range_line.visible = true
	elif preview_min_range_line:
		preview_min_range_line.visible = false
