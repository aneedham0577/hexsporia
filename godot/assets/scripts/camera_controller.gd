class_name CameraController
extends Camera2D

signal hex_clicked(coord: Vector2i, is_secondary: bool)
signal hex_hovered(coord: Vector2i)

@export var min_zoom: float = 0.1
@export var max_zoom: float = 5.0
@export var zoom_step: float = 1.15
@export var lerp_speed: float = 22.0
@export var drag_threshold: float = 6.0 # Pixels before click turns into drag

# Unified Selector
var selector_coord: Vector2i = Vector2i.ZERO
var is_gamepad_mode: bool = false
var gamepad_repeat_timer: float = 0.0
const GAMEPAD_INITIAL_DELAY: float = 0.25
const GAMEPAD_REPEAT_RATE: float = 0.14
var was_directional_active: bool = false

var target_cam_pos: Vector2 = Vector2.ZERO
var target_zoom: Vector2 = Vector2(2.0, 2.0)

var is_panning: bool = false
var pan_anchor_screen: Vector2 = Vector2.ZERO
var pan_anchor_cam: Vector2 = Vector2.ZERO

var click_press_pos: Vector2 = Vector2.ZERO
var is_left_dragging: bool = false

# Touch / pinch
var _touch_points: Dictionary = {} # index -> screen pos
var _pinch_start_dist: float = 0.0
var _pinch_start_zoom: Vector2 = Vector2.ONE
var _touch_pan_active: bool = false
var _touch_press_pos: Vector2 = Vector2.ZERO
var _touch_moved: bool = false
var hud_safe_left: float = 8.0
var hud_safe_right: float = 300.0
var hud_safe_bottom: float = 24.0
## When false, directional input (arrows / d-pad / left stick) is reserved for UI focus nav.
var board_navigation_enabled: bool = true

func _ready() -> void:
	zoom = target_zoom
	position = target_cam_pos
	# Emit initial hover on start
	call_deferred("_emit_initial_hover")

func _emit_initial_hover() -> void:
	hex_hovered.emit(selector_coord)

@export var right_stick_pan_speed: float = 650.0
@export var trigger_zoom_speed: float = 3.8 # Faster continuous zoom speed multiplier
var is_right_stick_panning: bool = false
var board_dag: HexDAG = null

func _process(delta: float) -> void:
	# 1. Handle Controller / Keyboard D-Pad & Analog navigation
	_process_gamepad_navigation(delta)

	# 2. Right Joystick free pan
	var rx = Input.get_joy_axis(0, JOY_AXIS_RIGHT_X)
	var ry = Input.get_joy_axis(0, JOY_AXIS_RIGHT_Y)
	var r_vec = Vector2(rx, ry)
	if r_vec.length() > 0.2:
		is_gamepad_mode = true
		var mag = (r_vec.length() - 0.2) / 0.8
		var pan_vel = r_vec.normalized() * mag * (right_stick_pan_speed / target_zoom.x)
		target_cam_pos += pan_vel * delta
		is_right_stick_panning = true

		# Keep selected tile at wherever the camera center is, snapped to an actual tile
		var center_hex = HexMath.pixel_to_hex(target_cam_pos)
		var valid_hex = _get_nearest_valid_tile(center_hex)
		if valid_hex != selector_coord:
			selector_coord = valid_hex
			hex_hovered.emit(selector_coord)
	else:
		is_right_stick_panning = false

	# 3. Continuous Controller Trigger / Held Key Zoom with Quadratic Response Curve
	var zoom_in_val: float = Input.get_action_strength("zoom_in")
	var zoom_out_val: float = Input.get_action_strength("zoom_out")
	var raw_net: float = zoom_in_val - zoom_out_val

	if abs(raw_net) > 0.05:
		is_gamepad_mode = true
		# Quadratic response curve: preserve sign while squaring magnitude for fine low-end & fast high-end
		var quad_net: float = sign(raw_net) * pow(abs(raw_net), 2.0)
		var zoom_factor: float = exp(quad_net * trigger_zoom_speed * delta)
		var viewport_size = get_viewport_rect().size
		# Anchor zoom to selector tile in gamepad mode, otherwise center of screen
		var selector_px = HexMath.hex_to_pixel(selector_coord)
		var focal_pos = (selector_px - target_cam_pos) * target_zoom + (viewport_size * 0.5)
		_zoom_towards(zoom_factor, focal_pos)

	# 4. Camera follow & smoothing
	if is_gamepad_mode and not is_right_stick_panning:
		var selector_pixel = HexMath.hex_to_pixel(selector_coord)
		target_cam_pos = target_cam_pos.lerp(selector_pixel, 8.0 * delta)

	_clamp_target_cam_pos()
	position = position.lerp(target_cam_pos, 1.0 - exp(-lerp_speed * delta))
	zoom = zoom.lerp(target_zoom, 1.0 - exp(-lerp_speed * delta))

	# Screen Shake
	if trauma > 0.0:
		trauma = max(0.0, trauma - delta * 2.6)
		offset = Vector2(randf_range(-1.0, 1.0), randf_range(-1.0, 1.0)) * (trauma * trauma * 10.0)
	else:
		offset = Vector2.ZERO

func _clamp_target_cam_pos() -> void:
	if board_dag == null or board_dag.nodes.is_empty():
		return
	var min_pt := Vector2(INF, INF)
	var max_pt := Vector2(-INF, -INF)
	for coord in board_dag.nodes.keys() + board_dag.cached_boundary.keys():
		var p: Vector2 = HexMath.hex_to_pixel(coord)
		min_pt.x = minf(min_pt.x, p.x)
		min_pt.y = minf(min_pt.y, p.y)
		max_pt.x = maxf(max_pt.x, p.x)
		max_pt.y = maxf(max_pt.y, p.y)
	var vp_half: Vector2 = (get_viewport_rect().size * 0.5) / maxf(target_zoom.x, 0.01)
	var pad: Vector2 = vp_half * 0.34
	target_cam_pos.x = clampf(target_cam_pos.x, min_pt.x - pad.x, max_pt.x + pad.x)
	target_cam_pos.y = clampf(target_cam_pos.y, min_pt.y - pad.y, max_pt.y + pad.y)

var trauma: float = 0.0

func shake(amount: float = 0.4) -> void:
	trauma = min(1.0, trauma + amount)

func _process_gamepad_navigation(delta: float) -> void:
	if not board_navigation_enabled:
		was_directional_active = false
		gamepad_repeat_timer = 0.0
		return

	# Read Joypad Left Stick
	var stick_x = Input.get_joy_axis(0, JOY_AXIS_LEFT_X)
	var stick_y = Input.get_joy_axis(0, JOY_AXIS_LEFT_Y)
	var dir = Vector2(stick_x, stick_y)
	if dir.length() < 0.35:
		dir = Vector2.ZERO

	# Read Joypad D-Pad
	if Input.is_joy_button_pressed(0, JOY_BUTTON_DPAD_UP):
		dir.y -= 1.0
	if Input.is_joy_button_pressed(0, JOY_BUTTON_DPAD_DOWN):
		dir.y += 1.0
	if Input.is_joy_button_pressed(0, JOY_BUTTON_DPAD_LEFT):
		dir.x -= 1.0
	if Input.is_joy_button_pressed(0, JOY_BUTTON_DPAD_RIGHT):
		dir.x += 1.0

	# Read keyboard arrow keys / UI actions as fallback
	if Input.is_action_pressed("ui_up"):
		dir.y -= 1.0
	if Input.is_action_pressed("ui_down"):
		dir.y += 1.0
	if Input.is_action_pressed("ui_left"):
		dir.x -= 1.0
	if Input.is_action_pressed("ui_right"):
		dir.x += 1.0

	if dir.length_squared() > 0.05:
		is_gamepad_mode = true
		if not was_directional_active:
			# Initial press
			_step_selector_in_direction(dir)
			gamepad_repeat_timer = GAMEPAD_INITIAL_DELAY
			was_directional_active = true
		else:
			gamepad_repeat_timer -= delta
			if gamepad_repeat_timer <= 0.0:
				_step_selector_in_direction(dir)
				gamepad_repeat_timer = GAMEPAD_REPEAT_RATE
	else:
		was_directional_active = false
		gamepad_repeat_timer = 0.0

func _step_selector_in_direction(dir: Vector2) -> void:
	if not board_dag or board_dag.nodes.is_empty():
		var hex_step = _vector_to_hex_direction(dir)
		selector_coord += hex_step
		hex_hovered.emit(selector_coord)
		return

	# Ensure current selector is valid first
	if not _is_selectable_tile(selector_coord):
		selector_coord = _get_nearest_valid_tile(selector_coord)

	# 1. Pure Cardinal D-Pad input (e.g. Up/Down/Left/Right)
	# Map cardinal inputs to symmetric opposite pairs so Up <-> Down and Left <-> Right are strictly reversible:
	# Right (1, 0) <-> Left (-1, 0)
	# Down  (0, 1) <-> Up   (0, -1)
	var direct_step = Vector2i.ZERO
	if abs(dir.x) > abs(dir.y):
		direct_step = Vector2i(1, 0) if dir.x > 0 else Vector2i(-1, 0)
	else:
		direct_step = Vector2i(0, 1) if dir.y > 0 else Vector2i(0, -1)

	var candidate = selector_coord + direct_step
	if _is_selectable_tile(candidate):
		selector_coord = candidate
		hex_hovered.emit(selector_coord)
		return

	# 2. If the direct cardinal step is not an active tile, check adjacent neighbor in the same half-plane
	var alt_step = Vector2i.ZERO
	if direct_step == Vector2i(0, -1):      # UP: primary (0, -1), secondary (1, -1)
		alt_step = Vector2i(1, -1)
	elif direct_step == Vector2i(0, 1):     # DOWN: primary (0, 1), secondary (-1, 1)
		alt_step = Vector2i(-1, 1)
	elif direct_step == Vector2i(1, 0):     # RIGHT: primary (1, 0), secondary (1, -1)
		alt_step = Vector2i(1, -1)
	elif direct_step == Vector2i(-1, 0):    # LEFT: primary (-1, 0), secondary (-1, 1)
		alt_step = Vector2i(-1, 1)

	if alt_step != Vector2i.ZERO and _is_selectable_tile(selector_coord + alt_step):
		selector_coord = selector_coord + alt_step
		hex_hovered.emit(selector_coord)
		return

	# 3. If no immediate neighbors in direction exist, find closest valid tile forward in cone
	var current_px = HexMath.hex_to_pixel(selector_coord)
	var move_dir = dir.normalized()
	var best_tile: Vector2i = selector_coord
	var min_cost: float = INF

	for coord in board_dag.nodes.keys() + board_dag.cached_boundary.keys():
		if coord == selector_coord:
			continue
		var c_px = HexMath.hex_to_pixel(coord)
		var to_c = c_px - current_px
		var dist = to_c.length()
		var to_c_dir = to_c.normalized()
		var dot = move_dir.dot(to_c_dir)
		if dot > 0.45: # Forward hemisphere
			var cost = dist / pow(dot, 2.0)
			if cost < min_cost:
				min_cost = cost
				best_tile = coord

	if best_tile != selector_coord:
		selector_coord = best_tile
		hex_hovered.emit(selector_coord)

func _get_nearest_valid_tile(target: Vector2i) -> Vector2i:
	if not board_dag or board_dag.nodes.is_empty():
		return target
	if _is_selectable_tile(target):
		return target

	# Find closest valid tile in Euclidean/hex distance
	var target_px = HexMath.hex_to_pixel(target)
	var nearest_coord: Vector2i = board_dag.core
	if not board_dag.spawners.is_empty():
		nearest_coord = board_dag.spawners[0]
	var min_dist_sq: float = INF

	for coord in board_dag.nodes.keys() + board_dag.cached_boundary.keys():
		var coord_px = HexMath.hex_to_pixel(coord)
		var d_sq = target_px.distance_squared_to(coord_px)
		if d_sq < min_dist_sq:
			min_dist_sq = d_sq
			nearest_coord = coord

	return nearest_coord

func _vector_to_hex_direction(dir: Vector2) -> Vector2i:
	var angle_deg = rad_to_deg(dir.angle())
	while angle_deg < 0.0:
		angle_deg += 360.0
	var sector = int(floor((angle_deg + 30.0) / 60.0)) % 6
	return HexMath.DIRECTIONS[sector]

func reset_camera(instant: bool = false) -> void:
	target_cam_pos = Vector2.ZERO
	target_zoom = Vector2(2.0, 2.0)
	if instant:
		position = target_cam_pos
		zoom = target_zoom
	selector_coord = Vector2i.ZERO
	if not is_gamepad_mode:
		selector_coord = HexMath.pixel_to_hex(get_global_mouse_position())
	hex_hovered.emit(selector_coord)

func _point_in_playfield(screen_pos: Vector2) -> bool:
	var vp := get_viewport_rect().size
	if screen_pos.x < hud_safe_left:
		return false
	if screen_pos.x > vp.x - hud_safe_right:
		return false
	if screen_pos.y > vp.y - hud_safe_bottom:
		return false
	return true

func _unhandled_input(event: InputEvent) -> void:
	# Touch / pinch (tablet & touchscreen)
	if event is InputEventScreenTouch:
		_handle_screen_touch(event)
		return
	if event is InputEventScreenDrag:
		_handle_screen_drag(event)
		return

	# Reset Camera shortcut (reset_view action: R key or Gamepad Right Stick Click)
	if event.is_action_pressed("reset_view"):
		reset_camera()
		get_viewport().set_input_as_handled()
		return
	elif event is InputEventJoypadButton and event.pressed and event.button_index == JOY_BUTTON_RIGHT_STICK:
		reset_camera()
		get_viewport().set_input_as_handled()
		return

	# 1. Discrete Mouse Wheel Focal Zooming
	if event is InputEventMouseButton and event.is_pressed():
		if event.is_action("zoom_in"):
			_handle_zoom_event(zoom_step, event)
			get_viewport().set_input_as_handled()
			return
		elif event.is_action("zoom_out"):
			_handle_zoom_event(1.0 / zoom_step, event)
			get_viewport().set_input_as_handled()
			return

	# 2. Mouse click action; board activation uses the selector in main._input.
	if event.is_action("click"):
		if event is InputEventJoypadButton:
			is_gamepad_mode = true
		if event.is_pressed():
			if get_viewport().gui_get_hovered_control() != null:
				return
			click_press_pos = get_viewport().get_mouse_position()
			pan_anchor_screen = click_press_pos
			pan_anchor_cam = target_cam_pos
			is_left_dragging = false
		else:
			if not is_left_dragging and get_viewport().gui_get_hovered_control() == null:
				var click_hex := HexMath.pixel_to_hex(get_global_mouse_position())
				if board_dag and _is_selectable_tile(click_hex):
					selector_coord = click_hex
					var is_secondary = Input.is_key_pressed(KEY_SHIFT) or Input.is_action_pressed("recycle")
					hex_clicked.emit(click_hex, is_secondary)
			is_left_dragging = false
		get_viewport().set_input_as_handled()
		return

	# 3. Dedicated Pan (Right / Middle click)
	if event.is_action("pan"):
		if event.is_pressed():
			is_panning = true
			pan_anchor_screen = get_viewport().get_mouse_position()
			pan_anchor_cam = target_cam_pos
		else:
			is_panning = false
		get_viewport().set_input_as_handled()
		return

	# 4. Mouse movement updates hover and selector
	if event is InputEventMouseMotion:
		if not is_left_dragging and not is_panning and get_viewport().gui_get_hovered_control() != null:
			return
		is_gamepad_mode = false
		var mouse_pos = get_viewport().get_mouse_position()

		if Input.is_action_pressed("click"):
			if not is_left_dragging and mouse_pos.distance_to(click_press_pos) > drag_threshold:
				is_left_dragging = true
			if is_left_dragging:
				var delta_screen = mouse_pos - pan_anchor_screen
				target_cam_pos = pan_anchor_cam - (delta_screen / target_zoom)
		elif is_panning:
			var delta_screen = mouse_pos - pan_anchor_screen
			target_cam_pos = pan_anchor_cam - (delta_screen / target_zoom)
		else:
			var mouse_world = get_global_mouse_position()
			var new_hex = HexMath.pixel_to_hex(mouse_world)
			if new_hex != selector_coord:
				selector_coord = new_hex
				hex_hovered.emit(selector_coord)

func _handle_screen_touch(event: InputEventScreenTouch) -> void:
	if event.pressed:
		if not _point_in_playfield(event.position) and _touch_points.is_empty():
			return
		_touch_points[event.index] = event.position
		if _touch_points.size() == 1:
			_touch_press_pos = event.position
			_touch_moved = false
			_touch_pan_active = false
			pan_anchor_screen = event.position
			pan_anchor_cam = target_cam_pos
			var world: Vector2 = (event.position - get_viewport_rect().size * 0.5) / target_zoom + target_cam_pos
			selector_coord = HexMath.pixel_to_hex(world)
			hex_hovered.emit(selector_coord)
		elif _touch_points.size() == 2:
			var pts: Array = _touch_points.values()
			_pinch_start_dist = pts[0].distance_to(pts[1])
			_pinch_start_zoom = target_zoom
		get_viewport().set_input_as_handled()
	else:
		if _touch_points.has(event.index):
			_touch_points.erase(event.index)
		if _touch_points.is_empty():
			if not _touch_moved and not _touch_pan_active:
				hex_clicked.emit(selector_coord, false)
			_touch_pan_active = false
			_touch_moved = false
		get_viewport().set_input_as_handled()

func _handle_screen_drag(event: InputEventScreenDrag) -> void:
	if not _touch_points.has(event.index) and not _point_in_playfield(event.position):
		return
	_touch_points[event.index] = event.position
	if _touch_points.size() >= 2:
		var pts: Array = _touch_points.values()
		var dist: float = pts[0].distance_to(pts[1])
		if _pinch_start_dist > 1.0:
			var factor = dist / _pinch_start_dist
			var mid = (pts[0] + pts[1]) * 0.5
			var old_z = target_zoom
			var new_z = (_pinch_start_zoom * factor).clamp(Vector2(min_zoom, min_zoom), Vector2(max_zoom, max_zoom))
			if old_z != new_z:
				var viewport_size = get_viewport_rect().size
				var viewport_offset = mid - (viewport_size * 0.5)
				target_cam_pos += viewport_offset * (1.0 / old_z.x - 1.0 / new_z.x)
				target_zoom = new_z
		_touch_moved = true
		get_viewport().set_input_as_handled()
		return
	if _touch_points.size() == 1:
		if event.position.distance_to(_touch_press_pos) > drag_threshold:
			_touch_pan_active = true
			_touch_moved = true
		if _touch_pan_active:
			var delta_screen = event.position - pan_anchor_screen
			target_cam_pos = pan_anchor_cam - (delta_screen / target_zoom)
		get_viewport().set_input_as_handled()

func _handle_zoom_event(factor: float, event: InputEvent) -> void:
	var viewport_size = get_viewport_rect().size
	var focal_screen_pos = viewport_size * 0.5 # Default: center of screen

	if event is InputEventMouseButton:
		is_gamepad_mode = false
		focal_screen_pos = event.position
	elif is_gamepad_mode:
		# In gamepad mode, zoom centered on the currently selected tile
		var selector_px = HexMath.hex_to_pixel(selector_coord)
		focal_screen_pos = (selector_px - target_cam_pos) * target_zoom + (viewport_size * 0.5)
	else:
		focal_screen_pos = get_viewport().get_mouse_position()

	_zoom_towards(factor, focal_screen_pos)

func _zoom_towards(factor: float, screen_pos: Vector2) -> void:
	var old_zoom = target_zoom
	var new_zoom = (target_zoom * factor).clamp(Vector2(min_zoom, min_zoom), Vector2(max_zoom, max_zoom))

	if old_zoom == new_zoom:
		return

	# Keep world position under focal point fixed during zoom
	var viewport_size = get_viewport_rect().size
	var viewport_offset = screen_pos - (viewport_size * 0.5)

	target_cam_pos += viewport_offset * (1.0 / old_zoom.x - 1.0 / new_zoom.x)
	target_zoom = new_zoom


func _is_selectable_tile(coord: Vector2i) -> bool:
	return board_dag != null and (board_dag.nodes.has(coord) or board_dag.cached_boundary.has(coord))
