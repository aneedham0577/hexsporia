extends SceneTree
var failures := 0
func check(condition: bool, message: String) -> void:
	if not condition:
		failures += 1
		push_error(message)
func _initialize() -> void:
	call_deferred("_run")
func settle() -> void:
	for index in range(4):
		await process_frame
func _run() -> void:
	var ui := Control.new()
	ui.size = Vector2(800, 600)
	root.add_child(ui)
	var scroll := ScrollContainer.new()
	scroll.position = Vector2(30, 30)
	scroll.size = Vector2(250, 180)
	scroll.follow_focus = true
	scroll.set_meta("focus_scroll_padding", Vector4(24, 28, 32, 36))
	ui.add_child(scroll)
	var content := Control.new()
	content.custom_minimum_size = Vector2(700, 900)
	scroll.add_child(content)
	var button := Button.new()
	button.position = Vector2(400, 700)
	button.size = Vector2(80, 32)
	content.add_child(button)
	var first := Button.new()
	first.position = Vector2(50, 50)
	first.size = Vector2(80, 32)
	content.add_child(first)
	var helper = load("res://assets/scripts/focus_scroll.gd").new()
	helper.duration = 0.0
	ui.add_child(helper)
	await settle()
	check(not scroll.follow_focus, "Shared focus handler must disable competing built-in scrolling")
	button.grab_focus()
	await settle()
	var rect := button.get_global_rect()
	var view := scroll.get_global_rect()
	check(rect.position.x >= view.position.x + 24 and rect.end.x <= view.end.x - scroll.get_v_scroll_bar().size.x - 32, "Focused control must respect horizontal padding")
	check(rect.position.y >= view.position.y + 28 and rect.end.y <= view.end.y - scroll.get_h_scroll_bar().size.y - 36, "Focused control must respect vertical padding")
	paused = true
	first.grab_focus()
	await settle()
	check(scroll.scroll_vertical < 100, "Focus scrolling must work while game is paused")
	button.grab_focus()
	first.grab_focus()
	await settle()
	check(scroll.scroll_vertical < 100, "Rapid focus changes must not apply stale requests")
	paused = false
	var nested := ScrollContainer.new()
	nested.position = Vector2(350, 500)
	nested.size = Vector2(160, 100)
	nested.follow_focus = true
	content.add_child(nested)
	var nested_content := Control.new()
	nested_content.custom_minimum_size = Vector2(400, 500)
	nested.add_child(nested_content)
	var nested_button := Button.new()
	nested_button.position = Vector2(200, 300)
	nested_button.size = Vector2(50, 30)
	nested_content.add_child(nested_button)
	await settle()
	check(not nested.follow_focus, "Dynamically added scroll containers must be covered")
	nested_button.grab_focus()
	await settle()
	check(nested.scroll_vertical > 0 and scroll.scroll_vertical > 0, "Nested focus must scroll both viewports")
	check(scroll.get_global_rect().encloses(nested_button.get_global_rect()), "Nested focused control must remain visible in outer viewport")
	helper.duration = 10.0
	first.grab_focus()
	await settle()
	var wheel := InputEventMouseButton.new()
	wheel.button_index = MOUSE_BUTTON_WHEEL_DOWN
	wheel.pressed = true
	helper._input(wheel)
	check(helper._tweens.is_empty(), "Manual scroll must cancel animated focus scrolling")
	var text := RichTextLabel.new()
	text.size = Vector2(200, 100)
	text.text = "Long text\n".repeat(100)
	ui.add_child(text)
	await settle()
	check(text.focus_mode == Control.FOCUS_ALL, "Scrollable rich text must be keyboard-focusable")
	text.grab_focus()
	await settle()
	var page := InputEventKey.new()
	page.pressed = true
	page.keycode = KEY_PAGEDOWN
	helper._unhandled_input(page)
	check(text.get_v_scroll_bar().value > 0, "Focused rich text must support page scrolling")
	ui.queue_free()
	await settle()
	# Verify registration of all actual scene and runtime pause panels.
	var scene = load("res://assets/scenes/main.tscn").instantiate()
	root.add_child(scene)
	await settle()
	scene.hud._open_runs_menu()
	await settle()
	var scrolls: Array = scene.hud.find_children("*", "ScrollContainer", true, false)
	check(scrolls.size() == 7, "Expected General, Controls, Audio, Video, Statistics, Debug, and runs viewports")
	for panel in scrolls:
		check(not panel.follow_focus, "Actual panel must use padded focus handler: " + panel.name)
	scene.hud._focus_scroll.duration = 0.0
	scene.hud.main_menu_overlay.hide()
	scene.hud.pause_menu_overlay.show()
	for tab_index in range(scene.hud.pause_tabs.get_tab_count()):
		scene.hud.pause_tabs.current_tab = tab_index
		await settle()
		var panel: Control = scene.hud.pause_tabs.get_current_tab_control()
		var candidates := panel.find_children("*", "Control", true, false)
		var target: Control = null
		for candidate in candidates:
			if (candidate is Button or candidate is HSlider) and candidate.is_visible_in_tree():
				target = candidate
		if target:
			target.focus_mode = Control.FOCUS_ALL
			target.grab_focus()
			await settle()
			check(panel.get_global_rect().intersects(target.get_global_rect()), "Tab focus target must be visible: " + panel.name)
	check(scene.hud.pause_tabs.get_tab_control(scene.hud.pause_tabs.get_tab_count() - 1).name == "Debug", "Debug must remain the final tab")
	print("Focus scrolling checks complete: %d failures" % failures)
	paused = false
	scene.queue_free()
	await settle()
	quit(1 if failures else 0)
