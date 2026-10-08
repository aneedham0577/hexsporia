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

var _music_player: AudioStreamPlayer
var _current_music_track: String = ""
var _is_looping_music: bool = true

func _ready() -> void:
	# Initialize BGM player on Music bus
	_music_player = AudioStreamPlayer.new()
	_music_player.bus = &"Music"
	_music_player.finished.connect(_on_music_finished)
	add_child(_music_player)

	# Initialize polyphonic SFX pool
	for i in range(POOL_SIZE):
		var player := AudioStreamPlayer.new()
		player.bus = &"SFX"
		add_child(player)
		_sfx_pool.append(player)

	_preload_audio()

func _on_music_finished() -> void:
	if _is_looping_music and _music_player.stream != null:
		_music_player.play()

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

func play_music(track_name: String, loop: bool = true) -> void:
	if _current_music_track == track_name and _music_player.playing:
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

	if stream is AudioStreamWAV:
		stream.loop_mode = AudioStreamWAV.LOOP_FORWARD if loop else AudioStreamWAV.LOOP_DISABLED

	_music_player.stream = stream
	_music_player.play()

func play_defeat() -> void:
	_music_player.stop()
	play_music("bgm_defeat.wav", false)
