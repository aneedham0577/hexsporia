extends Node
class_name AudioManagerClass

## AudioManager for Hexsporia
## Handles polyphonic SFX pooling, micro-pitch variance (anti-machine-gunning),
## and seamless BGM transitions using Godot's AudioBusLayout.

const SFX_DIR := "res://assets/audio/sfx/"
const MUSIC_DIR := "res://assets/audio/music/"

const SFX_FILES := {
	"turret_fire": "sfx_turret_fire.wav",
	"artillery_launch": "sfx_artillery_launch.wav",
	"artillery_impact": "sfx_artillery_impact.wav",
	"pylon_beam": "sfx_pylon_beam.wav",
	"slime_pop_acid": "sfx_slime_pop_acid.wav",
	"slime_pop_magma": "sfx_slime_pop_magma.wav",
	"slime_pop_void": "sfx_slime_pop_void.wav",
	"core_hit": "sfx_core_hit.wav",
	"defense_place": "sfx_defense_place.wav",
	"defense_sell": "sfx_defense_sell.wav",
	"wave_start": "sfx_wave_start.wav",
	"wave_clear": "sfx_wave_clear.wav",
	"error_deny": "sfx_error_deny.wav",
}

const UI_SOUNDS := ["defense_place", "defense_sell", "error_deny"]

var _sfx_cache: Dictionary = {}
var _music_cache: Dictionary = {}
var _sfx_pool: Array[AudioStreamPlayer] = []
var _pool_index: int = 0
const POOL_SIZE: int = 12

var _music_players: Array[AudioStreamPlayer] = []
var _active_player_idx: int = 0
var _current_music_track: String = ""
var _is_looping_music: bool = true
var _music_tween: Tween = null
var _current_loop_track: String = ""
var _current_phase: String = "" # "build", "combat", "defeat", or ""
var _current_variation: int = 1

func _ready() -> void:
	# Initialize two BGM players for smooth crossfades on Music bus
	for i in range(2):
		var p := AudioStreamPlayer.new()
		p.bus = &"Music"
		p.volume_db = -80.0
		add_child(p)
		_music_players.append(p)

	_music_players[0].finished.connect(func(): _on_player_finished(0))
	_music_players[1].finished.connect(func(): _on_player_finished(1))

	# Initialize polyphonic SFX pool
	for i in range(POOL_SIZE):
		var player := AudioStreamPlayer.new()
		player.bus = &"SFX"
		add_child(player)
		_sfx_pool.append(player)

	_preload_audio()

const INTRO_LOOP_CROSSFADE_SEC: float = 2.0
var _is_transitioning_to_loop: bool = false

func _process(_delta: float) -> void:
	# If an intro track is currently playing and waiting to transition to its loop version:
	if _current_loop_track != "" and not _is_transitioning_to_loop:
		var active_player = _music_players[_active_player_idx]
		if active_player.playing and active_player.stream != null:
			var stream_len = active_player.stream.get_length()
			var playback_pos = active_player.get_playback_position()
			# Trigger the crossfade into the loop track 2.0s before the intro file ends,
			# perfectly overlapping the intro's tail with the loop's crossfaded head!
			if playback_pos >= (stream_len - INTRO_LOOP_CROSSFADE_SEC):
				_is_transitioning_to_loop = true
				var next_track = _current_loop_track
				_current_loop_track = ""
				play_music(next_track, true, INTRO_LOOP_CROSSFADE_SEC)

func _on_player_finished(player_idx: int) -> void:
	if player_idx != _active_player_idx:
		return

	# Fallback if _process didn't catch the transition before the file ended
	if _current_loop_track != "":
		var next_track = _current_loop_track
		_current_loop_track = ""
		play_music(next_track, true, 0.0)
	elif _is_looping_music:
		# Restart looping track
		var p = _music_players[player_idx]
		if p.stream != null:
			p.play()

func _preload_audio() -> void:
	for key in SFX_FILES:
		var path: String = SFX_DIR + SFX_FILES[key]
		if ResourceLoader.exists(path):
			_sfx_cache[key] = load(path)

	var bgm_tracks := [
		"bgm_defeat.wav",
		"bgm_build_phase_intro_v1.wav", "bgm_build_phase_loop_v1.wav",
		"bgm_build_phase_intro_v2.wav", "bgm_build_phase_loop_v2.wav",
		"bgm_build_phase_intro_v3.wav", "bgm_build_phase_loop_v3.wav",
		"bgm_wave_combat_intro_v1.wav", "bgm_wave_combat_loop_v1.wav",
		"bgm_wave_combat_intro_v2.wav", "bgm_wave_combat_loop_v2.wav",
		"bgm_wave_combat_intro_v3.wav", "bgm_wave_combat_loop_v3.wav",
		# Fallbacks if referenced
		"bgm_build_phase.wav", "bgm_wave_combat.wav"
	]
	for track in bgm_tracks:
		var path: String = MUSIC_DIR + track
		if ResourceLoader.exists(path):
			_music_cache[track] = load(path)

# Voice concurrency limiter to prevent acoustic clutter when hundreds of events trigger
const MAX_CONCURRENT_VOICES := {
	"slime_pop_acid": 3,
	"slime_pop_magma": 3,
	"slime_pop_void": 3,
	"turret_fire": 4,
	"pylon_beam": 3,
	"artillery_launch": 2,
	"artillery_impact": 3,
}
var _last_play_time: Dictionary = {}
const MIN_RETRIGGER_INTERVAL := 0.04 # 40ms minimum cooldown per specific sound key

var _camera_ref: Camera2D = null

func register_camera(cam: Camera2D) -> void:
	_camera_ref = cam

func play_sfx(key: String, pitch_variance: float = 0.08, volume_db: float = 0.0, world_pos: Vector2 = Vector2.INF) -> void:
	if not _sfx_cache.has(key):
		var path: String = SFX_DIR + SFX_FILES.get(key, "")
		if ResourceLoader.exists(path):
			_sfx_cache[key] = load(path)
		else:
			return # Audio not generated yet

	var now: float = Time.get_ticks_msec() / 1000.0

	# 1. Spatial & Viewport Frustum Culling
	# If a world position is provided and we have an active camera:
	var zoom_vol_mod: float = 0.0
	if world_pos != Vector2.INF and is_instance_valid(_camera_ref):
		var vp: Viewport = _camera_ref.get_viewport()
		if vp != null:
			var vp_size: Vector2 = vp.get_visible_rect().size
			var cam_zoom: Vector2 = _camera_ref.zoom
			var half_size: Vector2 = (vp_size * 0.5) / cam_zoom
			var cam_pos: Vector2 = _camera_ref.global_position

			# Generous 12% margin around viewport edges so sounds don't pop abruptly at screen boundaries
			var margin: Vector2 = half_size * 0.12
			var visible_rect := Rect2(cam_pos - half_size - margin, (half_size + margin) * 2.0)

			# Drop sound completely if out of screen frame
			if not visible_rect.has_point(world_pos):
				return

			# Scale volume dynamically with zoom level:
			# At close zoom (>= 2.0x): full volume (0 dB)
			# At far zoom (e.g. 0.2x): attenuated smoothly down to -14 dB
			# Clamped so it doesn't become totally inaudible or deafening
			var current_zoom: float = cam_zoom.x
			if current_zoom < 2.0:
				var t: float = clampf((2.0 - current_zoom) / 1.8, 0.0, 1.0)
				zoom_vol_mod = -14.0 * t

	# 2. Voice Rate-Limiting & Anti-Spam (prevents cacophony when 100+ enemies pop at once)
	var last_time: float = _last_play_time.get(key, -1.0)
	if now - last_time < MIN_RETRIGGER_INTERVAL:
		return
	_last_play_time[key] = now

	var stream: AudioStream = _sfx_cache[key]
	var player: AudioStreamPlayer = _sfx_pool[_pool_index]
	_pool_index = (_pool_index + 1) % POOL_SIZE

	# Route UI clicks to dry UI bus, game actions to reverbed SFX bus
	player.bus = &"UI" if key in UI_SOUNDS else &"SFX"
	player.stream = stream
	player.volume_db = volume_db + zoom_vol_mod
	player.pitch_scale = randf_range(1.0 - pitch_variance, 1.0 + pitch_variance)
	player.play()

func start_build_phase_music(fade_time: float = 2.0) -> void:
	start_phase_music("build", fade_time)

func start_combat_phase_music(fade_time: float = 2.0) -> void:
	start_phase_music("combat", fade_time)

func start_phase_music(phase_name: String, fade_time: float = 2.0) -> void:
	# Avoid restarting if already in this phase and playing
	if _current_phase == phase_name and (_music_players[0].playing or _music_players[1].playing):
		return

	_current_phase = phase_name

	# Pick a random variation (1, 2, or 3). If same phase restarted, try to pick another
	var variation = randi_range(1, 3)
	if variation == _current_variation:
		variation = ((variation % 3) + 1)
	_current_variation = variation

	var prefix = "bgm_build_phase" if phase_name == "build" else "bgm_wave_combat"
	var intro_track = "%s_intro_v%d.wav" % [prefix, variation]
	var loop_track = "%s_loop_v%d.wav" % [prefix, variation]

	# Fallbacks if specific variation files are not found
	if not ResourceLoader.exists(MUSIC_DIR + intro_track):
		intro_track = "%s_intro.wav" % prefix
	if not ResourceLoader.exists(MUSIC_DIR + loop_track):
		loop_track = "%s_loop.wav" % prefix
	if not ResourceLoader.exists(MUSIC_DIR + loop_track):
		loop_track = "%s.wav" % prefix

	# Set the designated loop track to play once the intro finishes
	_current_loop_track = loop_track
	_is_transitioning_to_loop = false

	# Play the intro once (loop = false). When it reaches its crossfade window, _process will crossfade into _current_loop_track
	play_music(intro_track, false, fade_time)

func play_music(track_name: String, loop: bool = true, fade_time: float = 2.0) -> void:
	if _current_music_track == track_name and _music_players[_active_player_idx].playing:
		return

	var path: String = MUSIC_DIR + track_name
	if not _music_cache.has(track_name):
		if ResourceLoader.exists(path):
			_music_cache[track_name] = load(path)
		else:
			return # Track not generated yet

	var stream: AudioStream = _music_cache[track_name]
	_current_music_track = track_name
	_is_looping_music = loop

	# Configure AudioStreamWAV properly: do NOT set LOOP_FORWARD when we handle looping via finished callback
	# This avoids Godot's zero-length loop rapid-fire finished recursion
	if stream is AudioStreamWAV:
		stream.loop_mode = AudioStreamWAV.LOOP_DISABLED

	var incoming_idx = 1 - _active_player_idx
	var outgoing_player = _music_players[_active_player_idx]
	var incoming_player = _music_players[incoming_idx]
	_active_player_idx = incoming_idx

	incoming_player.stream = stream
	incoming_player.volume_db = -80.0
	incoming_player.play()

	if _music_tween and _music_tween.is_valid():
		_music_tween.kill()

	_music_tween = create_tween().set_parallel(true)
	# Fade in incoming track with smooth ease
	_music_tween.tween_property(incoming_player, "volume_db", 0.0, fade_time).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_OUT)
	# Fade out outgoing track if it was playing
	if outgoing_player.playing:
		_music_tween.tween_property(outgoing_player, "volume_db", -80.0, fade_time).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_IN)
		_music_tween.chain().tween_callback(outgoing_player.stop)

func play_defeat() -> void:
	_current_phase = "defeat"
	_current_loop_track = ""
	_is_looping_music = false
	for p in _music_players:
		p.stop()
	play_music("bgm_defeat.wav", false, 0.2)
