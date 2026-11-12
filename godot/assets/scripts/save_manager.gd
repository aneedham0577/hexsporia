class_name SaveManager
extends RefCounted

## SaveManager handles run-state serialization and restoration for Hexsporia.
## Stores current wave, biomass, core health, and placed defenses.

const SAVE_PATH := "user://savegame.json"

static func has_save_file() -> bool:
	return FileAccess.file_exists(SAVE_PATH)

static func delete_save_file() -> void:
	if has_save_file():
		var dir = DirAccess.open("user://")
		if dir:
			dir.remove("savegame.json")

static func save_game(state: Dictionary) -> bool:
	var file = FileAccess.open(SAVE_PATH, FileAccess.WRITE)
	if not file:
		push_warning("Failed to open save file for writing: " + SAVE_PATH)
		return false
	var json_str = JSON.stringify(state, "  ")
	file.store_string(json_str)
	file.close()
	return true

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
	if json.data is Dictionary:
		return json.data
	return {}
