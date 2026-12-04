extends Node2D

## Main:
## The Root Scene Coordinator / Orchestrator.
## Coordinates HexDAG model, BoardView, CombatSystem, BuildController, and HUD.

@onready var graph_root: Node2D = $Graph
@onready var tiles_node: Node2D = $Graph/Tiles
@onready var connectors_node: Node2D = $Graph/Connectors
@onready var defenses_node: Node2D = $Graph/Defenses
@onready var enemies_node: Node2D = $Graph/Enemies
@onready var effects_node: Node2D = $Graph/Effects

# Preloaded Scenes
const HUD_SCENE: PackedScene = preload("res://assets/scenes/ui/hud.tscn")
const DEFENSE_SCENES: Array[PackedScene] = [
	preload("res://assets/scenes/entities/defenses/turret.tscn"),
	preload("res://assets/scenes/entities/defenses/artillery.tscn"),
	preload("res://assets/scenes/entities/defenses/pylon.tscn"),
	preload("res://assets/scenes/entities/defenses/tesla.tscn"),
	preload("res://assets/scenes/entities/defenses/flak.tscn"),
]
const ENEMY_SCENES: Dictionary = {
	"slime_acid": preload("res://assets/scenes/entities/enemies/acid_slime.tscn"),
	"slime_magma": preload("res://assets/scenes/entities/enemies/magma_slime.tscn"),
	"slime_void": preload("res://assets/scenes/entities/enemies/void_slime.tscn"),
	"slime_crystal": preload("res://assets/scenes/entities/enemies/crystal_slime.tscn"),
	"slime_spore": preload("res://assets/scenes/entities/enemies/spore_slime.tscn"),
}
const SF_BLOB_SPORE: SpriteFrames = preload("res://assets/animations/blob_spore.tres")
const SF_BLOB_ACID: SpriteFrames = preload("res://assets/animations/blob_acid.tres")
const SF_BLOB_MAGMA: SpriteFrames = preload("res://assets/animations/blob_magma.tres")
const SF_BLOB_VOID: SpriteFrames = preload("res://assets/animations/blob_void.tres")
const SF_BLOB_CRYSTAL: SpriteFrames = preload("res://assets/animations/blob_crystal.tres")
const SF_BLOB_CORE: SpriteFrames = preload("res://assets/animations/blob_core.tres")

# Domain Model & Subsystems
var dag: HexDAG
var wave_manager: WaveManager
var tick_manager: TickManager = TickManager.new()
var run_seed: int = 0
var map_rng: RandomNumberGenerator = RandomNumberGenerator.new()
var wave_rng: RandomNumberGenerator = RandomNumberGenerator.new()
var combat_rng: RandomNumberGenerator = RandomNumberGenerator.new()

var board_view: BoardView
var combat_system: CombatSystem
var build_controller: BuildController
var camera: CameraController
var hud: HUD

# Active Simulation Entities
var active_enemies: Array[Enemy] = []
var active_defenses: Array[Defense] = []
var active_resource_blobs: Array[ResourceBlob] = []
var enemy_spawn_counter: int = 0

# Game State
var current_wave: int = 1
var is_wave_active: bool = false
var harvest_cleanup_timer: float = 0.0
const MAX_HARVEST_CLEANUP_SECONDS: float = 6.0
var core_health: int = 100
var core_max_health: int = 100
var _core_warning_played: bool = false
var wave_enemies_spawned: int = 0
var wave_enemies_reached_core: int = 0
var biomass: int = GameBalance.STARTING_BIOMASS
var biomass_collected: int = 0
var defenses_placed: int = 0
var waves_completed: int = 0
var wave_resource_totals: Dictionary = {}
var _enemy_preview_key: String = ""
var enemies_killed: int = 0
var peak_defenses: int = 0
var run_time_seconds: float = 0.0
var last_selected_tile: Vector2i = Vector2i.ZERO
var _has_last_selected: bool = false

func _ready() -> void:
	_init_layers()
	_init_subsystems()
	_init_game(1)
	get_tree().paused = true
	AudioManager.start_build_phase_music.call_deferred(2.0)

func _init_layers() -> void:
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

func _init_subsystems() -> void:
	# 1. Camera
	camera = CameraController.new()
	camera.hex_clicked.connect(_on_hex_clicked)
	camera.hex_hovered.connect(_on_hex_hovered)
	add_child(camera)
	AudioManager.register_camera(camera)

	# 1b. Ambient Gameplay Backdrop (gradient blobs below graph & UI)
	var bg_layer := CanvasLayer.new()
	bg_layer.layer = -100
	add_child(bg_layer)
	var game_backdrop = MenuBackdrop.new()
	game_backdrop.draw_hex_lattice = false
	game_backdrop.fill_background = true
	game_backdrop.draw_blobs = false
	game_backdrop.draw_motes = false
	game_backdrop.camera_ref = camera
	bg_layer.add_child(game_backdrop)

	# 1c. Airborne Particles (above graph, below HUD, 1.0x world-locked to tiles)
	var fg_layer := CanvasLayer.new()
	fg_layer.layer = 0
	add_child(fg_layer)
	var fg_motes = MenuBackdrop.new()
	fg_motes.draw_hex_lattice = false
	fg_motes.fill_background = false
	fg_motes.draw_blobs = false
	fg_motes.draw_motes = true
	fg_motes.camera_ref = camera
	fg_layer.add_child(fg_motes)

	# 2. Board View
	board_view = BoardView.new()
	add_child(board_view)

	# 3. Combat System
	combat_system = CombatSystem.new()
	combat_system.setup(effects_node)
	combat_system.combat_rng = combat_rng
	add_child(combat_system)

	# 4. Build Controller
	build_controller = BuildController.new()
	build_controller.selection_changed.connect(_on_selection_changed)
	build_controller.defense_inspected.connect(_on_defense_inspected)
	build_controller.tile_selected.connect(_on_tile_selected)
	build_controller.start_wave_requested.connect(_on_start_wave_requested)
	build_controller.reset_board_requested.connect(_on_reset_board_requested)
	add_child(build_controller)

	# 5. HUD
	hud = HUD_SCENE.instantiate()
	hud.mouse_hidden.connect(_clear_hex_hover)
	hud.defense_selected.connect(build_controller.select_defense)
	hud.confirm_action_requested.connect(_on_confirm_action_requested)
	hud.start_wave_requested.connect(_on_start_wave_requested)
	hud.time_scale_changed.connect(_on_time_scale_changed)
	hud.reset_board_requested.connect(_on_reset_board_requested)
	hud.add_biomass_requested.connect(_on_add_biomass_requested)
	hud.pause_toggled.connect(_on_pause_toggled)
	hud.game_started.connect(_on_game_started)
	hud.restart_run_requested.connect(_on_restart_run_requested)
	hud.save_and_quit_requested.connect(_on_save_and_quit_requested)
	hud.abandon_run_requested.connect(_on_abandon_run_requested)
	hud.reset_all_data_requested.connect(_on_reset_all_data_requested)
	hud.reset_game_over_requested.connect(_on_reset_game_over_requested)
	hud.resume_run_requested.connect(_on_resume_run_requested)
	hud.quit_to_menu_requested.connect(_on_quit_to_menu_requested)
	hud.defense_recycle_requested.connect(_on_defense_recycle_requested)
	hud.inspector_closed.connect(_on_inspector_closed)
	hud.run_selected.connect(_on_run_selected)
	hud.new_run_requested.connect(_on_new_run_requested)
	hud.board_nav_mode_changed.connect(_on_board_nav_mode_changed)
	add_child(hud)
	if camera:
		camera.hud_safe_left = 8.0
		camera.hud_safe_right = 300.0
		camera.hud_safe_bottom = 24.0
		camera.board_navigation_enabled = true

	# 6. Full-Screen CRT / Arcade Post-Process Overlay
	var crt_layer := CanvasLayer.new()
	crt_layer.layer = 100
	add_child(crt_layer)
	var crt_rect := ColorRect.new()
	crt_rect.set_anchors_preset(Control.PRESET_FULL_RECT)
	crt_rect.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var crt_mat := ShaderMaterial.new()
	crt_mat.shader = load("res://assets/shaders/crt_arcade.gdshader")
	crt_rect.material = crt_mat
	var vcfg := ConfigFile.new()
	if vcfg.load("user://video_settings.cfg") == OK:
		crt_rect.visible = bool(vcfg.get_value("video", "crt_enabled", true))
	if hud:
		hud.crt_toggled.connect(func(enabled: bool): crt_rect.visible = enabled)
	crt_layer.add_child(crt_rect)

var is_game_active: bool = false
var is_run_in_progress: bool = false
var is_game_over: bool = false
var active_run_id: String = ""

func _on_run_selected(run_id: String) -> void:
	active_run_id = run_id
	_on_resume_run_requested()


func _on_new_run_requested(run_name: String, seed_text: String = "") -> void:
	if not seed_text.is_empty() and not RunRng.is_valid_seed_text(seed_text):
		return
	if seed_text.is_empty():
		reset_board(1)
	else:
		reset_board(1, int(seed_text))
	is_game_over = false
	if hud:
		hud.is_game_over_inspect = false
	active_run_id = SaveManager.create_run(run_name)
	if not _save_current_run():
		push_error("Run could not be saved; returning to menu")
		_on_quit_to_menu_requested()


func _on_game_started() -> void:
	is_game_active = true
	is_run_in_progress = true
	clear_session_selection(true)
	_set_world_graph_visible(true)
	get_tree().paused = false
	_set_board_nav_mode(true)
	if hud:
		hud.is_run_in_progress = true
		hud.focus_board()

func _roll_new_run_seed() -> void:
	run_seed = int(Time.get_unix_time_from_system()) ^ randi()


func _apply_run_seeds() -> void:
	map_rng.seed = RunRng.hash_seed(run_seed, "map")
	combat_rng.seed = RunRng.hash_seed(run_seed, "combat")
	if hud:
		hud.run_seed_display = run_seed


func _init_game(num_branches: int) -> void:
	_roll_new_run_seed()
	_apply_run_seeds()
	dag = HexDAG.new(num_branches)
	dag.set_map_rng(map_rng)
	dag.reset(num_branches)
	wave_manager = WaveManager.new(dag)
	board_view.setup(dag, tiles_node, connectors_node)
	build_controller.setup(dag)

	if camera:
		camera.board_dag = dag

	rebuild_board()
	_update_hud_display()
	if not is_game_active:
		_set_world_graph_visible(false)

func _process(delta: float) -> void:
	if not is_game_active or is_game_over or get_tree().paused:
		return
	if is_game_active and not get_tree().paused:
		run_time_seconds += delta
	var ticks_to_run = tick_manager.update(delta)
	for t in range(ticks_to_run):
		if is_game_over or not is_game_active or get_tree().paused:
			break
		_simulation_tick()

const SpatialIndex = preload("res://assets/scripts/spatial_index.gd")
var targeting_index = SpatialIndex.new()
var resource_index = SpatialIndex.new()
var _enemy_tick_snapshot: Array[Enemy] = []
var _blob_tick_snapshot: Array[ResourceBlob] = []
var _enemy_survivors: Array[Enemy] = []
var profiling_enabled := false
var performance_totals: Dictionary = {}
var performance_samples: Dictionary = {}

func _profile_stage(stage: String, started: int) -> void:
	if profiling_enabled:
		var elapsed := Time.get_ticks_usec() - started
		performance_totals[stage] = int(performance_totals.get(stage, 0)) + elapsed
		if not performance_samples.has(stage):
			performance_samples[stage] = []
		if performance_samples[stage].size() < 4096:
			performance_samples[stage].append(elapsed)

func _simulation_tick() -> void:
	if not is_game_active or is_game_over:
		return
	var tick_dt = TickManager.TICK_DURATION
	var stage_started := Time.get_ticks_usec() if profiling_enabled else 0

	resource_index.rebuild_static(active_resource_blobs)
	# 1. Spawning from Wave Manager
	if is_wave_active and wave_manager:
		var due_events = wave_manager.advance_tick()
		for ev in due_events:
			_spawn_enemy_from_frontier(ev)

		if wave_manager.is_spawning_complete() and active_enemies.is_empty():
			var any_blob_harvestable = false
			if not active_resource_blobs.is_empty():
				for d in active_defenses:
					if is_instance_valid(d) and (d.is_targeting_blob() or d.can_reach_any_blob(resource_index.query_radius(d.global_position, d.range_px + HexMath.tiles_to_pixel_dist(GameBalance.RESOURCE_BLOB_TARGET_RADIUS_TILES) + 0.01))):
						any_blob_harvestable = true
						break

			if any_blob_harvestable and harvest_cleanup_timer < MAX_HARVEST_CLEANUP_SECONDS:
				harvest_cleanup_timer += tick_dt
			else:
				_on_wave_cleared()

	_profile_stage("spawning", stage_started)
	stage_started = Time.get_ticks_usec() if profiling_enabled else 0
	# 2. Combat Projectiles (stable targets; splits join the next tick).
	_enemy_tick_snapshot.assign(active_enemies)
	var enemies_this_tick := _enemy_tick_snapshot
	_blob_tick_snapshot.assign(active_resource_blobs)
	combat_system.advance_tick(enemies_this_tick, _blob_tick_snapshot)
	_profile_stage("projectiles", stage_started)
	stage_started = Time.get_ticks_usec() if profiling_enabled else 0

	# 3. Advance Enemies
	# Snapshot iteration: newly split enemies join next tick, never midway through a pass.
	for e in enemies_this_tick:
		if is_instance_valid(e) and not e.is_queued_for_deletion() and e.health > 0:
			e.advance_tick(tick_dt, dag, combat_rng)
			if is_game_over:
				return
	_enemy_survivors.clear()
	var surviving_enemies := _enemy_survivors
	for e in active_enemies:
		if is_instance_valid(e) and not e.is_queued_for_deletion() and e.health > 0:
			surviving_enemies.append(e)
	var old_enemies := active_enemies
	active_enemies = surviving_enemies
	_enemy_survivors = old_enemies
	_profile_stage("enemies", stage_started)
	stage_started = Time.get_ticks_usec() if profiling_enabled else 0

	targeting_index.rebuild(active_enemies)
	resource_index.rebuild_static(active_resource_blobs)
	# 4. Advance Defenses
	for d in active_defenses:
		if is_instance_valid(d):
			d.update_combat(tick_dt, active_enemies, active_resource_blobs, dag, is_wave_active, targeting_index, resource_index)

	_profile_stage("targeting", stage_started)
	stage_started = Time.get_ticks_usec() if profiling_enabled else 0
	if is_wave_active:
		var remaining_spawns = wave_manager.get_remaining_spawns_count() if wave_manager else 0
		var display_wave = maxi(1, dag.step_count) if dag else 1
		hud.update_wave_status(display_wave, true, remaining_spawns, active_enemies.size())
		if hud.is_inspecting_route():
			hud.set_spike_counts(combat_system.get_spike_counts())
	_profile_stage("hud", stage_started)

func _input(event: InputEvent) -> void:
	# Handle activation before GUI focus can consume it on the board proxy.
	# In UI navigation mode the same buttons activate the focused control.
	if not is_game_active or get_tree().paused or camera == null or not camera.board_navigation_enabled:
		return
	var focused := get_viewport().gui_get_focus_owner()
	if focused != null and hud != null and focused != hud.board_focus_proxy and focused.is_visible_in_tree():
		return
	if event.is_action_pressed("space") and not event.is_echo():
		camera.selector_coord = camera._get_nearest_valid_tile(camera.selector_coord)
		if event is InputEventJoypadButton:
			camera.is_gamepad_mode = true
		_on_hex_clicked(camera.selector_coord, false)
		get_viewport().set_input_as_handled()

func _unhandled_input(event: InputEvent) -> void:
	if not is_game_active or get_tree().paused:
		return
	# Start wave shortcut (R on keyboard, X on Gamepad) even while navigating the grid
	if event.is_action_pressed("start_wave"):
		if is_game_active and not get_tree().paused and not is_wave_active:
			_on_start_wave_requested()
			get_viewport().set_input_as_handled()
			return


	if build_controller and build_controller.handle_input(event):
		get_viewport().set_input_as_handled()
		_refresh_hover_overlay()
		_update_hud_display()
		return

	# Fast-forward expansion debug shortcut: S key (Shift+S for 10, Ctrl+S for 100)
	var is_step_action = false
	if not is_game_over and GameBalance.DEBUG_TOOLS_ENABLED and event is InputEventKey and event.pressed and not event.echo:
		# Debug shortcut: F1 or R key to grant 10,000 resources (biomass)
		if event.keycode == KEY_F1 or (event.keycode == KEY_R and event.alt_pressed):
			_on_add_biomass_requested(10000)
			get_viewport().set_input_as_handled()
			return

		if event.keycode == KEY_S and not event.ctrl_pressed:
			is_step_action = true

	if is_step_action:
		var is_shift = Input.is_key_pressed(KEY_SHIFT)
		var step_count: int = 10 if is_shift else 1
		_advance_debug_steps(step_count)
		get_viewport().set_input_as_handled()

func _on_hex_clicked(clicked_hex: Vector2i, is_secondary: bool = false) -> void:
	if not is_game_active or get_tree().paused:
		return
	# Gamepad A on the already-selected tile confirms when Confirm is available.
	if camera and camera.is_gamepad_mode and not is_secondary and hud and hud.is_confirm_available():
		if build_controller and build_controller.has_selection() and clicked_hex == build_controller.selected_tile:
			_on_confirm_action_requested()
			return
	var allow_recycle := _can_modify_board() and GameBalance.DEBUG_TOOLS_ENABLED and GameBalance.RECYCLE_ENABLED
	build_controller.mutations_enabled = _can_modify_board()
	var result = build_controller.try_click_hex(clicked_hex, biomass, is_secondary and allow_recycle)
	if result["action"] == "recycle":
		biomass += result["refund"]
		_remove_defense_instance(result["coord"])
		if board_view:
			board_view.clear_selection_overlays(active_defenses)
		_set_camera_safe_margins(false)
		_set_board_nav_mode(true)
		if hud:
			hud.focus_board()
	elif result["action"] == "inspect":
		var target_def: Defense = null
		for d in active_defenses:
			if is_instance_valid(d) and d.coord == result["coord"]:
				target_def = d
				break
		if target_def:
			build_controller.set_inspected(result["coord"], target_def)
	elif result["action"] == "inspect_tile":
		var node = dag.get_node(result["coord"])
		if node and hud:
			build_controller.select_tile(result["coord"])
			if board_view:
				board_view.set_selected_defense_coord(result["coord"], active_defenses)
			var s_type = dag.spawner_types.get(result["coord"], 0)
			_update_resource_preview()
			hud.open_tile_inspector(result["coord"], node, s_type)
	elif result["action"] == "inspect_fog":
		if hud:
			build_controller.select_tile(result["coord"])
			if board_view:
				board_view.set_selected_defense_coord(result["coord"], active_defenses)
			hud.open_fog_inspector(result["coord"])
	_update_hud_display()
	_refresh_hover_overlay()

func _on_tile_selected(coord: Vector2i) -> void:
	if not build_controller.has_selection():
		if board_view:
			board_view.clear_selection_overlays(active_defenses)
		_set_camera_safe_margins(false)
		_set_board_nav_mode(true)
		if hud:
			hud.focus_board()
		_restore_hover_to_last_selected()
	else:
		AudioManager.play_sfx("tile_select")
		last_selected_tile = coord
		_has_last_selected = true
		if board_view:
			board_view.set_selected_defense_coord(coord, active_defenses)
		_set_camera_safe_margins(true)
		_set_board_nav_mode(false)
		if hud:
			hud.focus_context_or_build()
	_refresh_hover_overlay()

func _on_defense_inspected(coord: Vector2i, defense: Defense) -> void:
	if not build_controller.has_selection():
		if board_view:
			board_view.clear_selection_overlays(active_defenses)
		_set_camera_safe_margins(false)
		_set_board_nav_mode(true)
		if hud:
			hud.focus_board()
			hud.close_inspector()
		_restore_hover_to_last_selected()
		return
	last_selected_tile = coord
	_has_last_selected = true
	if board_view:
		board_view.set_selected_defense_coord(coord, active_defenses)
	_set_camera_safe_margins(true)
	_set_board_nav_mode(false)
	if hud == null:
		return
	if is_instance_valid(defense):
		hud.open_inspector(coord, defense, build_controller.highlighted_type)
		hud.focus_context_or_build()
	else:
		# Tile inspect without defense instance — context already opened by caller
		hud.focus_context_or_build()

func _set_board_nav_mode(enabled: bool) -> void:
	if camera:
		camera.board_navigation_enabled = enabled

func _on_board_nav_mode_changed(enabled: bool) -> void:
	_set_board_nav_mode(enabled)

func _restore_hover_to_last_selected() -> void:
	## After context closes, keep the cursor on the tile you just left.
	if not _has_last_selected or camera == null:
		return
	if dag and not (dag.nodes.has(last_selected_tile) or dag.cached_boundary.has(last_selected_tile)):
		return
	if Input.mouse_mode == Input.MOUSE_MODE_HIDDEN:
		camera.is_gamepad_mode = true
	camera.selector_coord = last_selected_tile
	camera.hex_hovered.emit(last_selected_tile)

func _on_inspector_closed() -> void:
	# Clear range/bracket immediately — do not wait for context slide.
	var restore := last_selected_tile
	if board_view:
		board_view.clear_selection_overlays(active_defenses)
	if build_controller and build_controller.has_selection():
		build_controller.clear_selection()
	_set_camera_safe_margins(false)
	_set_board_nav_mode(true)
	if hud:
		hud.focus_board()
	if _has_last_selected:
		last_selected_tile = restore
		_restore_hover_to_last_selected()
	_refresh_hover_overlay()

func _set_camera_safe_margins(context_open: bool) -> void:
	if camera == null:
		return
	camera.hud_safe_left = 8.0
	camera.hud_safe_bottom = 24.0
	camera.hud_safe_right = 384.0 if context_open else 24.0

func clear_session_selection(reset_hover: bool = true) -> void:
	## Full UI/selection reset for menu transitions and load boundaries.
	last_selected_tile = Vector2i.ZERO
	_has_last_selected = false
	if build_controller:
		build_controller.clear_selection()
	if board_view:
		board_view.clear_selection_overlays(active_defenses)
	if hud:
		hud.force_clear_context()
	_set_camera_safe_margins(false)
	_set_board_nav_mode(true)
	if reset_hover and camera:
		camera.selector_coord = Vector2i.ZERO
		camera.hex_hovered.emit(camera.selector_coord)
	_refresh_hover_overlay()

func _can_modify_board() -> bool:
	return is_game_active and not is_game_over and not get_tree().paused and not is_wave_active


func _on_confirm_action_requested() -> void:
	if not _can_modify_board():
		AudioManager.play_sfx("error_deny", 0.0)
		return
	var defense: Defense = null
	if build_controller.has_selection():
		for d in active_defenses:
			if is_instance_valid(d) and d.coord == build_controller.selected_tile:
				defense = d
				break
	build_controller.mutations_enabled = true
	var result = build_controller.confirm_action(biomass, defense)
	if result["action"] == "place":
		defenses_placed += 1
		biomass -= result["cost"]
		_spawn_defense_instance(result["coord"], result["defense_type"])
		# Keep selection on the new defense and open its inspector
		var placed: Defense = null
		for d in active_defenses:
			if is_instance_valid(d) and d.coord == result["coord"]:
				placed = d
				break
		if placed:
			build_controller.set_inspected(result["coord"], placed)
		if hud:
			hud.advance_tutorial_on_action("place")
	elif result["action"] == "merge":
		biomass -= result["cost"]
		_merge_defense_instance(result["coord"], result["donor_type"])
		var merged: Defense = null
		for d in active_defenses:
			if is_instance_valid(d) and d.coord == result["coord"]:
				merged = d
				break
		if merged:
			hud.open_inspector(result["coord"], merged, build_controller.highlighted_type)
		if hud:
			hud.advance_tutorial_on_action("merge")
	_update_hud_display()
	_refresh_hover_overlay()

func _on_defense_recycle_requested(coord: Vector2i) -> void:
	if not _can_modify_board() or not GameBalance.DEBUG_TOOLS_ENABLED or not GameBalance.RECYCLE_ENABLED:
		return
	if dag and dag.place_defense(coord, -1):
		AudioManager.play_sfx("defense_sell")
		biomass += GameBalance.DEFENSE_COST
		_remove_defense_instance(coord)
		last_selected_tile = coord
		_has_last_selected = true
		if board_view:
			board_view.clear_selection_overlays(active_defenses)
		if build_controller:
			build_controller.clear_selection()
		_set_camera_safe_margins(false)
		_set_board_nav_mode(true)
		if hud:
			hud.focus_board()
		_restore_hover_to_last_selected()
		_update_hud_display()
		_refresh_hover_overlay()

func _merge_defense_instance(coord: Vector2i, donor_type: int) -> void:
	for d in active_defenses:
		if is_instance_valid(d) and d.coord == coord:
			var donor_attr = DefenseAttributes.create_default(donor_type)
			var success = d.merge_with(donor_attr)
			if success:
				var merge_key := "defense_max_tier" if d.attributes.tier >= 3 else "defense_merge"
				AudioManager.play_sfx(merge_key, 0.0)
			else:
				AudioManager.play_sfx("error_deny", 0.0)
				# Refund cost if already at max tier
				biomass += GameBalance.DEFENSE_COST
			break

var _has_hovered_hex: bool = false
var _last_hovered_hex: Vector2i = Vector2i.ZERO

func _clear_hex_hover() -> void:
	_has_hovered_hex = false
	if board_view:
		board_view.clear_hover()

func _on_hex_hovered(hover_hex: Vector2i) -> void:
	if Input.mouse_mode == Input.MOUSE_MODE_HIDDEN and ((hud and (hud._context_open or hud._ui_nav_enabled)) or (camera and not camera.is_gamepad_mode)):
		_clear_hex_hover()
		if board_view and build_controller:
			board_view._apply_selection_range(build_controller.selected_tile, build_controller.highlighted_type, active_defenses)
		return
	if not _has_hovered_hex or hover_hex != _last_hovered_hex:
		_has_hovered_hex = true
		_last_hovered_hex = hover_hex
		var on_board := dag != null and (dag.nodes.has(hover_hex) or dag.cached_boundary.has(hover_hex))
		if is_game_active and on_board:
			AudioManager.play_sfx("tile_hover")
	# Hover = outline / range preview only. Never opens context.
	if board_view and build_controller:
		board_view.update_hover(
			hover_hex,
			build_controller.highlighted_type,
			active_defenses,
			build_controller.selected_tile
		)

func _refresh_hover_overlay() -> void:
	var hover_coord = Vector2i.ZERO
	if camera:
		if (hud and hud._last_input_was_mouse) or (not camera.is_gamepad_mode and get_viewport().gui_get_hovered_control() != null):
			_clear_hex_hover()
			if board_view and build_controller:
				board_view._apply_selection_range(build_controller.selected_tile, build_controller.highlighted_type, active_defenses)
			return
		else:
			if camera.board_dag and not camera.board_dag.nodes.has(camera.selector_coord):
				camera.selector_coord = camera._get_nearest_valid_tile(camera.selector_coord)
			hover_coord = camera.selector_coord
	_on_hex_hovered(hover_coord)

func _on_selection_changed(_def_type: int) -> void:
	_update_hud_display()
	_refresh_hover_overlay()
	# Refresh context preview for highlighted type without changing selection.
	if build_controller and build_controller.has_selection() and hud:
		var coord = build_controller.selected_tile
		var target_def: Defense = null
		for d in active_defenses:
			if is_instance_valid(d) and d.coord == coord:
				target_def = d
				break
		if target_def:
			hud.open_inspector(coord, target_def, build_controller.highlighted_type)
		else:
			var node = dag.get_node(coord) if dag else null
			if node:
				hud.open_tile_inspector(coord, node, dag.spawner_types.get(coord, 0))

func _on_add_biomass_requested(amount: int) -> void:
	if is_game_over or not is_game_active or not GameBalance.DEBUG_TOOLS_ENABLED:
		return
	biomass += amount
	AudioManager.play_sfx("resource_harvest", 0.025)
	_update_hud_display()

var is_paused_by_menu: bool = false
func _on_pause_toggled(is_paused: bool) -> void:
	is_paused_by_menu = is_paused
	get_tree().paused = is_paused or not is_game_active
	_update_hud_display()
	if is_paused:
		AudioManager.start_build_phase_music(0.6, 0.0, false)
	elif is_wave_active:
		AudioManager.start_combat_phase_music(0.6, 0.0, false)

func _on_time_scale_changed(scale_val: float) -> void:
	if tick_manager:
		tick_manager.time_scale = scale_val
	if combat_system:
		combat_system.time_scale = tick_manager.time_scale

func _spawn_defense_instance(coord: Vector2i, sub_type: int) -> void:
	var def: Defense = null
	if sub_type >= 0 and sub_type < DEFENSE_SCENES.size():
		def = DEFENSE_SCENES[sub_type].instantiate()
	else:
		def = Defense.new()

	defenses_node.add_child(def)
	def.setup(coord, sub_type)
	if board_view:
		var idle_state: Dictionary = board_view.get_preview_idle_state(coord, sub_type)
		if not idle_state.is_empty():
			def.target_angle_rad = float(idle_state.get("target_angle_rad", 0.0))
			if def.head_pivot:
				def.head_pivot.rotation = float(idle_state.get("rotation", 0.0))
	def.combat_rng = combat_rng
	def.projectile_fired.connect(_on_defense_projectile_fired)
	active_defenses.append(def)
	peak_defenses = maxi(peak_defenses, active_defenses.size())

func _remove_defense_instance(coord: Vector2i) -> void:
	for i in range(active_defenses.size() - 1, -1, -1):
		var d = active_defenses[i]
		if is_instance_valid(d) and d.coord == coord:
			active_defenses.remove_at(i)
			d.queue_free()

func _on_defense_projectile_fired(origin: Vector2, target: Vector2, def_type: int, dmg: int, target_ref: Node2D, attr: DefenseAttributes = null) -> void:
	if is_game_over or not is_game_active or not is_wave_active:
		return
	combat_system.on_defense_projectile_fired(origin, target, def_type, dmg, target_ref, active_enemies, active_resource_blobs, attr)

func _spawn_enemy_from_frontier(ev: WaveManager.SpawnEvent) -> void:
	var sp = ev.spawner_coord
	var targets = dag.dag.get(sp, [])
	var tgt = dag.core
	if not targets.is_empty():
		var idx = combat_rng.randi_range(0, targets.size() - 1)
		tgt = targets[idx]
	var spawn_dist = float(maxi(1, dag.dist_from_core.get(sp, HexMath.hex_distance(sp, dag.core))))
	_spawn_enemy_instance(ev.slime_type, sp, tgt, ev.level, 0, false, spawn_dist, ev.spawn_seed)

func _spawn_enemy_instance(type_name: String, start_node: Vector2i, target_node: Vector2i, lvl: int, start_prog_subunits: int = 0, is_merged_spawn: bool = false, spawn_dist: float = 1.0, spawn_seed: int = 0) -> Enemy:
	var enemy: Enemy = null
	if ENEMY_SCENES.has(type_name):
		enemy = ENEMY_SCENES[type_name].instantiate()
	else:
		enemy = Enemy.new()

	# Count split children too; breaches cannot outnumber the wave population.
	wave_enemies_spawned += 1

	# Earlier spawned enemies render above later spawned enemies.
	# Keep relative z-index positive within Godot's valid range [-4096, 4096] (e.g. 3000 - counter)
	# so enemies always stay well above path tiles (z=0) and path connectors (z=10).
	enemy_spawn_counter = (enemy_spawn_counter + 1) % 2500
	enemy.z_as_relative = true
	enemy.z_index = maxi(1, 3000 - enemy_spawn_counter)

	enemies_node.add_child(enemy)
	enemy.setup(type_name, start_node, target_node, lvl, start_prog_subunits, is_merged_spawn, spawn_dist, spawn_seed)
	enemy.died.connect(_on_enemy_died)
	enemy.reached_core.connect(_on_enemy_reached_core)
	active_enemies.append(enemy)
	return enemy

func _on_enemy_reached_core(enemy: Enemy) -> void:
	if is_game_over or not is_wave_active:
		return
	wave_enemies_reached_core += 1
	var scaled_dmg := wave_manager.get_core_damage(enemy.slime_type, enemy.level)

	core_health = maxi(0, core_health - scaled_dmg)
	AudioManager.play_sfx("core_hit")
	if core_health > 0 and core_health <= core_max_health * 0.25 and not _core_warning_played:
		_core_warning_played = true
		AudioManager.play_sfx("core_warning", 0.0)
	_update_hud_display()

	if board_view:
		board_view.flash_core_damage()

	# Breaches only defeat the run through actual core damage.
	if core_health <= 0:
		core_health = 0
		_update_hud_display()
		_on_game_over()

func _on_enemy_died(enemy: Enemy) -> void:
	if is_game_over:
		return
	enemies_killed += 1
	combat_system.spawn_enemy_death_fx(enemy)

	# Fission Slimes above level 1 split into two level-1 Fission Slimes.
	var stats = GameBalance.SLIME_BASE_STATS.get(enemy.slime_type, {})
	if stats.get("split_on_death", false) and enemy.level >= 2:
		AudioManager.play_sfx("fission_split", 0.025, 0.0, enemy.global_position)
		var split_count = 2
		for i in range(split_count):
			var sub_subunits = maxi(0, enemy.progress_subunits - (i * 200))
			_spawn_enemy_instance(
				"slime_spore",
				enemy.current_node,
				enemy.target_node,
				1, # mini level 1
				sub_subunits,
				true,
				enemy.spawn_distance,
				enemy.spawn_seed + i + 1
			)

func _on_start_wave_requested() -> void:
	if not is_game_active or is_game_over or get_tree().paused or is_wave_active:
		return
	is_wave_active = true
	# Persist an interrupted-combat marker before starting the simulation.
	if not _save_current_run():
		is_wave_active = false
		_update_hud_display()
		return
	hud.close_inspector()
	harvest_cleanup_timer = 0.0
	_core_warning_played = false
	wave_enemies_spawned = 0
	wave_enemies_reached_core = 0
	var wave_num = maxi(1, dag.step_count) if dag else 1
	core_max_health = GameBalance.get_core_max_hp(wave_num)
	core_health = core_max_health
	AudioManager.play_sfx("wave_start")
	AudioManager.start_combat_phase_music(1.0)
	if wave_manager:
		wave_rng.seed = RunRng.hash_seed(run_seed, "wave", wave_num)
		wave_manager.prepare_wave(wave_num, wave_rng)

	_spawn_wave_resource_blobs(wave_num)
	hud.update_wave_status(wave_num, true, wave_manager.get_remaining_spawns_count() if wave_manager else 0, 0)
	hud.advance_tutorial_on_action("start_wave")
	_update_hud_display()
	_refresh_selected_tile_context()
	_refresh_hover_overlay()

func _spawn_wave_resource_blobs(wave_num: int) -> void:
	wave_resource_totals.clear()
	for b in active_resource_blobs:
		if is_instance_valid(b):
			b.queue_free()
	active_resource_blobs.clear()

	if dag == null:
		return

	# 1. Core biomass deposit (constant reliable harvest on the core)
	var core_bounty = GameBalance.CORE_BLOB_YIELD
	var core_blob_hp = 60
	var core_blob = ResourceBlob.new()
	effects_node.add_child(core_blob)
	core_blob.setup(dag.core, core_blob_hp, core_bounty, SF_BLOB_CORE)
	core_blob.harvest_chunk.connect(_on_resource_blob_chunk_harvested)
	core_blob.harvested.connect(_on_resource_blob_harvested)
	active_resource_blobs.append(core_blob)

	# 2. Frontier Spawner Biomass deposits (archetype-themed)
	var total_resource_budget = GameBalance.get_spawner_biomass_budget(wave_num, dag.spawners.size())
	var spawner_biomass_yields = GameBalance.distribute_spawner_biomass(dag.spawners, dag.dist_from_core, dag.core, total_resource_budget)

	var spawner_blob_frames: Dictionary = {
		GameBalance.SpawnerType.ACID: SF_BLOB_ACID,
		GameBalance.SpawnerType.MAGMA: SF_BLOB_MAGMA,
		GameBalance.SpawnerType.VOID: SF_BLOB_VOID,
		GameBalance.SpawnerType.CRYSTAL: SF_BLOB_CRYSTAL,
		GameBalance.SpawnerType.FISSION: SF_BLOB_SPORE,
	}

	for sp in dag.spawners:
		var spawner_yield = spawner_biomass_yields.get(sp, 0)
		if spawner_yield < GameBalance.MIN_BLOB_YIELD:
			continue
		var blob_hp = GameBalance.get_resource_blob_hp(spawner_yield)
		var sp_type = dag.spawner_types.get(sp, GameBalance.SpawnerType.ACID)
		var sf = spawner_blob_frames.get(sp_type, SF_BLOB_SPORE)

		var blob = ResourceBlob.new()
		effects_node.add_child(blob)
		blob.setup(sp, blob_hp, spawner_yield, sf)
		blob.harvest_chunk.connect(_on_resource_blob_chunk_harvested)
		blob.harvested.connect(_on_resource_blob_harvested)
		active_resource_blobs.append(blob)

	for blob in active_resource_blobs:
		wave_resource_totals[blob.coord] = blob.biomass_yield
	if board_view:
		board_view.update_spawner_resource_states(active_resource_blobs)

func _on_resource_blob_chunk_harvested(_blob: ResourceBlob, amount: int) -> void:
	if is_game_over:
		return
	biomass_collected += amount
	biomass += amount
	_update_hud_display()

func _on_resource_blob_harvested(blob: ResourceBlob, _total_yield: int) -> void:
	active_resource_blobs.erase(blob)
	AudioManager.play_sfx("resource_harvest", 0.025, 0.0, blob.global_position)
	if board_view:
		board_view.update_spawner_resource_states(active_resource_blobs)
	_update_hud_display()

func _on_wave_cleared() -> void:
	if is_game_over or not is_wave_active:
		return
	waves_completed += 1
	is_wave_active = false
	wave_manager.stop()
	AudioManager.play_sfx("wave_clear")
	# Fade out combat music with a pause before introducing build music
	AudioManager.start_build_phase_music(1.2, 0.8)

	if combat_system:
		combat_system.clear_ground_hazards()

	# Also reset defense attack states
	for d in active_defenses:
		if is_instance_valid(d):
			d.stop_combat()

	for b in active_resource_blobs:
		if is_instance_valid(b):
			b.expire()
	active_resource_blobs.clear()
	if board_view:
		board_view.update_spawner_resource_states(active_resource_blobs)

	var wave_num = maxi(1, dag.step_count + 1) if dag else 1
	core_max_health = GameBalance.get_core_max_hp(wave_num)
	core_health = core_max_health

	if dag:
		var previous_tiles: int = dag.nodes.size()
		dag.step()
		rebuild_board()
		if dag.nodes.size() > previous_tiles:
			_play_board_expansion_after_clear()

	_update_hud_display()
	_refresh_selected_tile_context()
	_refresh_hover_overlay()
	_save_current_run()

func _on_game_over(record_result: bool = true, play_sound: bool = true) -> void:
	if is_game_over:
		return
	is_run_in_progress = false
	is_game_over = true
	is_wave_active = false
	core_health = 0
	wave_manager.stop()
	tick_manager.reset()
	if combat_system:
		combat_system.clear()
	for d in active_defenses:
		if is_instance_valid(d):
			d.stop_combat()
	_clear_active_enemy_entities()
	_clear_active_resource_blobs()
	clear_session_selection(true)
	_update_hud_display()
	AudioManager.start_build_phase_music(1.2, 0.8)
	_save_current_run()
	if play_sound:
		AudioManager.play_defeat()
	get_tree().paused = true
	var wave_num = maxi(1, dag.step_count) if dag else 1
	var stats := {
		"wave": wave_num,
		"biomass": biomass,
		"kills": enemies_killed,
		"biomass_collected": biomass_collected,
		"defenses_placed": defenses_placed,
		"waves_completed": waves_completed,
		"peak_defenses": peak_defenses,
		"run_time": run_time_seconds,
		"run_seed": run_seed,
	}
	if record_result:
		MetaProgression.record_defeat(stats)
	if hud:
		hud.show_defeat_screen(stats)

func _on_restart_run_requested() -> void:
	if not active_run_id.is_empty():
		SaveManager.delete_run(active_run_id)
		active_run_id = ""
	get_tree().paused = false
	active_run_id = SaveManager.create_run("New Run")
	reset_board(1)
	is_run_in_progress = true
	_save_current_run()
	core_health = core_max_health
	biomass = GameBalance.STARTING_BIOMASS
	_update_hud_display()
	AudioManager.start_build_phase_music(1.0)

func _save_current_run() -> bool:
	if active_run_id.is_empty():
		return false
	var def_list: Array = []
	for d in active_defenses:
		if is_instance_valid(d):
			def_list.append(d.serialize())

	var state = {
		"version": 5,
		"is_game_over": is_game_over,
		"is_wave_active": is_wave_active,
		"run_seed": str(run_seed),
		"map_rng_state": str(map_rng.state),
		"combat_rng_state": str(combat_rng.state),
		"wave": maxi(1, dag.step_count) if dag else 1,
		"biomass": biomass,
		"core_health": core_health,
		"core_max_health": core_max_health,
		"dag": dag.serialize() if dag else {},
		"defenses": def_list,
		"kills": enemies_killed,
		"biomass_collected": biomass_collected,
		"defenses_placed": defenses_placed,
		"waves_completed": waves_completed,
		"peak_defenses": peak_defenses,
		"run_time": run_time_seconds,
	}
	var saved := SaveManager.save_run(active_run_id, state)
	if saved:
		MetaProgression.record_run_progress(active_run_id, state)
	return saved


func _on_save_and_quit_requested() -> void:
	if not is_game_active or is_wave_active:
		return
	if _save_current_run():
		_on_quit_to_menu_requested()


func _on_abandon_run_requested() -> void:
	# Abandoning run during active combat counts as defeat
	_on_game_over()

func _on_resume_run_requested() -> void:
	clear_session_selection(true)
	var state = SaveManager.load_run(active_run_id) if not active_run_id.is_empty() else {}
	if state.is_empty():
		push_error("Run could not be loaded; returning to menu")
		_on_quit_to_menu_requested()
		return
	var restore_defeat := bool(state.get("is_game_over", false)) or bool(state.get("is_wave_active", false))
	is_game_over = false
	if hud:
		hud.is_game_over_inspect = false
	run_seed = int(state.get("run_seed", 0))
	if not state.has("run_seed"):
		_roll_new_run_seed()
	_apply_run_seeds()
	biomass = int(state.get("biomass", GameBalance.STARTING_BIOMASS))
	var wave_num = int(state.get("wave", 1))
	core_max_health = GameBalance.get_core_max_hp(wave_num)
	core_health = clampi(int(state.get("core_health", state.get("core_hp", core_max_health))), 0, core_max_health)
	restore_defeat = restore_defeat or core_health <= 0
	biomass_collected = int(state.get("biomass_collected", 0))
	waves_completed = int(state.get("waves_completed", 0))
	defenses_placed = int(state.get("defenses_placed", state.get("defenses", []).size()))
	enemies_killed = int(state.get("kills", 0))
	peak_defenses = int(state.get("peak_defenses", 0))
	run_time_seconds = float(state.get("run_time", 0.0))
	_core_warning_played = false
	wave_enemies_spawned = 0
	wave_enemies_reached_core = 0
	harvest_cleanup_timer = 0.0
	is_wave_active = false

	if tick_manager:
		tick_manager.reset()

	_clear_active_defense_entities()
	_clear_active_enemy_entities()
	_clear_active_resource_blobs()

	# Drop menu-reset board visuals before applying the saved DAG (prevents ghost tiles).
	if board_view:
		board_view.clear_board()
	if combat_system:
		combat_system.clear()
	if wave_manager:
		wave_manager.reset()
	if dag:
		dag.set_map_rng(map_rng)
		if state.has("dag") and state["dag"] is Dictionary and not state["dag"].is_empty():
			dag.deserialize(state["dag"])
		else:
			dag.step_count = wave_num
	if state.get("map_rng_state", "") is String and str(state.get("map_rng_state", "")).is_valid_int():
		map_rng.state = int(state["map_rng_state"])
	if state.get("combat_rng_state", "") is String and str(state.get("combat_rng_state", "")).is_valid_int():
		combat_rng.state = int(state["combat_rng_state"])
	_restore_defenses_from_save(state.get("defenses", []))
	rebuild_board()

	if board_view:
		board_view.update_spawner_resource_states(active_resource_blobs)

	_update_hud_display()
	hud.update_wave_status(wave_num, false, 0, 0)
	if restore_defeat:
		_on_game_over(false, false)
		return
	else:
		is_run_in_progress = true
	AudioManager.start_build_phase_music(1.0)


func _clear_active_defense_entities() -> void:
	for d in active_defenses:
		if is_instance_valid(d):
			d.queue_free()
	active_defenses.clear()

func _clear_active_enemy_entities() -> void:
	for e in active_enemies:
		if is_instance_valid(e):
			e.queue_free()
	active_enemies.clear()

func _clear_active_resource_blobs() -> void:
	for b in active_resource_blobs:
		if is_instance_valid(b):
			b.queue_free()
	active_resource_blobs.clear()


func _restore_defenses_from_save(defs: Array) -> void:
	var restored := {}
	for d_data in defs:
		if not d_data is Dictionary:
			continue
		var c = Vector2i(int(d_data.get("coord_x", 0)), int(d_data.get("coord_y", 0)))
		var t = int(d_data.get("type", 0))
		if dag == null or not dag.nodes.has(c) or restored.has(c) or t not in range(5):
			continue
		var node = dag.get_node(c)
		if node and node.type == HexDAG.NodeType.FOUNDATION:
			dag.place_defense(c, t)
		elif node == null or node.type != HexDAG.NodeType.DEFENSE:
			continue
		elif node:
			node.sub_type = t
		restored[c] = true
		_spawn_defense_instance(c, t)
		var donor_1 = int(d_data.get("donor_1", -1))
		var donor_2 = int(d_data.get("donor_2", -1))
		var target: Defense = null
		for d in active_defenses:
			if is_instance_valid(d) and d.coord == c:
				target = d
				break
		if target == null:
			continue
		if donor_1 >= 0:
			target.merge_with(DefenseAttributes.create_default(donor_1), false)
		if donor_2 >= 0:
			target.merge_with(DefenseAttributes.create_default(donor_2), false)
		target.restore_simulation_state(d_data)

func _set_world_graph_visible(vis: bool) -> void:
	tiles_node.visible = vis
	connectors_node.visible = vis
	defenses_node.visible = vis
	enemies_node.visible = vis
	effects_node.visible = vis
	if board_view:
		board_view.visible = vis


func _on_quit_to_menu_requested() -> void:
	is_game_active = false
	is_run_in_progress = false
	active_run_id = ""
	get_tree().paused = true
	clear_session_selection(true)
	_set_world_graph_visible(false)
	reset_board(1)
	AudioManager.start_build_phase_music(1.2)
	if hud:
		hud.show_main_menu()

func rebuild_board() -> void:
	if combat_system:
		combat_system.set_route_graph(dag)
	for defense in active_defenses:
		if is_instance_valid(defense):
			defense.invalidate_route_cache()
	if board_view:
		board_view.sync_board()

	# Synchronize active defense entities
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

func _on_reset_board_requested(num_branches: int) -> void:
	if not is_game_active or is_game_over or not GameBalance.DEBUG_TOOLS_ENABLED:
		return
	reset_board(clampi(num_branches, 1, 3))


func _on_reset_game_over_requested() -> void:
	if not GameBalance.DEBUG_TOOLS_ENABLED or not is_game_active or not is_game_over:
		return
	is_game_over = false
	is_run_in_progress = true
	is_wave_active = false
	core_health = core_max_health
	_core_warning_played = false
	harvest_cleanup_timer = 0.0
	wave_manager.stop()
	tick_manager.reset()
	clear_session_selection(true)
	if hud:
		hud.reset_game_over_debug_ui()
	_update_hud_display()
	_refresh_hover_overlay()
	_save_current_run()


func reset_board(num_branches: int, seed_override: Variant = null) -> void:
	is_game_over = false
	if hud:
		hud.is_game_over_inspect = false
		hud.hide_defeat_screen()
	clear_session_selection(true)
	_clear_active_resource_blobs()
	tick_manager.reset()
	core_max_health = GameBalance.get_core_max_hp(1)
	for e in active_enemies:
		if is_instance_valid(e):
			e.queue_free()
	active_enemies.clear()

	for child in enemies_node.get_children():
		child.queue_free()
	for child in effects_node.get_children():
		child.queue_free()
	for d in active_defenses:
		if is_instance_valid(d):
			d.queue_free()
	active_defenses.clear()

	core_health = core_max_health
	biomass = GameBalance.STARTING_BIOMASS

	current_wave = 1
	is_wave_active = false
	biomass_collected = 0
	defenses_placed = 0
	waves_completed = 0
	enemies_killed = 0
	peak_defenses = 0
	run_time_seconds = 0.0
	if seed_override is int:
		run_seed = seed_override
	else:
		_roll_new_run_seed()
	_apply_run_seeds()

	if combat_system:
		combat_system.clear()
	if wave_manager:
		wave_manager.reset()
	if board_view:
		board_view.clear_board()

	if dag:
		dag.set_map_rng(map_rng)
		dag.reset(num_branches)
	if camera:
		camera.reset_camera(true)
	rebuild_board()

func _has_affordable_build_action() -> bool:
	if dag == null or biomass < GameBalance.DEFENSE_COST:
		return false
	for node in dag.nodes.values():
		if node.type == HexDAG.NodeType.FOUNDATION:
			return true
	for defense in active_defenses:
		if is_instance_valid(defense) and not defense.is_queued_for_deletion() and defense.attributes != null and defense.attributes.tier < 3:
			return true
	return false

func _update_hud_display() -> void:
	if board_view:
		board_view.build_preview_enabled = _can_modify_board()
		board_view.selection_ranges_enabled = not is_game_over
	if build_controller:
		build_controller.mutations_enabled = _can_modify_board()
	if hud:
		hud.is_game_over_inspect = is_game_over
		if combat_system:
			hud.set_spike_counts(combat_system.get_spike_counts())
		hud.update_selection(build_controller.selected_defense_type if build_controller else 0)
		if dag:
			_update_resource_preview()
			hud.update_biomass_status(biomass)
			hud.update_core_status(core_health, core_max_health, dag.spawners.size())
			var remaining_spawns = wave_manager.get_remaining_spawns_count() if wave_manager else 0
			var display_wave = maxi(1, dag.step_count)
			hud.update_wave_status(display_wave, is_wave_active, remaining_spawns, active_enemies.size())
			hud.set_build_actions_available(_has_affordable_build_action())


func _advance_debug_steps(count: int) -> void:
	if not GameBalance.DEBUG_TOOLS_ENABLED or not is_game_active or is_game_over or is_wave_active:
		return
	for index in range(clampi(count, 1, 100)):
		if not dag.step():
			break
	core_max_health = GameBalance.get_core_max_hp(maxi(1, dag.step_count))
	core_health = core_max_health
	rebuild_board()
	_save_current_run()


func _update_resource_preview() -> void:
	if not hud or not dag:
		return
	var wave_num := maxi(1, dag.step_count)
	var budget := GameBalance.get_spawner_biomass_budget(wave_num, dag.spawners.size())
	var biomass_yields := GameBalance.distribute_spawner_biomass(dag.spawners, dag.dist_from_core, dag.core, budget)
	biomass_yields[dag.core] = GameBalance.CORE_BLOB_YIELD
	var remaining: Dictionary = {}
	if is_wave_active:
		for coord in wave_resource_totals:
			remaining[coord] = 0
		for blob in active_resource_blobs:
			if is_instance_valid(blob):
				remaining[blob.coord] = maxi(0, blob.biomass_yield - blob.harvested_amount)
	hud.set_resource_preview(biomass_yields, wave_num, is_wave_active, remaining, wave_resource_totals if is_wave_active else {})
	_update_enemy_previews(wave_num)


func _on_reset_all_data_requested() -> void:
	if not GameBalance.DEBUG_TOOLS_ENABLED:
		return
	# Stop the current run without saving or awarding progression.
	_on_quit_to_menu_requested()
	var router := get_node_or_null("/root/InputRouter")
	if router:
		router.reset_to_defaults()
	AudioManager.reset_mixer_defaults()
	if hud:
		hud.crt_toggled.emit(true)
	var reset_ok := SaveManager.reset_all_data()
	if hud:
		hud.refresh_after_data_reset(reset_ok)


func _refresh_selected_tile_context() -> void:
	if not hud or not hud._context_open or not build_controller.has_selection():
		return
	var focused := get_viewport().gui_get_focus_owner()
	var coord := build_controller.selected_tile
	var node := dag.get_node(coord)
	if node == null:
		if dag.cached_boundary.has(coord):
			hud.open_fog_inspector(coord)
		else:
			build_controller.clear_selection()
		return
	if node.type == HexDAG.NodeType.DEFENSE:
		for defense in active_defenses:
			if is_instance_valid(defense) and defense.coord == coord:
				hud.open_inspector(coord, defense, build_controller.highlighted_type)
				break
	else:
		hud.open_tile_inspector(coord, node, dag.spawner_types.get(coord, 0))
	# If a transition removed the focused action, leave focus on the reachable header.
	if focused and (not focused.is_visible_in_tree() or focused is BaseButton and focused.disabled):
		hud._auto_focus(hud.btn_close_inspector)


func _update_enemy_previews(wave_num: int) -> void:
	var key := "%d:%d:%d:%d:%d" % [run_seed, wave_num, dag.spawners.hash(), dag.spawner_types.hash(), dag.dist_from_core.hash()]
	if key == _enemy_preview_key:
		return
	_enemy_preview_key = key
	# A separate RNG previews the exact schedule without advancing gameplay RNG state.
	var rng := RandomNumberGenerator.new()
	rng.seed = RunRng.hash_seed(run_seed, "wave", wave_num)
	var plan := WaveManager.new(dag)
	plan.prepare_wave(wave_num, rng)
	var profiles: Dictionary = {}
	var max_level := 1
	for event in plan.scheduled_spawns:
		max_level = maxi(max_level, event.level)
		var profile: Dictionary = profiles.get(event.spawner_coord, {"count": 0, "min_level": event.level, "max_level": event.level})
		profile["count"] += 1
		profile["potential_core_damage"] = int(profile.get("potential_core_damage", 0)) + plan.get_core_damage(event.slime_type, event.level)
		profile["min_level"] = mini(profile["min_level"], event.level)
		profile["max_level"] = maxi(profile["max_level"], event.level)
		var stats: Dictionary = GameBalance.SLIME_BASE_STATS[event.slime_type]
		profile["MAX HP"] = GameBalance.get_enemy_max_hp(stats["base_hp"], profile["max_level"])
		profile["SPEED"] = stats["speed"]
		profile["ARMOR"] = stats.get("flat_armor", 0)
		profile["CORE DAMAGE"] = plan.get_core_damage(event.slime_type, profile["max_level"])
		profiles[event.spawner_coord] = profile
	var bounds := {"MAX HP": 1.0, "SPEED": 1.0, "ARMOR": 1.0, "CORE DAMAGE": float(max_level * 10)}
	for stats in GameBalance.SLIME_BASE_STATS.values():
		bounds["MAX HP"] = maxf(bounds["MAX HP"], GameBalance.get_enemy_max_hp(stats["base_hp"], max_level))
		bounds["SPEED"] = maxf(bounds["SPEED"], stats["speed"])
		bounds["ARMOR"] = maxf(bounds["ARMOR"], stats.get("flat_armor", 0))
	hud.set_enemy_profiles(profiles, bounds)

func _play_board_expansion_after_clear() -> void:
	var expansion_wave: int = waves_completed
	var expansion_run: String = active_run_id
	# Let the wave-clear chord speak first; suppress if the player already left build.
	await get_tree().create_timer(0.65, false).timeout
	if is_game_active and not is_game_over and not is_wave_active and waves_completed == expansion_wave and active_run_id == expansion_run:
		AudioManager.play_sfx("board_expand", 0.0, -3.0)
