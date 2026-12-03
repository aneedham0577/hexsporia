extends Node
class_name AudioManagerClass

## AudioManager for Hexsporia
## Handles polyphonic SFX pooling, micro-pitch variance (anti-machine-gunning),
## and seamless BGM transitions using Godot's AudioBusLayout.

const SFX_DIR := "res://assets/audio/sfx/"
const MUSIC_DIR := "res://assets/audio/music/"

var SFX_FILES: Dictionary = {}

const UI_SOUNDS := ["ui_select", "ui_confirm", "ui_back", "ui_nav", "tile_hover", "tile_select",
	"defense_place", "defense_merge", "defense_max_tier", "defense_sell", "error_deny", "tutorial_complete"]
const CUE_SOUNDS := ["wave_start", "wave_clear"]

var _sfx_cache: Dictionary = {}
var _sound_events: Dictionary = {}
var enemy_movement_enabled: bool = false
var _last_movement_time: float = -1.0
const MUSIC_MIX_DB: float = -9.0

const MIXER_BUSES := ["Master", "Music", "UI", "SFX", "Weapons", "Impacts", "Enemies", "Actions"]
const MIXER_DEFAULTS := {
	"Master": 0.0,
	"Music": 0.0,
	"UI": -2.0,
	"SFX": -3.0,
	"Weapons": -2.0,
	"Impacts": -3.5,
	"Enemies": -4.0,
	"Actions": 0.0,
}

var _user_mixer_scales: Dictionary = {}

func get_bus_linear(bus_name: String) -> float:
	return float(_user_mixer_scales.get(bus_name, 1.0))

func set_bus_linear(bus_name: String, linear: float, persist: bool = true) -> void:
	var idx := AudioServer.get_bus_index(bus_name)
	if idx == -1:
		return
	var clamped := clampf(linear, 0.0, 2.0)
	_user_mixer_scales[bus_name] = clamped
	var base_db := float(MIXER_DEFAULTS.get(bus_name, 0.0))
	var db := -80.0 if clamped <= 0.001 else (base_db + linear_to_db(clamped))
	AudioServer.set_bus_volume_db(idx, db)
	if persist:
		var config := ConfigFile.new()
		config.load("user://audio_settings.cfg")
		config.set_value("mixer", bus_name, clamped)
		config.save("user://audio_settings.cfg")

func reset_mixer_defaults() -> void:
	var config := ConfigFile.new()
	config.load("user://audio_settings.cfg")
	for bus_name in MIXER_BUSES:
		_user_mixer_scales[bus_name] = 1.0
		var idx := AudioServer.get_bus_index(bus_name)
		if idx != -1:
			AudioServer.set_bus_volume_db(idx, float(MIXER_DEFAULTS.get(bus_name, 0.0)))
		config.set_value("mixer", bus_name, 1.0)
	config.save("user://audio_settings.cfg")

func _load_mixer_settings() -> void:
	var config := ConfigFile.new()
	if config.load("user://audio_settings.cfg") != OK:
		return
	for bus_name in MIXER_BUSES:
		if config.has_section_key("mixer", bus_name):
			set_bus_linear(bus_name, float(config.get_value("mixer", bus_name, 1.0)), false)

func set_enemy_movement_enabled(enabled: bool, persist: bool = true) -> void:
	enemy_movement_enabled = enabled
	if not enabled:
		for player in _sfx_pool:
			if player.get_meta("sound_group", "") == "Movement":
				player.stop()
	if persist:
		var config := ConfigFile.new()
		config.set_value("audio", "enemy_movement", enabled)
		config.save("user://audio_settings.cfg")

func play_enemy_movement(_kind: String, _world_pos: Vector2) -> void:
	# Disabled to prevent acoustic clutter
	return

var _music_cache: Dictionary = {}
var _sfx_pool: Array[AudioStreamPlayer] = []
const POOL_SIZE: int = 24
var _ui_pool: Array[AudioStreamPlayer] = []
var _cue_player: AudioStreamPlayer
var _last_variant: Dictionary = {}
var _duck_tween: Tween
var _duck_db: float = 0.0
const PHASE_TRACKS := {
	"build": [
		"build/The Living Frontier.ogg", "build/Beneath the Biolights.ogg",
		"build/A Garden of Machines.ogg", "build/Signals Across the Mycelium.ogg",
		"build/Glass Beneath the Ash.ogg", "build/The Last Quiet Sector.ogg",
		"build/Orbital Rain.ogg", "build/Roots Remember.ogg",
		"build/A Light in the Void.ogg", "build/Tomorrow Takes Root.ogg",
	],
	"combat": [
		"combat/Breach Protocol.ogg", "combat/Sporebreaker.ogg",
		"combat/Core Overdrive.ogg", "combat/Neon Counterattack.ogg",
		"combat/Flakstorm.ogg", "combat/No Ground Given.ogg",
		"combat/Arc Runner.ogg", "combat/Redline Bloom.ogg",
		"combat/Containment Zero.ogg", "combat/We Hold the Core.ogg",
	],
}
var _phase_track_indices: Dictionary = {"build": -1, "combat": -1}

var _music_players: Array[AudioStreamPlayer] = []
var _phase_players: Dictionary = {} # "build": AudioStreamPlayer, "combat": AudioStreamPlayer
var _active_player_idx: int = 0
var _current_music_track: String = ""
var _is_looping_music: bool = true
var _music_tween: Tween = null
var _current_phase: String = "" # "build", "combat", "defeat", or ""

func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	var config := ConfigFile.new()
	if config.load("user://audio_settings.cfg") == OK:
		enemy_movement_enabled = bool(config.get_value("audio", "enemy_movement", false))
	# Separate material categories; retain the user-facing parent SFX bus.
	var category_trims := {
		"Weapons": -2.0,
		"Impacts": -3.5,
		"Enemies": -4.0,
		"Movement": -4.0,
		"Actions": 0.0,
	}
	for category in category_trims.keys():
		if AudioServer.get_bus_index(category) == -1:
			AudioServer.add_bus()
			var index: int = AudioServer.bus_count - 1
			AudioServer.set_bus_name(index, category)
			AudioServer.set_bus_send(index, "SFX")
			AudioServer.set_bus_volume_db(index, category_trims[category])
	var sfx_bus_idx := AudioServer.get_bus_index("SFX")
	if sfx_bus_idx != -1:
		AudioServer.set_bus_volume_db(sfx_bus_idx, -3.0)
	var ui_bus_idx := AudioServer.get_bus_index("UI")
	if ui_bus_idx != -1:
		AudioServer.set_bus_volume_db(ui_bus_idx, -2.0)
	var master_idx := AudioServer.get_bus_index("Master")
	if master_idx != -1 and AudioServer.get_bus_effect_count(master_idx) == 0:
		var limiter := AudioEffectLimiter.new()
		limiter.ceiling_db = -0.5
		limiter.threshold_db = -2.0
		AudioServer.add_bus_effect(master_idx, limiter)
	_load_mixer_settings()
	# Internal bus preserves the user's Music volume while cues briefly duck it.
	if AudioServer.get_bus_index("MusicPlayback") == -1:
		AudioServer.add_bus()
		var bus_idx: int = AudioServer.bus_count - 1
		AudioServer.set_bus_name(bus_idx, "MusicPlayback")
		AudioServer.set_bus_send(bus_idx, "Music")

	# Initialize two BGM players for smooth crossfades on Music bus
	for i in range(2):
		var p := AudioStreamPlayer.new()
		p.process_mode = Node.PROCESS_MODE_ALWAYS
		p.bus = &"MusicPlayback"
		p.volume_db = -80.0
		add_child(p)
		_music_players.append(p)

	_music_players[0].finished.connect(func(): _on_player_finished(0))
	_music_players[1].finished.connect(func(): _on_player_finished(1))

	# Dedicated phase playlists; each song finishes once before choosing another.
	for phase in PHASE_TRACKS:
		var p := AudioStreamPlayer.new()
		p.process_mode = Node.PROCESS_MODE_ALWAYS
		p.bus = &"MusicPlayback"
		p.volume_db = -80.0
		add_child(p)
		_phase_players[phase] = p

	# Initialize polyphonic SFX pool
	for i in range(POOL_SIZE):
		var player := AudioStreamPlayer.new()
		player.process_mode = Node.PROCESS_MODE_ALWAYS
		player.bus = &"SFX"
		add_child(player)
		_sfx_pool.append(player)
	for i in range(3):
		var player := AudioStreamPlayer.new()
		player.bus = &"UI"
		add_child(player)
		_ui_pool.append(player)
	_cue_player = AudioStreamPlayer.new()
	_cue_player.bus = &"UI"
	add_child(_cue_player)

	_preload_audio()
	# Cover menus and dynamically created buttons without hover/ping noise.
	get_tree().node_added.connect(_register_ui_button)
	for button in get_tree().root.find_children("*", "BaseButton", true, false):
		_register_ui_button(button)

func _register_ui_button(node: Node) -> void:
	if node is BaseButton and not node.get_meta("generic_sfx_wired", false):
		node.set_meta("generic_sfx_wired", true)
		node.pressed.connect(_play_ui_click.bind(node))

func _play_ui_click(button: BaseButton) -> void:
	_play_unhandled_button.call_deferred(button)

func _play_unhandled_button(button: BaseButton) -> void:
	if is_instance_valid(button) and not button.get_meta("sfx_wired", false):
		play_sfx("ui_select", 0.0, -2.0)


func _process(_delta: float) -> void:
	AudioServer.set_bus_volume_db(AudioServer.get_bus_index("MusicPlayback"), MUSIC_MIX_DB + _duck_db)

func _on_player_finished(player_idx: int) -> void:
	# Native Ogg looping is sample-timed; this fallback is only for other streams.
	if player_idx == _active_player_idx and _is_looping_music:
		var p = _music_players[player_idx]
		if p.stream != null and not (p.stream is AudioStreamOggVorbis):
			p.play()

func _preload_audio() -> void:
	# Explicit categories, gains and cooldowns for every generated event.
	for key in UI_SOUNDS:
		_sound_events[key] = {"group": "UI", "priority": 8, "cooldown": 0.06}
	for key in ["turret_fire", "artillery_fire", "pylon_fire", "tesla_fire", "flak_fire"]:
		_sound_events[key] = {"group": "Weapons", "priority": 5}
	for key in ["bullet_hit", "resource_hit", "flak_land", "flak_trigger", "artillery_hit", "tesla_chain"]:
		_sound_events[key] = {"group": "Impacts", "priority": 3, "cooldown": 0.10, "gain_db": -3.0}
	_sound_events["resource_hit"]["cooldown"] = 0.16
	_sound_events["flak_land"]["cooldown"] = 0.12
	for key in ["mod_arc", "mod_pierce", "mod_explosive", "mod_corrosive"]:
		_sound_events[key] = {"group": "Weapons", "priority": 2, "cooldown": 0.12, "gain_db": -6.0}
	for key in ["enemy_pop", "enemy_pop_acid", "enemy_pop_magma", "enemy_pop_void", "enemy_pop_crystal", "enemy_pop_spore", "fission_split", "void_arrive"]:
		_sound_events[key] = {"group": "Enemies", "priority": 3, "cooldown": 0.12}
	for key in ["core_hit", "core_warning", "board_expand", "defeat", "resource_harvest"]:
		_sound_events[key] = {"group": "Actions", "priority": 9, "cooldown": 0.10}
	_sound_events["void_arrive"]["cooldown"] = 0.30
	_sound_events["core_warning"]["voices"] = 1
	_sound_events["tutorial_complete"]["cooldown"] = 0.30
	for key in [
		"tile_hover", "tile_select", "ui_nav", "ui_select", "ui_confirm", "ui_back", "error_deny",
		"wave_start", "wave_clear", "defeat", "core_hit", "resource_harvest",
		"defense_place", "defense_merge", "defense_sell",
		"turret_fire", "artillery_fire", "artillery_hit", "pylon_fire", "tesla_fire", "tesla_chain", "flak_fire",
		"enemy_pop", "enemy_pop_acid", "enemy_pop_magma", "enemy_pop_void", "enemy_pop_crystal", "enemy_pop_spore",
		"bullet_hit", "resource_hit", "flak_land", "flak_trigger", "mod_arc", "mod_pierce",
		"mod_explosive", "mod_corrosive", "void_arrive", "fission_split", "board_expand",
		"core_warning", "defense_max_tier", "tutorial_complete",
	]:
		SFX_FILES[key] = "%s.wav" % key
	for key in SFX_FILES:
		var variants: Array[AudioStream] = []
		var filename: String = SFX_FILES[key]
		for index in range(4):
			var variant_file: String = filename if index == 0 else filename.get_basename() + "_%d.wav" % (index + 1)
			var path: String = SFX_DIR + variant_file
			if ResourceLoader.exists(path):
				variants.append(load(path))
		if not variants.is_empty():
			_sfx_cache[key] = variants


# Voice concurrency limiter to prevent acoustic clutter when hundreds of events trigger
const MAX_CONCURRENT_VOICES := {
	"enemy_pop_acid": 3,
	"enemy_pop_magma": 3,
	"enemy_pop_void": 3,
	"turret_fire": 4,
	"pylon_fire": 3,
	"artillery_fire": 2,
	"artillery_hit": 3,
	"bullet_hit": 3,
	"tesla_fire": 3,
	"flak_fire": 3,
	"flak_land": 2,
	"flak_trigger": 3,
}
var _last_play_time: Dictionary = {}
var _last_ui_feedback: float = -1.0
const GENERIC_UI_FEEDBACK := {"ui_nav": 0, "ui_select": 1, "ui_confirm": 2}
const ACTION_FEEDBACK := ["defense_place", "defense_merge", "defense_max_tier", "defense_sell",
	"error_deny", "ui_back", "tutorial_complete", "wave_start", "wave_clear"]
var _pending_ui_feedback: Dictionary = {}
var _ui_flush_scheduled: bool = false
var _action_feedback_frame: int = -1
const MIN_RETRIGGER_INTERVAL := 0.04 # 40ms minimum cooldown per specific sound key

var _camera_ref: Camera2D = null

func register_camera(cam: Camera2D) -> void:
	_camera_ref = cam

func play_sfx(key: String, pitch_variance: float = 0.08, volume_db: float = 0.0, world_pos: Vector2 = Vector2.INF) -> void:
	if not _sfx_cache.has(key):
		return
	var frame: int = Engine.get_process_frames()
	if key in GENERIC_UI_FEEDBACK:
		# Button, focus and action callbacks can arrive in either signal order.
		# Wait until they finish, then keep only the most specific generic cue.
		if _action_feedback_frame == frame:
			return
		var pending_key: String = str(_pending_ui_feedback.get("key", "ui_nav"))
		if _pending_ui_feedback.is_empty() or GENERIC_UI_FEEDBACK[key] > GENERIC_UI_FEEDBACK[pending_key]:
			_pending_ui_feedback = {"key": key, "pitch": pitch_variance, "volume": volume_db, "position": world_pos}
		if not _ui_flush_scheduled:
			_ui_flush_scheduled = true
			_flush_ui_feedback.call_deferred()
		return
	if key in ACTION_FEEDBACK:
		_action_feedback_frame = frame
		_pending_ui_feedback.clear()
	_play_sfx_now(key, pitch_variance, volume_db, world_pos)

func _flush_ui_feedback() -> void:
	_ui_flush_scheduled = false
	if _pending_ui_feedback.is_empty():
		return
	var feedback: Dictionary = _pending_ui_feedback
	_pending_ui_feedback = {}
	_play_sfx_now(feedback["key"], feedback["pitch"], feedback["volume"], feedback["position"])

func _play_sfx_now(key: String, pitch_variance: float, volume_db: float, world_pos: Vector2) -> void:
	if not _sfx_cache.has(key):
		return
	if key in CUE_SOUNDS:
		_play_cue(key)
		return

	var settings: Dictionary = _sound_events.get(key, {})
	var group: String = str(settings.get("group", "Weapons"))
	var now: float = Time.get_ticks_msec() / 1000.0
	if group == "Movement":
		if not enemy_movement_enabled or get_tree().paused or now - _last_movement_time < 0.20:
			return
	# Throttle generic UI chatter without letting it discard a committed action.
	if key in GENERIC_UI_FEEDBACK:
		if now - _last_ui_feedback < 0.06:
			return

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
				zoom_vol_mod = -6.0 * t

	# 2. Voice Rate-Limiting & Anti-Spam (prevents cacophony when 100+ enemies pop at once)
	var last_time: float = _last_play_time.get(key, -1.0)
	if now - last_time < float(settings.get("cooldown", MIN_RETRIGGER_INTERVAL)):
		return
	var voices: int = 0
	var player: AudioStreamPlayer = null
	var pool: Array[AudioStreamPlayer] = _ui_pool if key in UI_SOUNDS else _sfx_pool
	for candidate in pool:
		if candidate.playing and candidate.get_meta("sound_key", "") == key:
			voices += 1
		if not candidate.playing and player == null:
			player = candidate
	# Category caps prevent death/movement crowds from filling the shared pool.
	var group_voices: int = 0
	for candidate in pool:
		if candidate.playing and candidate.get_meta("sound_group", "") == group:
			group_voices += 1
	var group_cap: int = 2 if group == "Movement" else (2 if group == "Enemies" else POOL_SIZE)
	if voices >= int(settings.get("voices", MAX_CONCURRENT_VOICES.get(key, 2))) or group_voices >= group_cap:
		return
	if player == null:
		# Important shots/actions can replace a lower-priority background voice.
		var priority: int = int(settings.get("priority", 4))
		for candidate in pool:
			if int(candidate.get_meta("sound_priority", 0)) < priority:
				if player == null or int(candidate.get_meta("sound_priority", 0)) < int(player.get_meta("sound_priority", 0)):
					player = candidate
		if player == null:
			return
		player.stop()
	_last_play_time[key] = now
	if key in GENERIC_UI_FEEDBACK:
		_last_ui_feedback = now
	if group == "Movement":
		_last_movement_time = now
	var variants: Array = _sfx_cache[key]
	var selected: int = 0
	if variants.size() > 1:
		var previous: int = int(_last_variant.get(key, -1))
		selected = randi_range(0, variants.size() - 2) if previous >= 0 else randi_range(0, variants.size() - 1)
		if previous >= 0 and selected >= previous:
			selected += 1
	_last_variant[key] = selected
	player.set_meta("sound_key", key)
	player.set_meta("sound_group", group)
	player.set_meta("sound_priority", int(settings.get("priority", 4)))

	# Route UI clicks to dry UI bus, game actions to reverbed SFX bus
	player.bus = &"UI" if key in UI_SOUNDS else StringName(group)
	player.stream = variants[selected]
	
	# Density-adaptive throttling: if many sounds are playing, duck impacts and death pops
	var density_attenuation_db: float = 0.0
	var active_sound_count: int = 0
	for candidate in pool:
		if candidate.playing:
			active_sound_count += 1
	if active_sound_count > 6 and (group == "Impacts" or group == "Enemies"):
		density_attenuation_db = -4.5
		
	player.volume_db = volume_db + zoom_vol_mod + density_attenuation_db + float(settings.get("gain_db", 0.0))
	var variance: float = minf(pitch_variance, 0.035)
	player.pitch_scale = randf_range(1.0 - variance, 1.0 + variance)
	player.play()

func _play_cue(key: String) -> void:
	_cue_player.stream = _sfx_cache[key][0]
	_cue_player.pitch_scale = 1.0
	_cue_player.volume_db = -3.0
	_cue_player.play()
	if _duck_tween and _duck_tween.is_valid():
		_duck_tween.kill()
	_duck_tween = create_tween()
	_duck_tween.set_pause_mode(Tween.TWEEN_PAUSE_PROCESS)
	_duck_tween.tween_property(self, "_duck_db", -7.0, 0.06)
	_duck_tween.tween_interval(maxf(0.0, _cue_player.stream.get_length() - 0.25))
	_duck_tween.tween_property(self, "_duck_db", 0.0, 0.45)

func play_weapon_fire(def_type: int, attr, origin: Vector2) -> void:
	var keys := ["turret_fire", "artillery_fire", "pylon_fire", "tesla_fire", "flak_fire"]
	var key: String = keys[clampi(def_type, 0, 4)]
	play_sfx(key, 0.025, 0.0, origin)
	if attr == null or attr.tier <= 1:
		return
	# One subtle modifier preserves identity without doubling every voice.
	var poison_dpt = attr.get("poison_damage_per_tick")
	var chains = attr.get("chain_count")
	var aoe_r = attr.get("aoe_radius_tiles")
	var pierce_c = attr.get("pierce_count")

	if poison_dpt != null and poison_dpt > 0:
		play_sfx("mod_corrosive", 0.02, 0.0, origin)
	elif chains != null and chains > 0 and key != "tesla_fire":
		play_sfx("mod_arc", 0.025, 0.0, origin)
	elif aoe_r != null and aoe_r > 0.0 and key != "artillery_fire":
		play_sfx("mod_explosive", 0.025, 0.0, origin)
	elif pierce_c != null and pierce_c > 1 and key != "pylon_fire":
		play_sfx("mod_pierce", 0.02, 0.0, origin)

func start_build_phase_music(fade_time: float = 1.0, pause_delay: float = 0.0, randomize_track: bool = true) -> void:
	start_phase_music("build", fade_time, pause_delay, randomize_track)

func start_combat_phase_music(fade_time: float = 1.0, pause_delay: float = 0.0, randomize_track: bool = true) -> void:
	start_phase_music("combat", fade_time, pause_delay, randomize_track)

func _pick_random_phase_track(phase_name: String) -> String:
	var track_list: Array = PHASE_TRACKS.get(phase_name, [])
	if track_list.is_empty():
		return ""
	var prev_idx: int = _phase_track_indices.get(phase_name, -1)
	var next_idx: int = randi() % track_list.size()
	if track_list.size() > 1 and next_idx == prev_idx:
		next_idx = (next_idx + 1 + (randi() % (track_list.size() - 1))) % track_list.size()
	_phase_track_indices[phase_name] = next_idx
	return track_list[next_idx]

func _load_phase_track(player: AudioStreamPlayer, phase_name: String, track_name: String) -> bool:
	if track_name.is_empty():
		return false
	if player.stream != null and player.get_meta("loaded_track", "") == track_name:
		return true
	var path: String = MUSIC_DIR + track_name
	if not _music_cache.has(track_name):
		if ResourceLoader.exists(path):
			_music_cache[track_name] = load(path)
		else:
			push_warning("Missing music track: " + path)
			return false
	var stream: AudioStream = _music_cache[track_name]
	if stream is AudioStreamOggVorbis:
		stream.loop = false
	elif stream is AudioStreamWAV:
		stream.loop_mode = AudioStreamWAV.LOOP_DISABLED
	player.stream = stream
	player.set_meta("loaded_track", track_name)
	if not player.is_connected("finished", Callable(self, "_on_phase_player_finished").bind(phase_name)):
		player.finished.connect(_on_phase_player_finished.bind(phase_name))
	return true

func _on_phase_player_finished(phase_name: String) -> void:
	var player: AudioStreamPlayer = _phase_players.get(phase_name)
	if player == null:
		return
	if _current_phase != phase_name:
		return
	var next_track := _pick_random_phase_track(phase_name)
	if _load_phase_track(player, phase_name, next_track):
		_current_music_track = next_track
		player.play()

func start_phase_music(phase_name: String, fade_time: float = 1.0, _pause_delay: float = 0.0, randomize_track: bool = true) -> void:
	if not PHASE_TRACKS.has(phase_name):
		push_warning("Unknown music phase: " + phase_name)
		return
	if _current_phase == phase_name:
		return

	var incoming_player: AudioStreamPlayer = _phase_players.get(phase_name)
	if incoming_player == null:
		return

	if randomize_track or incoming_player.stream == null:
		var track_name := _pick_random_phase_track(phase_name)
		if not _load_phase_track(incoming_player, phase_name, track_name):
			return
		incoming_player.volume_db = -80.0
		incoming_player.play()

	_current_phase = phase_name
	_current_music_track = str(incoming_player.get_meta("loaded_track", ""))
	_is_looping_music = false
	incoming_player.stream_paused = false

	if _music_tween and _music_tween.is_valid():
		_music_tween.kill()

	_music_tween = create_tween().bind_node(self)
	_music_tween.set_pause_mode(Tween.TWEEN_PAUSE_PROCESS)

	# Equal-power crossfade so total perceived volume stays constant (no mid-fade silence)
	var out_players: Array[AudioStreamPlayer] = []
	for other_phase in _phase_players:
		if other_phase != phase_name:
			var other_player: AudioStreamPlayer = _phase_players[other_phase]
			if other_player.playing:
				out_players.append(other_player)

	if not incoming_player.playing:
		incoming_player.volume_db = -80.0
		incoming_player.play()

	var target_db := 3.0 if phase_name == "combat" else -3.0
	_music_tween.tween_method(func(t: float):
		var in_db := linear_to_db(maxf(sin(t * PI * 0.5), 0.0001)) + target_db
		incoming_player.volume_db = in_db
		var out_db := linear_to_db(maxf(cos(t * PI * 0.5), 0.0001))
		for op in out_players:
			op.volume_db = out_db
	, 0.0, 1.0, fade_time)
	_music_tween.tween_callback(func():
		for outgoing in out_players:
			outgoing.stream_paused = true
	)

func play_music(track_name: String, loop: bool = true, fade_time: float = 1.0, start_at: float = 0.0, loop_start: float = 0.0, pause_delay: float = 0.0) -> bool:
	if _current_music_track == track_name and _music_players[_active_player_idx].playing:
		return true

	var path: String = MUSIC_DIR + track_name
	if not _music_cache.has(track_name):
		if ResourceLoader.exists(path):
			var loaded: AudioStream = load(path)
			if loaded == null:
				return false
			_music_cache[track_name] = loaded
		else:
			push_warning("Missing music track: " + path)
			return false

	var stream: AudioStream = _music_cache[track_name]
	_current_music_track = track_name
	_is_looping_music = loop
	if stream is AudioStreamOggVorbis:
		stream.loop = loop
		stream.loop_offset = loop_start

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

	if _music_tween and _music_tween.is_valid():
		_music_tween.kill()

	if fade_time <= 0.0 and pause_delay <= 0.0:
		incoming_player.volume_db = 0.0
		incoming_player.play(start_at)
		outgoing_player.stop()
		return true

	_music_tween = create_tween().bind_node(self)
	_music_tween.set_pause_mode(Tween.TWEEN_PAUSE_PROCESS)

	# 1. Fade out current outgoing track
	if outgoing_player.playing:
		_music_tween.tween_property(outgoing_player, "volume_db", -80.0, fade_time)
		_music_tween.tween_callback(outgoing_player.stop)

	# 2. Add breathing room pause between ending track and beginning next
	if pause_delay > 0.0:
		_music_tween.tween_interval(pause_delay)

	# 3. Start incoming track and fade it in
	_music_tween.tween_callback(func():
		incoming_player.play(start_at)
	)
	_music_tween.tween_property(incoming_player, "volume_db", 0.0, fade_time)
	return true

func play_defeat() -> void:
	play_sfx("defeat")
	var timer := get_tree().create_timer(1.8, true)
	timer.timeout.connect(func():
		if _current_phase == "defeat":
			start_build_phase_music(1.5)
	)
