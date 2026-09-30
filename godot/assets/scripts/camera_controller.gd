class_name CameraController
extends Camera2D

signal hex_clicked(coord: Vector2i)
signal hex_hovered(coord: Vector2i)

@export var min_zoom: float = 0.5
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

func _ready() -> void:
	zoom = target_zoom
	position = target_cam_pos
	# Emit initial hover on start
	call_deferred("_emit_initial_hover")

func _emit_initial_hover() -> void:
	hex_hovered.emit(selector_coord)

@export var right_stick_pan_speed: float = 650.0
var is_right_stick_panning: bool = false

func _process(delta: float) -> void:
	# 1. Handle Controller / Keyboard D-Pad & Analog navigation
	_process_gamepad_navigation(delta)

	# 2. Right Joystick free pan
	var rx = Input.get_joy_axis(0, JOY_AXIS_RIGHT_X)
	var ry = Input.get_joy_axis(0, JOY_AXIS_RIGHT_Y)
	var r_vec = Vector2(rx, ry)
	if r_vec.length() > 0.2:
		var mag = (r_vec.length() - 0.2) / 0.8
		var pan_vel = r_vec.normalized() * mag * (right_stick_pan_speed / target_zoom.x)
		target_cam_pos += pan_vel * delta
		is_right_stick_panning = true
	else:
		is_right_stick_panning = false

	# 3. Camera follow & smoothing
	if is_gamepad_mode and not is_right_stick_panning:
		var selector_pixel = HexMath.hex_to_pixel(selector_coord)
		target_cam_pos = target_cam_pos.lerp(selector_pixel, 8.0 * delta)

	position = position.lerp(target_cam_pos, 1.0 - exp(-lerp_speed * delta))
	zoom = zoom.lerp(target_zoom, 1.0 - exp(-lerp_speed * delta))

	# Screen Shake
	if trauma > 0.0:
		trauma = max(0.0, trauma - delta * 2.6)
		offset = Vector2(randf_range(-1.0, 1.0), randf_range(-1.0, 1.0)) * (trauma * trauma * 10.0)
	else:
		offset = Vector2.ZERO

var trauma: float = 0.0

func shake(amount: float = 0.4) -> void:
	trauma = min(1.0, trauma + amount)

func _process_gamepad_navigation(delta: float) -> void:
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
	var hex_step = _vector_to_hex_direction(dir)
	selector_coord += hex_step
	hex_hovered.emit(selector_coord)

func _vector_to_hex_direction(dir: Vector2) -> Vector2i:
	var angle_deg = rad_to_deg(dir.angle())
	while angle_deg < 0.0:
		angle_deg += 360.0
	var sector = int(floor((angle_deg + 30.0) / 60.0)) % 6
	return HexMath.DIRECTIONS[sector]

func _unhandled_input(event: InputEvent) -> void:
	# 1. Focal Zooming
	if event.is_action_pressed("zoom_in"):
		_zoom_towards(zoom_step, get_viewport().get_mouse_position())
		get_viewport().set_input_as_handled()
		return
	elif event.is_action_pressed("zoom_out"):
		_zoom_towards(1.0 / zoom_step, get_viewport().get_mouse_position())
		get_viewport().set_input_as_handled()
		return

	# 2. Click action (Left click or Gamepad A)
	if event.is_action("click"):
		if event.is_pressed():
			click_press_pos = get_viewport().get_mouse_position()
			pan_anchor_screen = click_press_pos
			pan_anchor_cam = target_cam_pos
			is_left_dragging = false
		else:
			if not is_left_dragging:
				hex_clicked.emit(selector_coord)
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

func _zoom_towards(factor: float, screen_pos: Vector2) -> void:
	var old_zoom = target_zoom
	var new_zoom = (target_zoom * factor).clamp(Vector2(min_zoom, min_zoom), Vector2(max_zoom, max_zoom))

	if old_zoom == new_zoom:
		return

	# Keep world position under cursor fixed during zoom
	var viewport_size = get_viewport_rect().size
	var mouse_viewport_offset = screen_pos - (viewport_size * 0.5)

	target_cam_pos += mouse_viewport_offset * (1.0 / old_zoom.x - 1.0 / new_zoom.x)
	target_zoom = new_zoom
