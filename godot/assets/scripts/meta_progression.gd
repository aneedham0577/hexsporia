class_name MetaProgression
extends RefCounted

const META_PATH := "user://meta_progression.json"


static func load_meta() -> Dictionary:
	if not FileAccess.file_exists(META_PATH):
		return {"dark_biomass": 0, "high_wave": 1}
	var file = FileAccess.open(META_PATH, FileAccess.READ)
	if not file:
		return {"dark_biomass": 0, "high_wave": 1}
	var content = file.get_as_text()
	file.close()
	var json = JSON.new()
	if json.parse(content) != OK or not (json.data is Dictionary):
		return {"dark_biomass": 0, "high_wave": 1}
	var data: Dictionary = json.data
	if not data.has("high_wave"):
		data["high_wave"] = 1
	return data


static func get_high_wave() -> int:
	var meta = load_meta()
	return int(meta.get("high_wave", 1))


static func is_tutorial_completed() -> bool:
	var meta = load_meta()
	return bool(meta.get("tutorial_completed", false))


static func set_tutorial_completed(done: bool = true) -> void:
	var meta = load_meta()
	meta["tutorial_completed"] = done
	save_meta(meta)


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
	var cur_high := int(meta.get("high_wave", 1))
	if wave > cur_high:
		meta["high_wave"] = wave
	save_meta(meta)


static func record_run_progress(run_id: String, stats: Dictionary) -> void:
	if run_id.is_empty():
		return
	var meta := load_meta()
	var checkpoints: Dictionary = meta.get("run_progress", {})
	var previous: Dictionary = checkpoints.get(run_id, {})
	var totals: Dictionary = meta.get("totals", {})
	var bests: Dictionary = meta.get("bests", {})
	if previous.is_empty():
		totals["runs"] = int(totals.get("runs", 0)) + 1
	for key in ["kills", "biomass_collected", "defenses_placed", "waves_completed", "run_time"]:
		var value := maxf(float(stats.get(key, 0)), float(previous.get(key, 0)))
		totals[key] = float(totals.get(key, 0)) + value - float(previous.get(key, 0))
		previous[key] = value
		bests[key] = maxf(float(bests.get(key, 0)), value)
	for key in ["wave", "peak_defenses"]:
		bests[key] = maxi(int(bests.get(key, 0)), int(stats.get(key, 0)))
	if bool(stats.get("is_game_over", false)) and not bool(previous.get("completed", false)):
		totals["completed_runs"] = int(totals.get("completed_runs", 0)) + 1
		previous["completed"] = true
	checkpoints[run_id] = previous
	meta["run_progress"] = checkpoints
	meta["totals"] = totals
	meta["bests"] = bests
	save_meta(meta)
