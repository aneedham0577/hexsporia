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

func _on_player_finished(player_idx: int) -> void:
	# Only restart if this player is currently the active music channel and looping is desired
	if player_idx == _active_player_idx and _is_looping_music:
		var p = _music_players[player_idx]
		if p.stream != null:
			p.play()

func _preload_audio() -> void:
	for key in SFX_FILES:
		var path: String = SFX_DIR + SFX_FILES[key]
		if ResourceLoader.exists(path):
			_sfx_cache[key] = load(path)

	var bgm_tracks := ["bgm_build_phase.wav", "bgm_wave_combat.wav", "bgm_defeat.wav"]
	for track in bgm_tracks:
		var path: String = MUSIC_DIR + track
		if ResourceLoader.exists(path):
			_music_cache[track] = load(path)

func play_sfx(key: String, pitch_variance: float = 0.08, volume_db: float = 0.0) -> void:
	if not _sfx_cache.has(key):
		var path: String = SFX_DIR + SFX_FILES.get(key, "")
		if ResourceLoader.exists(path):
			_sfx_cache[key] = load(path)
		else:
			return # Audio not generated yet

	var stream: AudioStream = _sfx_cache[key]
	var player: AudioStreamPlayer = _sfx_pool[_pool_index]
	_pool_index = (_pool_index + 1) % POOL_SIZE

	# Route UI clicks to dry UI bus, game actions to reverbed SFX bus
	player.bus = &"UI" if key in UI_SOUNDS else &"SFX"
	player.stream = stream
	player.volume_db = volume_db
	player.pitch_scale = randf_range(1.0 - pitch_variance, 1.0 + pitch_variance)
	player.play()

func play_music(track_name: String, loop: bool = true, fade_time: float = 0.8) -> void:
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
	# Fade in incoming track
	_music_tween.tween_property(incoming_player, "volume_db", 0.0, fade_time)
	# Fade out outgoing track if it was playing
	if outgoing_player.playing:
		_music_tween.tween_property(outgoing_player, "volume_db", -80.0, fade_time)
		_music_tween.chain().tween_callback(outgoing_player.stop)

func play_defeat() -> void:
	_is_looping_music = false
	for p in _music_players:
		p.stop()
	play_music("bgm_defeat.wav", false, 0.2)
