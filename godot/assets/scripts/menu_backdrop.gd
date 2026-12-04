class_name MenuBackdrop
extends Control

## Ambient backdrop with glowing nebulae and motes.
## Hex lattice is optional via draw_hex_lattice (true for main menu, false for main game).

@export var draw_hex_lattice: bool = true
@export var fill_background: bool = true
@export var draw_blobs: bool = true
@export var draw_motes: bool = true

var _time: float = 0.0
var _motes: Array[Dictionary] = []
var camera_ref: Camera2D = null

func _ready() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	_seed_motes()
	set_process(true)
	queue_redraw()

func _notification(what: int) -> void:
	if what == NOTIFICATION_RESIZED:
		queue_redraw()

func _seed_motes() -> void:
	_motes.clear()
	var rng := RandomNumberGenerator.new()
	rng.seed = 42
	for i in range(64):
		_motes.append({
			"pos": Vector2(rng.randf(), rng.randf()),
			"speed": rng.randf_range(0.012, 0.045),
			"phase": rng.randf() * TAU,
			"size": rng.randf_range(1.2, 3.0),
			"tint": Color(0.2, 0.85, 0.55, rng.randf_range(0.18, 0.4)) if i % 3 else Color(0.25, 0.7, 1.0, rng.randf_range(0.14, 0.35)),
		})

func _process(delta: float) -> void:
	_time += delta
	for m in _motes:
		m["pos"].y = fposmod(float(m["pos"].y) - float(m["speed"]) * delta * 0.10, 1.0)
		m["pos"].x = fposmod(float(m["pos"].x) + sin(_time * 0.35 + float(m["phase"])) * delta * 0.01, 1.0)
	queue_redraw()

func _center_falloff(np: Vector2) -> float:
	## 1 at edges, lower toward screen center (smooth, no hard rect).
	var d := Vector2(np.x - 0.5, np.y - 0.48).length() / 0.72
	d = clampf(d, 0.0, 1.0)
	# Smoothstep so center is soft, not a box
	return d * d * (3.0 - 2.0 * d)

func _draw() -> void:
	var sz := size
	if sz.x < 2.0 or sz.y < 2.0:
		return

	if fill_background:
		draw_rect(Rect2(Vector2.ZERO, sz), Color(0.035, 0.05, 0.08, 1.0))

	if draw_blobs and is_instance_valid(camera_ref):
		# Gentle 0.15x atmospheric parallax, fixed screen scale (no zoom scaling)
		var cam_pos := camera_ref.global_position * 0.15
		var base_corners := [
			Vector2(0.18, 0.22),
			Vector2(0.82, 0.25),
			Vector2(0.20, 0.78),
			Vector2(0.80, 0.75),
		]
		for ci in range(base_corners.size()):
			var phase := _time * 0.28 + ci * 1.65
			var drift := Vector2(sin(phase * 0.85) * 0.12, cos(phase * 0.65) * 0.10)
			var pad := 260.0
			var raw_p: Vector2 = sz * (base_corners[ci] + drift) - cam_pos
			var glow_c := Vector2(fposmod(raw_p.x + pad, sz.x + pad * 2.0) - pad, fposmod(raw_p.y + pad, sz.y + pad * 2.0) - pad)
			for i in range(5):
				var r := 48.0 + i * 42.0 + sin(phase * 1.4) * 8.0
				var a := 0.055 - i * 0.008
				var col := Color(0.06, 0.38, 0.44, a) if ci % 2 == 0 else Color(0.08, 0.44, 0.30, a)
				draw_circle(glow_c, r, col)
	elif draw_blobs:
		# Main menu: soft drifting nebula glows
		var base_corners := [
			Vector2(0.18, 0.22),
			Vector2(0.82, 0.25),
			Vector2(0.20, 0.78),
			Vector2(0.80, 0.75),
		]
		for ci in range(base_corners.size()):
			var phase := _time * 0.28 + ci * 1.65
			var drift := Vector2(sin(phase * 0.85) * 0.12, cos(phase * 0.65) * 0.10)
			var glow_c: Vector2 = sz * (base_corners[ci] + drift)
			for i in range(5):
				var r := 48.0 + i * 42.0 + sin(phase * 1.4) * 8.0
				var a := 0.055 - i * 0.008
				var col := Color(0.06, 0.38, 0.44, a) if ci % 2 == 0 else Color(0.08, 0.44, 0.30, a)
				draw_circle(glow_c, r, col)

	# Static hex lattice (optional; disabled for main gameplay background)
	if draw_hex_lattice:
		var hex_r := 26.0
		var dx := hex_r * 1.75
		var dy := hex_r * 1.52
		var pulse := 0.20 + 0.03 * sin(_time * 0.55)
		var y := -dy
		var row := 0
		while y < sz.y + dy:
			var x := -dx + (dx * 0.5 if row % 2 else 0.0)
			while x < sz.x + dx:
				var np := Vector2(x / sz.x, y / sz.y)
				var a := pulse * _center_falloff(np)
				_draw_hex(Vector2(x, y), hex_r * 0.88, Color(0.18, 0.42, 0.58, a))
				x += dx
			y += dy
			row += 1

	if draw_motes:
		var use_cam := is_instance_valid(camera_ref)
		var m_scale := (camera_ref.zoom.x * 0.5) if use_cam else 1.0
		var m_cam := camera_ref.global_position if use_cam else Vector2.ZERO
		var wrap_size := 1200.0
		for m in _motes:
			var p := Vector2.ZERO
			if use_cam:
				var wx := fposmod(float(m["pos"].x) * wrap_size - m_cam.x + wrap_size * 0.5, wrap_size) - wrap_size * 0.5
				var wy := fposmod(float(m["pos"].y) * wrap_size - m_cam.y + wrap_size * 0.5, wrap_size) - wrap_size * 0.5
				p = sz * 0.5 + Vector2(wx, wy) * camera_ref.zoom.x
			else:
				p = Vector2(float(m["pos"].x) * sz.x, float(m["pos"].y) * sz.y)
			var fall := _center_falloff(m["pos"]) if draw_hex_lattice else 1.0
			var mpulse := 0.7 + 0.3 * sin(_time * 1.6 + float(m["phase"]))
			var c: Color = m["tint"]
			c.a *= mpulse * (0.35 + 0.65 * fall)
			draw_circle(p, float(m["size"]) * mpulse * (m_scale * 1.8 if use_cam else 1.0), c)

func _draw_hex(center: Vector2, radius: float, color: Color) -> void:
	if color.a < 0.02:
		return
	var pts := PackedVector2Array()
	for i in range(6):
		var ang := deg_to_rad(60.0 * i - 30.0)
		pts.append(center + Vector2(cos(ang), sin(ang)) * radius)
	pts.append(pts[0])
	draw_polyline(pts, color, 1.0, true)
