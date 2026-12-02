extends SceneTree
var failures := 0
func check(condition: bool, message: String) -> void:
	if not condition:
		failures += 1
		push_error(message)
func _initialize() -> void:
	call_deferred("_run")
func _run() -> void:
	var scene = load("res://assets/scenes/main.tscn").instantiate()
	root.add_child(scene)
	scene.set_process(false)
	await process_frame
	scene.hud._start_new_run_confirmed()
	scene._on_new_run_requested("Wave UI regression")
	var rid: String = scene.active_run_id
	var ground := Vector2i.ZERO
	for c in scene.dag.nodes:
		if scene.dag.nodes[c].type == HexDAG.NodeType.GROUND:
			ground = c
			break
	scene.biomass = 100000
	scene._on_hex_clicked(ground)
	check(scene.hud._context_open and scene.hud.is_confirm_available(), "Ground context should permit building before launch")
	check(scene.hud.btn_start_wave.visible, "Start wave must appear during build phase")
	scene._on_start_wave_requested()
	check(not scene.hud.btn_start_wave.visible, "Start wave must hide while the wave runs")
	check(scene.hud._context_open and scene.hud.btn_confirm.disabled, "Wave launch must disable an already-open context")
	var before: int = scene.biomass
	scene._on_confirm_action_requested()
	check(scene.active_defenses.is_empty() and scene.biomass == before, "Direct confirm must not bypass wave build lock even with debug enabled")
	check(scene.build_controller.confirm_action(scene.biomass)["action"] == "none", "Build controller must also be locked")
	scene.hud.toggle_pause()
	await process_frame
	await process_frame
	scene.hud._confirm_abandon_run()
	var overlay = scene.hud._abandon_overlay
	check(is_instance_valid(overlay) and not overlay is Window, "Abandon must use custom in-game overlay")
	check(paused and not scene.is_game_over, "Opening abandon confirmation must keep wave paused")
	check(scene.hud.get_viewport().gui_get_focus_owner().name == "Cancel", "Cancellation must have default focus")
	scene.hud._confirm_abandon_run()
	check(scene.hud._abandon_overlay == overlay, "Repeated requests must not duplicate modal")
	var cancel := InputEventAction.new()
	cancel.action = "ui_cancel"
	cancel.pressed = true
	scene.hud._input(cancel)
	check(scene.hud._abandon_overlay == null and paused and not scene.is_game_over, "Back must dismiss confirmation without abandoning or unpausing")
	scene.hud._confirm_abandon_run()
	scene.hud._abandon_overlay.find_child("ConfirmAbandon", true, false).pressed.emit()
	check(scene.is_game_over and paused and scene.hud._abandon_overlay == null, "Confirmed abandonment must transition directly to paused defeat")
	check(SaveManager.load_run(rid).get("is_game_over", false), "Abandonment must save defeat")
	scene._on_quit_to_menu_requested()
	scene.hud._start_new_run_confirmed()
	scene._on_run_selected(rid)
	check(scene.is_game_over and scene.hud.defeat_overlay.visible, "Defeated save must restore its result screen")
	check(root.get_node("AudioManager")._current_phase != "defeat", "Loading a defeated save must not replay defeat audio")
	# Defeat inspection must replace content and hide gameplay actions.
	scene.hud.btn_restart_run.pressed.emit()
	scene._on_hex_clicked(ground)
	check(not scene.hud.btn_confirm.visible and not scene.hud.btn_start_wave.visible, "Defeat inspection must hide build and wave buttons")
	check(scene.hud.inspector_stats.text == "An empty foundation. The run has ended.", "Empty defeat foundation must replace prior details")
	check(not scene.board_view.preview.range_ring.visible, "Defeat selection must not show range")
	check("[right]" not in scene.hud.defeat_stats_label.text, "Summary values must remain left aligned")
	var fog: Vector2i = scene.dag.cached_boundary.keys()[0]
	check(scene.camera._is_selectable_tile(fog), "Fog must support navigation")
	scene._on_hex_clicked(fog)
	check(scene.hud.inspector_title.text == "FOG FRONTIER", "Fog must be selectable")
	scene.hud.is_game_over_inspect = false
	scene.hud.update_wave_status(2, true, 5, 3)
	check(scene.hud.wave_label.text == "WAVE 2  ENEMIES: 3 / 8", "Wave count must combine alive and pending enemies")
	scene.hud.update_wave_status(2, true, 5, 2)
	check(scene.hud.wave_label.text == "WAVE 2  ENEMIES: 2 / 7", "Kills must reduce remaining total")
	scene.hud.update_wave_status(2, true, 5, 4)
	check(scene.hud.wave_label.text == "WAVE 2  ENEMIES: 4 / 9", "Splits must increase remaining total")
	SaveManager.delete_run(rid)
	print("Wave UI checks complete: %d failures" % failures)
	paused = false
	scene.queue_free()
	await process_frame
	quit(1 if failures else 0)
