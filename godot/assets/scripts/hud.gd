class_name HUD
extends CanvasLayer

signal defense_selected(type_index: int)
signal start_wave_requested()
signal time_scale_changed(new_scale: float)
signal reset_board_requested(branches: int)
signal add_biomass_requested(amount: int)
signal pause_toggled(is_paused: bool)
signal game_started()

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

# Main Menu Overlay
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

	# Main Menu Buttons
	if btn_start_game:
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
			if selected_type != -1:
				select_defense(-1)
				get_viewport().set_input_as_handled()
				return
			if not has_started:
				_on_close_pause_pressed()
				get_viewport().set_input_as_handled()
				return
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
# HOVER TOOLTIPS (DEFENSES, ENEMIES, RESOURCE BLOBS/SPORES)
# ==============================================================================

func show_defense_tooltip(attr: DefenseAttributes, donor_type: int = -1) -> void:
	if not entity_tooltip or attr == null:
		return

	var title_text = "TIER %d: %s" % [attr.merge_level, attr.hybrid_title]
	tooltip_title.text = title_text

	match attr.base_archetype:
		Defense.Type.TURRET:
			tooltip_title.modulate = Color(1.0, 0.85, 0.35, 1.0) # Amber
		Defense.Type.ARTILLERY:
			tooltip_title.modulate = Color(1.0, 0.5, 0.2, 1.0)   # Orange
		Defense.Type.PYLON:
			tooltip_title.modulate = Color(0.3, 0.85, 1.0, 1.0)  # Cyan
		Defense.Type.TESLA:
			tooltip_title.modulate = Color(0.75, 0.45, 1.0, 1.0) # Violet
		Defense.Type.FLAK:
			tooltip_title.modulate = Color(1.0, 0.65, 0.2, 1.0)  # Amber-Bronze

	var tps: float = float(GameBalance.TICKS_PER_SECOND)
	var lines: Array[String] = []

	if attr.burst_count > 1:
		lines.append("[b]Burst Volley:[/b] %d shots (delay %d ticks)" % [attr.burst_count, attr.intra_burst_ticks])
		lines.append("[b]Reload Cooldown:[/b] %.1fs (%d ticks)" % [float(attr.inter_burst_cooldown_ticks) / tps, attr.inter_burst_cooldown_ticks])
		lines.append("[b]Damage Per Shot:[/b] %d ([color=#fbbf24]%d total volley[/color])" % [attr.damage, attr.damage * attr.burst_count])
	else:
		var cadence: float = tps / float(max(1, attr.inter_burst_cooldown_ticks))
		lines.append("[b]Damage:[/b] %d" % attr.damage)
		lines.append("[b]Cadence:[/b] %.1f/s (%d ticks)" % [cadence, attr.inter_burst_cooldown_ticks])

	lines.append("[b]Range:[/b] %.1f tiles%s" % [attr.range_tiles, " (Min: %.1f)" % attr.min_range_tiles if attr.min_range_tiles > 0.0 else ""])

	var payload = attr.create_projectile_payload()
	if payload.pierce_count > 1:
		lines.append("[color=#c084fc][b]Piercing Lance:[/b] %d targets[/color]" % payload.pierce_count)
	if payload.chain_count > 0:
		lines.append("[color=#38bdf8][b]Tesla Chain:[/b] jumps to %d targets[/color]" % payload.chain_count)
	if payload.status_shock_duration_ticks > 0:
		lines.append("[color=#e0e7ff][b]Shock Stun:[/b] 0.15s paralyzing freeze[/color]")
	if payload.aoe_radius_tiles > 0.0:
		lines.append("[color=#fb923c][b]AoE Blast:[/b] %d dmg (%.1f tiles)[/color]" % [payload.aoe_damage, payload.aoe_radius_tiles])
	if payload.ground_hazard_type == "caltrop_spike":
		lines.append("[color=#f59e0b][b]Area Denial:[/b] seeds lingering caltrop spike traps (%d dmg)[/color]" % payload.ground_hazard_damage)
	elif payload.ground_hazard_ticks > 0:
		lines.append("[color=#ef4444][b]Crater Hazard:[/b] %.1fs ground burn[/color]" % (float(payload.ground_hazard_ticks) / tps))

	tooltip_stats.text = "\n".join(lines)

	# Merge preview prompt
	var preview_lines: Array[String] = []
	if donor_type != -1:
		if attr.merge_level >= 3:
			preview_lines.append("[color=#ef4444][b]MAX TIER REACHED (Tier 3 Apex)[/b][/color]")
		else:
			# Simulate next tier outcome
			var dummy_attr = DefenseAttributes.create_default(attr.base_archetype)
			dummy_attr.donor_1 = attr.donor_1
			dummy_attr.donor_2 = attr.donor_2
			dummy_attr.merge_level = attr.merge_level
			var donor_dummy = DefenseAttributes.create_default(donor_type)
			dummy_attr.merge_donor(donor_dummy)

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
		preview_lines.append("[color=#94a3b8]Select a defense on the left to merge into this tower.[/color]")

	preview_lines.append("[color=#cbd5e1][Shift+Click / RMB: Sell & Refund 100 Biomatter][/color]")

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
