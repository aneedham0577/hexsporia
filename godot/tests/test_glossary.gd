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
	check(HexDAG.NodeType.CORE == 0 and HexDAG.NodeType.ROUTE == 1 and HexDAG.NodeType.SPAWNER == 2 and HexDAG.NodeType.FOUNDATION == 3 and HexDAG.NodeType.DEFENSE == 4, "Renamed tile enums must preserve save ordinals")
	var attributes = load("res://assets/scripts/defense_attributes.gd")
	var turret = attributes.create_default(0)
	var artillery = attributes.create_default(1)
	check(turret.hybrid_title == "TURRET" and artillery.hybrid_title == "ARTILLERY", "Chassis names must match picker names")
	var flak = attributes.create_default(4)
	check(flak.get_display_stats()["SPIKE DAMAGE"] == flak.create_projectile_payload().direct_damage, "Spike damage must describe the damage actually applied")
	var hud = scene.hud
	var stat_row = hud._stat_bar_rows[0]
	var font: Font = stat_row._resolve_font()
	for caption in hud.STAT_BAR_LABELS:
		check(font.get_string_size(caption, HORIZONTAL_ALIGNMENT_LEFT, -1, stat_row.FONT_SIZE).x <= stat_row.LABEL_W - 6, "Stat labels must fit the fixed column: " + caption)
	hud.update_biomass_status(123)
	check(hud.biomass_label.text.begins_with("BIOMASS: 123"), "Currency must be labeled BIOMASS")
	hud.update_core_status(25, 50, 3)
	check(hud.core_health_label.text.begins_with("CORE HP: 25 / 50"), "Core health must not be named after spores")
	hud.open_tile_inspector(scene.dag.core, scene.dag.nodes[scene.dag.core])
	check(hud.inspector_title.text == "CORE", "Core context must use its canonical name")
	var spore_coord: Vector2i = scene.dag.spawners[0]
	hud.open_tile_inspector(spore_coord, scene.dag.nodes[spore_coord], GameBalance.SpawnerType.FISSION)
	check(hud.inspector_title.text == "FISSION SPORE" and "ENEMY PROFILE" in hud.inspector_stats.text and "THREAT" not in hud.inspector_stats.text, "Spores must show Fission names without Threat labels")
	check("biomass deposit" in hud.inspector_notice.text, "Harvest instructions must use biomass deposit")
	check(GameBalance.SpawnerType.FISSION == 4 and GameBalance.SPAWNER_TYPE_NAMES[4] == "slime_spore", "Fission rename must preserve numeric families and saved enemy IDs")
	check("SPORES: 3" in hud.core_health_label.text, "The core HUD must count spores")

	for entry in root.get_node("InputRouter").REBINDABLE_ACTIONS:
		check(entry.label not in ["PREV TURRET", "NEXT TURRET"], "Generic defense selection must not name only Turret")
	# Persisted field names remain stable even though runtime fields have canonical names.
	hud._start_new_run_confirmed()
	scene._on_new_run_requested("Glossary compatibility", "123")
	var rid: String = scene.active_run_id
	var foundation := Vector2i.ZERO
	for coord in scene.dag.nodes:
		if scene.dag.nodes[coord].type == HexDAG.NodeType.FOUNDATION:
			foundation = coord
			break
	scene.biomass = 1000
	scene._on_hex_clicked(foundation)
	scene._on_confirm_action_requested()
	var defense = scene.active_defenses[0]
	defense.merge_with(attributes.create_default(1))
	check(defense.attributes.tier == 2 and defense.serialize()["merge_level"] == 2, "Tier rename must preserve the legacy defense save key")
	scene._on_save_and_quit_requested()
	hud._start_new_run_confirmed()
	scene._on_run_selected(rid)
	check(scene.active_defenses.size() == 1 and scene.active_defenses[0].attributes.tier == 2, "Existing merge-level saves must restore the correct tier")
	SaveManager.delete_run(rid)
	scene.queue_free()
	await process_frame
	print("Glossary checks: ", failures, " failures")
	quit(1 if failures else 0)
