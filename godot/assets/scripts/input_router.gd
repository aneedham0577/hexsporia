extends Node

## InputRouter Autoload:
## Tracks last-used input device (kbm vs gamepad + controller family),
## manages rebindable InputMap actions, and persists user://input_bindings.cfg.

signal input_device_changed(device: String, family: String)
signal bindings_changed()

const BINDINGS_PATH := "user://input_bindings.cfg"

const ACTION_CLICK := "click"
const ACTION_PAN := "pan"
const ACTION_ZOOM_IN := "zoom_in"
const ACTION_ZOOM_OUT := "zoom_out"
const ACTION_PREV_DEFENSE := "prev_defense"
const ACTION_NEXT_DEFENSE := "next_defense"
const ACTION_RECYCLE := "recycle"
const ACTION_START_WAVE := "start_wave"
const ACTION_BACK := "back"
const ACTION_RESET_VIEW := "reset_view"

const REBINDABLE_ACTIONS := [
	{"action": "space", "label": "SELECT TILE / ACTIVATE"},
	{"action": "focus_ui", "label": "UI NAVIGATION / TAB"},
	{"action": ACTION_START_WAVE, "label": "START WAVE"},
	{"action": ACTION_PREV_DEFENSE, "label": "PREV DEFENSE"},
	{"action": ACTION_NEXT_DEFENSE, "label": "NEXT DEFENSE"},
	{"action": ACTION_RECYCLE, "label": "RECYCLE"},
	{"action": ACTION_BACK, "label": "BACK / CANCEL"},
	{"action": ACTION_RESET_VIEW, "label": "RESET VIEW"},
	{"action": ACTION_ZOOM_IN, "label": "ZOOM IN"},
	{"action": ACTION_ZOOM_OUT, "label": "ZOOM OUT"},
]

var active_device: String = "kbm" # "kbm" | "gamepad"
var gamepad_family: String = "xbox" # "xbox" | "playstation" | "nintendo" | "generic"
var _default_events: Dictionary = {} # action -> Array[InputEvent]

func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	_snapshot_defaults()
	load_bindings()
	_detect_gamepad_family()

func _snapshot_defaults() -> void:
	_default_events.clear()
	for entry in REBINDABLE_ACTIONS:
		var act: String = entry["action"]
		if InputMap.has_action(act):
			var evs: Array[InputEvent] = []
			for ev in InputMap.action_get_events(act):
				evs.append(ev.duplicate())
			_default_events[act] = evs

func _input(event: InputEvent) -> void:
	var next_device := active_device
	if event is InputEventKey or event is InputEventMouseButton:
		if event.is_pressed():
			next_device = "kbm"
	elif event is InputEventJoypadButton:
		if event.pressed:
			next_device = "gamepad"
	elif event is InputEventJoypadMotion:
		if absf(event.axis_value) > 0.25:
			next_device = "gamepad"

	if next_device != active_device:
		active_device = next_device
		if active_device == "gamepad":
			_detect_gamepad_family()
		input_device_changed.emit(active_device, gamepad_family)

func _detect_gamepad_family() -> void:
	var pads := Input.get_connected_joypads()
	if pads.is_empty():
		return
	var joy_name := Input.get_joy_name(pads[0]).to_lower()
	if "ps4" in joy_name or "ps5" in joy_name or "dualsense" in joy_name or "dualshock" in joy_name or "playstation" in joy_name:
		gamepad_family = "playstation"
	elif "nintendo" in joy_name or "switch" in joy_name or "pro controller" in joy_name or "joy-con" in joy_name:
		gamepad_family = "nintendo"
	elif "xbox" in joy_name or "xinput" in joy_name:
		gamepad_family = "xbox"
	else:
		gamepad_family = "xbox"

func is_secondary_modifier() -> bool:
	return Input.is_action_pressed(ACTION_RECYCLE)

static func _is_gamepad_event(ev: InputEvent) -> bool:
	return ev is InputEventJoypadButton or ev is InputEventJoypadMotion

func rebind_action(action: String, slot: String, new_event: InputEvent) -> void:
	if action == "space" or _is_reserved_activation(new_event):
		return
	if not InputMap.has_action(action) or new_event == null:
		return
	var want_pad := (slot == "gamepad")
	var existing := InputMap.action_get_events(action)
	var kept: Array[InputEvent] = []
	for ev in existing:
		if _is_gamepad_event(ev) != want_pad:
			kept.append(ev)
	kept.append(new_event.duplicate())
	InputMap.action_erase_events(action)
	for ev in kept:
		InputMap.action_add_event(action, ev)
	save_bindings()
	bindings_changed.emit()

func reset_to_defaults() -> void:
	for act in _default_events.keys():
		InputMap.action_erase_events(act)
		for ev in _default_events[act]:
			InputMap.action_add_event(act, ev.duplicate())
	if FileAccess.file_exists(BINDINGS_PATH):
		DirAccess.remove_absolute(BINDINGS_PATH)
	bindings_changed.emit()

func save_bindings() -> void:
	var cfg := ConfigFile.new()
	for entry in REBINDABLE_ACTIONS:
		var act: String = entry["action"]
		if InputMap.has_action(act):
			cfg.set_value("bindings", act, InputMap.action_get_events(act))
	cfg.save(BINDINGS_PATH)

func load_bindings() -> void:
	var cfg := ConfigFile.new()
	if cfg.load(BINDINGS_PATH) != OK:
		return
	for entry in REBINDABLE_ACTIONS:
		var act: String = entry["action"]
		if act == "space":
			continue # Ignore legacy SELECT TILE overrides; activation is reserved.
		if cfg.has_section_key("bindings", act):
			var evs = cfg.get_value("bindings", act, [])
			if evs is Array and not evs.is_empty():
				var allowed: Array[InputEvent] = []
				for ev in evs:
					if ev is InputEvent and not _is_reserved_activation(ev):
						allowed.append(ev)
				# A removed legacy collision must leave a usable default binding.
				for want_pad in [false, true]:
					var has_slot := false
					for ev in allowed:
						if _is_gamepad_event(ev) == want_pad:
							has_slot = true
					if not has_slot:
						for ev in _default_events.get(act, []):
							if _is_gamepad_event(ev) == want_pad:
								allowed.append(ev.duplicate())
				InputMap.action_erase_events(act)
				for ev in allowed:
					InputMap.action_add_event(act, ev)

func get_action_label(action: String, slot: String = "") -> String:
	if not InputMap.has_action(action):
		return "—"
	var use_slot := slot if slot != "" else active_device
	var want_pad := (use_slot == "gamepad")
	for ev in InputMap.action_get_events(action):
		if _is_gamepad_event(ev) == want_pad:
			return format_event_label(ev, gamepad_family)
	return "—"

func get_action_icon_path(action: String, slot: String = "") -> String:
	if not InputMap.has_action(action):
		return ""
	var use_slot := slot if slot != "" else active_device
	var want_pad := (use_slot == "gamepad")
	for ev in InputMap.action_get_events(action):
		if _is_gamepad_event(ev) == want_pad:
			var p := _format_event_icon_path(ev, gamepad_family)
			if p != "" and ResourceLoader.exists(p):
				return p
	return ""

static func _format_event_icon_path(ev: InputEvent, family: String = "xbox") -> String:
	var base := "res://assets/sprites/ui/input_prompts/"
	if ev is InputEventKey:
		var kc: Key = ev.physical_keycode if ev.physical_keycode != 0 else ev.keycode
		if kc == KEY_SPACE:
			return base + "kbm/keyboard_space_keycap.tres"
		if kc == KEY_EQUAL:
			return base + "kbm/keyboard_equals.png"
		var key_str := OS.get_keycode_string(kc).to_lower().replace(" ", "_")
		return base + "kbm/keyboard_%s.png" % key_str
	if ev is InputEventMouseButton:
		match ev.button_index:
			MOUSE_BUTTON_LEFT: return base + "kbm/mouse_left.png"
			MOUSE_BUTTON_RIGHT: return base + "kbm/mouse_right.png"
			MOUSE_BUTTON_WHEEL_UP: return base + "kbm/mouse_scroll_up.png"
			MOUSE_BUTTON_WHEEL_DOWN: return base + "kbm/mouse_scroll_down.png"
			_: return base + "kbm/mouse.png"
	if ev is InputEventJoypadButton:
		var fam := family if family in ["xbox", "playstation", "nintendo"] else "xbox"
		if fam == "xbox":
			match ev.button_index:
				JOY_BUTTON_A: return base + "xbox/xbox_button_color_a.png"
				JOY_BUTTON_B: return base + "xbox/xbox_button_color_b.png"
				JOY_BUTTON_X: return base + "xbox/xbox_button_color_x.png"
				JOY_BUTTON_Y: return base + "xbox/xbox_button_color_y.png"
				JOY_BUTTON_LEFT_SHOULDER: return base + "xbox/xbox_lb.png"
				JOY_BUTTON_RIGHT_SHOULDER: return base + "xbox/xbox_rb.png"
				JOY_BUTTON_START: return base + "xbox/xbox_button_start.png"
				JOY_BUTTON_BACK: return base + "xbox/xbox_button_back.png"
				JOY_BUTTON_RIGHT_STICK: return base + "xbox/xbox_rs.png"
		elif fam == "playstation":
			match ev.button_index:
				JOY_BUTTON_A: return base + "playstation/playstation_button_color_cross.png"
				JOY_BUTTON_B: return base + "playstation/playstation_button_color_circle.png"
				JOY_BUTTON_X: return base + "playstation/playstation_button_color_square.png"
				JOY_BUTTON_Y: return base + "playstation/playstation_button_color_triangle.png"
				JOY_BUTTON_LEFT_SHOULDER: return base + "playstation/playstation_trigger_l1.png"
				JOY_BUTTON_RIGHT_SHOULDER: return base + "playstation/playstation_trigger_r1.png"
		elif fam == "nintendo":
			match ev.button_index:
				JOY_BUTTON_A: return base + "nintendo/switch_button_b.png"
				JOY_BUTTON_B: return base + "nintendo/switch_button_a.png"
				JOY_BUTTON_X: return base + "nintendo/switch_button_y.png"
				JOY_BUTTON_Y: return base + "nintendo/switch_button_x.png"
				JOY_BUTTON_LEFT_SHOULDER: return base + "nintendo/switch_button_l.png"
				JOY_BUTTON_RIGHT_SHOULDER: return base + "nintendo/switch_button_r.png"
	if ev is InputEventJoypadMotion:
		if family == "xbox":
			if ev.axis == JOY_AXIS_TRIGGER_LEFT: return base + "xbox/xbox_lt.png"
			if ev.axis == JOY_AXIS_TRIGGER_RIGHT: return base + "xbox/xbox_rt.png"
	return ""

static func format_event_label(ev: InputEvent, family: String = "xbox") -> String:
	if ev is InputEventKey:
		var kc: Key = ev.physical_keycode if ev.physical_keycode != 0 else ev.keycode
		return OS.get_keycode_string(kc)
	if ev is InputEventMouseButton:
		match ev.button_index:
			MOUSE_BUTTON_LEFT: return "LMB"
			MOUSE_BUTTON_RIGHT: return "RMB"
			MOUSE_BUTTON_MIDDLE: return "MMB"
			MOUSE_BUTTON_WHEEL_UP: return "Wheel Up"
			MOUSE_BUTTON_WHEEL_DOWN: return "Wheel Down"
			_: return "Mouse %d" % ev.button_index
	if ev is InputEventJoypadButton:
		match ev.button_index:
			JOY_BUTTON_A:
				return "Cross" if family == "playstation" else ("B" if family == "nintendo" else "A")
			JOY_BUTTON_B:
				return "Circle" if family == "playstation" else ("A" if family == "nintendo" else "B")
			JOY_BUTTON_X:
				return "Square" if family == "playstation" else ("Y" if family == "nintendo" else "X")
			JOY_BUTTON_Y:
				return "Triangle" if family == "playstation" else ("X" if family == "nintendo" else "Y")
			JOY_BUTTON_LEFT_SHOULDER:
				return "L1" if family == "playstation" else ("L" if family == "nintendo" else "LB")
			JOY_BUTTON_RIGHT_SHOULDER:
				return "R1" if family == "playstation" else ("R" if family == "nintendo" else "RB")
			JOY_BUTTON_LEFT_STICK: return "L-Stick"
			JOY_BUTTON_RIGHT_STICK: return "R-Stick"
			JOY_BUTTON_START: return "Options" if family == "playstation" else "Start"
			JOY_BUTTON_BACK: return "Share" if family == "playstation" else "Select"
			_: return "Btn %d" % ev.button_index
	if ev is InputEventJoypadMotion:
		if ev.axis == JOY_AXIS_TRIGGER_LEFT:
			return "L2" if family == "playstation" else ("ZL" if family == "nintendo" else "LT")
		if ev.axis == JOY_AXIS_TRIGGER_RIGHT:
			return "R2" if family == "playstation" else ("ZR" if family == "nintendo" else "RT")
		return "Axis %d" % ev.axis
	return "—"


static func _is_reserved_activation(event: InputEvent) -> bool:
	if event is InputEventJoypadButton:
		return event.button_index == JOY_BUTTON_A
	if event is InputEventKey:
		return event.keycode in [KEY_ENTER, KEY_KP_ENTER, KEY_SPACE] or event.physical_keycode in [KEY_ENTER, KEY_KP_ENTER, KEY_SPACE]
	return false
