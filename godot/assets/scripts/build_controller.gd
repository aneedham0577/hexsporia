class_name BuildController
extends Node

## Tile-first build/inspect controller.
## Map clicks only select tiles. highlighted_type is browsed via bottom bar / hotkeys.
## Place and merge commit only through confirm_action().

signal selection_changed(defense_type: int) ## highlighted_type changed
signal tile_selected(coord: Vector2i) ## selected tile changed
signal defense_inspected(coord: Vector2i, defense: Defense) ## legacy inspect signal for HUD fill
signal start_wave_requested()
signal reset_board_requested(branches: int)

var mutations_enabled: bool = false
var dag: HexDAG
var highlighted_type: int = Defense.Type.TURRET
var selected_tile: Vector2i = Vector2i.ZERO
var _has_selection: bool = false
## Kept as alias for older call sites / HUD
var selected_defense_type: int:
	get:
		return highlighted_type
	set(v):
		set_highlighted_type(v)
var inspected_coord: Vector2i:
	get:
		return selected_tile
	set(v):
		selected_tile = v

func setup(p_dag: HexDAG) -> void:
	dag = p_dag

func set_highlighted_type(type_idx: int) -> void:
	if type_idx < 0:
		type_idx = Defense.Type.TURRET
	highlighted_type = clampi(type_idx, 0, 4)
	selection_changed.emit(highlighted_type)

func select_defense(type_idx: int) -> void:
	## Bottom bar / hotkeys: only change highlight (never commit).
	set_highlighted_type(type_idx)

func cycle_defense(direction: int) -> void:
	set_highlighted_type((highlighted_type + direction + 5) % 5)

func select_tile(coord: Vector2i) -> void:
	_has_selection = true
	selected_tile = coord
	tile_selected.emit(selected_tile)

func clear_selection() -> void:
	if not _has_selection:
		return
	_has_selection = false
	selected_tile = Vector2i.ZERO
	tile_selected.emit(selected_tile)
	defense_inspected.emit(selected_tile, null)

func set_inspected(coord: Vector2i, defense: Defense) -> void:
	_has_selection = true
	selected_tile = coord
	tile_selected.emit(selected_tile)
	defense_inspected.emit(coord, defense)

func clear_inspected() -> void:
	clear_selection()

func deselect() -> void:
	clear_selection()

func has_selection() -> bool:
	return _has_selection

func get_selected_node() -> HexDAG.HexNode:
	if dag == null or not has_selection():
		return null
	return dag.get_node(selected_tile)

func can_confirm_place(biomass: int) -> bool:
	var node = get_selected_node()
	if not mutations_enabled or node == null or node.type != HexDAG.NodeType.FOUNDATION:
		return false
	return biomass >= GameBalance.DEFENSE_COST

func can_confirm_merge(biomass: int, defense: Defense) -> bool:
	if not mutations_enabled or not is_instance_valid(defense) or defense.is_queued_for_deletion() or defense.coord != selected_tile or defense.attributes == null:
		return false
	if defense.attributes.tier >= 3:
		return false
	return biomass >= GameBalance.DEFENSE_COST

func confirm_action(biomass: int, defense: Defense = null) -> Dictionary:
	## Returns place/merge/none dict for main to apply.
	if not mutations_enabled or not has_selection() or dag == null or highlighted_type not in range(5):
		return {"action": "none"}
	var node = dag.get_node(selected_tile)
	if node == null:
		return {"action": "none"}

	if node.type == HexDAG.NodeType.FOUNDATION:
		if biomass < GameBalance.DEFENSE_COST:
			AudioManager.play_sfx("error_deny", 0.0)
			return {"action": "none"}
		if dag.place_defense(selected_tile, highlighted_type):
			AudioManager.play_sfx("defense_place")
			return {
				"action": "place",
				"coord": selected_tile,
				"defense_type": highlighted_type,
				"cost": GameBalance.DEFENSE_COST
			}
		return {"action": "none"}

	if node.type == HexDAG.NodeType.DEFENSE:
		if not is_instance_valid(defense) or defense.is_queued_for_deletion() or defense.coord != selected_tile or defense.attributes == null:
			return {"action": "none"}
		if defense.attributes and defense.attributes.tier >= 3:
			AudioManager.play_sfx("error_deny", 0.0)
			return {"action": "none"}
		if biomass < GameBalance.DEFENSE_COST:
			AudioManager.play_sfx("error_deny", 0.0)
			return {"action": "none"}
		return {
			"action": "merge",
			"coord": selected_tile,
			"donor_type": highlighted_type,
			"cost": GameBalance.DEFENSE_COST
		}

	return {"action": "none"}

func handle_input(event: InputEvent) -> bool:
	if event.is_action_pressed("prev_defense"):
		cycle_defense(-1)
		AudioManager.play_sfx("ui_nav")
		return true
	elif event.is_action_pressed("next_defense"):
		cycle_defense(1)
		AudioManager.play_sfx("ui_nav")
		return true
	elif event.is_action_pressed("back"):
		if has_selection():
			clear_selection()
			return true

	if event is InputEventKey and event.pressed and not event.echo:
		if event.keycode == KEY_ESCAPE:
			if has_selection():
				clear_selection()
				return true
		elif event.keycode in [KEY_1, KEY_KP_1]:
			if event.ctrl_pressed and GameBalance.DEBUG_TOOLS_ENABLED:
				reset_board_requested.emit(1)
			else:
				set_highlighted_type(Defense.Type.TURRET)
			return true
		elif event.keycode in [KEY_2, KEY_KP_2]:
			if event.ctrl_pressed and GameBalance.DEBUG_TOOLS_ENABLED:
				reset_board_requested.emit(2)
			else:
				set_highlighted_type(Defense.Type.ARTILLERY)
			return true
		elif event.keycode in [KEY_3, KEY_KP_3]:
			if event.ctrl_pressed and GameBalance.DEBUG_TOOLS_ENABLED:
				reset_board_requested.emit(3)
			else:
				set_highlighted_type(Defense.Type.PYLON)
			return true
		elif event.keycode in [KEY_4, KEY_KP_4]:
			set_highlighted_type(Defense.Type.TESLA)
			return true
		elif event.keycode in [KEY_5, KEY_KP_5]:
			set_highlighted_type(Defense.Type.FLAK)
			return true

	# start_wave is intentionally not bound to Enter (see project.godot).
	if event.is_action_pressed("start_wave"):
		start_wave_requested.emit()
		return true

	return false

func try_click_hex(clicked_hex: Vector2i, _current_biomass: int = 999999, is_secondary: bool = false) -> Dictionary:
	## Map interaction is select-only (plus secondary recycle convenience while recycle exists).
	if dag == null:
		return {"action": "none"}

	var node = dag.get_node(clicked_hex)
	if node == null:
		if dag.cached_boundary.has(clicked_hex):
			return {"action": "inspect_fog", "coord": clicked_hex}
		return {"action": "none"}

	if node.type == HexDAG.NodeType.DEFENSE:
		if mutations_enabled and GameBalance.DEBUG_TOOLS_ENABLED and GameBalance.RECYCLE_ENABLED and (is_secondary or Input.is_action_pressed("recycle")):
			# Gamepad / explicit recycle action only — shift-click removed
			if dag.place_defense(clicked_hex, -1):
				AudioManager.play_sfx("defense_sell")
				clear_selection()
				return {
					"action": "recycle",
					"coord": clicked_hex,
					"refund": GameBalance.DEFENSE_COST
				}
		return {"action": "inspect", "coord": clicked_hex}

	if node.type in [HexDAG.NodeType.FOUNDATION, HexDAG.NodeType.CORE, HexDAG.NodeType.SPAWNER, HexDAG.NodeType.ROUTE]:
		return {"action": "inspect_tile", "coord": clicked_hex}

	return {"action": "none"}
