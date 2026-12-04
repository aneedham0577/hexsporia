class_name SaveManager
extends RefCounted

## SaveManager handles run-state serialization and restoration for Hexsporia.
## Stores current wave, biomass, core health, and placed defenses.

const SAVE_PATH := "user://savegame.json"
const RUNS_DIR := "user://runs"


static func _ensure_runs_dir() -> void:
	if not DirAccess.dir_exists_absolute(RUNS_DIR):
		DirAccess.make_dir_recursive_absolute(RUNS_DIR)


static func _valid_run_id(run_id: String) -> bool:
	if run_id.is_empty() or run_id.length() > 96:
		return false
	for ch in run_id:
		if not ch in "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_-":
			return false
	return true


static func _write_atomic(path: String, payload: Dictionary) -> bool:
	var temporary := path + ".tmp"
	var file := FileAccess.open(temporary, FileAccess.WRITE)
	if file == null:
		push_error("Cannot write save: " + path)
		return false
	file.store_string(JSON.stringify(payload, "  "))
	file.flush()
	var write_error := file.get_error()
	file.close()
	if write_error != OK:
		return false
	var result := DirAccess.rename_absolute(temporary, path)
	if result != OK:
		push_error("Cannot commit save: " + path)
	return result == OK


static func _run_path(run_id: String) -> String:
	return "%s/%s.json" % [RUNS_DIR, run_id]


static func _migrate_legacy_save_if_needed() -> void:
	_ensure_runs_dir()
	if FileAccess.file_exists(SAVE_PATH):
		var legacy := load_game()
		if not legacy.is_empty():
			var rid := create_run("Legacy Run")
			if not rid.is_empty() and save_run(rid, legacy):
				delete_save_file()


static func list_runs() -> Array[Dictionary]:
	_migrate_legacy_save_if_needed()
	var runs: Array[Dictionary] = []
	var dir := DirAccess.open(RUNS_DIR)
	if dir == null:
		return runs
	dir.list_dir_begin()
	var fname := dir.get_next()
	while fname != "":
		if not dir.current_is_dir() and fname.ends_with(".json"):
			var run_id := fname.trim_suffix(".json")
			var data := load_run(run_id)
			if not data.is_empty():
				runs.append({
					"id": run_id,
					"name": str(data.get("run_name", run_id)),
					"wave": int(data.get("wave", 1)),
					"biomass": int(data.get("biomass", 0)),
					"core_hp": int(data.get("core_health", data.get("core_hp", 0))),
					"is_game_over": bool(data.get("is_game_over", false)) or bool(data.get("is_wave_active", false)),
					"updated_at": int(data.get("updated_at", 0)),
				})
		fname = dir.get_next()
	dir.list_dir_end()
	runs.sort_custom(func(a: Dictionary, b: Dictionary) -> bool:
		return int(a.get("updated_at", 0)) > int(b.get("updated_at", 0))
	)
	return runs


static func create_run(run_name: String) -> String:
	_ensure_runs_dir()
	var clean_name := run_name.strip_edges().left(80)
	if clean_name.is_empty():
		clean_name = "New Run"
	var run_id := "run_%d_%d" % [Time.get_ticks_usec(), randi()]
	var initial_data := {
		"run_id": run_id,
		"run_name": clean_name,
		"updated_at": int(Time.get_unix_time_from_system()),
	}
	return run_id if save_run(run_id, initial_data) else ""


static func save_run(run_id: String, state: Dictionary) -> bool:
	if not _valid_run_id(run_id) or not _valid_state(state):
		return false
	_ensure_runs_dir()
	var existing := load_run(run_id)
	var payload := state.duplicate(true)
	payload["run_id"] = run_id
	if not payload.has("run_name"):
		payload["run_name"] = str(existing.get("run_name", "Run"))
	payload["updated_at"] = int(Time.get_unix_time_from_system())
	return _write_atomic(_run_path(run_id), payload)


static func load_run(run_id: String) -> Dictionary:
	if not _valid_run_id(run_id):
		return {}
	var path := _run_path(run_id)
	if not FileAccess.file_exists(path):
		return {}
	var file := FileAccess.open(path, FileAccess.READ)
	if not file:
		return {}
	if file.get_length() > 16 * 1024 * 1024:
		file.close()
		return {}
	var content := file.get_as_text()
	file.close()
	var json := JSON.new()
	if json.parse(content) != OK:
		return {}
	if not json.data is Dictionary or not _valid_state(json.data):
		return {}
	return json.data


static func rename_run(run_id: String, new_name: String) -> void:
	var data := load_run(run_id)
	if data.is_empty():
		return
	var clean := new_name.strip_edges().left(80)
	if clean.is_empty():
		return
	data["run_name"] = clean
	save_run(run_id, data)


static func delete_run(run_id: String) -> void:
	if not _valid_run_id(run_id):
		return
	var path := _run_path(run_id)
	if FileAccess.file_exists(path):
		var dir := DirAccess.open(RUNS_DIR)
		if dir:
			dir.remove(run_id + ".json")

static func has_save_file() -> bool:
	return FileAccess.file_exists(SAVE_PATH)

static func delete_save_file() -> void:
	if has_save_file():
		var dir = DirAccess.open("user://")
		if dir:
			dir.remove("savegame.json")

static func save_game(state: Dictionary) -> bool:
	return _write_atomic(SAVE_PATH, state)

static func load_game() -> Dictionary:
	if not has_save_file():
		return {}
	var file = FileAccess.open(SAVE_PATH, FileAccess.READ)
	if not file:
		push_warning("Failed to open save file for reading: " + SAVE_PATH)
		return {}
	var content = file.get_as_text()
	file.close()
	var json = JSON.new()
	var err = json.parse(content)
	if err != OK:
		push_warning("Failed to parse savegame JSON: " + json.get_error_message())
		return {}
	if json.data is Dictionary and _valid_state(json.data):
		return json.data
	return {}


## Reject malformed input before it reaches typed model/entity restoration.
static func _valid_state(data: Dictionary) -> bool:
	for key in ["version", "wave", "biomass", "core_health", "core_max_health", "core_hp", "kills", "biomass_collected", "defenses_placed", "waves_completed", "peak_defenses", "run_time", "updated_at"]:
		if data.has(key) and not _number(data[key]):
			return false
	if data.has("run_seed"):
		if data["run_seed"] is String:
			if not RunRng.is_valid_seed_text(data["run_seed"]):
				return false
		elif not _number(data["run_seed"]):
			return false
	for key in ["run_id", "run_name", "map_rng_state", "combat_rng_state"]:
		if data.has(key) and not data[key] is String:
			return false
	for key in ["map_rng_state", "combat_rng_state"]:
		if data.has(key) and not RunRng.is_valid_seed_text(data[key]):
			return false
	for key in ["is_game_over", "is_wave_active"]:
		if data.has(key) and not data[key] is bool:
			return false
	for key in ["wave", "biomass", "core_health", "core_max_health", "core_hp", "kills", "biomass_collected", "defenses_placed", "waves_completed", "peak_defenses", "run_time"]:
		if float(data.get(key, 0)) < 0 or float(data.get(key, 0)) > 1.0e9:
			return false
	if int(data.get("wave", 1)) < 1 or int(data.get("wave", 1)) > 100000:
		return false
	if int(data.get("version", 1)) > 5:
		return false
	if not data.get("defenses", []) is Array or data.get("defenses", []).size() > 20000:
		return false
	var occupied := {}
	for defense in data.get("defenses", []):
		if not defense is Dictionary:
			return false
		for key in defense:
			if key in ["target_type"]:
				if not defense[key] is String:
					return false
				continue
			if key in ["is_attacking", "is_in_active_burst"]:
				if not defense[key] is bool:
					return false
				continue
			if not _number(defense[key]):
				return false
		var coord := Vector2i(int(defense.get("coord_x", 0)), int(defense.get("coord_y", 0)))
		if occupied.has(coord) or int(defense.get("type", -1)) not in range(5):
			return false
		occupied[coord] = true
		for key in ["donor_1", "donor_2"]:
			if int(defense.get(key, -1)) not in range(-1, 5):
				return false
	if data.has("dag"):
		if not data["dag"] is Dictionary:
			return false
		if not data["dag"].is_empty() and not HexDAG.is_valid_save(data["dag"]):
			return false
	return true


static func _number(value: Variant) -> bool:
	return (value is int or value is float) and is_finite(float(value)) and absf(float(value)) <= 1.0e15


static func reset_all_data() -> bool:
	# Delete only this game's known saves and settings; leave logs and unrelated files alone.
	var paths: Array[String] = [SAVE_PATH, SAVE_PATH + ".tmp", "user://meta_progression.json", "user://audio_settings.cfg", "user://video_settings.cfg", "user://input_bindings.cfg"]
	if DirAccess.dir_exists_absolute(RUNS_DIR):
		for filename in DirAccess.get_files_at(RUNS_DIR):
			if filename.ends_with(".json") or filename.ends_with(".json.tmp"):
				paths.append(RUNS_DIR.path_join(filename))
	var success := true
	for path in paths:
		if FileAccess.file_exists(path) and DirAccess.remove_absolute(path) != OK:
			push_error("Could not reset game data: " + path)
			success = false
	return success
