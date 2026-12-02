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
	var payload = load("res://assets/scripts/projectile_payload.gd").create_default(4)
	var position := Vector2.ZERO
	for i in range(100):
		combat._spawn_ground_spike_hazard(position, payload)
	check(combat.active_projectiles.size() == 1 and combat.active_projectiles[0].pierce_remaining == 100, "All one hundred shots must accumulate in a single nearby pile")
	check(combat.get_spike_counts().get(Vector2i.ZERO, 0) == 100, "Tile count must show charges without a cap")
	var saved: Array = combat.serialize()
	combat.deserialize(saved)
	check(combat.active_projectiles[0].pierce_remaining == 100, "Large charge counts must round-trip serialization")
	var pile = combat.active_projectiles[0]
	var enemy = scene._spawn_enemy_instance("slime_acid", scene.dag.spawners[0], scene.dag.core, 1000, 0, true)
	enemy.global_position = position
	enemy.is_emerging = false
	var victims = scene.active_enemies.duplicate()
	for i in range(100):
		enemy.invulnerability_timer = 0.0
		combat._resolve_ground_hazard_tick(pile, victims)
	check(pile.pierce_remaining == 0 and pile.ground_hazard_ticks == 0, "Each hit must consume exactly one charge until the pile is exhausted")
	combat.clear()
	combat._spawn_ground_spike_hazard(position, payload)
	var stronger = load("res://assets/scripts/projectile_payload.gd").create_default(4)
	stronger.direct_damage *= 2
	combat._spawn_ground_spike_hazard(position, stronger)
	check(combat.active_projectiles.size() == 2, "Different damage payloads must not lose their stats by merging")
	combat._spawn_crater_caltrop_cluster(position, payload)
	var total := 0
	for value in combat.get_spike_counts().values():
		total += int(value)
	check(total == 4, "Cluster deposits must retain both new charges")
	var in_flight = combat.SimProjectile.new()
	in_flight.payload = payload
	in_flight.ticks_remaining = 1
	in_flight.ground_hazard_ticks = -1
	in_flight.target_pos = Vector2(10000, 10000)
	combat.active_projectiles.append(in_flight)
	combat.clear_ground_hazards()
	check(combat.active_projectiles.size() == 1 and combat.get_spike_counts().is_empty(), "Wave end must clear all stored spike charges")
	victims.clear()
	var no_blobs = scene.active_resource_blobs.duplicate()
	combat._resolve_projectile_impact(in_flight, victims, no_blobs)
	check(combat.active_projectiles.size() == 1 and in_flight.ground_hazard_ticks == 0, "Late impacts must not replenish traps after wave end")
	var trail := Vector2i(1, 0)
	scene.hud.open_tile_inspector(trail, HexDAG.HexNode.new(trail, HexDAG.NodeType.ROUTE))
	scene.hud.set_spike_counts({trail: 100})
	check("100" in scene.hud.inspector_stats.text and "capacity" not in scene.hud.inspector_stats.text, "Route inspection must refresh charges without displaying a maximum")
	scene.queue_free()
	await process_frame
	print("Flak accumulation checks: ", failures, " failures")
	quit(1 if failures else 0)
