extends SceneTree
var failures := 0
func check(ok: bool, message: String) -> void:
	if not ok:
		failures += 1
		push_error(message)
func _initialize() -> void:
	call_deferred("run_checks")
func settle() -> void:
	for i in range(3):
		await process_frame
func run_checks() -> void:
	var scene = load("res://assets/scenes/main.tscn").instantiate()
	root.add_child(scene)
	scene.set_process(false)
	await settle()
	var hud = scene.hud
	hud.open_options_from_main_menu()
	await settle()
	var panel: Control = hud.pause_menu_overlay.get_node("Center/Panel")
	var width: float = panel.size.x
	check(width <= 520.1, "Stats content must not widen Options beyond its authored width (actual: %s)" % width)
	var order: Array[String] = []
	for index in range(hud.pause_tabs.get_tab_count()):
		order.append(hud.pause_tabs.get_tab_control(index).name)
	check(order.find("Statistics") == order.find("Video") + 1 and order.find("Debug") == order.find("Statistics") + 1, "Stats must sit between Video and Debug")
	hud.pause_tabs.current_tab = order.find("Statistics")
	await settle()
	check(is_equal_approx(panel.size.x, width), "Opening stats must preserve Options width")
	hud._statistics_tabs.current_tab = 0
	await settle()
	var value_x: float = hud._statistics_labels[0].get_child(1).position.x
	hud._statistics_tabs.current_tab = 1
	await settle()
	check(is_equal_approx(value_x, hud._statistics_labels[1].get_child(1).position.x), "Both stats pages must preserve value-column positions")
	for button in hud.find_children("*", "Button", true, false):
		check(not button.has_node("ContrastBacking"), "Icon/button backing must be removed")
	var badge: String = hud._fmt_input_badge("space", "Space")
	check(not badge.contains("bgcolor"), "Inline icons must not draw a black background")
	var defense = load("res://assets/scenes/entities/defenses/turret.tscn").instantiate()
	root.add_child(defense)
	var attr = load("res://assets/scripts/defense_attributes.gd").create_default(0)
	attr.range_tiles = 3.5
	defense.setup(Vector2i.ZERO, 0, attr)
	var blob = load("res://assets/scripts/resource_blob.gd").new()
	root.add_child(blob)
	blob.position = HexMath.hex_to_pixel(Vector2i(4, 0))
	check(not defense.can_reach_any_blob([blob]), "Four straight center-to-center tile steps must exceed range 3.5")
	blob.position = HexMath.hex_to_pixel(Vector2i(2, 2))
	check(HexMath.hex_distance(Vector2i(2, 2)) == 4 and defense.can_reach_any_blob([blob]), "Targeting must use Euclidean distance rather than hex-step distance")
	blob.position = Vector2(HexMath.tiles_to_pixel_dist(3.9), 0)
	check(defense.can_reach_any_blob([blob]), "Blob edge must be reachable at range plus 0.4 tiles")
	defense._refresh_track_and_fire_targets([], [blob])
	check(defense.track_entity == blob and defense.target_entity == blob, "Blob allowance must apply to acquisition and tracking")
	var shots := [0]
	defense.projectile_fired.connect(func(_origin, _target, _type, _damage, _entity, _attributes): shots[0] += 1)
	defense.simulation_aim_rad = 0.0
	for tick in range(50):
		defense.update_combat(1.0 / GameBalance.TICKS_PER_SECOND, [], [blob])
	check(shots[0] > 0, "Defense must actually fire at blobs overlapping the outer boundary")
	blob.position = Vector2(HexMath.tiles_to_pixel_dist(3.91), 0)
	check(not defense.can_reach_any_blob([blob]), "Blob allowance must stop beyond 0.4 tiles")
	var point := Node2D.new()
	root.add_child(point)
	point.position = Vector2(HexMath.tiles_to_pixel_dist(3.7), 0)
	check(not defense._target_in_outer_range(point), "Blob radius allowance must not extend other targets' range")
	point.queue_free()
	check(is_equal_approx(defense.range_sprite.radius_px, defense.range_px), "Displayed circle must match actual targeting range")
	var expected_colors := [Color("00e5ff"), Color("f97316"), Color("00e676"), Color("b388ff"), Color("f59e0b")]
	for type_index in range(5):
		defense.defense_type = type_index
		defense._setup_range_indicator()
		scene.board_view.preview._show_range_ring(Vector2i.ZERO, type_index)
		var expected: Color = expected_colors[type_index]
		expected.a = 0.9
		check(defense.range_sprite.ring_color == expected and scene.board_view.preview.range_ring.ring_color == expected, "Built and preview range colors must match the defense type palette")
	defense.queue_free()
	blob.queue_free()
	scene.queue_free()
	await settle()
	print("Icon layout and range checks complete: %d failures" % failures)
	quit(1 if failures else 0)
