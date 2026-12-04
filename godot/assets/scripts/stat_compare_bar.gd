class_name StatCompareBar
extends Control

## Fixed-layout stat row: label | blue current fill + green upgrade delta.
## Uses the project theme font so it matches HUD labels / BBCode.

@export var label_text: String = "STAT"
@export var current_value: float = 0.0
@export var preview_value: float = 0.0
@export var max_value: float = 100.0
@export var as_integer: bool = false
@export var as_flag: bool = false ## yes/no style (0/1), still draws a bar segment

const LABEL_W := 112.0
const BAR_H := 10.0
const ROW_H := 26.0
const FONT_SIZE := 16
const COL_CURRENT := Color(0.22, 0.65, 0.95, 1.0) # blue
const COL_PREVIEW := Color(0.30, 0.85, 0.45, 1.0) # green
const COL_LOSS := Color(0.95, 0.3, 0.3, 1.0)
const COL_TRACK := Color(0.12, 0.16, 0.22, 1.0)
const COL_LABEL := Color(0.75, 0.82, 0.90, 1.0)
const COL_VALUE := Color(0.85, 0.90, 0.95, 1.0)

var _font: Font = null

func _ready() -> void:
	custom_minimum_size = Vector2(0, ROW_H)
	size_flags_horizontal = Control.SIZE_EXPAND_FILL
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	_font = _resolve_font()

func _resolve_font() -> Font:
	var f := get_theme_font("font", "Label")
	if f:
		return f
	if ThemeDB.get_project_theme():
		f = ThemeDB.get_project_theme().get_default_font()
		if f:
			return f
	return ThemeDB.fallback_font

func _notification(what: int) -> void:
	if what == NOTIFICATION_RESIZED or what == NOTIFICATION_THEME_CHANGED:
		_font = _resolve_font()
		queue_redraw()

func set_values(p_label: String, cur: float, preview: float, p_max: float, p_as_int: bool = false, p_as_flag: bool = false) -> void:
	label_text = p_label
	current_value = cur
	preview_value = preview
	max_value = maxf(0.001, p_max)
	as_integer = p_as_int
	as_flag = p_as_flag
	queue_redraw()

func _draw() -> void:
	if _font == null:
		_font = _resolve_font()
	var font := _font if _font else ThemeDB.fallback_font
	var w := size.x
	var bar_x := LABEL_W
	var bar_w := maxf(40.0, w - LABEL_W - 86.0)
	var bar_y := (ROW_H - BAR_H) * 0.5

	var cur := current_value
	var pre := preview_value
	var mx := max_value
	if as_flag:
		cur = 1.0 if current_value > 0.0 else 0.0
		pre = 1.0 if preview_value > 0.0 else 0.0
		mx = 1.0

	var cur_t := clampf(cur / mx, 0.0, 1.0)
	var pre_t := clampf(pre / mx, 0.0, 1.0)

	var baseline := 19.0
	draw_string(font, Vector2(0, baseline), label_text, HORIZONTAL_ALIGNMENT_LEFT, LABEL_W - 6, FONT_SIZE, COL_LABEL)

	draw_rect(Rect2(bar_x, bar_y, bar_w, BAR_H), COL_TRACK)
	var cur_w := bar_w * minf(cur_t, pre_t)
	if cur_w > 0.5:
		draw_rect(Rect2(bar_x, bar_y, cur_w, BAR_H), COL_CURRENT)
	var pre_w := bar_w * maxf(pre_t, cur_t)
	if pre_w > cur_w + 0.5:
		var improved := preview_value > current_value
		if label_text == "MIN RANGE":
			improved = not improved
		draw_rect(Rect2(bar_x + cur_w, bar_y, pre_w - cur_w, BAR_H), COL_PREVIEW if improved else COL_LOSS)

	var val: String
	if as_flag:
		var cur_s := "YES" if cur > 0.0 else "NO"
		var pre_s := "YES" if pre > 0.0 else "NO"
		val = cur_s if cur_s == pre_s else "%s→%s" % [cur_s, pre_s]
	elif as_integer:
		if is_equal_approx(current_value, preview_value):
			val = "%d" % int(round(current_value))
		else:
			val = "%d→%d" % [int(round(current_value)), int(round(preview_value))]
	else:
		if is_equal_approx(current_value, preview_value):
			val = "%.1f" % current_value
		else:
			val = "%.1f→%.1f" % [current_value, preview_value]
	draw_string(font, Vector2(bar_x + bar_w + 6, baseline), val, HORIZONTAL_ALIGNMENT_LEFT, 82, FONT_SIZE, COL_VALUE)
