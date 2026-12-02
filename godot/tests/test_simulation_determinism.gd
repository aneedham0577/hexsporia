extends SceneTree
## Run with isolated APPDATA: Godot --headless --path godot --script res://tests/test_simulation_determinism.gd
var failures: int = 0
var scene: Node2D

func check(condition: bool, message: String) -> void:
	if not condition:
		failures += 1
		push_error(message)

func _initialize() -> void:
	call_deferred("_run")

func _test_clock() -> void:
	var clock := TickManager.new()
	var executed := 0
	for frame in range(600):
		executed += clock.update(1.0 / 60.0)
	check(executed == 200, "60 FPS clock must execute exactly 200 ticks in 10 seconds")
	clock.reset()
	clock.time_scale = 100.0
	executed = clock.update(10.0)
	check(executed == TickManager.MAX_TICKS_PER_FRAME and clock.pending_ticks > 0, "Catch-up work must be capped with debt retained")
	while clock.pending_ticks > 0:
		executed += clock.update(0.0)
	check(executed == 20000, "Hitch catch-up must not drop ticks")
	check(clock.update(-1.0) == 0 and clock.update(NAN) == 0 and clock.update(INF) == 0, "Invalid frame times must not poison the clock")
	clock.time_scale = NAN
	check(is_finite(clock.time_scale), "Invalid simulation speed must be rejected")

func _trace() -> Array:
	var enemies := []
	for e in scene.active_enemies:
		if is_instance_valid(e):
			enemies.append([e.slime_type, e.health, e.current_node, e.target_node, e.progress_subunits, e.emergence_ticks_remaining, e.shock_ticks, e.poison_ticks])
	var defenses := []
	for d in scene.active_defenses:
		defenses.append([d.coord, d.current_inter_burst_cooldown, d.current_lock_on_ticks, d.shots_fired_in_burst, d.simulation_aim_rad])
	var projectiles := []
	for p in scene.combat_system.active_projectiles:
		projectiles.append([p.target_pos, p.ticks_remaining, p.pierce_remaining, p.ground_hazard_ticks, p.payload.direct_damage])
	return [str(scene.combat_rng.state), projectiles, scene.core_health, scene.biomass, scene.enemies_killed, scene.is_wave_active, scene.is_game_over, scene.wave_manager.wave_tick_timer, enemies, defenses, scene.combat_system.active_projectiles.size()]

func _scenario(frame_delta: float, speed: float, engine_speed: float, inspect: bool, fortified: bool = true, extra_enemies: int = 0) -> Array:
	paused = false
	scene.hud._start_new_run_confirmed()
	scene._on_new_run_requested("Determinism regression")
	var rid: String = scene.active_run_id
	scene.reset_board(3)
	scene.run_seed = 1357911
	scene._apply_run_seeds()
	scene.dag.reset(3)
	for index in range(3):
		scene.dag.step()
	var type_index := 0
	for sp in scene.dag.spawners:
		scene.dag.spawner_types[sp] = [GameBalance.SpawnerType.VOID, GameBalance.SpawnerType.FISSION, GameBalance.SpawnerType.CRYSTAL][type_index % 3]
		type_index += 1
	scene.rebuild_board()
	scene.biomass = 100000
	var grounds: Array = []
	for c in scene.dag.nodes:
		if scene.dag.nodes[c].type == HexDAG.NodeType.FOUNDATION:
			grounds.append(c)
	for index in range(grounds.size() if fortified else 0):
		scene.build_controller.select_tile(grounds[index])
		scene.build_controller.select_defense(index % 5)
		scene._on_confirm_action_requested()
		var d = scene.active_defenses[-1]
		d.merge_with(DefenseAttributes.create_default((index + 1) % 5))
		d.merge_with(DefenseAttributes.create_default((index + 2) % 5))
	scene.clear_session_selection()
	scene._on_time_scale_changed(speed)
	Engine.time_scale = engine_speed
	scene._on_start_wave_requested()
	# Include all five enemy families, including those absent from this frontier mix.
	for enemy_type in ["slime_acid", "slime_magma"]:
		var event := WaveManager.SpawnEvent.new()
		event.spawner_coord = scene.dag.spawners[0]
		event.slime_type = enemy_type
		event.launch_tick = 0
		event.level = 2
		event.spawn_seed = 1234
		scene.wave_manager.scheduled_spawns.push_front(event)
	for extra_index in extra_enemies:
		var event := WaveManager.SpawnEvent.new()
		event.spawner_coord = scene.dag.spawners[extra_index % scene.dag.spawners.size()]
		event.slime_type = ["slime_acid", "slime_magma", "slime_void", "slime_spore", "slime_crystal"][extra_index % 5]
		event.launch_tick = 0
		event.level = 2
		event.spawn_seed = 9000 + extra_index
		scene.wave_manager.scheduled_spawns.push_front(event)
	var trace := []
	var frame := 0
	while scene.is_wave_active and trace.size() < 2000 and frame < 20000:
		var count: int = scene.tick_manager.update(frame_delta * Engine.time_scale)
		for tick_index in range(count):
			if not scene.is_wave_active:
				break
			scene._simulation_tick()
			trace.append(_trace())
		# Deliberately vary render interpolation and global cosmetic random draws.
		for d in scene.active_defenses:
			d._process(frame_delta * Engine.time_scale)
		if inspect and not scene.active_defenses.is_empty():
			var selected = scene.active_defenses[frame % scene.active_defenses.size()]
			scene.board_view.preview.update_selection(scene.dag, selected.coord, frame % 5, scene.active_defenses, true)
		frame += 1
		await process_frame # Exercise real rendering, animation callbacks, and deferred frees.
	check(not scene.is_wave_active, "Deterministic wave must finish within tick budget")
	check(scene.is_game_over != fortified, "Fortified layout must win; unguarded layout must lose")
	print("Scenario delta=%s sim=%s engine=%s inspect=%s: %d ticks, kills=%d" % [frame_delta, speed, engine_speed, inspect, trace.size(), scene.enemies_killed])
	Engine.time_scale = 1.0
	SaveManager.delete_run(rid)
	scene._on_quit_to_menu_requested()
	return trace

func _test_preview_and_placement() -> void:
	paused = false
	scene.hud._start_new_run_confirmed()
	scene._on_new_run_requested("Placement regression")
	var rid: String = scene.active_run_id
	var ground := Vector2i.ZERO
	for c in scene.dag.nodes:
		if scene.dag.nodes[c].type == HexDAG.NodeType.FOUNDATION:
			ground = c
			break
	scene.biomass = GameBalance.DEFENSE_COST - 1
	scene.build_controller.select_tile(ground)
	scene._on_confirm_action_requested()
	check(scene.dag.get_node(ground).type == HexDAG.NodeType.FOUNDATION and scene.active_defenses.is_empty(), "Unaffordable builds must be side-effect free")
	scene.biomass = GameBalance.DEFENSE_COST * 10
	scene._on_confirm_action_requested()
	var defense = scene.active_defenses[0]
	var original: DefenseAttributes = defense.attributes
	var before: Dictionary = defense.serialize()
	var preview := DefenseAttributes.create_default(3)
	preview.merge_donor(DefenseAttributes.create_default(4))
	defense.set_merge_preview(preview)
	check(defense.attributes == original and defense.serialize() == before, "Merge ghosts must not change live stats or saves")
	check(defense.merge_with(DefenseAttributes.create_default(1)), "Merging while previewing should succeed")
	check(defense.attributes.tier == 2 and defense.attributes.donor_1 == 1, "Real merge must use purchased donor only")
	defense.set_merge_preview(null)
	check(defense.attributes.tier == 2, "Clearing ghost must not revert real merge")
	check(not scene.dag.place_defense(ground, 3), "Repeated placement must not sell a defense")
	scene.board_view.preview.update_selection(scene.dag, Vector2i(-999, -999), 0, scene.active_defenses)
	check(not scene.board_view.preview.ghost_rig.visible, "Cleared selection must hide ghost")
	var deaths := [0]
	var enemy = scene._spawn_enemy_instance("slime_acid", Vector2i(1, 0), Vector2i.ZERO, 1)
	enemy.died.connect(func(_e): deaths[0] += 1)
	enemy.is_emerging = false
	enemy.invulnerability_timer = 0.0
	enemy.take_damage(enemy.health)
	enemy.take_damage(1000)
	check(deaths[0] == 1, "Dead enemy must emit death only once even before frame deletion")
	# Spawn animation completion must never be required for simulation progress.
	for enemy_type in ["slime_acid", "slime_magma", "slime_void", "slime_crystal", "slime_spore"]:
		var spawned = scene._spawn_enemy_instance(enemy_type, Vector2i(1, 0), Vector2i.ZERO, 1)
		var required_ticks: int = spawned.emergence_ticks_remaining
		for index in range(required_ticks):
			spawned.advance_tick(TickManager.TICK_DURATION, scene.dag, scene.combat_rng)
		check(not spawned.is_emerging, "Emergence must complete without rendered frames for " + enemy_type)
		spawned.queue_free()
	SaveManager.delete_run(rid)
	scene._on_quit_to_menu_requested()

func _run() -> void:
	_test_clock()
	scene = load("res://assets/scenes/main.tscn").instantiate()
	root.add_child(scene)
	current_scene = scene
	scene.set_process(false)
	await process_frame
	_test_preview_and_placement()
	var baseline: Array = await _scenario(1.0 / 60.0, 1.0, 1.0, false)
	scene.targeting_index.brute_force = true
	scene.resource_index.brute_force = true
	scene.combat_system.spatial_queries_enabled = false
	var brute_trace: Array = await _scenario(0.5, 1.0, 1.0, false)
	check(brute_trace == baseline, "Spatial and brute-force combat must match every tick")
	scene.targeting_index.brute_force = false
	scene.resource_index.brute_force = false
	scene.combat_system.spatial_queries_enabled = true
	check(await _scenario(0.5, 1.0, 1.0, false) == baseline, "Hitch frames must match every baseline simulation tick")
	check(await _scenario(1.0 / 60.0, 100.0, 1.0, true) == baseline, "100x simulation and inspection must match every baseline tick")
	check(await _scenario(1.0 / 60.0, 10.0, 20.0, true) == baseline, "Combined engine and simulation speed must match every baseline tick")
	check(await _scenario(1.0, 1000.0, 100.0, false) == baseline, "Extreme backlog must match every baseline tick")
	var crowded: Array = await _scenario(0.5, 1.0, 1.0, false, true, 60)
	scene.targeting_index.brute_force = true
	scene.resource_index.brute_force = true
	scene.combat_system.spatial_queries_enabled = false
	check(await _scenario(0.5, 1.0, 1.0, false, true, 60) == crowded, "Crowded spatial combat must match brute force, including spore splits")
	scene.targeting_index.brute_force = false
	scene.resource_index.brute_force = false
	scene.combat_system.spatial_queries_enabled = true
	var defeat_baseline: Array = await _scenario(1.0 / 60.0, 1.0, 1.0, false, false)
	check(await _scenario(0.5, 100.0, 20.0, false, false) == defeat_baseline, "Defeat must occur on the same tick at high speed")
	print("Simulation regression complete: %d failures" % failures)
	paused = false
	Engine.time_scale = 1.0
	var audio = root.get_node("AudioManager")
	if audio._music_tween and audio._music_tween.is_valid():
		audio._music_tween.kill()
	for player in audio._music_players + audio._sfx_pool + audio._ui_pool + audio._phase_players.values():
		player.stop()
		player.stream = null
	audio._cue_player.stop()
	audio._cue_player.stream = null
	audio._music_cache.clear()
	audio._sfx_cache.clear()
	scene.queue_free()
	await process_frame
	quit(1 if failures else 0)
