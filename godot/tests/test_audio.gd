extends SceneTree
## Run: Godot --headless --path godot --script res://tests/test_audio.gd

func _initialize() -> void:
	call_deferred("_run")

func _run() -> void:
	await process_frame
	var audio = root.get_node("AudioManager")
	for key in ["turret_fire", "artillery_launch", "artillery_impact", "pylon_beam", "tesla_fire", "flak_fire", "flak_land", "flak_trigger", "bullet_hit", "mod_arc", "mod_pierce", "mod_explosive", "mod_corrosive"]:
		assert(audio._sfx_cache[key].size() == 4, "Missing alternatives: " + key)
	for key in audio.SFX_FILES:
		assert(audio._sfx_cache.has(key), "Missing SFX: " + key)
	# Optional movement is silent when disabled and has a shared two-voice budget.
	audio.set_enemy_movement_enabled(false, false)
	var last_move = audio._last_play_time.get("enemy_move_acid", -1.0)
	audio.play_enemy_movement("slime_acid", Vector2.ZERO)
	assert(audio._last_play_time.get("enemy_move_acid", -1.0) == last_move)
	audio.set_enemy_movement_enabled(true, false)
	for kind in ["slime_acid", "slime_magma", "slime_void"]:
		audio._last_movement_time = -1.0
		audio.play_enemy_movement(kind, Vector2.ZERO)
	var movement_voices: int = 0
	for player in audio._sfx_pool:
		if player.playing and player.get_meta("sound_group", "") == "Movement":
			movement_voices += 1
	assert(movement_voices == 2, "Movement group exceeded its voice budget")
	audio.set_enemy_movement_enabled(false, false)
	for player in audio._sfx_pool:
		assert(not player.playing, "Disabling movement should stop its active voices")
	# Fill the pool with background voices; core warnings must be able to replace one.
	for player in audio._sfx_pool:
		player.stream = audio._sfx_cache["artillery_impact"][0]
		player.set_meta("sound_key", "test_background")
		player.set_meta("sound_group", "Movement")
		player.set_meta("sound_priority", 0)
		player.play()
	audio.play_sfx("core_hit")
	assert(audio._last_play_time.has("core_hit"), "Important action was dropped behind background voices")
	for player in audio._sfx_pool:
		player.stop()
	var payload_script = load("res://assets/scripts/projectile_payload.gd")
	assert(payload_script.create_default(0).impact_sound == "bullet_hit")
	assert(payload_script.create_default(1).impact_sound == "artillery_impact")
	assert(payload_script.create_default(2).impact_sound.is_empty(), "Laser should not stack target-hit sounds")
	assert(payload_script.create_default(3).impact_sound.is_empty(), "Tesla should zap on firing only")
	assert(payload_script.create_default(4).impact_sound == "flak_land")
	var button := Button.new()
	root.add_child(button)
	button.pressed.emit()
	assert(audio._last_play_time.has("ui_click"), "UI button did not click")
	button.queue_free()
	for phase in ["build", "combat", "build"]:
		audio.start_phase_music(phase, 0.04, 0.0)
		await audio._music_tween.finished
		assert(audio._current_phase == phase)
		assert(audio._current_music_track == audio.PHASE_TRACKS[phase])
		var index: int = audio._active_player_idx
		var player: AudioStreamPlayer = audio._music_players[index]
		assert(player.playing and player.stream is AudioStreamOggVorbis)
		assert(player.stream.loop)
		assert(absf(AudioServer.get_bus_volume_db(AudioServer.get_bus_index("MusicPlayback")) + 6.0) < 0.01, "Music/SFX balance offset missing")
		var expected_length: float = 184.615385 if phase == "build" else 137.142857
		assert(absf(player.stream.get_length() - expected_length) < 0.01, "Wrong soundtrack version")
		assert(absf(player.stream.loop_offset - float(audio.PHASE_LOOP_OFFSETS[phase])) < 0.001)
		assert(not audio._music_players[1 - index].playing, "Outgoing music did not stop")
		# Cross the real native loop boundary and verify the configured restart.
		player.seek(player.stream.get_length() - 0.08)
		await create_timer(0.3).timeout
		assert(player.playing, "Music stopped at loop boundary")
		var position: float = player.get_playback_position()
		assert(position >= player.stream.loop_offset - 0.02 and position < player.stream.loop_offset + 1.0, "Loop returned to the wrong point")
		audio.start_phase_music(phase, 0.04, 0.0)
		assert(audio._active_player_idx == index, "Repeated phase request restarted music")
	# Preserve the existing fade-out, breather pause, then fade-in behavior.
	audio.start_phase_music("combat", 0.04, 0.08)
	var incoming: AudioStreamPlayer = audio._music_players[audio._active_player_idx]
	var outgoing: AudioStreamPlayer = audio._music_players[1 - audio._active_player_idx]
	assert(not incoming.playing, "Incoming music skipped the phase breather")
	var transition_started: int = Time.get_ticks_msec()
	await audio._music_tween.finished
	assert(Time.get_ticks_msec() - transition_started >= 120, "Phase transition skipped its pause")
	assert(incoming.playing and not outgoing.playing, "Incoming phase did not start")
	# Force enough requests to exercise the voice cap rather than retrigger timing.
	var previous: int = -1
	for i in range(20):
		audio._last_play_time["turret_fire"] = -1.0
		audio.play_sfx("turret_fire")
		if i < 4:
			assert(int(audio._last_variant["turret_fire"]) != previous)
			previous = int(audio._last_variant["turret_fire"])
	var active: int = 0
	for player in audio._sfx_pool:
		if player.playing and player.get_meta("sound_key", "") == "turret_fire":
			active += 1
	assert(active == 4, "Turret concurrency cap failed")
	audio.play_sfx("wave_clear")
	for key in audio.SFX_FILES:
		if key not in audio.CUE_SOUNDS:
			audio.play_sfx(key)
	assert(audio._cue_player.playing, "Combat interrupted wave cue")
	assert(audio._cue_player.pitch_scale == 1.0)
	await create_timer(0.3).timeout
	print("Cue duck level: ", audio._duck_db)
	assert(audio._duck_db < -6.0, "Music did not duck")
	audio.play_defeat()
	assert(audio._current_music_track == "bgm_defeat.wav")
	assert(not audio._cue_player.playing)
	assert(audio._duck_db == 0.0)
	assert(not audio._is_looping_music)
	for player in audio._music_players:
		player.stop()
	if audio._music_tween and audio._music_tween.is_valid():
		audio._music_tween.kill()
	audio._music_cache.clear()
	audio._sfx_cache.clear()
	for player in audio._sfx_pool:
		player.stop()
		player.stream = null
	for player in audio._ui_pool:
		player.stop()
		player.stream = null
	for player in audio._music_players:
		player.stream = null
	audio._cue_player.stream = null
	# Allow the audio thread to release stopped stream playbacks before shutdown.
	await create_timer(0.2).timeout
	print("PASS: all SFX, build/combat transitions, native loop boundaries, voice limits, protected cues, ducking and defeat")
	quit()
