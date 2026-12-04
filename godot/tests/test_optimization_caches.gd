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
	var attr = load("res://assets/scripts/defense_attributes.gd").create_default(0)
	var original = attr.create_projectile_payload()
	check(original == attr.create_projectile_payload(), "Unchanged defenses must reuse immutable projectile templates")
	attr.merge_donor(load("res://assets/scripts/defense_attributes.gd").create_default(1))
	var upgraded = attr.create_projectile_payload()
	check(original != upgraded and original.direct_damage == 25 and upgraded.direct_damage == attr.damage, "Merging must replace the template without mutating in-flight payloads")
	var manager := WaveManager.new(scene.dag)
	var rng := RandomNumberGenerator.new()
	rng.seed = 12345
	manager.prepare_wave(20, rng)
	var scheduled: Array = manager.scheduled_spawns.duplicate()
	var launched: Array = []
	for tick in range(10000):
		launched.append_array(manager.advance_tick())
		var state: Dictionary = manager.serialize()
		check(state.scheduled_spawns.size() == scheduled.size() - launched.size(), "Serialized schedule must contain only pending events")
		if manager.is_spawning_complete():
			break
	check(launched == scheduled and manager.get_remaining_spawns_count() == 0, "Cursor scheduling must launch every event once in original order")
	manager.prepare_wave(20, rng)
	manager.advance_tick()
	var saved: Dictionary = manager.serialize()
	var restored := WaveManager.new(scene.dag)
	restored.deserialize(saved)
	check(restored.serialize() == saved, "Cursor scheduling must round-trip pending events")
	var combat = scene.combat_system
	var line: Line2D = combat._take_visual("line")
	scene.effects_node.add_child(line)
	line.add_point(Vector2.ONE)
	line.modulate = Color.RED
	combat._recycle_visual(line)
	var reused: Line2D = combat._take_visual("line")
	check(reused == line and reused.points.is_empty() and reused.modulate == Color.WHITE and reused.get_parent() == null, "Pooled visuals must reset and detach cleanly")
	scene.effects_node.add_child(reused)
	combat._recycle_visual(reused)
	paused = false
	var visual_payload = load("res://assets/scripts/projectile_payload.gd").create_default(0)
	visual_payload.flight_ticks = 1
	combat._spawn_ballistic_bullet(Vector2.ZERO, Vector2(30, 0), visual_payload)
	combat._spawn_piercing_lance(Vector2.ZERO, Vector2(30, 0), visual_payload, null)
	combat._spawn_procedural_lightning_arc(Vector2.ZERO, Vector2(30, 0))
	await create_timer(0.4).timeout
	check(scene.effects_node.get_child_count() == 0, "Completed pooled bullets and paired beams must detach without orphaned visuals")
	scene.queue_free()
	await process_frame
	check(not is_instance_valid(reused), "Scene teardown must release detached pooled visuals")
	print("Optimization cache checks: ", failures, " failures")
	quit(1 if failures else 0)
