class_name HUD
extends CanvasLayer

signal defense_selected(type_index: int)
signal start_wave_requested()
signal time_scale_changed(new_scale: float)
signal reset_board_requested(branches: int)
signal add_biomass_requested(amount: int)
signal pause_toggled(is_paused: bool)
signal game_started()
signal resume_run_requested()
signal save_and_quit_requested()
signal restart_run_requested()
signal quit_to_menu_requested()
signal defense_recycle_requested(coord: Vector2i)
signal inspector_closed()

# Top Bar
@onready var spore_health_label: Label = $TopBar/Panel/VBox/CoreHealthLabel
@onready var spore_health_bar: ProgressBar = $TopBar/Panel/VBox/CoreHealthBar
@onready var wave_label: Label = $TopBar/Panel/VBox/HBoxStatus/WaveLabel
@onready var step_label: Label = $TopBar/Panel/VBox/HBoxStatus/StepLabel

# Menu / Pause Button
@onready var btn_menu: Button = $TopLeftControls/BtnMenu

# Side Defense Dock
@onready var btn_turret: Button = $DefenseDock/Panel/VBox/BtnTurret
@onready var btn_artillery: Button = $DefenseDock/Panel/VBox/BtnArtillery
@onready var btn_pylon: Button = $DefenseDock/Panel/VBox/BtnPylon
@onready var btn_tesla: Button = $DefenseDock/Panel/VBox/BtnTesla
@onready var btn_flak: Button = $DefenseDock/Panel/VBox/BtnFlak
@onready var btn_deselect: Button = $DefenseDock/Panel/VBox/BtnDeselect

# Bottom Wave Starter
@onready var btn_start_wave: Button = $BottomCenterBar/BtnStartWave

# Unified Tooltip
@onready var entity_tooltip: MarginContainer = $EntityTooltip
@onready var tooltip_title: Label = $EntityTooltip/Panel/VBox/Title
@onready var tooltip_stats: RichTextLabel = $EntityTooltip/Panel/VBox/StatsLabel
@onready var tooltip_action: RichTextLabel = $EntityTooltip/Panel/VBox/ActionPromptLabel

# Selected Defense Inspector Dock
@onready var inspector_dock: MarginContainer = $InspectorDock
@onready var inspector_title: Label = $InspectorDock/Panel/VBox/InspectorTitle
@onready var inspector_stats: RichTextLabel = $InspectorDock/Panel/VBox/InspectorStats
@onready var inspector_notice: RichTextLabel = $InspectorDock/Panel/VBox/UpgradeNotice
@onready var btn_sell_defense: Button = $InspectorDock/Panel/VBox/HBoxActions/BtnSell
@onready var btn_close_inspector: Button = $InspectorDock/Panel/VBox/HBoxActions/BtnCloseInspector
var inspected_defense_coord: Vector2i = Vector2i(-999, -999)
var inspected_attributes: DefenseAttributes = null

# Defeat / Game Over Overlay
var defeat_overlay: Control = null
var defeat_stats_label: Label = null
var btn_restart_run: Button = null
var btn_defeat_quit: Button = null

func show_defeat_screen(wave: int, biomass_harvested: int) -> void:
	if not defeat_overlay:
		_create_defeat_overlay()
	if defeat_stats_label:
		defeat_stats_label.text = "WAVES SURVIVED: %d\nTOTAL BIOMASS ACCUMULATED: %d\n\nCORE HEART INTEGRITY COMPROMISED." % [wave - 1, biomass_harvested]
	if defeat_overlay:
		defeat_overlay.visible = true

func hide_defeat_screen() -> void:
	if defeat_overlay:
		defeat_overlay.visible = false

func _create_defeat_overlay() -> void:
	defeat_overlay = Control.new()
	defeat_overlay.set_anchors_preset(Control.PRESET_FULL_RECT)
	defeat_overlay.process_mode = Node.PROCESS_MODE_ALWAYS
	
	var bg = ColorRect.new()
	bg.set_anchors_preset(Control.PRESET_FULL_RECT)
	bg.color = Color(0.04, 0.05, 0.08, 0.88)
	defeat_overlay.add_child(bg)
	
	var center = CenterContainer.new()
	center.set_anchors_preset(Control.PRESET_FULL_RECT)
	defeat_overlay.add_child(center)
	
	var panel = PanelContainer.new()
	panel.custom_minimum_size = Vector2(360, 240)
	center.add_child(panel)
	
	var vbox = VBoxContainer.new()
	vbox.add_theme_constant_override("separation", 16)
	panel.add_child(vbox)
	
	var title = Label.new()
	title.text = "REACTOR COMPROMISED"
	title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	title.add_theme_color_override("font_color", Color(0.95, 0.25, 0.25))
	title.add_theme_font_size_override("font_size", 20)
	vbox.add_child(title)
	
	defeat_stats_label = Label.new()
	defeat_stats_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	defeat_stats_label.add_theme_color_override("font_color", Color(0.85, 0.9, 0.95))
	defeat_stats_label.add_theme_font_size_override("font_size", 13)
	vbox.add_child(defeat_stats_label)
	
	var hbox = HBoxContainer.new()
	hbox.add_theme_constant_override("separation", 12)
	hbox.alignment = BoxContainer.ALIGNMENT_CENTER
	vbox.add_child(hbox)
	
	btn_restart_run = Button.new()
	btn_restart_run.text = " [ RESTART RUN ] "
	btn_restart_run.pressed.connect(func():
		hide_defeat_screen()
		restart_run_requested.emit()
	)
	hbox.add_child(btn_restart_run)
	
	btn_defeat_quit = Button.new()
	btn_defeat_quit.text = " [ QUIT TO MENU ] "
	btn_defeat_quit.pressed.connect(func():
		hide_defeat_screen()
		quit_to_menu_requested.emit()
	)
	hbox.add_child(btn_defeat_quit)
	
	add_child(defeat_overlay)
	defeat_overlay.visible = false
@onready var main_menu_overlay: Control = $MainMenuOverlay
@onready var btn_start_game: Button = $MainMenuOverlay/Center/Panel/VBox/BtnStartGame
@onready var btn_open_how_to_play: Button = $MainMenuOverlay/Center/Panel/VBox/BtnOpenHowToPlay
@onready var btn_quit_game: Button = $MainMenuOverlay/Center/Panel/VBox/BtnQuitGame

# Pause Menu Overlay
@onready var pause_menu_overlay: Control = $PauseMenuOverlay
@onready var btn_close_pause: Button = $PauseMenuOverlay/Center/Panel/VBox/HeaderHBox/BtnClose
@onready var pause_tabs: TabContainer = $PauseMenuOverlay/Center/Panel/VBox/Tabs
@onready var tick_rate_label: Label = $PauseMenuOverlay/Center/Panel/VBox/Tabs/Debug/Margin/VBox/SpeedLabel
@onready var tick_rate_slider: HSlider = $PauseMenuOverlay/Center/Panel/VBox/Tabs/Debug/Margin/VBox/TickRateSlider
@onready var btn_reset_1: Button = $PauseMenuOverlay/Center/Panel/VBox/Tabs/Debug/Margin/VBox/HBoxReset/BtnReset1
@onready var btn_reset_2: Button = $PauseMenuOverlay/Center/Panel/VBox/Tabs/Debug/Margin/VBox/HBoxReset/BtnReset2
@onready var btn_reset_3: Button = $PauseMenuOverlay/Center/Panel/VBox/Tabs/Debug/Margin/VBox/HBoxReset/BtnReset3
@onready var btn_add_biomass: Button = $PauseMenuOverlay/Center/Panel/VBox/Tabs/Debug/Margin/VBox/BtnAddBiomass

var buttons: Array[Button] = []
var selected_type: int = -1 # -1 = None / Deselected
var is_paused: bool = false
var has_started: bool = false

func _ready() -> void:
	var movement_toggle: CheckButton = $PauseMenuOverlay/Center/Panel/VBox/Tabs/Audio/MovementToggle
	movement_toggle.set_pressed_no_signal(AudioManager.enemy_movement_enabled)
	movement_toggle.toggled.connect(func(enabled: bool): AudioManager.set_enemy_movement_enabled(enabled))
	buttons = [btn_turret, btn_artillery, btn_pylon, btn_tesla, btn_flak]
	for i in range(buttons.size()):
		var idx = i
		buttons[i].pressed.connect(func():
			if selected_type == idx:
				select_defense(-1)
			else:
				select_defense(idx)
		)

	if btn_deselect:
		btn_deselect.pressed.connect(func():
			select_defense(-1)
		)

	if btn_start_wave:
		btn_start_wave.pressed.connect(func():
			start_wave_requested.emit()
		)

	if btn_sell_defense:
		btn_sell_defense.pressed.connect(func():
			if inspected_defense_coord != Vector2i(-999, -999):
				defense_recycle_requested.emit(inspected_defense_coord)
				close_inspector()
		)

	if btn_close_inspector:
		btn_close_inspector.pressed.connect(func():
			close_inspector()
		)

	# Main Menu Buttons
	if btn_start_game:
		if SaveManager.has_save_file():
			btn_start_game.text = " [ RESUME RUN ] "
			btn_start_game.pressed.connect(func():
				_on_start_game_pressed()
				resume_run_requested.emit()
			)
		else:
			btn_start_game.text = " [ NEW RUN ] "
			btn_start_game.pressed.connect(_on_start_game_pressed)
	if btn_open_how_to_play:
		btn_open_how_to_play.pressed.connect(func():
			if main_menu_overlay:
				main_menu_overlay.visible = false
			if pause_menu_overlay:
				pause_menu_overlay.visible = true
				if btn_close_pause:
					btn_close_pause.text = " [X] BACK "
				if pause_tabs:
					pause_tabs.current_tab = 0
		)
	if btn_quit_game:
		btn_quit_game.pressed.connect(func():
			get_tree().quit()
		)

	# Pause Menu Buttons
	if btn_menu:
		btn_menu.pressed.connect(toggle_pause)
	if btn_close_pause:
		btn_close_pause.pressed.connect(_on_close_pause_pressed)

	if tick_rate_slider:
		tick_rate_slider.value_changed.connect(_on_tick_rate_slider_changed)

	if btn_reset_1:
		btn_reset_1.pressed.connect(func():
			reset_board_requested.emit(1)
			toggle_pause()
		)
	if btn_reset_2:
		btn_reset_2.pressed.connect(func():
			reset_board_requested.emit(2)
			toggle_pause()
		)
	if btn_reset_3:
		btn_reset_3.pressed.connect(func():
			reset_board_requested.emit(3)
			toggle_pause()
		)
	if btn_add_biomass:
		btn_add_biomass.pressed.connect(func():
			add_biomass_requested.emit(500)
		)

	# Save & Quit Button in Pause Menu
	var btn_save_quit = Button.new()
	btn_save_quit.text = " [ SAVE & QUIT RUN ] "
	btn_save_quit.pressed.connect(func():
		toggle_pause()
		save_and_quit_requested.emit()
	)
	if btn_close_pause and btn_close_pause.get_parent():
		btn_close_pause.get_parent().add_child(btn_save_quit)
		btn_close_pause.get_parent().move_child(btn_save_quit, 0)

	update_selection(-1)

func _on_start_game_pressed() -> void:
	has_started = true
	if main_menu_overlay:
		main_menu_overlay.visible = false
	game_started.emit()

func _on_close_pause_pressed() -> void:
	if not has_started:
		# Return back to main menu
		if pause_menu_overlay:
			pause_menu_overlay.visible = false
		if main_menu_overlay:
			main_menu_overlay.visible = true
	else:
		toggle_pause()

func toggle_pause() -> void:
	if not has_started:
		return
	is_paused = !is_paused
	if pause_menu_overlay:
		pause_menu_overlay.visible = is_paused
		if btn_close_pause:
			btn_close_pause.text = " [X] RESUME "
	pause_toggled.emit(is_paused)

func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventKey and event.pressed and not event.echo:
		if event.keycode == KEY_ESCAPE:
			# 1. If pause menu is currently open, close it and resume play
			if pause_menu_overlay and pause_menu_overlay.visible:
				toggle_pause()
				get_viewport().set_input_as_handled()
				return
			# 2. If inspector dock is open, close it
			if inspector_dock and inspector_dock.visible:
				close_inspector()
				get_viewport().set_input_as_handled()
				return
			# 3. If a defense was selected from menu, clear it
			if selected_type != -1:
				select_defense(-1)
				get_viewport().set_input_as_handled()
				return
			# 4. If game hasn't started yet, close menu overlay
			if not has_started:
				_on_close_pause_pressed()
				get_viewport().set_input_as_handled()
				return
			# 5. Otherwise open pause menu
			if has_started:
				toggle_pause()
				get_viewport().set_input_as_handled()
				return

func _on_tick_rate_slider_changed(val: float) -> void:
	if tick_rate_label:
		var tps = int(round(val * float(GameBalance.TICKS_PER_SECOND)))
		tick_rate_label.text = "SIMULATION SPEED: %.1fx (%d TPS)" % [val, tps]
	time_scale_changed.emit(val)

func select_defense(idx: int) -> void:
	if selected_type != idx and idx != -1:
		AudioManager.play_sfx("ui_click", 0.0, 0.0)
	selected_type = idx
	update_selection(selected_type)
	defense_selected.emit(selected_type)

func update_selection(idx: int) -> void:
	selected_type = idx
	for i in range(buttons.size()):
		if i == selected_type:
			buttons[i].modulate = Color(1.25, 1.25, 0.45, 1.0)
		else:
			buttons[i].modulate = Color(0.85, 0.85, 0.9, 0.85)

func update_spore_health(current: int, max_hp: int, spore_count: int) -> void:
	if not spore_health_bar or not spore_health_label:
		return
	spore_health_bar.max_value = max_hp
	spore_health_bar.value = current
	var pct = int((float(current) / float(max(1, max_hp))) * 100.0)
	if current > 0:
		spore_health_label.text = "CORE: %d%% | ACTIVE SPAWNERS: %d" % [pct, spore_count]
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
		wave_label.text = "WAVE %d ACTIVE [INCOMING: %d | FOES: %d]" % [wave_num, remaining_spawns, enemies_active]
		wave_label.modulate = Color(1.0, 0.4, 0.4, 1.0)
		btn_start_wave.disabled = true
		btn_start_wave.text = "WAVE %d RUNNING" % wave_num
	else:
		wave_label.text = "BUILD PHASE - PREPARE FOR WAVE %d" % wave_num
		wave_label.modulate = Color(0.4, 1.0, 0.6, 1.0)
		btn_start_wave.disabled = false
		btn_start_wave.text = "[ENTER] START WAVE %d" % wave_num

func update_core_health(current: int, max_hp: int) -> void:
	update_spore_health(current, max_hp, 1)

func update_step_count(steps: int, biomass_amount: int = 100) -> void:
	if step_label:
		step_label.text = "STEP: %d  |  BIOMATTER: %d" % [steps, biomass_amount]

# ==============================================================================
# DEFENSE INSPECTOR & RPG STAT VISUAL METERS
# ==============================================================================

static func _make_stat_meter(val: float, max_val: float, fill_color: String = "#38bdf8", total_pips: int = 8) -> String:
	var filled_count = clampi(int(round((val / max_val) * total_pips)), 1, total_pips)
	var filled_str = "[color=%s]%s[/color]" % [fill_color, "■".repeat(filled_count)]
	var empty_str = "[color=#475569]%s[/color]" % "□".repeat(total_pips - filled_count)
	return filled_str + empty_str

static func _format_defense_stats_bbcode(attr: DefenseAttributes) -> String:
	var tps: float = float(GameBalance.TICKS_PER_SECOND)
	var lines: Array[String] = []

	# Visual Archetype Badge
	var badge = ""
	match attr.base_archetype:
		Defense.Type.TURRET:
			badge = "[color=#fef08a][KINETIC CORE][/color]"
		Defense.Type.ARTILLERY:
			badge = "[color=#fed7aa][SIEGE CORE][/color]"
		Defense.Type.PYLON:
			badge = "[color=#bae6fd][OPTICS CORE][/color]"
		Defense.Type.TESLA:
			badge = "[color=#e9d5ff][VOLTAIC CORE][/color]"
		Defense.Type.FLAK:
			badge = "[color=#fed7aa][SHRAPNEL CORE][/color]"
	lines.append(badge)

	# 1. Firepower
	var total_dmg = attr.damage * attr.burst_count
	var dmg_meter = _make_stat_meter(float(total_dmg), 200.0, "#fbbf24")
	if attr.burst_count > 1:
		lines.append("[b]FIREPOWER:[/b] %s %d [color=#94a3b8](%dx%d)[/color]" % [dmg_meter, total_dmg, attr.damage, attr.burst_count])
	else:
		lines.append("[b]FIREPOWER:[/b] %s %d" % [dmg_meter, total_dmg])

	# 2. Cadence (attacks per second)
	var cadence: float = tps / float(max(1, attr.inter_burst_cooldown_ticks))
	var cad_meter = _make_stat_meter(cadence, 6.0, "#34d399")
	lines.append("[b]CADENCE:  [/b] %s %.1f/s" % [cad_meter, cadence])

	# 3. Range
	var rng_meter = _make_stat_meter(attr.range_tiles, 8.0, "#38bdf8")
	var min_rng_txt = " [color=#f87171](Min %.1f)[/color]" % attr.min_range_tiles if attr.min_range_tiles > 0.0 else ""
	lines.append("[b]RANGE:    [/b] %s %.1f%s" % [rng_meter, attr.range_tiles, min_rng_txt])

	# Special Modules / Payloads
	var payload = attr.create_projectile_payload()
	if payload.pierce_count > 1:
		lines.append("[color=#c084fc]• Piercing Beam: %d targets[/color]" % payload.pierce_count)
	if payload.chain_count > 0:
		lines.append("[color=#38bdf8]• Voltaic Arc: jumps %d targets[/color]" % payload.chain_count)
	if payload.status_shock_duration_ticks > 0:
		lines.append("[color=#e0e7ff]• Shock Paralyze: 0.15s freeze[/color]")
	if payload.aoe_radius_tiles > 0.0:
		lines.append("[color=#fb923c]• Explosive Blast: %d dmg (%.1f tiles)[/color]" % [payload.aoe_damage, payload.aoe_radius_tiles])
	if payload.ground_hazard_type == "caltrop_spike":
		lines.append("[color=#f59e0b]• Caltrop Field: %d trap dmg[/color]" % payload.ground_hazard_damage)
	elif payload.ground_hazard_ticks > 0:
		lines.append("[color=#ef4444]• Ground Hazard: %.1fs burn[/color]" % (float(payload.ground_hazard_ticks) / tps))

	return "\n".join(lines)

func open_tile_inspector(coord: Vector2i, node: HexDAG.HexNode, spawner_type: int = 0) -> void:
	if not inspector_dock:
		return
	inspected_defense_coord = coord
	inspected_attributes = null

	if node.type == HexDAG.NodeType.CORE:
		inspector_title.text = "REACTOR CORE HEART"
		inspector_title.modulate = Color(0.3, 0.9, 1.0, 1.0)
		var lines: Array[String] = [
			"[b]STATUS:[/b] [color=#4ade80]OPERATIONAL[/color]",
			"[b]COORDINATES:[/b] (0, 0)",
			"[b]ROLE:[/b] Main power generator. Defend from all converging biological threats.",
			"[color=#ef4444]If Reactor reaches 0 HP, game is lost.[/color]"
		]
		inspector_stats.text = "\n".join(lines)
		inspector_notice.text = "[color=#94a3b8]Construct and merge defenses along flanking nodes to protect the core.[/color]"
		if btn_sell_defense:
			btn_sell_defense.visible = false
		inspector_dock.visible = true
	elif node.type == HexDAG.NodeType.SPAWNER:
		var type_name: String = "ACID SPAWNER"
		var color: Color = Color(0.4, 0.9, 0.3)
		var traits: String = "Spawns corrosive runners. Fast movement speed."
		if spawner_type == GameBalance.SpawnerType.MAGMA:
			type_name = "MAGMA SPAWNER"
			color = Color(1.0, 0.5, 0.2)
			traits = "Spawns dense volcanic tanks. High durability and resistance."
		elif spawner_type == GameBalance.SpawnerType.VOID:
			type_name = "VOID SPAWNER"
			color = Color(0.8, 0.4, 1.0)
			traits = "Spawns phase-shifter organisms capable of warping past defense lines."
		elif spawner_type == GameBalance.SpawnerType.CRYSTAL:
			type_name = "CRYSTAL SPAWNER"
			color = Color(0.2, 0.7, 1.0)
			traits = "Spawns heavy armored crystalline juggernauts with flat kinetic damage reduction."
		elif spawner_type == GameBalance.SpawnerType.SPORE:
			type_name = "SPORE SPAWNER"
			color = Color(0.9, 0.8, 0.2)
			traits = "Spawns high-speed vibrating spore runners that rapidly split upon defeat."

		inspector_title.text = type_name
		inspector_title.modulate = color
		var lines: Array[String] = [
			"[b]COORDINATES:[/b] (%d, %d)" % [coord.x, coord.y],
			"[b]STATUS:[/b] [color=#f87171]ACTIVE INCUBATOR[/color]",
			"[b]BIOLOGICAL TRAIT:[/b] %s" % traits
		]
		inspector_stats.text = "\n".join(lines)
		inspector_notice.text = "[color=#fde047]Enemies emerge periodically from this vector during active combat waves.[/color]"
		if btn_sell_defense:
			btn_sell_defense.visible = false
		inspector_dock.visible = true
	elif node.type == HexDAG.NodeType.GROUND:
		inspector_title.text = "EMPTY FOUNDATION HEX"
		inspector_title.modulate = Color(0.7, 0.8, 0.9, 1.0)
		var lines: Array[String] = [
			"[b]COORDINATES:[/b] (%d, %d)" % [coord.x, coord.y],
			"[b]TERRAIN:[/b] Stable Hex Bedrock",
			"[b]BUILD COST:[/b] 100 Biomass",
			"[color=#38bdf8]Select a defense type below or from the dock to construct.[/color]"
		]
		inspector_stats.text = "\n".join(lines)
		inspector_notice.text = "[color=#4ade80]Press 1-5 or click a tower on the left to place on this tile.[/color]"
		if btn_sell_defense:
			btn_sell_defense.visible = false
		inspector_dock.visible = true
	elif node.type == HexDAG.NodeType.PATH:
		inspector_title.text = "BIOLOGICAL TRAIL"
		inspector_title.modulate = Color(0.6, 0.6, 0.7, 1.0)
		var lines: Array[String] = [
			"[b]COORDINATES:[/b] (%d, %d)" % [coord.x, coord.y],
			"[b]TERRAIN:[/b] Invasive Slime Trail",
			"[b]USAGE:[/b] Path traversed by biological enemies.",
			"[color=#f59e0b]Flak Cannons deploy Area-Denial Spike Traps along this lane.[/color]"
		]
		inspector_stats.text = "\n".join(lines)
		inspector_notice.text = "[color=#94a3b8]Cannot build towers directly on active enemy path vectors.[/color]"
		if btn_sell_defense:
			btn_sell_defense.visible = false
		inspector_dock.visible = true

func open_inspector(coord: Vector2i, defense: Defense, donor_type: int = -1) -> void:
	if not inspector_dock or not is_instance_valid(defense) or defense.attributes == null:
		close_inspector()
		return

	inspected_defense_coord = coord
	inspected_attributes = defense.attributes

	inspector_title.text = "TIER %d: %s" % [inspected_attributes.merge_level, inspected_attributes.hybrid_title]
	match inspected_attributes.base_archetype:
		Defense.Type.TURRET:
			inspector_title.modulate = Color(1.0, 0.85, 0.35, 1.0)
		Defense.Type.ARTILLERY:
			inspector_title.modulate = Color(1.0, 0.5, 0.2, 1.0)
		Defense.Type.PYLON:
			inspector_title.modulate = Color(0.3, 0.85, 1.0, 1.0)
		Defense.Type.TESLA:
			inspector_title.modulate = Color(0.75, 0.45, 1.0, 1.0)
		Defense.Type.FLAK:
			inspector_title.modulate = Color(1.0, 0.65, 0.2, 1.0)

	inspector_stats.text = _format_defense_stats_bbcode(inspected_attributes)

	# Format upgrade notice / preview
	var preview_lines: Array[String] = []
	if donor_type != -1:
		if inspected_attributes.merge_level >= 3:
			preview_lines.append("[color=#ef4444][b]MAX TIER REACHED (Tier 3 Apex)[/b][/color]")
		else:
			var dummy_attr = DefenseAttributes.create_default(inspected_attributes.base_archetype)
			dummy_attr.donor_1 = inspected_attributes.donor_1
			dummy_attr.donor_2 = inspected_attributes.donor_2
			dummy_attr.merge_level = inspected_attributes.merge_level
			var donor_dummy = DefenseAttributes.create_default(donor_type)
			dummy_attr.merge_donor(donor_dummy)
			var cur_p = inspected_attributes.create_projectile_payload()
			var next_p = dummy_attr.create_projectile_payload()

			preview_lines.append("[color=#fde047][b]UPGRADE PREVIEW (100 Biomass):[/b][/color]")
			preview_lines.append("[color=#38bdf8]-> %s (Tier %d)[/color]\n" % [dummy_attr.hybrid_title, dummy_attr.merge_level])
			
			var stat_diffs: Array[String] = []
			if dummy_attr.damage != inspected_attributes.damage:
				var diff = dummy_attr.damage - inspected_attributes.damage
				var sign_str = "+%d" % diff if diff > 0 else "%d" % diff
				stat_diffs.append("  • [b]Damage:[/b]    %d -> [color=#4ade80]%d (%s)[/color]" % [inspected_attributes.damage, dummy_attr.damage, sign_str])
			if dummy_attr.burst_count != inspected_attributes.burst_count:
				var diff = dummy_attr.burst_count - inspected_attributes.burst_count
				var sign_str = "+%d" % diff if diff > 0 else "%d" % diff
				stat_diffs.append("  • [b]Volley:[/b]    %d -> [color=#4ade80]%d (%s shots)[/color]" % [inspected_attributes.burst_count, dummy_attr.burst_count, sign_str])
			if abs(dummy_attr.range_tiles - inspected_attributes.range_tiles) > 0.05:
				var diff = dummy_attr.range_tiles - inspected_attributes.range_tiles
				var sign_str = "+%.1f" % diff if diff > 0 else "%.1f" % diff
				stat_diffs.append("  • [b]Range:[/b]     %.1f -> [color=#4ade80]%.1f (%s tiles)[/color]" % [inspected_attributes.range_tiles, dummy_attr.range_tiles, sign_str])
			if next_p.aoe_radius_tiles > cur_p.aoe_radius_tiles:
				stat_diffs.append("  • [b]AoE Blast:[/b] [color=#4ade80]%.1f tiles (%d dmg)[/color]" % [next_p.aoe_radius_tiles, next_p.aoe_damage])
			if next_p.chain_count > cur_p.chain_count:
				stat_diffs.append("  • [b]Chain Arc:[/b]  [color=#4ade80]%d jumps[/color]" % next_p.chain_count)
			if next_p.status_shock_duration_ticks > cur_p.status_shock_duration_ticks:
				stat_diffs.append("  • [b]Shock Stun:[/b] [color=#4ade80]0.15s paralyze[/color]")
			if next_p.pierce_count > cur_p.pierce_count:
				stat_diffs.append("  • [b]Pierce:[/b]     [color=#4ade80]%d targets[/color]" % next_p.pierce_count)
			if cur_p.ground_hazard_type != "caltrop_spike" and next_p.ground_hazard_type == "caltrop_spike":
				stat_diffs.append("  • [b]Spikes:[/b]     [color=#4ade80]Caltrop Spike Trap Field[/color]")
			preview_lines.append("\n".join(stat_diffs))
	else:
		preview_lines.append("[color=#94a3b8]Select a defense card on the left dock to preview merge upgrade.[/color]")

	inspector_notice.text = "\n".join(preview_lines)
	inspector_dock.visible = true
	if btn_sell_defense:
		btn_sell_defense.visible = true
	# Hide general hover tooltip if inspector is open
	if entity_tooltip:
		entity_tooltip.visible = false

func close_inspector() -> void:
	if not inspector_dock or not inspector_dock.visible:
		return
	inspected_defense_coord = Vector2i(-999, -999)
	inspected_attributes = null
	inspector_dock.visible = false
	inspector_closed.emit()

# ==============================================================================
# HOVER TOOLTIPS (DEFENSES, ENEMIES, RESOURCE BLOBS/SPORES)
# ==============================================================================

func show_defense_tooltip(attr: DefenseAttributes, donor_type: int = -1) -> void:
	if not entity_tooltip or attr == null:
		return
	# If inspector dock is already open, suppress the floating hover tooltip to prevent visual clutter
	if inspector_dock and inspector_dock.visible:
		return

	var title_text = "TIER %d: %s" % [attr.merge_level, attr.hybrid_title]
	tooltip_title.text = title_text

	match attr.base_archetype:
		Defense.Type.TURRET:
			tooltip_title.modulate = Color(1.0, 0.85, 0.35, 1.0)
		Defense.Type.ARTILLERY:
			tooltip_title.modulate = Color(1.0, 0.5, 0.2, 1.0)
		Defense.Type.PYLON:
			tooltip_title.modulate = Color(0.3, 0.85, 1.0, 1.0)
		Defense.Type.TESLA:
			tooltip_title.modulate = Color(0.75, 0.45, 1.0, 1.0)
		Defense.Type.FLAK:
			tooltip_title.modulate = Color(1.0, 0.65, 0.2, 1.0)

	tooltip_stats.text = _format_defense_stats_bbcode(attr)

	# Merge preview prompt
	var preview_lines: Array[String] = []
	if donor_type != -1:
		if attr.merge_level >= 3:
			preview_lines.append("[color=#ef4444][b]MAX TIER REACHED (Tier 3 Apex)[/b][/color]")
		else:
			var dummy_attr = DefenseAttributes.create_default(attr.base_archetype)
			dummy_attr.donor_1 = attr.donor_1
			dummy_attr.donor_2 = attr.donor_2
			dummy_attr.merge_level = attr.merge_level
			var donor_dummy = DefenseAttributes.create_default(donor_type)
			dummy_attr.merge_donor(donor_dummy)
			var payload = attr.create_projectile_payload()
			var next_payload = dummy_attr.create_projectile_payload()

			preview_lines.append("[color=#fde047][b]Upgrade to Tier %d: %s (100 Biomass):[/b][/color]" % [dummy_attr.merge_level, dummy_attr.hybrid_title])
			if dummy_attr.burst_count > attr.burst_count:
				preview_lines.append("+ Volley burst: %d -> %d shots!" % [attr.burst_count, dummy_attr.burst_count])
			if dummy_attr.damage > attr.damage:
				preview_lines.append("+ Damage: %d -> %d" % [attr.damage, dummy_attr.damage])
			if dummy_attr.range_tiles > attr.range_tiles:
				preview_lines.append("+ Range: %.1f -> %.1f tiles" % [attr.range_tiles, dummy_attr.range_tiles])
			if next_payload.aoe_radius_tiles > payload.aoe_radius_tiles:
				preview_lines.append("+ AoE Blast: %.1f tiles (%d dmg)" % [next_payload.aoe_radius_tiles, next_payload.aoe_damage])
			if next_payload.chain_count > payload.chain_count:
				preview_lines.append("+ Chain Lightning: %d jumps" % next_payload.chain_count)
			if next_payload.status_shock_duration_ticks > payload.status_shock_duration_ticks:
				preview_lines.append("+ Shock Stun: 0.15s paralyzing freeze")
			if next_payload.pierce_count > payload.pierce_count:
				preview_lines.append("+ Pierce count: %d targets" % next_payload.pierce_count)
			if payload.ground_hazard_type != "caltrop_spike" and next_payload.ground_hazard_type == "caltrop_spike":
				preview_lines.append("+ Deploys lingering caltrop spike traps!")
	else:
		preview_lines.append("[color=#94a3b8]Click to select/inspect tower. Shift+Click to recycle.[/color]")

	tooltip_action.text = "\n".join(preview_lines)
	entity_tooltip.visible = true

func show_enemy_tooltip(enemy: Enemy) -> void:
	if not entity_tooltip or not is_instance_valid(enemy):
		return

	var type_display = "SLIME"
	match enemy.slime_type:
		"slime_acid":
			type_display = "ACID SLIME"
			tooltip_title.modulate = Color(0.4, 1.0, 0.4, 1.0)
		"slime_magma":
			type_display = "MAGMA SLIME"
			tooltip_title.modulate = Color(1.0, 0.5, 0.2, 1.0)
		"slime_void":
			type_display = "VOID SLIME"
			tooltip_title.modulate = Color(0.8, 0.4, 1.0, 1.0)

	tooltip_title.text = "LVL %d %s" % [enemy.level, type_display]

	var lines: Array[String] = []
	lines.append("[b]Health:[/b] %d / %d" % [enemy.health, enemy.max_health])
	lines.append("[b]Speed:[/b] %.1f tiles/sec" % enemy.speed)

	if enemy.slowdown_ticks > 0:
		lines.append("[color=#38bdf8][b]Slowed:[/b] -%d%% (%d ticks left)[/color]" % [int(enemy.slowdown_ratio * 100.0), enemy.slowdown_ticks])
	if enemy.poison_ticks > 0:
		lines.append("[color=#4ade80][b]Poisoned:[/b] %d dmg/tick (%d ticks left)[/color]" % [enemy.poison_dpt, enemy.poison_ticks])

	tooltip_stats.text = "\n".join(lines)

	var action_lines: Array[String] = []
	if enemy.slime_type == "slime_void":
		action_lines.append("[color=#c084fc]Trait: Teleports to evade artillery fire.[/color]")
	elif enemy.slime_type == "slime_magma":
		action_lines.append("[color=#fb923c]Trait: Heavy volcanic shell, high durability.[/color]")
	else:
		action_lines.append("[color=#4ade80]Trait: Fast corrosive swarm runner.[/color]")

	tooltip_action.text = "\n".join(action_lines)
	entity_tooltip.visible = true

func show_resource_blob_tooltip(blob: ResourceBlob) -> void:
	if not entity_tooltip or not is_instance_valid(blob):
		return

	tooltip_title.text = "BIOMASS SPORE"
	tooltip_title.modulate = Color(0.5, 0.9, 1.0, 1.0)

	var lines: Array[String] = []
	lines.append("[b]Integrity:[/b] %d / %d" % [blob.health, blob.max_health])
	lines.append("[b]Total Bounty:[/b] %d Biomatter" % blob.bounty_value)
	var remaining_bounty = blob.bounty_value - blob.harvested_amount
	lines.append("[b]Remaining Yield:[/b] %d Biomatter" % remaining_bounty)

	tooltip_stats.text = "\n".join(lines)

	var action_lines: Array[String] = []
	action_lines.append("[color=#38bdf8]Towers automatically target spores when no enemies are in range to harvest biomatter.[/color]")

	tooltip_action.text = "\n".join(action_lines)
	entity_tooltip.visible = true

func hide_tooltip() -> void:
	if entity_tooltip:
		entity_tooltip.visible = false

func hide_defense_tooltip() -> void:
	hide_tooltip()
