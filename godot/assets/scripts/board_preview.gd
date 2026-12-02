class_name BoardPreview
extends Node2D

## Manages placement range ring, placement ghost rig, and in-place merge previews.

var range_ring: RangeRingDrawer = null
var ghost_rig: DefenseVisualRig = null

var _previewed_defense: Defense = null
var _previewed_donor_type: int = -1
var _ghost_coord: Vector2i = Vector2i(-999, -999)
var _ghost_type: int = -1


func _ready() -> void:
	range_ring = RangeRingDrawer.new()
	range_ring.visible = false
	range_ring.z_as_relative = false
	range_ring.z_index = 35
	add_child(range_ring)

	ghost_rig = DefenseVisualRig.new()
	ghost_rig.visible = false
	ghost_rig.modulate = Color(1.0, 1.0, 1.0, 0.7)
	ghost_rig.z_as_relative = false
	ghost_rig.z_index = 40
	add_child(ghost_rig)


func _process(delta: float) -> void:
	if ghost_rig and ghost_rig.visible:
		ghost_rig.step_idle(delta, false)
		ghost_rig.step_aim_and_recoil(delta, 3.2)


func clear() -> void:
	if range_ring:
		range_ring.visible = false
	if ghost_rig:
		ghost_rig.visible = false
	_ghost_coord = Vector2i(-999, -999)
	_ghost_type = -1
	_clear_merge_preview()


func _clear_merge_preview() -> void:
	if is_instance_valid(_previewed_defense):
		_previewed_defense.set_merge_preview(null)
	_previewed_defense = null
	_previewed_donor_type = -1


func get_ghost_idle_state(coord: Vector2i, defense_type: int) -> Dictionary:
	return ghost_rig.get_idle_state() if ghost_rig and ghost_rig.visible and coord == _ghost_coord and defense_type == _ghost_type else {}


func update_selection(dag: HexDAG, selected_tile: Vector2i, highlighted_type: int, active_defenses: Array, allow_mutations: bool = true) -> void:
	var has_selection := selected_tile != Vector2i(-999, -999) and dag != null and dag.nodes.has(selected_tile)
	if not has_selection:
		clear()
		for d in active_defenses:
			if is_instance_valid(d):
				d.set_highlight(false)
		return

	var sel_node = dag.get_node(selected_tile)
	if sel_node == null:
		clear()
		return

	if sel_node.type == HexDAG.NodeType.GROUND and highlighted_type in range(5):
		_clear_merge_preview()
		_show_range_ring(selected_tile, highlighted_type)
		if allow_mutations:
			_show_place_ghost(selected_tile, highlighted_type)
		elif ghost_rig:
			ghost_rig.hide()
		for d in active_defenses:
			if is_instance_valid(d):
				d.set_highlight(false)
	elif sel_node.type == HexDAG.NodeType.DEFENSE:
		if range_ring:
			range_ring.visible = false
		if ghost_rig:
			ghost_rig.visible = false
		_ghost_coord = Vector2i(-999, -999)
		_ghost_type = -1
		var target_def: Defense = null
		for d in active_defenses:
			if is_instance_valid(d):
				d.set_highlight(d.coord == selected_tile)
				if d.coord == selected_tile:
					target_def = d
		if allow_mutations and target_def and target_def.attributes and target_def.attributes.merge_level < 3 and highlighted_type in range(5):
			if _previewed_defense != target_def or _previewed_donor_type != highlighted_type:
				_clear_merge_preview()
				var base_attrs: DefenseAttributes = target_def.attributes
				var merge_attrs := DefenseAttributes.new()
				merge_attrs.base_archetype = base_attrs.base_archetype
				merge_attrs.merge_level = base_attrs.merge_level + 1
				merge_attrs.donor_1 = base_attrs.donor_1
				merge_attrs.donor_2 = base_attrs.donor_2
				if merge_attrs.donor_1 == -1:
					merge_attrs.donor_1 = highlighted_type
				else:
					merge_attrs.donor_2 = highlighted_type
				_previewed_defense = target_def
				_previewed_donor_type = highlighted_type
				target_def.set_merge_preview(merge_attrs)
		else:
			_clear_merge_preview()
	else:
		clear()
		for d in active_defenses:
			if is_instance_valid(d):
				d.set_highlight(false)


func _show_place_ghost(coord: Vector2i, defense_type: int) -> void:
	if ghost_rig == null:
		return
	if not (ghost_rig.visible and _ghost_coord == coord and _ghost_type == defense_type):
		var attrs := DefenseAttributes.new()
		attrs.base_archetype = defense_type
		attrs.merge_level = 1
		ghost_rig.build_from_attributes(attrs)
		ghost_rig.position = HexMath.hex_to_pixel(coord)
		ghost_rig.visible = true
		_ghost_coord = coord
		_ghost_type = defense_type


func _show_range_ring(center_coord: Vector2i, defense_type: int) -> void:
	if range_ring == null or defense_type < 0:
		return
	var range_tiles: float = GameBalance.get_defense_stat(defense_type, "range_tiles", 3.5)
	var min_range_tiles: float = GameBalance.get_defense_stat(defense_type, "min_range_tiles", 0.0)
	var indicator_radius := HexMath.range_to_indicator_radius(range_tiles)
	var inner_radius: float = HexMath.range_to_indicator_radius(min_range_tiles) if min_range_tiles > 0.0 else 0.0
	var col := Color(0.22, 0.74, 0.97, 0.9)
	match defense_type:
		Defense.Type.TURRET:
			col = Color(1.0, 0.85, 0.2, 0.9)
		Defense.Type.ARTILLERY:
			col = Color(1.0, 0.35, 0.25, 0.9)
		Defense.Type.PYLON:
			col = Color(0.2, 0.9, 1.0, 0.9)
		Defense.Type.TESLA:
			col = Color(0.75, 0.4, 1.0, 0.9)
		Defense.Type.FLAK:
			col = Color(0.2, 0.95, 0.55, 0.9)
	range_ring.position = HexMath.hex_to_pixel(center_coord)
	range_ring.configure(indicator_radius, col, false, inner_radius, true)
	range_ring.visible = true
