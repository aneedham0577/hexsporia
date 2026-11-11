extends SceneTree
## Run: Godot --headless --path godot --script res://tests/test_audio.gd

func _initialize() -> void:
	call_deferred("_run")

func _run() -> void:
	await process_frame
	var audio = root.get_node("AudioManager")
	for key in ["turret_fire", "artillery_launch", "artillery_impact", "pylon_beam", "tesla_fire", "tesla_chain", "flak_fire", "flak_land", "flak_trigger", "bullet_hit", "pylon_hit", "mod_arc", "mod_pierce", "mod_explosive", "mod_corrosive"]:
		assert(audio._sfx_cache[key].size() == 4, "Missing alternatives: " + key)
	for key in audio.SFX_FILES:
		assert(audio._sfx_cache.has(key), "Missing SFX: " + key)
	for phase in ["build", "combat", "build"]:
		audio.start_phase_music(phase, 0.04)
		await create_timer(0.15).timeout
		assert(audio._current_phase == phase)
		assert(audio._current_music_track == audio.PHASE_TRACKS[phase])
		var index: int = audio._active_player_idx
		var player: AudioStreamPlayer = audio._music_players[index]
		assert(player.playing and player.stream is AudioStreamOggVorbis)
		assert(player.stream.loop)
		assert(absf(player.stream.loop_offset - float(audio.PHASE_LOOP_OFFSETS[phase])) < 0.001)
		assert(not audio._music_players[1 - index].playing, "Outgoing music did not stop")
		# Cross the real native loop boundary; it must skip the intro and stay alive.
		player.seek(player.stream.get_length() - 0.08)
		await create_timer(0.3).timeout
		assert(player.playing, "Music stopped at loop boundary")
		var position: float = player.get_playback_position()
		assert(position >= player.stream.loop_offset - 0.02 and position < player.stream.loop_offset + 1.0, "Loop returned to the intro or wrong point")
		audio.start_phase_music(phase, 0.04)
		assert(audio._active_player_idx == index, "Repeated phase request restarted music")
	var incoming: AudioStreamPlayer = audio._music_players[audio._active_player_idx]
	var outgoing: AudioStreamPlayer = audio._music_players[1 - audio._active_player_idx]
	outgoing.stream = incoming.stream
	outgoing.play()
	audio._crossfade_music(0.5, incoming, outgoing, 1.0)
	var power: float = pow(db_to_linear(incoming.volume_db), 2.0) + pow(db_to_linear(outgoing.volume_db), 2.0)
	assert(absf(power - 1.0) < 0.001, "Crossfade loses music power at midpoint")
	outgoing.stop()
	incoming.volume_db = 0.0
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
