extends SceneTree
## Godot --headless --path godot --script res://tests/test_music_playlist.gd

func _initialize() -> void:
	call_deferred("_run")

func _run() -> void:
	await process_frame
	var audio = root.get_node("AudioManager")
	for phase in ["build", "combat"]:
		assert(audio.PHASE_TRACKS[phase].size() == 10)
		for track in audio.PHASE_TRACKS[phase]:
			var stream = load(audio.MUSIC_DIR + track)
			assert(stream is AudioStreamOggVorbis and not stream.loop)
			assert(stream.get_length() > 165.0 and stream.get_length() < 200.0)
		audio.start_phase_music(phase, 0.01)
		await audio._music_tween.finished
		var player: AudioStreamPlayer = audio._phase_players[phase]
		assert(player.playing and not player.stream_paused)
		var previous: String = player.get_meta("loaded_track")
		assert(audio._current_music_track == previous)
		# Seek through the actual end, exercising the finished signal and next pick.
		player.seek(player.stream.get_length() - 0.04)
		await create_timer(0.4).timeout
		assert(player.playing, "Playlist stopped after the song ended")
		assert(player.get_meta("loaded_track") != previous, "Immediate repeat")
		assert(audio._current_music_track == player.get_meta("loaded_track"))
		assert(not player.stream.loop)
		var selected = player.stream
		audio.start_phase_music(phase, 0.01)
		assert(player.stream == selected, "Repeated phase request restarted the song")
		previous = audio._pick_random_phase_track(phase)
		for i in range(100):
			var next: String = audio._pick_random_phase_track(phase)
			assert(next != previous and next in audio.PHASE_TRACKS[phase])
			previous = next
	var build: AudioStreamPlayer = audio._phase_players["build"]
	assert(build.stream_paused, "Inactive phase must pause after crossfade")
	var old_build = build.stream
	audio._on_phase_player_finished("build")
	assert(build.stream == old_build, "Inactive playlist advanced")
	audio.start_build_phase_music(0.01, 0.0, false)
	await audio._music_tween.finished
	assert(build.playing and not build.stream_paused)
	assert(audio._phase_players["combat"].stream_paused)
	for player in audio._phase_players.values():
		player.stop()
		player.stream = null
	audio._music_cache.clear()
	await create_timer(0.1).timeout
	print("PASS: 20 named tracks, no loops, real song-end rotation, no immediate repeats, phase transitions and inactive-phase guards")
	quit()
