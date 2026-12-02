extends SceneTree
var failures := 0
func check(ok: bool, message: String) -> void:
	if not ok:
		failures += 1
		push_error(message)
func _initialize() -> void:
	call_deferred("run_checks")
func settle() -> void:
	for index in range(3):
		await process_frame
func run_checks() -> void:
	# This test intentionally resets saves; it may only run in this disposable profile.
	if not OS.get_user_data_dir().replace("\\", "/").contains("/temp/reset-data-test/"):
		push_error("Use the isolated temp/reset-data-test APPDATA profile for this test")
		quit(1)
		return
	var scene = load("res://assets/scenes/main.tscn").instantiate()
	root.add_child(scene)
	scene.set_process(false)
	await settle()
	var hud = scene.hud
	hud._btn_statistics.pressed.emit()
	await settle()
	for grid in hud._statistics_labels:
		check(grid.get_parent() is MarginContainer and grid.get_parent().get_theme_constant("margin_top") == 20, "Each stats table needs padding below its tab strip")
		for index in range(0, grid.get_child_count(), 2):
			if grid.get_child(index).text.contains("BIOMASS"):
				check(grid.get_child(index + 1).get_theme_color("font_color") == Color("4ade80"), "Statistics biomass values must be green")
	hud.close_options_to_main_menu()
	hud._start_new_run_confirmed()
	scene._on_new_run_requested("Preview and reset regression", "17")
	var rid: String = scene.active_run_id
	scene._on_hex_clicked(scene.dag.core)
	check(hud._resource_yield_label.visible and hud._resource_yield_label.text.contains("NEXT WAVE") and hud._resource_yield_label.text.contains("40 BIOMASS"), "Core must preview next wave bounty")
	var sp: Vector2i = scene.dag.spawners[0]
	scene._on_hex_clicked(sp)
	var expected: int = hud._resource_bounties[sp]
	check(hud._resource_yield_label.text.contains("%d BIOMASS" % expected), "Spawner must preview its allocated bounty")
	scene._on_start_wave_requested()
	var actual := 0
	for blob in scene.active_resource_blobs:
		if blob.coord == sp:
			actual = blob.bounty_value
	check(expected == actual, "Preview must match actual spawned resource bounty")
	check(hud._resource_yield_label.text.contains("THIS WAVE"), "Active wave must not claim an unknown future allocation")
	scene._on_wave_cleared()
	scene._on_save_and_quit_requested()
	hud._open_runs_menu()
	await settle()
	var green_biomass := false
	for label in hud._runs_list_vbox.find_children("*", "RichTextLabel", true, false):
		if label.text.contains("BIOMASS [color=#4ade80]"):
			green_biomass = true
	check(green_biomass, "Saved run biomass must be green")
	hud._close_runs_menu()
	if GameBalance.DEBUG_TOOLS_ENABLED:
		MetaProgression.set_tutorial_completed(true)
		var router = root.get_node("InputRouter")
		var key := InputEventKey.new()
		key.physical_keycode = KEY_G
		router.rebind_action("focus_ui", "kbm", key)
		root.get_node("AudioManager").set_bus_linear("Master", 0.3)
		hud.open_options_from_main_menu()
		await settle()
		hud._reset_data_button.pressed.emit()
		check(SaveManager.load_run(rid).size() > 0 and MetaProgression.is_tutorial_completed(), "Opening reset dialog must not erase data")
		check(hud.get_viewport().gui_get_focus_owner().name == "Cancel", "Reset must default to cancellation")
		hud._abandon_overlay.find_child("Cancel", true, false).pressed.emit()
		check(SaveManager.load_run(rid).size() > 0, "Cancel must retain all data")
		hud._reset_data_button.pressed.emit()
		hud._abandon_overlay.find_child("ConfirmResetAllData", true, false).pressed.emit()
		await settle()
		check(SaveManager.list_runs().is_empty(), "Confirmed reset must remove every saved run")
		check(not MetaProgression.is_tutorial_completed() and MetaProgression.load_meta().get("totals", {}).is_empty(), "Reset must clear tutorial and statistics")
		check(router.get_action_label("focus_ui", "kbm") == "Tab", "Reset must restore default bindings")
		check(is_equal_approx(root.get_node("AudioManager").get_bus_linear("Master"), 1.0), "Reset must restore default audio")
		for path in ["user://audio_settings.cfg", "user://video_settings.cfg", "user://input_bindings.cfg", "user://meta_progression.json"]:
			check(not FileAccess.file_exists(path), "Reset must remove stored setting " + path)
		check(scene.active_run_id.is_empty() and hud.main_menu_center.visible, "Reset must return to main menu without an active run")
	else:
		check(hud._reset_data_button == null, "Reset button must be absent outside debug mode")
		SaveManager.delete_run(rid)
	paused = false
	scene.queue_free()
	await settle()
	print("Resource preview and reset checks complete: %d failures" % failures)
	quit(1 if failures else 0)
