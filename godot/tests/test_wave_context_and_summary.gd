extends SceneTree
var failures := 0
func check(ok: bool, message: String) -> void:
	if not ok:
		failures += 1
		push_error(message)
func _initialize() -> void:
	call_deferred("run_checks")
func settle() -> void:
	for index in range(3):
		await process_frame
func run_checks() -> void:
	var scene = load("res://assets/scenes/main.tscn").instantiate()
	root.add_child(scene)
	scene.set_process(false)
	await settle()
	var hud = scene.hud
	hud._start_new_run_confirmed()
	scene._on_new_run_requested("Wave context and summary", "17")
	var rid: String = scene.active_run_id
	hud.toggle_pause()
	await settle()
	check(not hud._view_summary_button.visible, "View Summary must be hidden in living runs")
	hud.toggle_pause()
	await settle()
	var sp: Vector2i = scene.dag.spawners[0]
	scene._on_hex_clicked(sp)
	scene._on_start_wave_requested()
	check(hud._resource_yield_label.text.contains("THIS WAVE"), "Context must refresh on wave start")
	var total: int = hud._wave_resource_total
	check(total > 40 and hud._wave_resource_remaining == total, "Wave must start with its full resource total remaining")
	var target: ResourceBlob
	for blob in scene.active_resource_blobs:
		if blob.coord == sp:
			target = blob
	check(is_instance_valid(target), "Selected spawner must have a biomass deposit")
	if target:
		target.take_damage(int(target.max_health / 2.0))
		check(hud._wave_resource_remaining == total - target.harvested_amount, "Incremental harvest must reduce wave resources")
		check(hud._resource_yield_label.text.contains("%d / %d BIOMASS" % [target.biomass_yield - target.harvested_amount, target.biomass_yield]), "Context must show remaining and total for the selected tile")
		target.take_damage(target.max_health)
		check(hud._resource_yield_label.text.contains("0 / %d BIOMASS" % target.biomass_yield), "Fully harvested tile must show zero remaining")
	check(hud.biomass_label.text.contains("WAVE BIOMASS:"), "Top HUD must show wave resources")
	scene._clear_active_enemy_entities()
	scene._on_wave_cleared()
	check(not hud.biomass_label.text.contains("WAVE BIOMASS:"), "Wave resource count must disappear between waves")
	var node = scene.dag.get_node(sp)
	check(hud.inspected_defense_coord == sp and hud._inspected_tile_type == node.type, "Wave end must inspect the selected tile's current type")
	if node.type == HexDAG.NodeType.ROUTE:
		check(hud.inspector_title.text == "ROUTE" and not hud._resource_yield_label.visible, "Old spawner must show route details and hide obsolete yield")
	for grid in hud._statistics_labels:
		check(grid.get_theme_constant("v_separation") == hud.defeat_stats_label.get_theme_constant("table_v_separation"), "Stats and summary must use the same row spacing")
		check(grid.custom_minimum_size.y == 0, "Stats rows must not stretch to fill a forced table height")
	scene._on_game_over(false, false)
	var summary: String = hud.defeat_stats_label.text
	hud.btn_restart_run.pressed.emit()
	hud.toggle_pause()
	await settle()
	check(hud._view_summary_button.visible and hud._view_summary_button.get_parent() == hud._general_content, "Defeated run General must offer View Summary")
	var before := MetaProgression.load_meta()
	hud._view_summary_button.pressed.emit()
	check(hud.defeat_overlay.visible and not hud.pause_menu_overlay.visible, "View Summary must switch from options to summary")
	check(hud.defeat_stats_label.text == summary and MetaProgression.load_meta() == before, "Reopening summary must preserve stats and not award progression")
	check(paused, "Reopened summary must keep gameplay paused")
	hud.btn_restart_run.pressed.emit()
	check(not paused and scene.is_game_over, "View Board must still return to defeated board inspection")
	SaveManager.delete_run(rid)
	scene.queue_free()
	await settle()
	print("Wave context and summary checks complete: %d failures" % failures)
	quit(1 if failures else 0)
