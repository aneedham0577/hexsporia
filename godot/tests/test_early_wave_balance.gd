extends SceneTree
var failures := 0
func check(ok: bool, message: String) -> void:
	if not ok:
		failures += 1
		push_error(message)
func _initialize() -> void:
	call_deferred("run_check")
func run_check() -> void:
	var scene = load("res://assets/scenes/main.tscn").instantiate()
	root.add_child(scene)
	scene.set_process(false)
	await process_frame
	for run_seed in [0, 17, 12345]:
		for scenario in range(10):
			var type := scenario % 5
			var defended := scenario < 5
			scene.hud._start_new_run_confirmed()
			scene._on_new_run_requested("Balance probe", str(run_seed))
			var rid: String = scene.active_run_id
			var sp: Vector2i = scene.dag.spawners[0]
			scene.dag.spawner_types[sp] = type
			var best := Vector2i.ZERO
			var score := INF
			for coord in scene.dag.nodes:
				if scene.dag.nodes[coord].type == HexDAG.NodeType.FOUNDATION:
					var p: Vector2 = HexMath.hex_to_pixel(coord)
					var distance := p.distance_to(HexMath.hex_to_pixel(sp)) + p.distance_to(Vector2.ZERO)
					if distance < score:
						score = distance
						best = coord
			if defended:
				scene._on_hex_clicked(best)
				scene._on_confirm_action_requested()
			scene.clear_session_selection()
			scene._on_start_wave_requested()
			var level_sum := 0
			for event in scene.wave_manager.scheduled_spawns:
				level_sum += event.level
			check(level_sum == GameBalance.get_total_threat(1, 1), "Core damage guarantee must preserve original level budget")
			check(scene.wave_manager.get_scheduled_core_damage() > scene.core_max_health, "Undefended damage must exceed core HP")
			var ticks := 0
			while scene.is_wave_active and ticks < 3000:
				scene._simulation_tick()
				ticks += 1
				if ticks % 60 == 0:
					await process_frame
			check(not scene.is_wave_active and scene.is_game_over != defended, "Wave 1 survival must match defense presence: seed=%d type=%d defended=%s" % [run_seed, type, defended])
			if not defended:
				check(scene.core_health == 0 and scene.enemies_killed == 0, "Unguarded wave must lose solely from breach damage")
			scene._on_quit_to_menu_requested()
			SaveManager.delete_run(rid)
			await process_frame
	scene.queue_free()
	await process_frame
	print("Early wave balance checks complete: %d failures" % failures)
	quit(1 if failures else 0)
