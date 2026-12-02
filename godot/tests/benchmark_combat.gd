extends "res://tests/test_simulation_determinism.gd"
## Repeatable end-to-end benchmark. Omit --headless to include rendered frames.
func _run() -> void:
	scene = load("res://assets/scenes/main.tscn").instantiate()
	root.add_child(scene)
	current_scene = scene
	scene.set_process(false)
	await process_frame
	scene.profiling_enabled = true
	var reference: Array = []
	for brute in [true, false]:
		scene.targeting_index.brute_force = brute
		scene.resource_index.brute_force = brute
		scene.combat_system.spatial_queries_enabled = not brute
		scene.performance_totals.clear()
		scene.performance_samples.clear()
		var started := Time.get_ticks_usec()
		var trace: Array = await _scenario(0.5, 1.0, 1.0, false, true, 60)
		var elapsed := Time.get_ticks_usec() - started
		if brute:
			reference = trace
		else:
			check(trace == reference, "Benchmark modes must produce identical combat")
		print("Combat benchmark brute=", brute, "; ticks=", trace.size(), "; wall_us=", elapsed, "; simulation_stage_us=", scene.performance_totals, "; pooled_visuals_reused=", scene.combat_system.visual_nodes_reused)
		for stage in scene.performance_samples:
			var samples: Array = scene.performance_samples[stage].duplicate()
			samples.sort()
			print("  ", stage, " median_us=", samples[samples.size() >> 1], "; p95_us=", samples[mini(samples.size() - 1, floori(samples.size() * 0.95))])
	scene.queue_free()
	await process_frame
	quit(1 if failures else 0)
