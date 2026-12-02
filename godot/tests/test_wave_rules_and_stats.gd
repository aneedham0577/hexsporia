extends SceneTree
var failures := 0
func check(ok: bool, message: String) -> void:
	if not ok:
		failures += 1
		push_error(message)
func _initialize() -> void:
	call_deferred("run_checks")
func settle() -> void:
	for i in range(3):
		await process_frame
func run_checks() -> void:
	# Every enemy mix must be lethal when entirely undefended, including early spore waves.
	var dag := HexDAG.new()
	var sp := Vector2i(1, 0)
	dag.spawners.append(sp)
	var rng := RandomNumberGenerator.new()
	var manager := WaveManager.new(dag)
	for type in range(5):
		dag.spawner_types[sp] = type
		for wave in [1, 2, 5, 25, 100]:
			for run_seed in [0, 17, 123]:
				rng.seed = run_seed
				manager.prepare_wave(wave, rng)
				check(manager.get_scheduled_core_damage() > GameBalance.get_core_max_hp(wave), "Wave damage must exceed core HP")
	var original := MetaProgression.load_meta()
	MetaProgression.save_meta({})
	var scene = load("res://assets/scenes/main.tscn").instantiate()
	root.add_child(scene)
	scene.set_process(false)
	await settle()
	var hud = scene.hud
	hud._start_new_run_confirmed()
	scene._on_new_run_requested("Wave rules regression", "17")
	var rid: String = scene.active_run_id
	scene._on_start_wave_requested()
	scene.wave_manager.scheduled_spawns.clear()
	var enemy = scene._spawn_enemy_instance("slime_spore", scene.dag.spawners[0], scene.dag.core, 1)
	scene.core_health = 10000
	scene.wave_enemies_spawned = 1
	scene._on_enemy_reached_core(enemy)
	check(scene.core_health == 10000 - scene.wave_manager.get_core_damage("slime_spore", 1) and not scene.is_game_over, "All enemies breaching must not force a defeat when core survives")
	scene._clear_active_enemy_entities()
	scene._on_wave_cleared()
	scene._on_wave_cleared()
	check(scene.waves_completed == 1, "Wave clear must count exactly once")
	check(int(MetaProgression.load_meta().totals.waves_completed) == 1, "Completed waves must enter lifetime totals")
	scene._on_save_and_quit_requested()
	hud._start_new_run_confirmed()
	scene._on_run_selected(rid)
	check(scene.waves_completed == 1, "Wave totals must persist through save/load")
	scene._on_game_over(false, false)
	check(not hud.defeat_stats_label.text.contains("BEST WAVE") and not hud.defeat_stats_label.text.contains("MOST DEFENSES"), "Game over must show run stats only")
	scene._on_quit_to_menu_requested()
	hud._open_runs_menu()
	await settle()
	var red_marker := false
	for label in hud._runs_list_vbox.find_children("*", "RichTextLabel", true, false):
		if label.text.contains("[color=#ef4444]GAME OVER[/color]"):
			red_marker = true
	check(red_marker, "Defeated saves must have a red Game Over marker")
	hud._close_runs_menu()
	hud.open_options_from_main_menu()
	await settle()
	check(not hud.pause_menu_overlay.get_node("Center/Panel/VBox/TabHint").visible, "Options must omit tab hint label")
	var bar: TabBar = hud.pause_tabs.get_tab_bar()
	bar.grab_focus()
	var right := InputEventKey.new()
	right.keycode = KEY_RIGHT
	right.physical_keycode = KEY_RIGHT
	right.pressed = true
	var previous: int = hud.pause_tabs.current_tab
	Input.parse_input_event(right)
	await settle()
	right.pressed = false
	Input.parse_input_event(right)
	check(hud.pause_tabs.current_tab == previous + 1, "Options tab bar must support arrow navigation")
	hud.pause_tabs.current_tab = hud._statistics_tabs.get_parent().get_parent().get_index()
	hud._refresh_statistics()
	await settle()
	hud._statistics_tabs.current_tab = 0
	await settle()
	var value_x: float = hud._statistics_labels[0].get_child(1).position.x
	hud._statistics_tabs.current_tab = 1
	await settle()
	check(is_equal_approx(value_x, hud._statistics_labels[1].get_child(1).position.x), "Totals and bests must use the same value column")
	var found_defenses := false
	for label in hud._statistics_labels[1].get_children():
		if label.text == "MOST DEFENSES":
			found_defenses = true
		check(not label.text.contains("SIMULTANEOUS"), "Simultaneous count must stay internal")
	check(found_defenses, "Bests must show a single Most Defenses stat")
	hud.close_options_to_main_menu()
	hud._set_type_picker_visible(true)
	hud._set_context_visible(true, true)
	hud.set_ui_nav_enabled(true)
	hud.update_selection(1)
	hud.buttons[2].focus_mode = Control.FOCUS_ALL
	hud.buttons[2].grab_focus()
	check(hud.buttons[1].get_node("SelectedTypeOutline").visible and not hud.buttons[2].get_node("SelectedTypeOutline").visible, "Selected defense outline must be independent of focus")
	var enter := InputEventKey.new()
	enter.keycode = KEY_ENTER
	enter.pressed = true
	check(not scene.build_controller.handle_input(enter), "Enter must not globally confirm context actions")
	SaveManager.delete_run(rid)
	MetaProgression.save_meta(original)
	paused = false
	scene.queue_free()
	await settle()
	print("Wave rules and stats checks complete: %d failures" % failures)
	quit(1 if failures else 0)
