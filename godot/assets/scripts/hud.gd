class_name HUD
extends CanvasLayer

signal defense_selected(type_index: int)
signal start_wave_requested()
signal time_scale_changed(new_scale: float)

@onready var spore_health_label: Label = $TopBar/VBox/CoreHealthLabel
@onready var spore_health_bar: ProgressBar = $TopBar/VBox/CoreHealthBar
@onready var wave_label: Label = $TopBar/VBox/WaveLabel
@onready var step_label: Label = $TopBar/VBox/StepLabel
@onready var btn_start_wave: Button = $BottomBar/HBox/BtnStartWave
@onready var btn_turret: Button = $BottomBar/HBox/BtnTurret
@onready var btn_artillery: Button = $BottomBar/HBox/BtnArtillery
@onready var btn_pylon: Button = $BottomBar/HBox/BtnPylon
@onready var shortcuts_panel: PanelContainer = $ShortcutsPanel
@onready var tick_rate_label: Label = $ShortcutsPanel/VBox/TickRateLabel
@onready var tick_rate_slider: HSlider = $ShortcutsPanel/VBox/TickRateSlider
@onready var defense_tooltip: MarginContainer = $DefenseTooltip
@onready var tooltip_title: Label = $DefenseTooltip/Panel/VBox/TowerTitle
@onready var tooltip_stats: RichTextLabel = $DefenseTooltip/Panel/VBox/StatsLabel
@onready var tooltip_preview: RichTextLabel = $DefenseTooltip/Panel/VBox/MergePreviewLabel

var buttons: Array[Button] = []
var selected_type: int = 0

func _ready() -> void:
	buttons = [btn_turret, btn_artillery, btn_pylon]
	for i in range(buttons.size()):
		var idx = i
		buttons[i].pressed.connect(func():
			select_defense(idx)
		)
	if btn_start_wave:
		btn_start_wave.pressed.connect(func():
			start_wave_requested.emit()
		)

	if tick_rate_slider:
		tick_rate_slider.value_changed.connect(_on_tick_rate_slider_changed)

	update_selection(0)

func _on_tick_rate_slider_changed(val: float) -> void:
	if tick_rate_label:
		var tps = int(round(val * float(GameBalance.TICKS_PER_SECOND)))
		tick_rate_label.text = "SPEED: %.1fx (%d TPS)" % [val, tps]
	time_scale_changed.emit(val)

func select_defense(idx: int) -> void:
	if selected_type != idx:
		AudioManager.play_sfx("defense_place", 0.04, -3.0)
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
		spore_health_label.text = "CORE INTEGRITY: %d%% | ACTIVE SPAWNERS: %d" % [pct, spore_count]
	else:
		spore_health_label.text = "CORE DESTROYED!"

	if pct > 60:
		spore_health_bar.modulate = Color(0.2, 0.9, 1.0, 1.0)
		spore_health_label.modulate = Color(0.9, 1.0, 1.0, 1.0)
	elif pct > 25:
		spore_health_bar.modulate = Color(1.0, 0.8, 0.2, 1.0)
		spore_health_label.modulate = Color(1.0, 0.85, 0.4, 1.0)
	else:
		spore_health_bar.modulate = Color(1.0, 0.25, 0.2, 1.0)
		spore_health_label.modulate = Color(1.0, 0.3, 0.3, 1.0)

func update_wave_status(wave_num: int, is_active: bool, remaining_spawns: int = 0, enemies_active: int = 0) -> void:
	if not wave_label or not btn_start_wave:
		return
	if is_active:
		wave_label.text = "WAVE %d ACTIVE | INCOMING: %d | FOES: %d" % [wave_num, remaining_spawns, enemies_active]
		wave_label.modulate = Color(1.0, 0.35, 0.35, 1.0)
		btn_start_wave.disabled = true
		btn_start_wave.text = "WAVE %d IN PROGRESS" % wave_num
	else:
		wave_label.text = "BUILD PHASE - PREPARE DEFENSES FOR WAVE %d" % wave_num
		wave_label.modulate = Color(0.4, 1.0, 0.6, 1.0)
		btn_start_wave.disabled = false
		btn_start_wave.text = "[F] START WAVE %d" % wave_num

# Backward-compatibility alias
func update_core_health(current: int, max_hp: int) -> void:
	update_spore_health(current, max_hp, 1)

func update_step_count(steps: int, biomass_amount: int = 100) -> void:
	if step_label:
		step_label.text = "STEP: %d  |  BIOMATTER: %d" % [steps, biomass_amount]

func show_defense_tooltip(attr: DefenseAttributes, donor_type: int = -1) -> void:
	if not defense_tooltip or attr == null:
		return

	var arch_name: String = "TURRET"
	match attr.base_archetype:
		Defense.Type.TURRET:
			arch_name = "TURRET" if attr.merge_level == 1 else "KINETIC HYBRID"
		Defense.Type.ARTILLERY:
			arch_name = "ARTILLERY" if attr.merge_level == 1 else "MORTAR HYBRID"
		Defense.Type.PYLON:
			arch_name = "PYLON" if attr.merge_level == 1 else "RESONANCE HYBRID"

	if tooltip_title:
		tooltip_title.text = "LVL %d %s" % [attr.merge_level, arch_name]

	var tps: float = float(GameBalance.TICKS_PER_SECOND)
	var cadence: float = tps / float(max(1, attr.cooldown_ticks))

	var lines: Array[String] = []
	lines.append("[b]Damage:[/b] %d" % attr.damage)
	lines.append("[b]Cadence:[/b] %.1f/s (%d ticks)" % [cadence, attr.cooldown_ticks])
	lines.append("[b]Range:[/b] %.1f tiles" % attr.range_tiles)

	if attr.pierce_count > 1:
		lines.append("[color=#c084fc][b]Pierce:[/b] %d targets[/color]" % attr.pierce_count)
	if attr.aoe_radius_tiles > 0.0:
		lines.append("[color=#fb923c][b]AoE:[/b] %d dmg (%.1f tiles)[/color]" % [attr.aoe_damage, attr.aoe_radius_tiles])
	if attr.slowdown_percent > 0.0:
		lines.append("[color=#38bdf8][b]Cryo Slow:[/b] %d%% (%.1fs)[/color]" % [int(attr.slowdown_percent * 100.0), float(attr.slowdown_duration_ticks) / tps])
	if attr.poison_damage_per_tick > 0:
		var total_poison = attr.poison_damage_per_tick * attr.poison_duration_ticks
		lines.append("[color=#4ade80][b]Poison DoT:[/b] %d dmg (%d/tick)[/color]" % [total_poison, attr.poison_damage_per_tick])

	if tooltip_stats:
		tooltip_stats.text = "\n".join(lines)

	# Merge preview prompt
	if tooltip_preview:
		var donor_label = "Turret"
		if donor_type == Defense.Type.ARTILLERY:
			donor_label = "Artillery"
		elif donor_type == Defense.Type.PYLON:
			donor_label = "Pylon"

		var preview_lines: Array[String] = []
		preview_lines.append("[color=#fde047][b]Merge with %s (100 Biomass):[/b][/color]" % donor_label)
		preview_lines.append("+%d Damage (Lvl %d -> %d)" % [GameBalance.MERGE_BONUS_DAMAGE, attr.merge_level, attr.merge_level + 1])
		if donor_type == Defense.Type.ARTILLERY and attr.aoe_radius_tiles == 0.0:
			preview_lines.append("+ AoE Blast Radius")
		elif donor_type == Defense.Type.PYLON and attr.slowdown_percent == 0.0:
			preview_lines.append("+ Cryo Slow Effect")
		elif donor_type == Defense.Type.TURRET:
			preview_lines.append("+ Higher Fire Rate")
		preview_lines.append("[color=#94a3b8][Shift+Click: Sell][/color]")

		tooltip_preview.text = "\n".join(preview_lines)

	defense_tooltip.visible = true

func hide_defense_tooltip() -> void:
	if defense_tooltip:
		defense_tooltip.visible = false
