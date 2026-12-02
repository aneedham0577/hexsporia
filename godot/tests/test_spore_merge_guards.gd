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
	var sp: Vector2i = scene.dag.spawners[0]
	for a_level in [1, 2, 5]:
		for b_level in [1, 2, 5]:
			var a = scene._spawn_enemy_instance("slime_spore", sp, scene.dag.core, a_level, 0, true)
			var b = scene._spawn_enemy_instance("slime_spore", sp, scene.dag.core, b_level, 0, true)
			var a_hp: int = a.health
			var b_hp: int = b.health
			check(not a.can_merge_with(b) and not b.can_merge_with(a), "Spore merging must be rejected in both directions")
			check(not a.merge_with(b) and not b.merge_with(a), "Direct calls must not bypass spore merge protection")
			check(a.level == a_level and b.level == b_level and a.health == a_hp and b.health == b_hp and not a.is_queued_for_deletion() and not b.is_queued_for_deletion(), "Rejected merges must leave both spores intact")
			scene._clear_active_enemy_entities()
			await process_frame
	var normal_a = scene._spawn_enemy_instance("slime_acid", sp, scene.dag.core, 1, 0, true)
	var normal_b = scene._spawn_enemy_instance("slime_acid", sp, scene.dag.core, 2, 0, true)
	check(normal_a.merge_with(normal_b) and normal_a.level == 3, "Non-spore merge behavior must remain available")
	scene._clear_active_enemy_entities()
	await process_frame
	var parent = scene._spawn_enemy_instance("slime_spore", sp, scene.dag.core, 3, 0, true)
	parent.invulnerability_timer = 0.0
	parent.take_damage(100000)
	var children: Array = []
	for enemy in scene.active_enemies:
		if is_instance_valid(enemy) and not enemy.is_queued_for_deletion() and enemy.health > 0:
			children.append(enemy)
	check(children.size() == 2, "Spores must retain their normal split behavior")
	if children.size() == 2:
		check(not children[0].merge_with(children[1]), "Real split siblings must not recombine")
	scene.queue_free()
	await process_frame
	print("Spore merge checks complete: %d failures" % failures)
	quit(1 if failures else 0)
