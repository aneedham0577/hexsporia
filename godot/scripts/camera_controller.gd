class_name CameraController
extends Camera2D

signal hex_clicked(coord: Vector2i)

@export var min_zoom: float = 0.5
@export var max_zoom: float = 5.0
@export var zoom_step: float = 1.15
@export var lerp_speed: float = 22.0
@export var drag_threshold: float = 6.0 # Pixels before click turns into drag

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

func _process(delta: float) -> void:
	# Exponential smoothing for responsive feel without drift
	position = position.lerp(target_cam_pos, 1.0 - exp(-lerp_speed * delta))
	zoom = zoom.lerp(target_zoom, 1.0 - exp(-lerp_speed * delta))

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

	# 2. Left click (click to place vs drag to pan)
	if event.is_action("click"):
		if event.is_pressed():
			click_press_pos = get_viewport().get_mouse_position()
			pan_anchor_screen = click_press_pos
			pan_anchor_cam = target_cam_pos
			is_left_dragging = false
		else:
			if not is_left_dragging:
				# Single click without drag: emit hex_clicked
				var mouse_world = get_global_mouse_position()
				var hex = HexMath.pixel_to_hex(mouse_world)
				hex_clicked.emit(hex)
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

	# 4. Mouse movement while dragging
	if event is InputEventMouseMotion:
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

func _zoom_towards(factor: float, screen_pos: Vector2) -> void:
	var old_zoom = target_zoom
	var new_zoom = (target_zoom * factor).clamp(Vector2(min_zoom, min_zoom), Vector2(max_zoom, max_zoom))

	if old_zoom == new_zoom:
		return

	# Keep world position under mouse fixed during zoom
	var viewport_size = get_viewport_rect().size
	var mouse_viewport_offset = screen_pos - (viewport_size * 0.5)

	target_cam_pos += mouse_viewport_offset * (1.0 / old_zoom.x - 1.0 / new_zoom.x)
	target_zoom = new_zoom
