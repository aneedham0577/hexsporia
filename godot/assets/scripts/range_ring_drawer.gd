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

var is_preview: bool = true
var target_dash_pitch_px: float = 12.0

func configure(p_radius: float, p_color: Color, p_hazard: bool = false, p_inner_radius: float = 0.0, p_is_preview: bool = true) -> void:
	radius_px = maxf(4.0, p_radius)
	inner_radius_px = maxf(0.0, p_inner_radius)
	if inner_radius_px >= radius_px:
		inner_radius_px = maxf(0.0, radius_px - 2.0)
	ring_color = p_color
	is_hazard = p_hazard
	is_preview = p_is_preview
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

	if is_preview:
		_draw_dashed_circle(radius_px, c)
		if inner_radius_px > 1.0:
			var inner_c := c
			inner_c.a = minf(1.0, c.a * 0.9)
			_draw_dashed_circle(inner_radius_px, inner_c)
	else:
		# Built / active defense: solid continuous circle outline with subtle transparency
		var solid_c := c
		solid_c.a = minf(0.55, c.a)
		_draw_solid_circle(radius_px, solid_c)
		if inner_radius_px > 1.0:
			var inner_solid_c := solid_c
			inner_solid_c.a = minf(0.50, solid_c.a * 0.9)
			_draw_solid_circle(inner_radius_px, inner_solid_c)

func _draw_dashed_circle(r: float, col: Color) -> void:
	# Circumference-matched dash count so inner & outer dashes have identical physical arc length
	var d_count := maxi(8, int(round(TAU * r / target_dash_pitch_px)))
	var step := TAU / float(d_count)
	var on := step * 0.55
	for i in range(d_count):
		var a0 := float(i) * step
		var a1 := a0 + on
		var p0 := Vector2(cos(a0), sin(a0)) * r
		var p1 := Vector2(cos(a1), sin(a1)) * r
		draw_line(p0, p1, col, line_width, true)

func _draw_solid_circle(r: float, col: Color) -> void:
	var segments := maxi(24, int(round(TAU * r / 4.0)))
	var pts := PackedVector2Array()
	for i in range(segments + 1):
		var a := TAU * float(i) / float(segments)
		pts.append(Vector2(cos(a), sin(a)) * r)
	draw_polyline(pts, col, line_width, true)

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
