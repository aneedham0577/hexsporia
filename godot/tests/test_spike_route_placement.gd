extends SceneTree
var failures := 0
func check(ok: bool, message: String) -> void:
	if not ok:
		failures += 1
		push_error(message)
func _initialize() -> void:
	call_deferred("run_checks")
func run_checks() -> void:
	var scene = load("res://assets/scenes/main.tscn").instantiate()
	root.add_child(scene)
	scene.set_process(false)
	await process_frame
	var combat = scene.combat_system
	var dag := HexDAG.new()
	dag.clear()
	dag.nodes[Vector2i.ZERO] = HexDAG.HexNode.new(Vector2i.ZERO, HexDAG.NodeType.CORE)
	for direction in HexMath.DIRECTIONS:
		dag.nodes[direction] = HexDAG.HexNode.new(direction, HexDAG.NodeType.SPAWNER)
		dag.dag[direction] = [Vector2i.ZERO]
	combat.set_route_graph(dag)
	var rng := RandomNumberGenerator.new()
	rng.seed = 1532
	for index in range(600):
		var position := Vector2(rng.randf_range(-150, 150), rng.randf_range(-150, 150))
		var snapped: Vector2 = combat._snap_spike_to_route(position)
		var distance := INF
		for direction in HexMath.DIRECTIONS:
			var nearest := Geometry2D.get_closest_point_to_segment(snapped, Vector2.ZERO, HexMath.hex_to_pixel(direction))
			distance = minf(distance, nearest.distance_squared_to(snapped))
		check(distance < 0.00001, "Spikes must land on a traversable centerline in all six route directions")
	var payload = load("res://assets/scripts/projectile_payload.gd").create_default(4)
	for index in range(50):
		combat._spawn_crater_caltrop_cluster(Vector2(40, 20), payload)
	var charges := 0
	var enemy = scene._spawn_enemy_instance("slime_acid", scene.dag.spawners[0], scene.dag.core, 1000, 0, true)
	enemy.is_emerging = false
	var victims = scene.active_enemies.duplicate()
	for pile in combat.active_projectiles:
		charges += pile.pierce_remaining
		enemy.global_position = pile.target_pos
		enemy.invulnerability_timer = 0.0
		var before: int = pile.pierce_remaining
		combat._resolve_ground_hazard_tick(pile, victims)
		check(pile.pierce_remaining == before - 1, "Every landed pile must trigger on an enemy following its centerline")
	check(charges == 100, "Centerline projection must preserve every explosion-cluster charge")
	combat.clear()
	var no_target: Node2D = null
	for index in range(50):
		combat.on_defense_projectile_fired(Vector2.ZERO, Vector2(35, 20), 4, 22, no_target, scene.active_enemies, scene.active_resource_blobs)
		var shot = combat.active_projectiles[-1]
		check(shot.target_pos.distance_to(combat._snap_spike_to_route(shot.target_pos)) < 0.001, "The flying pellet endpoint must match the safe landing position")
	# Changing the graph must discard old cached segments.
	dag.clear()
	dag.nodes[Vector2i(20, 20)] = HexDAG.HexNode.new(Vector2i(20, 20), HexDAG.NodeType.ROUTE)
	combat.set_route_graph(dag)
	check(combat._snap_spike_to_route(Vector2.ZERO).is_equal_approx(HexMath.hex_to_pixel(Vector2i(20, 20))), "Board rebuild must invalidate cached route geometry")
	scene.queue_free()
	await process_frame
	print("Spike route placement checks: ", failures, " failures")
	quit(1 if failures else 0)
