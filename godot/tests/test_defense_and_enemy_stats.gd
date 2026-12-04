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
	var attributes = load("res://assets/scripts/defense_attributes.gd")
	var bounds: Dictionary = attributes.get_display_stat_bounds()
	var builds := 0
	var reached: Dictionary = {}
	for base in range(5):
		for first in range(-1, 5):
			for second in range(-1, 5):
				if first == -1 and second != -1:
					continue
				var build = attributes.create_default(base)
				if first >= 0:
					build.merge_donor(attributes.create_default(first))
				if second >= 0:
					build.merge_donor(attributes.create_default(second))
				builds += 1
				var stats: Dictionary = build.get_display_stats()
				check(stats["DAMAGE"] == build.damage and stats["DAMAGE"] == build.create_projectile_payload().direct_damage, "Displayed damage must equal actual final hit damage")
				for key in stats:
					check(stats[key] >= bounds[key].min and stats[key] <= bounds[key].max, "Every legal build must fit shared stat bounds")
					if is_equal_approx(stats[key], bounds[key].max):
						reached[key] = true
	check(builds == 155 and reached.size() == bounds.size(), "Bounds must cover all 155 builds and be attainable")
	for wave in range(1, 31):
		for count in range(1, 13):
			var dag := HexDAG.new()
			for index in range(count):
				var coord := Vector2i(index + 1, 0)
				dag.spawners.append(coord)
				dag.dist_from_core[coord] = 1 if index == 0 else index * 20
				dag.spawner_types[coord] = index % 5
			var rng := RandomNumberGenerator.new()
			rng.seed = 17
			var plan := WaveManager.new(dag)
			plan.prepare_wave(wave, rng)
			var levels := 0
			for event in plan.scheduled_spawns:
				levels += event.level
				check(plan.get_core_damage(event.slime_type, event.level) == 10 * event.level, "All types must deal ten core damage per level")
			var threat := maxi(ceili(2.5 * count), roundi(3.0 * pow(wave, 1.6)))
			check(GameBalance.get_core_max_hp(wave) == 25 * wave and levels == threat, "Wave generation must conserve the exact requested threat formula")
			check(plan.get_scheduled_core_damage() == 10 * threat and 10 * threat > GameBalance.get_core_max_hp(wave), "Breach damage must be a direct threat function without a multiplier")
	var hud = scene.hud
	hud._start_new_run_confirmed()
	scene._on_new_run_requested("Defense and enemy stats regression", "17")
	var rid: String = scene.active_run_id
	var map_state: int = scene.map_rng.state
	var combat_state: int = scene.combat_rng.state
	var wave_state: int = scene.wave_rng.state
	var sp: Vector2i = scene.dag.spawners[0]
	scene._on_hex_clicked(sp)
	check(hud._enemy_stats_container.visible and hud._enemy_stat_rows.size() == 3, "Spawner must display enemy stat bars")
	var profile: Dictionary = hud._enemy_profiles[sp]
	var preview_rng := RandomNumberGenerator.new()
	preview_rng.seed = RunRng.hash_seed(scene.run_seed, "wave", 1)
	var preview_plan := WaveManager.new(scene.dag)
	preview_plan.prepare_wave(1, preview_rng)
	var total_potential := 0
	for coord in hud._enemy_profiles:
		var expected := 0
		for event in preview_plan.scheduled_spawns:
			if event.spawner_coord == coord:
				expected += preview_plan.get_core_damage(event.slime_type, event.level)
		check(hud._enemy_profiles[coord].potential_core_damage == expected, "Spawner potential must sum its exact scheduled breach damage")
		total_potential += expected
	check(total_potential == preview_plan.get_scheduled_core_damage(), "Spawner totals must conserve wave breach damage")
	check(hud._enemy_potential_damage_label.text == "POTENTIAL CORE DAMAGE: %d" % profile.potential_core_damage, "Spawner must display its potential core damage")
	check(profile["CORE DAMAGE"] == 10 * profile.max_level and hud._enemy_stat_rows[0].current_value == profile["MAX HP"], "Enemy bars must use planned levels and actual enemy stats")
	check(map_state == scene.map_rng.state and combat_state == scene.combat_rng.state and wave_state == scene.wave_rng.state, "Spawner previews must not consume gameplay RNG")
	scene._on_hex_clicked(scene.dag.core)
	check(not hud._enemy_stats_container.visible, "Enemy bars must hide when leaving a spawner")
	var first = attributes.create_default(0)
	first.merge_donor(attributes.create_default(0))
	var second = attributes.create_default(1)
	second.merge_donor(attributes.create_default(0))
	check(first.get_display_stats()["BURSTS"] == 2 and second.get_display_stats()["BURSTS"] == 2, "Bursts must show shots per burst")
	check(first.damage * first.burst_count == 104 and second.damage * second.burst_count == 334, "Existing merge burst damage must be preserved")
	check(not first.get_display_stats().has("DIRECT DPS") and first.get_display_stats().has("FIRE RATE"), "Context stats must use the compact labels")
	# Validate split behavior through real death signals.
	for level in [1, 2, 5]:
		scene._clear_active_enemy_entities()
		var parent = scene._spawn_enemy_instance("slime_spore", sp, scene.dag.core, level, 500, true)
		parent.invulnerability_timer = 0.0
		parent.take_damage(100000)
		var children: Array = []
		for enemy in scene.active_enemies:
			if is_instance_valid(enemy) and not enemy.is_queued_for_deletion() and enemy.health > 0:
				children.append(enemy)
		check(children.size() == (0 if level == 1 else 2), "Only level-two-or-higher spores must split into two children")
		var child_damage := 0
		for child in children:
			check(child.level == 1 and child.max_health == 45, "Split children must be normal level-one spores")
			child_damage += GameBalance.get_enemy_core_damage(child.slime_type, child.level)
		check(child_damage <= level * 10, "Splitting must not increase potential core damage")
		await settle()
	var ground := Vector2i.ZERO
	for coord in scene.dag.nodes:
		if scene.dag.nodes[coord].type == HexDAG.NodeType.FOUNDATION:
			ground = coord
			break
	scene._on_hex_clicked(ground)
	scene._on_confirm_action_requested()
	hud._set_context_visible(true, true)
	await settle()
	check(hud._stat_bar_rows.size() == 9 and hud.context_rail.get_global_rect().position.y >= 0 and hud.context_rail.get_global_rect().end.y <= hud.get_viewport().get_visible_rect().size.y and hud.context_rail.size.y <= 720, "Expanded defense bars must remain inside the viewport: %s viewport=%s" % [hud.context_rail.get_global_rect(), hud.get_viewport().get_visible_rect().size])
	SaveManager.delete_run(rid)
	scene.queue_free()
	await settle()
	print("Defense bounds, enemy stats and formula checks complete: %d failures" % failures)
	quit(1 if failures else 0)
