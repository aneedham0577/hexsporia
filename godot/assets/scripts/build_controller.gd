class_name BuildController
extends Node

## BuildController:
## Manages user selection, placement, and selling/removal of defenses.
## Interacts with the HexDAG domain model and notifies visual/combat systems.

signal selection_changed(defense_type: int)
signal defense_inspected(coord: Vector2i, defense: Defense)
signal start_wave_requested()
signal reset_board_requested(branches: int)

var dag: HexDAG
var selected_defense_type: int = -1 # -1 = None (deselected)
var inspected_coord: Vector2i = Vector2i(-999, -999)

func setup(p_dag: HexDAG) -> void:
	dag = p_dag

func select_defense(type_idx: int) -> void:
	# If inspecting a defense, selecting a dock card prepares it as an upgrade/merge donor!
	# Clicking an already selected defense deselects it
	if selected_defense_type == type_idx:
		selected_defense_type = -1
	else:
		selected_defense_type = type_idx
	selection_changed.emit(selected_defense_type)

func deselect() -> void:
	selected_defense_type = -1
	clear_inspected()
	selection_changed.emit(selected_defense_type)

func set_inspected(coord: Vector2i, defense: Defense) -> void:
	inspected_coord = coord
	defense_inspected.emit(coord, defense)

func clear_inspected() -> void:
	if inspected_coord == Vector2i(-999, -999):
		return
	inspected_coord = Vector2i(-999, -999)
	defense_inspected.emit(inspected_coord, null)

func cycle_defense(direction: int) -> void:
	if selected_defense_type == -1:
		selected_defense_type = Defense.Type.TURRET if direction > 0 else Defense.Type.FLAK
	else:
		selected_defense_type = (selected_defense_type + direction + 5) % 5
	selection_changed.emit(selected_defense_type)

func handle_input(event: InputEvent) -> bool:
	if event.is_action_pressed("prev_defense"):
		cycle_defense(-1)
		return true
	elif event.is_action_pressed("next_defense"):
		cycle_defense(1)
		return true

	if event is InputEventKey and event.pressed and not event.echo:
		if event.keycode == KEY_ESCAPE:
			if selected_defense_type != -1 or inspected_coord != Vector2i(-999, -999):
				deselect()
				return true
		elif event.keycode in [KEY_1, KEY_KP_1]:
			if event.ctrl_pressed:
				reset_board_requested.emit(1)
			else:
				select_defense(Defense.Type.TURRET)
			return true
		elif event.keycode in [KEY_2, KEY_KP_2]:
			if event.ctrl_pressed:
				reset_board_requested.emit(2)
			else:
				select_defense(Defense.Type.ARTILLERY)
			return true
		elif event.keycode in [KEY_3, KEY_KP_3]:
			if event.ctrl_pressed:
				reset_board_requested.emit(3)
			else:
				select_defense(Defense.Type.PYLON)
			return true
		elif event.keycode in [KEY_4, KEY_KP_4]:
			select_defense(Defense.Type.TESLA)
			return true
		elif event.keycode in [KEY_5, KEY_KP_5]:
			select_defense(Defense.Type.FLAK)
			return true
		elif event.keycode == KEY_ENTER or event.physical_keycode == KEY_ENTER or event.keycode == KEY_KP_ENTER or event.physical_keycode == KEY_KP_ENTER:
			start_wave_requested.emit()
			return true

	return false

func try_click_hex(clicked_hex: Vector2i, current_biomass: int = 999999, is_secondary: bool = false) -> Dictionary:
	if dag == null:
		return {"action": "none"}

	var node = dag.get_node(clicked_hex)
	if node == null:
		return {"action": "none"}

	# Clicking an existing defense:
	if node.type == HexDAG.NodeType.DEFENSE:
		# Secondary click (right click / shift-click): sell / recycle
		if is_secondary or Input.is_key_pressed(KEY_SHIFT):
			if dag.place_defense(clicked_hex, selected_defense_type):
				AudioManager.play_sfx("defense_sell")
				clear_inspected()
				return {
					"action": "sell",
					"coord": clicked_hex,
					"refund": GameBalance.DEFENSE_COST
				}
		else:
			# If a dock defense card is selected, merge it directly
			if selected_defense_type != -1:
				if current_biomass < GameBalance.DEFENSE_COST:
					AudioManager.play_sfx("error_deny", 0.0)
					return {"action": "none"}
				return {
					"action": "merge",
					"coord": clicked_hex,
					"donor_type": selected_defense_type,
					"cost": GameBalance.DEFENSE_COST
				}
			else:
				# No dock card selected -> SELECT / INSPECT this defense!
				return {
					"action": "inspect",
					"coord": clicked_hex
				}

	# Clicking ground: place defense or inspect empty foundation
	elif node.type == HexDAG.NodeType.GROUND:
		if is_secondary or selected_defense_type == -1:
			return {
				"action": "inspect_tile",
				"coord": clicked_hex
			}
		if current_biomass < GameBalance.DEFENSE_COST:
			AudioManager.play_sfx("error_deny", 0.0)
			return {"action": "none"}
		if dag.place_defense(clicked_hex, selected_defense_type):
			AudioManager.play_sfx("defense_place")
			return {
				"action": "place",
				"coord": clicked_hex,
				"defense_type": selected_defense_type,
				"cost": GameBalance.DEFENSE_COST
			}

	# Clicking Core, Spawner, or Path: inspect tile details
	elif node.type in [HexDAG.NodeType.CORE, HexDAG.NodeType.SPAWNER, HexDAG.NodeType.PATH]:
		return {
			"action": "inspect_tile",
			"coord": clicked_hex
		}

	elif inspected_coord != Vector2i(-999, -999):
		clear_inspected()

	return {"action": "none"}
