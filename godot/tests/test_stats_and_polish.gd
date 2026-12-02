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
	var original := MetaProgression.load_meta()
	MetaProgression.save_meta({})
	var audio = root.get_node("AudioManager")
	audio._last_variant.erase("ui_click")
	var scene = load("res://assets/scenes/main.tscn").instantiate()
	root.add_child(scene)
	scene.set_process(false)
	await settle()
	var hud = scene.hud
	check(not audio._last_variant.has("ui_click"), "Scene initialization must not play a UI click")
	hud._btn_statistics.pressed.emit()
	await settle()
	check(hud.pause_tabs.get_current_tab_control().name == "Statistics", "Main menu Statistics must open its tab")
	check(hud._statistics_tabs.get_tab_count() == 2, "Statistics must separate totals and bests")
	hud._statistics_tabs.get_tab_bar().grab_focus()
	var right := InputEventKey.new()
	right.keycode = KEY_RIGHT
	right.physical_keycode = KEY_RIGHT
	right.pressed = true
	Input.parse_input_event(right)
	await settle()
	right.pressed = false
	Input.parse_input_event(right)
	check(hud._statistics_tabs.current_tab == 1, "Arrow navigation must reach lifetime bests")
	hud.close_options_to_main_menu()
	hud._open_runs_menu()
	await settle()
	hud._new_run_name_edit.grab_focus()
	var event := InputEventJoypadButton.new()
	event.button_index = JOY_BUTTON_A
	event.pressed = true
	Input.parse_input_event(event)
	await settle()
	check(hud._new_run_name_edit.is_editing(), "A must enter text editing")
	event.pressed = false
	Input.parse_input_event(event)
	check(hud._runs_back.get_node("ContrastBacking").color == Color.BLACK, "Buttons need black contrast backing")
	check(hud._runs_list_vbox.get_parent() is MarginContainer, "Saved list needs space for focus outlines")
	hud._close_runs_menu()
	hud._start_new_run_confirmed()
	scene._on_new_run_requested("Stats regression", "12345")
	var rid: String = scene.active_run_id
	var ground := Vector2i.ZERO
	for coord in scene.dag.nodes:
		if scene.dag.nodes[coord].type == HexDAG.NodeType.GROUND:
			ground = coord
			break
	scene._on_resource_blob_chunk_harvested(null, 75)
	scene.biomass = 1000
	scene._on_hex_clicked(ground)
	scene._on_confirm_action_requested()
	check(scene.defenses_placed == 1 and scene.biomass_collected == 75, "Run counters must count placement and collected biomass")
	scene._on_confirm_action_requested()
	check(scene.active_defenses[0].attributes.merge_level == 2, "Prepare an upgraded defense")
	hud.update_wave_status(1, true, 5, 0)
	check(not hud.btn_sell_defense.visible and hud.btn_sell_defense.disabled, "Recycle must hide when wave starts")
	hud.update_wave_status(1, false)
	check(hud.btn_sell_defense.visible == (GameBalance.DEBUG_TOOLS_ENABLED and GameBalance.RECYCLE_ENABLED), "Recycle must return between waves")
	scene._save_current_run()
	var totals: Dictionary = MetaProgression.load_meta().totals.duplicate()
	scene._save_current_run()
	check(MetaProgression.load_meta().totals == totals, "Repeated saves must not double-count lifetime totals")
	scene._on_save_and_quit_requested()
	hud._start_new_run_confirmed()
	scene._on_run_selected(rid)
	check(scene.biomass_collected == 75 and scene.defenses_placed == 1, "Run counters must survive loading")
	check(scene.active_defenses[0].modulate == Color.WHITE and scene.active_defenses[0].scale == Vector2.ONE, "Loading upgrade must not replay fusion pop")
	check(scene.active_defenses[0].attributes.merge_level == 2, "Loaded upgrade must retain its attributes")
	scene._on_game_over(false, false)
	check(hud.defeat_stats_label.text.contains("BIOMASS COLLECTED") and hud.defeat_stats_label.text.contains("DEFENSES PLACED"), "Summary must contain new totals")
	check(hud._copy_seed_button.visible == GameBalance.DEBUG_TOOLS_ENABLED, "Copy seed must follow debug mode")
	check(hud.defeat_stats_label.text.contains("SEED") == GameBalance.DEBUG_TOOLS_ENABLED, "Summary seed must follow debug mode")
	check(not hud.btn_restart_run.has_theme_stylebox_override("normal"), "View Board must not use red wave styling")
	check(int(MetaProgression.load_meta().totals.completed_runs) == 1, "Defeat must count completion once")
	MetaProgression.record_run_progress(rid, SaveManager.load_run(rid))
	check(int(MetaProgression.load_meta().totals.completed_runs) == 1, "Restoring defeat must not recount completion")
	SaveManager.delete_run(rid)
	MetaProgression.save_meta(original)
	paused = false
	scene.queue_free()
	await settle()
	print("Stats and polish checks complete: %d failures" % failures)
	quit(1 if failures else 0)
