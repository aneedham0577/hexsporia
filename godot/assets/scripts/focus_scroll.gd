extends Node
## Shared padded focus scrolling for every ScrollContainer under this UI root.
## Per-container metadata: focus_scroll_padding = Vector4(left, top, right, bottom).
## Per-control metadata: focus_scroll_edge = "start" / "end" for section boundaries.
@export var padding: Vector4 = Vector4(16, 16, 16, 16)
@export var duration: float = 0.10
var _tweens: Dictionary = {}
var _focus_revision: int = 0

func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	get_viewport().gui_focus_changed.connect(_on_focus_changed)
	get_viewport().size_changed.connect(func(): _on_focus_changed(get_viewport().gui_get_focus_owner()))
	get_tree().node_added.connect(_register_scroll)
	for scroll in get_parent().find_children("*", "Control", true, false):
		_register_scroll(scroll)

func _register_scroll(node: Node) -> void:
	if not get_parent().is_ancestor_of(node):
		return
	if node is RichTextLabel and node.scroll_active and not node.fit_content:
		node.focus_mode = Control.FOCUS_ALL
	if node is ScrollContainer:
		node.follow_focus = false # Prevent built-in edge scrolling fighting padded animation.
		if not node.tree_exiting.is_connected(_forget_scroll.bind(node)):
			node.tree_exiting.connect(_forget_scroll.bind(node), CONNECT_ONE_SHOT)

func _forget_scroll(scroll: ScrollContainer) -> void:
	cancel_scroll(scroll)

func cancel_scroll(scroll: ScrollContainer) -> void:
	var tween: Tween = _tweens.get(scroll)
	if tween and tween.is_valid():
		tween.kill()
	_tweens.erase(scroll)

func _on_focus_changed(control: Control) -> void:
	for scroll in _tweens.keys():
		cancel_scroll(scroll)
	_focus_revision += 1
	var revision := _focus_revision
	# Containers and dynamically rebuilt lists need their final layout first.
	await get_tree().process_frame
	if revision != _focus_revision or not is_instance_valid(control) or not control.is_visible_in_tree():
		return
	if get_viewport().gui_get_focus_owner() != control or not get_parent().is_ancestor_of(control):
		return
	var ancestor := control.get_parent()
	while ancestor and ancestor != get_parent():
		if ancestor is ScrollContainer:
			reveal(ancestor, control)
			# Let an inner viewport settle before measuring its focus rect in an outer one.
			if duration > 0.0:
				await get_tree().create_timer(duration, true).timeout
			await get_tree().process_frame
			if revision != _focus_revision or not is_instance_valid(control) or not is_instance_valid(ancestor) or get_viewport().gui_get_focus_owner() != control:
				return
		ancestor = ancestor.get_parent()

func reveal(scroll: ScrollContainer, control: Control, animated: bool = true) -> void:
	if not is_instance_valid(scroll) or not is_instance_valid(control) or not scroll.is_ancestor_of(control) or not control.is_visible_in_tree():
		return
	cancel_scroll(scroll)
	var inset: Variant = scroll.get_meta("focus_scroll_padding", padding)
	if not inset is Vector4:
		inset = padding
	var rect: Rect2 = (scroll.get_global_transform().affine_inverse() * control.get_global_transform()) * Rect2(Vector2.ZERO, control.size)
	var view_size := scroll.size
	if scroll.get_v_scroll_bar().visible:
		view_size.x -= scroll.get_v_scroll_bar().size.x
	if scroll.get_h_scroll_bar().visible:
		view_size.y -= scroll.get_h_scroll_bar().size.y
	var panel := scroll.get_theme_stylebox("panel")
	var origin := Vector2(panel.get_margin(SIDE_LEFT), panel.get_margin(SIDE_TOP))
	view_size -= origin + Vector2(panel.get_margin(SIDE_RIGHT), panel.get_margin(SIDE_BOTTOM))
	var next_x := _offset(scroll.scroll_horizontal, rect.position.x - origin.x, rect.size.x, view_size.x, inset.x, inset.z, scroll.get_h_scroll_bar())
	var next_y := _offset(scroll.scroll_vertical, rect.position.y - origin.y, rect.size.y, view_size.y, inset.y, inset.w, scroll.get_v_scroll_bar())
	var edge: String = str(control.get_meta("focus_scroll_edge", ""))
	if edge == "start":
		next_y = 0
	elif edge == "end":
		next_y = int(maxf(0.0, scroll.get_v_scroll_bar().max_value - scroll.get_v_scroll_bar().page))
	if not animated or duration <= 0.0:
		scroll.scroll_horizontal = next_x
		scroll.scroll_vertical = next_y
		return
	if next_x == scroll.scroll_horizontal and next_y == scroll.scroll_vertical:
		return
	var tween := create_tween().bind_node(scroll).set_parallel(true)
	tween.set_pause_mode(Tween.TWEEN_PAUSE_PROCESS)
	_tweens[scroll] = tween
	tween.tween_property(scroll, "scroll_horizontal", next_x, duration).set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_OUT)
	tween.tween_property(scroll, "scroll_vertical", next_y, duration).set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_OUT)

func _offset(current: int, start: float, extent: float, viewport_extent: float, before: float, after: float, bar: ScrollBar) -> int:
	before = clampf(before, 0.0, maxf(0.0, viewport_extent * 0.5))
	after = clampf(after, 0.0, maxf(0.0, viewport_extent * 0.5))
	var target := float(current)
	if extent > viewport_extent - before - after or start < before:
		target += start - before
	elif start + extent > viewport_extent - after:
		target += start + extent - (viewport_extent - after)
	return int(clampf(ceil(target), 0.0, maxf(0.0, bar.max_value - bar.page)))

func _input(event: InputEvent) -> void:
	# Manual scrolling takes precedence over a previous focus animation.
	var manual := false
	if event is InputEventMouseButton:
		manual = event.pressed and (event.button_index in [MOUSE_BUTTON_WHEEL_UP, MOUSE_BUTTON_WHEEL_DOWN, MOUSE_BUTTON_WHEEL_LEFT, MOUSE_BUTTON_WHEEL_RIGHT] or event.button_index == MOUSE_BUTTON_LEFT and get_viewport().gui_get_hovered_control() is ScrollBar)
	elif event is InputEventPanGesture:
		manual = true
	elif event is InputEventScreenTouch:
		manual = event.pressed
	elif event is InputEventKey:
		manual = event.pressed and event.keycode in [KEY_PAGEUP, KEY_PAGEDOWN, KEY_HOME, KEY_END]
	elif event is InputEventJoypadMotion:
		manual = event.axis == JOY_AXIS_RIGHT_Y and absf(event.axis_value) > 0.2
	if manual:
		_focus_revision += 1
		for scroll in _tweens.keys():
			cancel_scroll(scroll)


func _process(delta: float) -> void:
	if absf(Input.get_joy_axis(0, JOY_AXIS_RIGHT_Y)) > 0.2:
		for scroll in _tweens.keys():
			cancel_scroll(scroll)
	var focused := get_viewport().gui_get_focus_owner()
	if focused is RichTextLabel and focused.scroll_active and get_parent().is_ancestor_of(focused):
		var axis := Input.get_joy_axis(0, JOY_AXIS_RIGHT_Y)
		if absf(axis) > 0.2:
			focused.get_v_scroll_bar().value += axis * 420.0 * delta

func _unhandled_input(event: InputEvent) -> void:
	var focused := get_viewport().gui_get_focus_owner()
	if not focused is RichTextLabel or not focused.scroll_active or not get_parent().is_ancestor_of(focused):
		return
	if event is InputEventKey and event.pressed and event.keycode in [KEY_PAGEUP, KEY_PAGEDOWN, KEY_HOME, KEY_END]:
		var bar: VScrollBar = focused.get_v_scroll_bar()
		match event.keycode:
			KEY_PAGEUP: bar.value -= bar.page * 0.8
			KEY_PAGEDOWN: bar.value += bar.page * 0.8
			KEY_HOME: bar.value = 0.0
			KEY_END: bar.value = bar.max_value - bar.page
		get_viewport().set_input_as_handled()
