class_name HexOutlineDrawer
extends Node2D

## Pointy-top hex outline for hover (dotted) / selection (solid). No fill.

enum Style { DOTTED, SOLID }

var radius_px: float = HexMath.DEFAULT_HEX_RADIUS
var outline_color: Color = Color(0.45, 0.9, 1.0, 0.95)
var line_width: float = 1.5
var style: Style = Style.DOTTED
var dash_count_per_edge: int = 3

func configure(p_color: Color, p_style: Style = Style.DOTTED, p_radius: float = HexMath.DEFAULT_HEX_RADIUS) -> void:
	outline_color = p_color
	style = p_style
	radius_px = maxf(4.0, p_radius)
	line_width = 2.0 if p_style == Style.SOLID else 1.35
	queue_redraw()

func _hex_corners() -> PackedVector2Array:
	var pts := PackedVector2Array()
	# Pointy-top: vertices at -30° + 60°*i
	for i in range(6):
		var ang := deg_to_rad(-30.0 + 60.0 * float(i))
		pts.append(Vector2(cos(ang), sin(ang)) * radius_px)
	return pts

func _draw() -> void:
	var corners := _hex_corners()
	if corners.size() < 6:
		return
	if style == Style.SOLID:
		for i in range(6):
			var a: Vector2 = corners[i]
			var b: Vector2 = corners[(i + 1) % 6]
			draw_line(a, b, outline_color, line_width, true)
		return
	# Dotted: several short segments per edge
	for i in range(6):
		var a: Vector2 = corners[i]
		var b: Vector2 = corners[(i + 1) % 6]
		var segs := maxi(2, dash_count_per_edge)
		for s in range(segs):
			var t0 := float(s) / float(segs)
			var t1 := (float(s) + 0.55) / float(segs)
			draw_line(a.lerp(b, t0), a.lerp(b, t1), outline_color, line_width, true)
