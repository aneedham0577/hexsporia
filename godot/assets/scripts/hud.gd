class_name HUD
extends CanvasLayer

signal defense_selected(type_index: int)

@onready var spore_health_label: Label = $TopBar/VBox/CoreHealthLabel
@onready var spore_health_bar: ProgressBar = $TopBar/VBox/CoreHealthBar
@onready var step_label: Label = $TopBar/VBox/StepLabel
@onready var btn_turret: Button = $BottomBar/HBox/BtnTurret
@onready var btn_artillery: Button = $BottomBar/HBox/BtnArtillery
@onready var btn_pylon: Button = $BottomBar/HBox/BtnPylon
@onready var shortcuts_panel: PanelContainer = $ShortcutsPanel

var buttons: Array[Button] = []
var selected_type: int = 0

func _ready() -> void:
	buttons = [btn_turret, btn_artillery, btn_pylon]
	for i in range(buttons.size()):
		var idx = i
		buttons[i].pressed.connect(func():
			select_defense(idx)
		)
	update_selection(0)

func select_defense(idx: int) -> void:
	selected_type = idx
	update_selection(selected_type)
	defense_selected.emit(selected_type)

func update_selection(idx: int) -> void:
	selected_type = idx
	for i in range(buttons.size()):
		if i == selected_type:
			buttons[i].modulate = Color(1.25, 1.25, 0.45, 1.0)
		else:
			buttons[i].modulate = Color(0.75, 0.75, 0.8, 0.8)

func update_spore_health(current: int, max_hp: int, spore_count: int) -> void:
	if not spore_health_bar or not spore_health_label:
		return
	spore_health_bar.max_value = max_hp
	spore_health_bar.value = current
	var pct = int((float(current) / float(max(1, max_hp))) * 100.0)
	if current > 0:
		spore_health_label.text = "SPORES ACTIVE: %d | INTEGRITY: %d%%" % [spore_count, pct]
	else:
		spore_health_label.text = "ALL SPORES OVERRUN!"

	if pct > 60:
		spore_health_bar.modulate = Color(0.2, 0.9, 1.0, 1.0)
		spore_health_label.modulate = Color(0.9, 1.0, 1.0, 1.0)
	elif pct > 25:
		spore_health_bar.modulate = Color(1.0, 0.8, 0.2, 1.0)
		spore_health_label.modulate = Color(1.0, 0.85, 0.4, 1.0)
	else:
		spore_health_bar.modulate = Color(1.0, 0.25, 0.2, 1.0)
		spore_health_label.modulate = Color(1.0, 0.3, 0.3, 1.0)

# Backward-compatibility alias
func update_core_health(current: int, max_hp: int) -> void:
	update_spore_health(current, max_hp, 1)

func update_step_count(steps: int) -> void:
	if step_label:
		step_label.text = "STEP: %d" % steps
