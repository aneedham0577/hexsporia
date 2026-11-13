class_name MetaProgression
extends RefCounted

const META_PATH := "user://meta_progression.json"


static func load_meta() -> Dictionary:
	if not FileAccess.file_exists(META_PATH):
		return {"dark_biomass": 0}
	var file = FileAccess.open(META_PATH, FileAccess.READ)
	if not file:
		return {"dark_biomass": 0}
	var content = file.get_as_text()
	file.close()
	var json = JSON.new()
	if json.parse(content) != OK or not (json.data is Dictionary):
		return {"dark_biomass": 0}
	return json.data


static func save_meta(data: Dictionary) -> bool:
	var file = FileAccess.open(META_PATH, FileAccess.WRITE)
	if not file:
		push_warning("Failed to write meta progression: " + META_PATH)
		return false
	file.store_string(JSON.stringify(data, "  "))
	file.close()
	return true


static func record_defeat(stats: Dictionary) -> void:
	var wave := int(stats.get("wave", 1))
	var kills := int(stats.get("kills", 0))
	var gained := wave * 10 + kills
	var meta = load_meta()
	var total := int(meta.get("dark_biomass", 0)) + gained
	meta["dark_biomass"] = total
	save_meta(meta)
