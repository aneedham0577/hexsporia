extends SceneTree
## Run: Godot --headless --path godot --script res://tests/test_audio_game.gd

func _initialize() -> void:
	call_deferred("_run")

func _run() -> void:
	var scene = load("res://assets/scenes/main.tscn").instantiate()
	root.add_child(scene)
	current_scene = scene
	await create_timer(0.2).timeout
	var audio = root.get_node("AudioManager")
	assert(audio._current_phase == "build")
	assert(audio._current_music_track == "bgm_build_phase.ogg")
	var movement_toggle: CheckButton = scene.hud.get_node("PauseMenuOverlay/Center/Panel/VBox/Tabs/Audio/MovementToggle")
	var original_movement: bool = audio.enemy_movement_enabled
	assert(movement_toggle.button_pressed == original_movement)
	movement_toggle.button_pressed = not original_movement
	assert(audio.enemy_movement_enabled == not original_movement, "Movement UI toggle is not connected")
	movement_toggle.button_pressed = original_movement
	scene._on_start_wave_requested()
	await create_timer(0.2).timeout
	assert(audio._current_phase == "combat")
	assert(audio._current_music_track == "bgm_wave_combat.ogg")
	var attributes = load("res://assets/scripts/defense_attributes.gd")
	for defense_type in range(5):
		var attr = attributes.create_default(defense_type)
		var origin = scene.camera.global_position
		scene.combat_system.on_defense_projectile_fired(origin, origin + Vector2(40, 0), defense_type, 10, null, scene.active_enemies, scene.active_resource_blobs, attr)
	await create_timer(0.3).timeout
	scene._on_wave_cleared()
	await create_timer(0.3).timeout
	assert(audio._current_phase == "build")
	assert(audio._current_music_track == "bgm_build_phase.ogg")
	assert(audio._cue_player.playing and audio._duck_db < -6.0)
	scene._on_game_over()
	assert(audio._current_phase == "defeat")
	assert(not audio._is_looping_music)
	print("PASS: real game startup, wave start, five weapon families, wave clear and defeat audio")
	scene.queue_free()
	if audio._music_tween and audio._music_tween.is_valid():
		audio._music_tween.kill()
	for player in audio._music_players + audio._sfx_pool + audio._ui_pool:
		player.stop()
		player.stream = null
	audio._cue_player.stop()
	audio._cue_player.stream = null
	audio._music_cache.clear()
	audio._sfx_cache.clear()
	attributes = null
	await create_timer(0.3).timeout
	call_deferred("quit")
