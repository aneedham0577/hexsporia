class_name DefenseVisualRig
extends Node2D

## Reusable modular sprite rig for both live Defense nodes and placement ghosts.

const IDLE_PART_FPS: float = 10.0
const IDLE_SCAN_MIN_SEC: float = 1.6
const IDLE_SCAN_MAX_SEC: float = 4.2

var head_pivot: Node2D = null
var slot_sprites: Dictionary = {}
var target_angle_rad: float = 0.0
var current_barrel_recoil: float = 0.0

var _part_anim_accum: float = 0.0
var _idle_scan_cd: float = 0.0


func _ready() -> void:
	_ensure_head_pivot()
	_idle_scan_cd = randf_range(0.4, IDLE_SCAN_MAX_SEC)


func _ensure_head_pivot() -> void:
	if head_pivot == null:
		head_pivot = Node2D.new()
		head_pivot.name = "HeadPivot"
		add_child(head_pivot)


func build_from_attributes(attrs: DefenseAttributes) -> void:
	if attrs == null:
		return
	_ensure_head_pivot()
	var resolved := DefensePartRegistry.resolve_composite(attrs)
	for slot_idx in [
		DefensePartRegistry.Slot.BASE_MOUNT,
		DefensePartRegistry.Slot.CENTER_HEAD,
		DefensePartRegistry.Slot.MODULE_LEFT,
		DefensePartRegistry.Slot.MODULE_RIGHT,
	]:
		var def = resolved.get(slot_idx)
		var existing_spr: Sprite2D = slot_sprites.get(slot_idx)
		if def == null:
			if is_instance_valid(existing_spr):
				existing_spr.hide()
				existing_spr.queue_free()
				slot_sprites.erase(slot_idx)
			continue
		if is_instance_valid(existing_spr) and existing_spr.get_meta("part_id", "") == def["id"]:
			existing_spr.hframes = def["hframes"]
			if existing_spr.hframes <= 1:
				existing_spr.frame = 0
			continue
		if is_instance_valid(existing_spr):
			existing_spr.hide()
			existing_spr.queue_free()
		if ResourceLoader.exists(def["path"]):
			var spr := Sprite2D.new()
			spr.name = "Part_" + def["id"]
			spr.texture = load(def["path"])
			spr.hframes = def["hframes"]
			spr.frame = (randi() % def["hframes"]) if def["hframes"] > 1 else 0
			HexMath.apply_art_scale(spr)
			spr.z_index = def["z_index"]
			spr.set_meta("part_id", def["id"])
			if slot_idx == DefensePartRegistry.Slot.BASE_MOUNT:
				add_child(spr)
			else:
				head_pivot.add_child(spr)
			slot_sprites[slot_idx] = spr


func step_idle(delta: float, is_engaged: bool = false) -> void:
	_part_anim_accum += delta
	var frame_dur := 1.0 / IDLE_PART_FPS
	if _part_anim_accum >= frame_dur:
		var steps := int(_part_anim_accum / frame_dur)
		_part_anim_accum = fmod(_part_anim_accum, frame_dur)
		var head_spr: Sprite2D = slot_sprites.get(DefensePartRegistry.Slot.CENTER_HEAD)
		if is_instance_valid(head_spr):
			DefensePartRegistry.step_idle_frames([head_spr], steps)

	if is_engaged:
		_idle_scan_cd = maxf(_idle_scan_cd, IDLE_SCAN_MIN_SEC * 0.5)
		return

	_idle_scan_cd -= delta
	if _idle_scan_cd <= 0.0:
		_idle_scan_cd = randf_range(IDLE_SCAN_MIN_SEC, IDLE_SCAN_MAX_SEC)
		target_angle_rad = randf_range(-PI, PI)


func step_aim_and_recoil(delta: float, turn_rate: float = 3.2) -> void:
	if head_pivot:
		head_pivot.rotation = lerp_angle(head_pivot.rotation, target_angle_rad, clampf(turn_rate * delta, 0.0, 1.0))
	if current_barrel_recoil > 0.0:
		current_barrel_recoil = maxf(0.0, current_barrel_recoil - 25.0 * delta)
		if head_pivot:
			head_pivot.position = Vector2(0.0, current_barrel_recoil).rotated(head_pivot.rotation)
	elif head_pivot and head_pivot.position != Vector2.ZERO:
		head_pivot.position = Vector2.ZERO


func get_idle_state() -> Dictionary:
	return {
		"rotation": head_pivot.rotation if head_pivot else 0.0,
		"target_angle_rad": target_angle_rad,
	}


func apply_idle_state(state: Dictionary) -> void:
	if state.is_empty():
		return
	target_angle_rad = float(state.get("target_angle_rad", 0.0))
	if head_pivot:
		head_pivot.rotation = float(state.get("rotation", 0.0))
