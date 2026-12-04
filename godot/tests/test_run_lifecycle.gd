extends SceneTree
## Use an isolated APPDATA directory when running this integration test.
var failures: int = 0

func check(condition: bool, message: String) -> void:
	if not condition:
		failures += 1
		push_error(message)

func _initialize() -> void:
	call_deferred("_run")

func _run() -> void:
	var scene = load("res://assets/scenes/main.tscn").instantiate()
	root.add_child(scene)
	current_scene = scene
	await process_frame
	scene.hud._start_new_run_confirmed()
	scene._on_new_run_requested("Lifecycle test")
	var rid: String = scene.active_run_id
	check(not rid.is_empty(), "Run creation failed")
	var ground := Vector2i.ZERO
	for c in scene.dag.nodes:
		if scene.dag.nodes[c].type == HexDAG.NodeType.FOUNDATION:
			ground = c
			break
	check(ground != Vector2i.ZERO, "Missing ground tile")
	scene.build_controller.select_tile(ground)
	scene._on_confirm_action_requested()
	check(scene.active_defenses.size() == 1, "Build should succeed before wave")
	scene._on_start_wave_requested()
	check(scene.is_wave_active, "Wave should start")
	check(scene.active_run_id == rid, "Starting combat must retain run identity")
	check(bool(SaveManager.load_run(rid).get("is_wave_active", false)), "Combat marker must persist")
	var nodes_before: int = scene.dag.nodes.size()
	# A breach while scheduled enemies remain must not cause premature defeat.
	var breacher = scene._spawn_enemy_instance("slime_acid", Vector2i(1, 0), Vector2i.ZERO, 1)
	scene.core_health = 100000
	scene._on_enemy_reached_core(breacher)
	check(not scene.is_game_over, "Pending spawns must prevent all-breached defeat")
	# Exercise lethal damage inside the enemy iteration, including its early return.
	scene.core_health = 1
	breacher.is_emerging = false
	breacher.progress_subunits = GameBalance.MILLITILES_PER_TILE
	scene._simulation_tick()
	check(scene.is_game_over and not scene.is_wave_active, "Defeat must end wave immediately")
	check(not scene.wave_manager.is_wave_active and scene.wave_manager.scheduled_spawns.is_empty(), "Defeat must cancel pending spawns")
	check(scene.active_enemies.is_empty() and scene.active_resource_blobs.is_empty(), "Defeat must clear combat entities")
	check(SaveManager.load_run(rid).get("is_game_over", false), "Defeat must persist")
	scene.hud.btn_restart_run.pressed.emit() # Inspect the board after defeat.
	var biomass_before: int = scene.biomass
	scene._on_start_wave_requested()
	scene._on_confirm_action_requested()
	scene._on_defense_recycle_requested(ground)
	scene._on_reset_board_requested(3)
	scene._simulation_tick()
	scene._update_hud_display()
	check(not scene.is_wave_active and scene.biomass == biomass_before, "Defeated board commands must be read-only")
	check(scene.dag.nodes.size() == nodes_before and scene.active_defenses.size() == 1, "Defeated board must not expand or lose defenses")
	check(scene.hud.btn_start_wave.disabled and scene.hud.btn_confirm.disabled, "HUD refresh must preserve defeat permissions")
	scene._on_quit_to_menu_requested()
	scene.hud._start_new_run_confirmed()
	scene._on_run_selected(rid)
	check(scene.is_game_over and not scene.is_wave_active, "Reload must restore defeat")
	check(scene.active_defenses.size() == 1 and scene.dag.nodes.size() == nodes_before, "Reload must restore defeated board")
	check(scene.core_health == 0, "Reload must preserve zero core health")
	var meta_before := MetaProgression.load_meta()
	scene._on_game_over()
	check(MetaProgression.load_meta() == meta_before, "Repeated defeat must not award duplicate progression")
	scene._on_quit_to_menu_requested()
	scene.hud._start_new_run_confirmed()
	scene._on_new_run_requested("Second lifecycle test")
	var second_id: String = scene.active_run_id
	check(not scene.is_game_over and not scene.hud.is_game_over_inspect, "New run must clear defeat state")
	scene._on_save_and_quit_requested()
	scene.hud._start_new_run_confirmed()
	scene._on_run_selected(second_id)
	check(not scene.is_game_over, "Between-wave reload must remain playable")
	var map_state: int = scene.map_rng.state
	scene._on_start_wave_requested()
	scene._on_wave_cleared()
	check(not scene.wave_manager.is_wave_active, "Wave clear must stop both wave flags")
	var saved := SaveManager.load_run(second_id)
	check(not saved.get("is_wave_active", true), "Wave clear must save a playable checkpoint")
	check(str(saved.get("map_rng_state", "")) == str(scene.map_rng.state), "Map RNG state must persist without JSON precision loss")
	check(scene.map_rng.state != map_state, "Expansion should consume map randomness")
	scene._on_start_wave_requested()
	scene._on_quit_to_menu_requested()
	scene.hud._start_new_run_confirmed()
	scene._on_run_selected(second_id)
	check(scene.is_game_over, "Interrupted Ironman wave must not become a free retry")
	check(not SaveManager.save_run("../escape", {}), "Save traversal must be rejected")
	check(SaveManager.load_run("../escape").is_empty(), "Load traversal must be rejected")
	check(not SaveManager._valid_state({"defenses": [1]}), "Malformed defenses must be rejected")
	check(not SaveManager._valid_state({"dag": {"nodes": "bad"}}), "Malformed graph must be rejected")
	for seed_value in range(10):
		var model := HexDAG.new()
		var rng := RandomNumberGenerator.new()
		rng.seed = seed_value
		model.set_map_rng(rng)
		model.reset()
		for step_index in range(20):
			model.step()
		check(HexDAG.is_valid_save(model.serialize()), "Generated board must pass save validation")
	var invalid_graph: Dictionary = scene.dag.serialize()
	var edge: Dictionary = invalid_graph["edges"][0]
	invalid_graph["edges"].append({"from_x": edge["to_x"], "from_y": edge["to_y"], "to_x": edge["from_x"], "to_y": edge["from_y"]})
	check(not HexDAG.is_valid_save(invalid_graph), "Cyclic saved graphs must be rejected")
	check(not SaveManager.save_run(second_id, {"defenses": [1]}), "Invalid writes must preserve prior save")
	check(not SaveManager.load_run(second_id).is_empty(), "Rejected write must leave previous save readable")
	SaveManager.delete_run(rid)
	SaveManager.delete_run(second_id)
	print("Lifecycle checks complete: %d failures" % failures)
	paused = false
	var audio = root.get_node("AudioManager")
	if audio._music_tween and audio._music_tween.is_valid():
		audio._music_tween.kill()
	for player in audio._music_players + audio._sfx_pool + audio._ui_pool + audio._phase_players.values():
		player.stop()
		player.stream = null
	audio._cue_player.stop()
	audio._cue_player.stream = null
	audio._music_cache.clear()
	audio._sfx_cache.clear()
	scene.queue_free()
	await process_frame
	quit(1 if failures else 0)
