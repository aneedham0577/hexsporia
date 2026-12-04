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
func press_key(code: Key) -> void:
	var event := InputEventKey.new()
	event.keycode = code
	event.physical_keycode = code
	event.pressed = true
	Input.parse_input_event(event)
	await settle()
	event = event.duplicate()
	event.pressed = false
	Input.parse_input_event(event)
	await settle()
func press_pad(button: JoyButton) -> void:
	var event := InputEventJoypadButton.new()
	event.button_index = button
	event.pressed = true
	Input.parse_input_event(event)
	await settle()
	event = event.duplicate()
	event.pressed = false
	Input.parse_input_event(event)
	await settle()
func _run() -> void:
	var scene = load("res://assets/scenes/main.tscn").instantiate()
	root.add_child(scene)
	scene.set_process(false)
	await settle()
	var hud = scene.hud
	hud._open_runs_menu()
	await settle()
	check(hud._runs_back.size.y >= 44 and hud._runs_back.custom_minimum_size.x > 88, "Saved runs Back must preserve icon room")
	hud._close_runs_menu()
	hud._start_new_run_confirmed()
	scene._on_new_run_requested("Input and layout regression")
	var rid: String = scene.active_run_id
	await settle()
	# Put the mouse away from the board while A activates the selector.
	var motion := InputEventMouseMotion.new()
	motion.position = Vector2(-1000, -1000)
	Input.parse_input_event(motion)
	await settle()
	var ground := Vector2i.ZERO
	for coord in scene.dag.nodes:
		if scene.dag.nodes[coord].type == HexDAG.NodeType.FOUNDATION:
			ground = coord
			break
	scene.camera.selector_coord = ground
	hud.focus_board()
	var accept := InputEventJoypadButton.new()
	accept.button_index = JOY_BUTTON_A
	accept.pressed = true
	check(accept.is_action_pressed("space") and not accept.is_action_pressed("start_wave") and not accept.is_action_pressed("click"), "A must select without conflicting with wave/mouse actions")
	Input.parse_input_event(accept)
	await settle()
	accept = accept.duplicate()
	accept.pressed = false
	Input.parse_input_event(accept)
	await settle()
	check(scene.active_defenses.is_empty(), "Releasing selection A must not also build a defense")
	check(scene.build_controller.selected_tile == ground and hud._context_open, "A must select cursor tile regardless of mouse position")
	hud.set_biomass(0)
	check(hud.inspector_notice.text.contains("#ef4444"), "Unaffordable cost must be red")
	hud.set_biomass(GameBalance.DEFENSE_COST)
	check(hud.inspector_notice.text.contains("#4ade80"), "Affordable cost must be green")
	hud.set_ui_nav_enabled(true)
	scene.camera.board_navigation_enabled = false
	hud.btn_start_wave.grab_focus()
	await press_key(KEY_RIGHT)
	check(hud.get_viewport().gui_get_focus_owner() == hud.btn_close_inspector, "Right from Start Wave must enter context")
	hud.btn_start_wave.grab_focus()
	await press_key(KEY_TAB)
	check(hud.get_viewport().gui_get_focus_owner() == hud.btn_close_inspector, "Tab from Start Wave must enter context")
	for button in hud.buttons:
		button.grab_focus()
		await press_key(KEY_UP)
		check(hud.get_viewport().gui_get_focus_owner() == hud.btn_close_inspector, "Up from each defense must reach Close")
		button.grab_focus()
		await press_key(KEY_DOWN)
		check(hud.get_viewport().gui_get_focus_owner() == hud.btn_confirm, "Down from each defense must reach Confirm")
	check(hud.defeat_stats_label.get_theme_constant("table_h_separation") == 32, "Summary table must have a clear column gap")
	hud.close_inspector()
	await settle()
	scene.camera.selector_coord = ground
	await press_key(KEY_SPACE)
	check(scene.build_controller.selected_tile == ground, "Space must select the cursor tile")
	hud.close_inspector()
	await settle()
	scene.camera.selector_coord = ground
	await press_key(KEY_ENTER)
	check(scene.build_controller.selected_tile == ground, "Enter must select the cursor tile")
	var router = root.get_node("InputRouter")
	router.rebind_action("start_wave", "gamepad", accept)
	check(router.get_action_label("start_wave", "gamepad") == "X", "A must remain reserved instead of rebinding to Start Wave")
	check(hud._rebind_pad_buttons[0].disabled and hud._rebind_kbm_buttons[0].disabled, "Activation bindings must be shown as locked")
	check(InputMap.has_action("pause"), "Pause must exist for modal input handling")
	hud.btn_start_wave.grab_focus()
	await press_key(KEY_DOWN)
	check(hud.get_viewport().gui_get_focus_owner() != hud.btn_close_inspector, "Down from Start Wave must not enter context")
	hud.close_inspector()
	await settle()
	# Explicitly display the tutorial regardless of the test profile's completion flag.
	hud._tutorial_step = 0
	hud._refresh_tutorial_step()
	hud._tutorial_panel.visible = true
	hud.set_ui_nav_enabled(true)
	scene.camera.board_navigation_enabled = false
	hud._wire_context_focus()
	hud.btn_start_wave.grab_focus()
	await press_pad(JOY_BUTTON_DPAD_DOWN)
	check(hud.get_viewport().gui_get_focus_owner() == hud._tutorial_btn_next, "Controller Down from Start Wave must reach tutorial without context")
	hud.btn_menu.grab_focus()
	await press_key(KEY_DOWN)
	check(hud.get_viewport().gui_get_focus_owner() == hud._tutorial_btn_skip, "Down from Menu must reach tutorial")
	hud._tutorial_btn_next.grab_focus()
	await press_pad(JOY_BUTTON_BACK)
	check(hud._tutorial_panel.visible, "Controller Tab equivalent must not dismiss tutorial")
	check(hud.get_viewport().gui_get_focus_owner() == hud.btn_menu, "Controller Tab must advance focus")
	hud._tutorial_btn_next.grab_focus()
	await press_pad(JOY_BUTTON_A)
	check(hud._tutorial_step == 1 and hud._tutorial_panel.visible, "A must activate tutorial Next")
	hud.btn_menu.grab_focus()
	await press_pad(JOY_BUTTON_A)
	check(hud.is_paused and hud.pause_menu_overlay.visible, "A must activate Menu")
	hud.btn_close_pause.grab_focus()
	await press_pad(JOY_BUTTON_A)
	check(not hud.is_paused, "A must activate Resume")
	var saved_device: String = router.active_device
	router.active_device = "kbm"
	var badge: String = hud._fmt_input_badge("space", "Space")
	check(badge.contains("img=34x20") and badge.contains("keyboard_space_keycap.tres"), "Space badge must preserve readable wide keycap proportions")
	router.active_device = saved_device
	var focus_action_found := false
	for entry in router.REBINDABLE_ACTIONS:
		if entry.action == "focus_ui":
			focus_action_found = true
	check(focus_action_found, "UI navigation must appear in rebind controls")
	SaveManager.delete_run(rid)
	print("Input and layout checks complete: %d failures" % failures)
	scene.queue_free()
	await settle()
	quit(1 if failures else 0)
