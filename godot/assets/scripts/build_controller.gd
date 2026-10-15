class_name BuildController
extends Node

## BuildController:
## Manages user selection, placement, and selling/removal of defenses.
## Interacts with the HexDAG domain model and notifies visual/combat systems.

signal defense_placed(coord: Vector2i, defense_type: int)
signal defense_sold(coord: Vector2i, defense_type: int)
signal selection_changed(defense_type: int)
signal start_wave_requested()
signal reset_board_requested(branches: int)

var dag: HexDAG
var selected_defense_type: int = Defense.Type.TURRET

func setup(p_dag: HexDAG) -> void:
	dag = p_dag

func select_defense(type_idx: int) -> void:
	selected_defense_type = type_idx
	selection_changed.emit(selected_defense_type)

func cycle_defense(direction: int) -> void:
	selected_defense_type = (selected_defense_type + direction + 3) % 3
	selection_changed.emit(selected_defense_type)

func handle_input(event: InputEvent) -> bool:
	if event.is_action_pressed("prev_defense"):
		cycle_defense(-1)
		return true
	elif event.is_action_pressed("next_defense"):
		cycle_defense(1)
		return true

	if event is InputEventKey and event.pressed and not event.echo:
		if event.keycode in [KEY_1, KEY_KP_1]:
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
		elif event.keycode == KEY_F or event.physical_keycode == KEY_F:
			start_wave_requested.emit()
			return true

	return false

func try_click_hex(clicked_hex: Vector2i, current_biomass: int = 999999) -> Dictionary:
	if dag == null:
		return {"action": "none"}

	var node = dag.get_node(clicked_hex)
	if node == null:
		return {"action": "none"}

	# Clicking an existing defense: sell / remove
	if node.type == HexDAG.NodeType.DEFENSE:
		if dag.place_defense(clicked_hex, selected_defense_type):
			AudioManager.play_sfx("defense_sell")
			defense_sold.emit(clicked_hex, selected_defense_type)
			return {
				"action": "sell",
				"coord": clicked_hex,
				"refund": GameBalance.DEFENSE_COST
			}

	# Clicking ground: place defense
	elif node.type == HexDAG.NodeType.GROUND:
		if current_biomass < GameBalance.DEFENSE_COST:
			return {"action": "none"}
		if dag.place_defense(clicked_hex, selected_defense_type):
			AudioManager.play_sfx("defense_place")
			defense_placed.emit(clicked_hex, selected_defense_type)
			return {
				"action": "place",
				"coord": clicked_hex,
				"defense_type": selected_defense_type,
				"cost": GameBalance.DEFENSE_COST
			}

	return {"action": "none"}
