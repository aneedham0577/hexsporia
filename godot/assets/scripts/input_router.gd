class_name InputRouter
extends RefCounted

## Normalized gameplay action names shared by KBM, gamepad, and touch.
## Bindings live in project.godot InputMap; CameraController + BuildController consume them.

const ACTION_CLICK := "click"
const ACTION_PAN := "pan"
const ACTION_ZOOM_IN := "zoom_in"
const ACTION_ZOOM_OUT := "zoom_out"
const ACTION_PREV_DEFENSE := "prev_defense"
const ACTION_NEXT_DEFENSE := "next_defense"
const ACTION_RECYCLE := "recycle"
const ACTION_START_WAVE := "start_wave"
const ACTION_BACK := "back"

static func is_secondary_modifier() -> bool:
	return Input.is_key_pressed(KEY_SHIFT) or Input.is_action_pressed(ACTION_RECYCLE)
