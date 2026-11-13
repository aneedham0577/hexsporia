class_name RangeRingDrawer
extends Node2D

## Pixel-leaning dashed range ring. With inner_radius_px > 0, only the valid
## band is tinted (artillery deadzone stays clear).

var radius_px: float = 97.0
var inner_radius_px: float = 0.0
var ring_color: Color = Color(0.2, 0.85, 1.0, 0.9)
var fill_alpha: float = 0.06
var dash_count: int = 36
var line_width: float = 2.0
var is_hazard: bool = false

func configure(p_radius: float, p_color: Color, p_hazard: bool = false, p_inner_radius: float = 0.0) -> void:
	radius_px = maxf(4.0, p_radius)
	inner_radius_px = maxf(0.0, p_inner_radius)
	if inner_radius_px >= radius_px:
		inner_radius_px = maxf(0.0, radius_px - 2.0)
	ring_color = p_color
	is_hazard = p_hazard
	fill_alpha = 0.0 if p_hazard else (0.09 if inner_radius_px > 0.0 else 0.05)
	queue_redraw()

func _draw() -> void:
	if radius_px <= 0.0:
		return
	var c := ring_color
	if is_hazard:
		c = Color(1.0, 0.35, 0.25, ring_color.a)

	if fill_alpha > 0.0:
		var fill := c
		fill.a = fill_alpha
		if inner_radius_px > 1.0:
			_draw_annulus(inner_radius_px, radius_px, fill)
		else:
			draw_circle(Vector2.ZERO, radius_px, fill)

	_draw_dashed_circle(radius_px, c)
	if inner_radius_px > 1.0:
		var inner_c := c
		inner_c.a = minf(1.0, c.a * 0.9)
		_draw_dashed_circle(inner_radius_px, inner_c)

func _draw_dashed_circle(r: float, col: Color) -> void:
	# Quantize to hex-ish flats for a less "vector UI" look
	var step := TAU / float(dash_count)
	var on := step * 0.55
	for i in range(dash_count):
		var a0 := float(i) * step
		var a1 := a0 + on
		var p0 := Vector2(cos(a0), sin(a0)) * r
		var p1 := Vector2(cos(a1), sin(a1)) * r
		draw_line(p0.round(), p1.round(), col, line_width, false)

func _draw_annulus(inner_r: float, outer_r: float, col: Color) -> void:
	var segments := 48
	var pts := PackedVector2Array()
	for i in range(segments + 1):
		var a := TAU * float(i) / float(segments)
		pts.append(Vector2(cos(a), sin(a)) * outer_r)
	for i in range(segments, -1, -1):
		var a2 := TAU * float(i) / float(segments)
		pts.append(Vector2(cos(a2), sin(a2)) * inner_r)
	draw_colored_polygon(pts, col)
