extends SceneTree
## Godot --headless --path godot --script res://tests/test_sfx_interactions.gd

func _initialize() -> void:
	call_deferred("_run")

func _reset_audio(audio: Node) -> void:
	for player in audio._sfx_pool + audio._ui_pool:
		player.stop()
	audio._last_play_time.clear()
	audio._last_ui_feedback = -1.0
	audio._pending_ui_feedback.clear()
	audio._action_feedback_frame = -1

func _run() -> void:
	await process_frame
	var audio = root.get_node("AudioManager")
	for key in audio.SFX_FILES:
		assert(audio._sfx_cache.has(key), "Missing registered SFX: " + key)
		_reset_audio(audio)
		audio.play_sfx(key, 0.0)
		await process_frame
		if key not in audio.CUE_SOUNDS:
			assert(audio._last_play_time.has(key), "Event failed to play: " + key)
			var pool: Array = audio._ui_pool if key in audio.UI_SOUNDS else audio._sfx_pool
			var routed := false
			for player in pool:
				if player.playing and player.get_meta("sound_key", "") == key:
					routed = true
			assert(routed, "Incorrect playback pool: " + key)
	_reset_audio(audio)
	var button := Button.new()
	root.add_child(button)
	button.pressed.emit()
	await process_frame
	assert(audio._last_play_time.has("ui_select"), "Unmanaged button lacks feedback")
	_reset_audio(audio)
	button.set_meta("sfx_wired", true)
	button.pressed.emit()
	await process_frame
	assert(not audio._last_play_time.has("ui_select"), "Generic handler duplicated explicit feedback")
	button.queue_free()

	# A semantic action must win regardless of which signal handler ran first.
	for action in ["defense_place", "defense_merge", "defense_max_tier", "defense_sell", "error_deny", "ui_back", "tutorial_complete", "wave_start"]:
		for generic_first in [true, false]:
			_reset_audio(audio)
			if generic_first:
				audio.play_sfx("ui_nav")
				audio.play_sfx("ui_select")
				audio.play_sfx("ui_confirm")
			audio.play_sfx(action, 0.0)
			if not generic_first:
				audio.play_sfx("ui_confirm")
				audio.play_sfx("ui_select")
				audio.play_sfx("ui_nav")
			await process_frame
			for generic in audio.GENERIC_UI_FEEDBACK:
				assert(not audio._last_play_time.has(generic), "Generic UI sound stacked over " + action)
			if action not in audio.CUE_SOUNDS:
				assert(audio._last_play_time.has(action), "Generic feedback suppressed " + action)
	_reset_audio(audio)
	audio.play_sfx("ui_select")
	audio.play_sfx("ui_confirm")
	await process_frame
	assert(audio._last_play_time.has("ui_confirm"), "Standalone confirmation was lost")
	assert(not audio._last_play_time.has("ui_select"), "Select stacked with confirm")

	var game = load("res://assets/scenes/main.tscn").instantiate()
	root.add_child(game)
	current_scene = game
	await process_frame
	game.is_game_active = true
	game.is_wave_active = true
	game.core_max_health = 100
	game.core_health = 26
	var enemy = load("res://assets/scripts/enemy.gd").new()
	enemy.slime_type = "slime_acid"
	enemy.level = 1
	_reset_audio(audio)
	game._on_enemy_reached_core(enemy)
	assert(game._core_warning_played, "Low core threshold did not latch")
	assert(audio._last_play_time.has("core_warning"), "Missing low core warning")
	audio._last_play_time.erase("core_warning")
	game._on_enemy_reached_core(enemy)
	assert(not audio._last_play_time.has("core_warning"), "Core warning repeated within a wave")
	enemy.free()

	for pair in [["slime_crystal", "enemy_pop_crystal"], ["slime_spore", "enemy_pop_spore"]]:
		_reset_audio(audio)
		var slime = game._spawn_enemy_instance(pair[0], game.dag.core, game.dag.core, 1)
		game.combat_system.spawn_enemy_death_fx(slime)
		assert(audio._last_play_time.has(pair[1]), "Wrong death sound: " + pair[0])
	_reset_audio(audio)
	var parent = game._spawn_enemy_instance("slime_spore", game.dag.core, game.dag.core, 2)
	game._on_enemy_died(parent)
	assert(audio._last_play_time.has("fission_split"), "Missing split cue")
	assert(not audio._last_play_time.has("enemy_pop_spore"), "Split duplicated normal death cue")

	_reset_audio(audio)
	game.is_wave_active = false
	game._spawn_defense_instance(game.dag.core, 0)
	game._merge_defense_instance(game.dag.core, 0)
	assert(audio._last_play_time.has("defense_merge"))
	_reset_audio(audio)
	game._merge_defense_instance(game.dag.core, 0)
	assert(audio._last_play_time.has("defense_max_tier"), "Tier 3 did not use capstone cue")
	# Exercise the real HUD button and the shared keyboard/controller action handler.
	paused = false
	var foundation = null
	for coord in game.dag.nodes:
		if game.dag.nodes[coord].type == game.dag.NodeType.FOUNDATION:
			foundation = coord
			break
	assert(foundation != null, "Test board needs a foundation")
	game.build_controller.select_tile(foundation)
	game.biomass = 10000
	for from_button in [false, true]:
		_reset_audio(audio)
		var previous_biomass: int = game.biomass
		if from_button:
			game.hud.btn_add_biomass.pressed.emit()
		else:
			var key := InputEventKey.new()
			key.keycode = KEY_F1
			key.pressed = true
			game._unhandled_input(key)
		await process_frame
		assert(game.biomass == previous_biomass + 10000, "Debug biomass grant failed")
		assert(audio._last_play_time.has("resource_harvest"), "Debug grant lacks biomass cue")
		assert(not audio._last_play_time.has("defense_place"), "Debug grant played placement cue")
		assert(not audio._last_play_time.has("ui_select"), "Debug button stacked generic feedback")
	for expected in ["defense_place", "defense_merge", "defense_max_tier"]:
		_reset_audio(audio)
		if expected == "defense_merge":
			game._on_confirm_action_requested()
		else:
			game.hud.btn_confirm.pressed.emit()
		await process_frame
		assert(audio._last_play_time.has(expected), "Real confirm action lacks " + expected)
		for generic in audio.GENERIC_UI_FEEDBACK:
			assert(not audio._last_play_time.has(generic), "Real confirm stacked generic feedback")
	_reset_audio(audio)
	game.hud._close_tutorial(true)
	assert(audio._last_play_time.has("tutorial_complete"), "Missing tutorial completion cue")

	_reset_audio(audio)
	# Give the chain one living target and ensure only one chain event is played.
	for slime in game.active_enemies:
		if is_instance_valid(slime):
			slime.invulnerability_timer = 0.0
			slime.is_emerging = false
	var payload = load("res://assets/scripts/projectile_payload.gd").create_default(3)
	payload.chain_range_px = 10000.0
	game.combat_system._resolve_chain_lightning(Vector2.ZERO, 1, 3, payload, game.active_enemies)
	assert(audio._last_play_time.has("tesla_chain"), "Chain resolution lacks secondary snap")

	_reset_audio(audio)
	game.is_wave_active = true
	game._on_wave_cleared()
	# Paused scene test: timers intentionally follow gameplay pause state.
	paused = false
	await create_timer(0.8).timeout
	assert(audio._last_play_time.has("board_expand"), "Expanded board lacks reveal cue")
	assert(audio._cue_player.pitch_scale == 1.0)
	# Reset must finish even though the obsolete arcade-audio mode no longer exists.
	audio.set_bus_linear("UI", 0.25, false)
	game.hud.reset_all_data_requested.emit()
	assert(not game.is_game_active, "Reset did not return to the menu")
	assert(is_equal_approx(audio.get_bus_linear("UI"), 1.0), "Reset did not restore mixer defaults")
	assert(not FileAccess.file_exists("user://audio_settings.cfg"), "Reset stopped before removing settings")
	assert(not FileAccess.file_exists("user://meta_progression.json"), "Reset stopped before removing progression")
	game.queue_free()
	await process_frame
	_reset_audio(audio)
	if audio._music_tween and audio._music_tween.is_valid():
		audio._music_tween.kill()
	if audio._duck_tween and audio._duck_tween.is_valid():
		audio._duck_tween.kill()
	for player in audio._sfx_pool + audio._ui_pool + audio._music_players + audio._phase_players.values():
		player.stop()
		player.stream = null
	audio._cue_player.stop()
	audio._cue_player.stream = null
	audio._sfx_cache.clear()
	audio._music_cache.clear()
	payload = null
	await create_timer(0.2).timeout
	print("PASS: registered SFX playback/routing, button ownership, core warning latch, material deaths, split, tier 3, tutorial, Tesla chain and board expansion")
	quit()
