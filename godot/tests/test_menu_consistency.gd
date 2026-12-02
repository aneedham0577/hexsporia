extends SceneTree
var failures := 0
func check(condition: bool, message: String) -> void:
	if not condition:
		failures += 1
		push_error(message)
func _initialize() -> void:
	call_deferred("_run")
func settle() -> void:
	for index in range(3):
		await process_frame
func _run() -> void:
	for seed_text in ["0", "12345", "-12345", "9223372036854775807", "-9223372036854775808"]:
		check(RunRng.is_valid_seed_text(seed_text), "Valid seed rejected: " + seed_text)
	for seed_text in ["", "abc", "1.5", "9223372036854775808", "-9223372036854775809"]:
		check(not RunRng.is_valid_seed_text(seed_text), "Invalid seed accepted: " + seed_text)
	var scene = load("res://assets/scenes/main.tscn").instantiate()
	root.add_child(scene)
	scene.set_process(false)
	await settle()
	var hud = scene.hud
	hud.open_options_from_main_menu()
	await settle()
	check(hud.pause_tabs.get_current_tab_control().name == "General", "Options must open General first")
	hud._btn_reset_tutorial.pressed.emit()
	check(hud._btn_reset_tutorial.text == "TUTORIAL RESET!", "Tutorial reset should provide feedback")
	hud.pause_tabs.current_tab = 1
	hud.pause_tabs.current_tab = 0
	check(hud._btn_reset_tutorial.text == "RESET TUTORIAL", "Reopening General must clear reset feedback")
	check(not hud.btn_save_quit.visible, "Exit to menu should be hidden outside a run")
	check(hud._btn_reset_tutorial.get_parent() == hud._general_content, "Reset tutorial must live in General")
	check(hud.pause_title.horizontal_alignment == HORIZONTAL_ALIGNMENT_LEFT and hud.pause_title.get_theme_color("font_color") == Color("38bdf8"), "Options header must be left aligned and blue")
	check(hud.btn_quit_game.icon == null and hud.btn_defeat_quit.icon == null and hud.btn_restart_run.icon == null, "Focus-only actions must not display Enter or A hints")
	check(hud.btn_close_pause.icon != null, "Options Back needs an icon")
	var back := InputEventAction.new()
	back.action = "ui_cancel"
	back.pressed = true
	hud._input(back)
	await settle()
	check(not hud.pause_menu_overlay.visible, "Escape must close Options")
	hud._open_runs_menu()
	await settle()
	check(hud._runs_back.icon != null, "Saved runs Back needs an icon")
	check(hud._new_run_seed_edit.visible == GameBalance.DEBUG_TOOLS_ENABLED and hud._new_run_seed_edit.editable == GameBalance.DEBUG_TOOLS_ENABLED, "Seed form must follow debug setting")
	var delete_id := SaveManager.create_run("Delete confirmation test")
	hud._refresh_runs_list()
	await settle()
	var delete_button: Button = hud._runs_list_vbox.find_child("DeleteRun", true, false)
	delete_button.grab_focus()
	delete_button.pressed.emit()
	check(delete_button.get_meta("confirming", false) and delete_button.get_theme_color("font_color") == Color("f87171"), "Delete confirmation must turn red")
	hud._new_run_seed_edit.grab_focus()
	check(delete_button.text == "DELETE" and not delete_button.get_meta("confirming", false), "Leaving delete button must cancel confirmation")
	SaveManager.delete_run(delete_id)
	hud._input(back)
	check(not hud._runs_panel.visible, "Back must close saved runs even with a field focused")
	hud._start_new_run_confirmed()
	scene._on_new_run_requested("Seed zero", "0")
	var first_id: String = scene.active_run_id
	var first_board: Dictionary = scene.dag.serialize()
	check(scene.run_seed == 0, "Explicit seed zero must not be randomized")
	scene._on_save_and_quit_requested()
	hud._start_new_run_confirmed()
	scene._on_run_selected(first_id)
	check(scene.run_seed == 0 and scene.dag.serialize() == first_board, "Zero seed must survive saving and loading")
	scene._on_quit_to_menu_requested()
	hud._start_new_run_confirmed()
	scene._on_new_run_requested("Same seed", "0")
	var second_id: String = scene.active_run_id
	check(scene.dag.serialize() == first_board, "Creating the same seed must produce the same board")
	scene._advance_debug_steps(5)
	check(scene.core_max_health == GameBalance.get_core_max_hp(maxi(1, scene.dag.step_count)) and scene.core_health == scene.core_max_health, "Debug advance must refresh current and maximum core HP")
	scene.core_health -= 17
	scene._update_hud_display()
	var damaged_hp: int = scene.core_health
	var maximum_hp: int = scene.core_max_health
	check(hud.spore_health_label.text.contains("%d / %d" % [damaged_hp, maximum_hp]) and not hud.spore_health_label.text.contains("%"), "HUD must display raw core health")
	scene._on_save_and_quit_requested()
	hud._start_new_run_confirmed()
	scene._on_run_selected(second_id)
	check(scene.core_health == damaged_hp and scene.core_max_health == maximum_hp, "Damaged core and maximum HP must survive reload")
	hud.toggle_pause()
	await settle()
	check(hud.pause_tabs.get_current_tab_control().name == "General" and hud.btn_save_quit.visible, "In-game pause must open General with Exit")
	check(hud.btn_save_quit.get_parent() == hud._general_content and hud.btn_save_quit.icon == null, "Focus-only Exit action must not show a shortcut icon")
	hud._input(back)
	await settle()
	scene._on_game_over(false, false)
	check(hud.btn_restart_run.text == "VIEW BOARD", "Board action must be renamed")
	check(hud.defeat_stats_label.text.contains("[table=2]"), "Summary values must use aligned columns")
	check(hud._defeat_back.icon != null, "Game-over Back needs an icon")
	check(hud.defeat_stats_label.text.contains("SUMMARY") and not hud.defeat_stats_label.text.contains("CARTOGRAPHIC") and not hud.defeat_stats_label.text.contains("BIO-CORRUPTIONS"), "Summary must use normal vocabulary")
	check(str(hud._copy_seed_button.get_meta("seed")) == "0", "Copy action must reference the exact displayed seed")
	hud._input(back)
	check(not hud.defeat_overlay.visible and scene.is_game_over, "Back from game over must inspect the defeated board")
	scene._on_quit_to_menu_requested()
	hud._start_new_run_confirmed()
	scene._on_new_run_requested("Large seed", "9223372036854775807")
	var large_id: String = scene.active_run_id
	check(str(SaveManager.load_run(large_id).get("run_seed")) == "9223372036854775807", "Large seed must be saved without precision loss")
	scene._on_quit_to_menu_requested()
	hud._open_runs_menu()
	await settle()
	hud._new_run_seed_edit.text = "not a seed"
	hud._runs_panel.find_child("CreateRun", true, false).pressed.emit()
	check(hud._seed_error.visible and hud._runs_panel.visible, "Invalid seed must leave the creation form open with an error")
	hud._new_run_seed_edit.text = "12345"
	hud._new_run_seed_edit.text_submitted.emit("12345")
	var form_id: String = scene.active_run_id
	check(scene.run_seed == 12345 and not hud._runs_panel.visible, "Seed form submission must start the requested seeded run")
	for rid in [first_id, second_id, large_id, form_id]:
		SaveManager.delete_run(rid)
	print("Menu consistency checks complete: %d failures" % failures)
	paused = false
	scene.queue_free()
	await settle()
	quit(1 if failures else 0)
