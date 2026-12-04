class_name HUD
extends CanvasLayer

signal defense_selected(type_index: int) ## highlighted type only
signal confirm_action_requested()
signal start_wave_requested()
signal time_scale_changed(new_scale: float)
signal reset_board_requested(branches: int)
signal add_biomass_requested(amount: int)
signal pause_toggled(is_paused: bool)
signal game_started()
signal resume_run_requested()
signal save_and_quit_requested()
@warning_ignore("unused_signal")
signal restart_run_requested()
signal quit_to_menu_requested()
signal defense_recycle_requested(coord: Vector2i)
signal inspector_closed()
signal board_nav_mode_changed(enabled: bool)
signal mouse_hidden
signal abandon_run_requested()
signal reset_all_data_requested()
signal reset_game_over_requested()
signal crt_toggled(enabled: bool)
signal run_selected(run_id: String)
signal new_run_requested(run_name: String, seed_text: String)

const WEAPON_NAMES := ["TURRET", "ARTILLERY", "PYLON", "TESLA", "FLAK"]
const WEAPON_ROLES := [
	"Kinetic DPS — single-target fire",
	"Siege lob — AoE mortar with min range",
	"Pierce beam — lane clear optics",
	"Chain shock — voltaic crowd control",
	"Shrapnel + route spikes — swarm denial",
]
const DEFENSE_ICON_SHEETS := [
	"res://assets/sprites/ui_icon_tower_turret/sheet.png",
	"res://assets/sprites/ui_icon_tower_artillery/sheet.png",
	"res://assets/sprites/ui_icon_tower_pylon/sheet.png",
	"res://assets/sprites/ui_icon_tower_tesla/sheet.png",
	"res://assets/sprites/ui_icon_tower_flak/sheet.png",
]

const CONTEXT_HIDDEN_X := 380.0
const CONTEXT_VISIBLE_X := -24.0
const STAT_BAR_LABELS := [
	"DAMAGE", "BURSTS", "FIRE RATE", "RANGE", "MIN RANGE",
	"PIERCE", "CHAIN", "BLAST", "SPIKE DAMAGE",
]

var is_run_in_progress: bool = false

@onready var core_health_label: Label = $TopBar/Panel/VBox/CoreHealthLabel
@onready var core_health_bar: ProgressBar = $TopBar/Panel/VBox/CoreHealthBar
@onready var wave_label: Label = $TopBar/Panel/VBox/HBoxStatus/WaveLabel
@onready var biomass_label: Label = $TopBar/Panel/VBox/HBoxStatus/BiomassLabel
@onready var btn_start_wave: Button = $TopBar/Panel/VBox/HBoxStatus/BtnStartWave
@onready var btn_menu: Button = $TopLeftControls/BtnMenu

@onready var type_picker: HBoxContainer = $ContextRail/Panel/VBox/TypePicker
@onready var btn_turret: Button = $ContextRail/Panel/VBox/TypePicker/BtnTurret
@onready var btn_artillery: Button = $ContextRail/Panel/VBox/TypePicker/BtnArtillery
@onready var btn_pylon: Button = $ContextRail/Panel/VBox/TypePicker/BtnPylon
@onready var btn_tesla: Button = $ContextRail/Panel/VBox/TypePicker/BtnTesla
@onready var btn_flak: Button = $ContextRail/Panel/VBox/TypePicker/BtnFlak
@onready var build_bar: MarginContainer = $BuildBar

@onready var context_rail: MarginContainer = $ContextRail
@onready var inspector_dock: MarginContainer = $ContextRail
@onready var inspector_title: Label = $ContextRail/Panel/VBox/HeaderHBox/InspectorTitle
@onready var inspector_stats: RichTextLabel = $ContextRail/Panel/VBox/InspectorStats
@onready var stats_bars: VBoxContainer = $ContextRail/Panel/VBox/StatsBars
@onready var inspector_notice: RichTextLabel = $ContextRail/Panel/VBox/UpgradeNotice
@onready var btn_confirm: Button = $ContextRail/Panel/VBox/BtnConfirm
@onready var btn_recycle_defense: Button = $ContextRail/Panel/VBox/BtnRecycle
@onready var btn_close_inspector: Button = $ContextRail/Panel/VBox/HeaderHBox/BtnCloseInspector

var inspected_defense_coord: Vector2i = Vector2i.ZERO
var _has_inspected_defense: bool = false
var inspected_attributes: DefenseAttributes = null
var _context_open: bool = false
var _confirm_enabled: bool = false
var _spike_counts: Dictionary = {}
var current_biomass: int = 0
var selected_type: int = 0
var _context_mode: String = "none" # ground | defense | info
var _stat_bar_rows: Array[StatCompareBar] = []

@onready var defeat_overlay: Control = $DefeatMenuOverlay
@onready var defeat_stats_label: RichTextLabel = %StatsLabel
@onready var btn_restart_run: Button = %BtnRestartRun
@onready var btn_defeat_quit: Button = %BtnQuitToMenu

@onready var main_menu_overlay: Control = $MainMenuOverlay
@onready var main_menu_center: Control = $MainMenuOverlay/Center
@onready var btn_start_game: Button = $MainMenuOverlay/Center/Panel/VBox/BtnStartGame
@onready var btn_resume_run: Button = $MainMenuOverlay/Center/Panel/VBox/BtnResumeRun
@onready var btn_open_how_to_play: Button = $MainMenuOverlay/Center/Panel/VBox/BtnOpenHowToPlay
@onready var btn_quit_game: Button = $MainMenuOverlay/Center/Panel/VBox/BtnQuitGame
@onready var logo_texture: TextureRect = $MainMenuOverlay/Center/Panel/VBox/LogoTexture

@onready var pause_menu_overlay: Control = $PauseMenuOverlay
@onready var pause_dark_backdrop: ColorRect = $PauseMenuOverlay/DarkBackdrop
@onready var pause_title: Label = $PauseMenuOverlay/Center/Panel/VBox/HeaderHBox/Title
@onready var btn_close_pause: Button = $PauseMenuOverlay/Center/Panel/VBox/HeaderHBox/BtnClose
@onready var pause_tabs: TabContainer = $PauseMenuOverlay/Center/Panel/VBox/Tabs
var btn_save_quit: Button = null
var options_from_menu: bool = false
var _pause_focusables: Array[Control] = []
@onready var tick_rate_label: Label = $PauseMenuOverlay/Center/Panel/VBox/Tabs/Debug/DebugPad/DebugInner/SpeedLabel
@onready var tick_rate_slider: HSlider = $PauseMenuOverlay/Center/Panel/VBox/Tabs/Debug/DebugPad/DebugInner/TickRateSlider
@onready var btn_reset_1: Button = $PauseMenuOverlay/Center/Panel/VBox/Tabs/Debug/DebugPad/DebugInner/HBoxReset/BtnReset1
@onready var btn_reset_2: Button = $PauseMenuOverlay/Center/Panel/VBox/Tabs/Debug/DebugPad/DebugInner/HBoxReset/BtnReset2
@onready var btn_reset_3: Button = $PauseMenuOverlay/Center/Panel/VBox/Tabs/Debug/DebugPad/DebugInner/HBoxReset/BtnReset3
@onready var btn_add_biomass: Button = $PauseMenuOverlay/Center/Panel/VBox/Tabs/Debug/DebugPad/DebugInner/BtnAddBiomass

var buttons: Array[Button] = []
var is_paused: bool = false
var has_started: bool = false
var is_wave_active: bool = false
var is_game_over_inspect: bool = false
var run_seed_display: int = 0
var _menu_buttons_wired: bool = false
var _ui_ready: bool = false
var _btn_statistics: Button
var _view_summary_button: Button
var _reset_game_over_button: Button
var _menu_capture_mode: bool = false
var _menu_capture_visibility: Dictionary = {}
var _menu_capture_panel_style: StyleBox
var _menu_capture_panel_size: Vector2
var _last_defeat_stats: Dictionary = {}
var _wave_resource_remaining: int = 0
var _wave_resource_total: int = 0
var _resource_remaining: Dictionary = {}
var _resource_totals: Dictionary = {}
var _reset_data_button: Button
var _enemy_stats_container: VBoxContainer
var _enemy_profile_label: RichTextLabel
var _enemy_potential_damage_label: Label
var _enemy_stat_rows: Array[StatCompareBar] = []
var _enemy_profiles: Dictionary = {}
var _enemy_stat_bounds: Dictionary = {}
var _resource_yield_label: RichTextLabel
var _resource_yields: Dictionary = {}
var _resource_wave: int = 1
var _resource_wave_active: bool = false
var _inspected_tile_type: int = -1
var _statistics_tabs: TabContainer
var _statistics_labels: Array[GridContainer] = []
var _context_tween: Tween = null
var _ui_nav_enabled: bool = false
var _last_input_was_mouse: bool = false
var board_focus_proxy: Control = null
var _logo_frames: Array[Texture2D] = []
var _logo_frame_i: int = 0
var _logo_frame_timer: float = 0.0
const LOGO_FPS := 30.0
const LOGO_FRAMES_PATH := "res://assets/animations/ui_logo_hexsporia.tres"

var _tutorial_panel: PanelContainer = null
var _tutorial_title: Label = null
var _tutorial_body: RichTextLabel = null
var _tutorial_btn_next: Button = null
var _tutorial_btn_skip: Button = null
var _btn_reset_tutorial: Button = null
var _btn_reset_bindings: Button = null
var _listening_action: String = ""
var _listening_slot: String = ""
var _listening_button: Button = null
var _rebind_kbm_buttons: Array[Button] = []
var _rebind_pad_buttons: Array[Button] = []
var _focus_scroll: Node = null
var _abandon_overlay: Control = null
var _abandon_return_focus: Control = null
var _tab_hint_rtl: RichTextLabel = null
var _tutorial_step: int = 0
const TUTORIAL_STEPS := [
	{
		"title": "TACTICAL BRIEFING (1/4) — SELECT TILE",
		"body": "Click, press [b]Space[/b], or press Gamepad [b]A[/b] on any green [color=#4ade80]foundation[/color] hex to inspect it.",
	},
	{
		"title": "TACTICAL BRIEFING (2/4) — PLACE DEFENSE",
		"body": "Choose a defense with [b]1–5[/b], [b]Q/E[/b], or [b]LB/RB[/b], then press [b]CONFIRM[/b] ([b]Enter[/b] / [b]A[/b]) to deploy.",
	},
	{
		"title": "TACTICAL BRIEFING (3/4) — MERGE DEFENSE",
		"body": "Select an existing defense and merge a donor defense into it to evolve hybrid traits (up to [color=#facc15]tier 3[/color]).",
	},
	{
		"title": "TACTICAL BRIEFING (4/4) — START WAVE",
		"body": "Press [b]START WAVE[/b] ([b]F[/b] / [b]X[/b]) when ready. [color=#94a3b8]Note: Save & Quit is only available between waves.[/color]",
	},
]

func show_defeat_screen(stats: Dictionary) -> void:
	_last_defeat_stats = stats.duplicate(true)
	_close_abandon_confirmation(false)
	is_game_over_inspect = true
	is_run_in_progress = false
	is_wave_active = false
	is_paused = false
	if pause_menu_overlay:
		pause_menu_overlay.visible = false
	if _tutorial_panel:
		_tutorial_panel.visible = false
	var wave = int(stats.get("wave", 1))
	var biomass_remaining = int(stats.get("biomass", 0))
	var kills = int(stats.get("kills", 0))
	var run_time = float(stats.get("run_time", 0.0))
	var seed_val = int(stats.get("run_seed", run_seed_display))
	var mins = int(run_time / 60.0)
	var secs = int(run_time) % 60
	if defeat_stats_label:
		var rows := [
			["Wave reached", str(wave), "#38bdf8"],
			["Waves completed", str(stats.get("waves_completed", 0)), "#f8fafc"],
			["Enemies defeated", str(kills), "#f8fafc"],
			["Biomass remaining", str(biomass_remaining), "#4ade80"],
			["Biomass collected", str(stats.get("biomass_collected", 0)), "#4ade80"],
			["Defenses placed", str(stats.get("defenses_placed", 0)), "#f8fafc"],
			["Time played", "%02d:%02d" % [mins, secs], "#f8fafc"],
		]
		if GameBalance.DEBUG_TOOLS_ENABLED:
			rows.append(["Seed", str(seed_val), "#cbd5e1"])
		var summary := "[b][color=#38bdf8]SUMMARY[/color][/b]\n\n[table=2]"
		for row in rows:
			summary += "[cell expand=1][color=#94a3b8]%s[/color][/cell][cell expand=1][color=%s][b]%s[/b][/color][/cell]" % [str(row[0]).to_upper(), row[2], row[1]]
		defeat_stats_label.text = summary + "[/table]"

	if defeat_overlay:
		defeat_overlay.visible = true
	if btn_restart_run:
		_auto_focus(btn_restart_run)

var _ui_sfx_ready: bool = false

func _attach_button_sfx(btn: Button) -> void:
	if btn == null or btn.get_meta("sfx_wired", false):
		return
	btn.set_meta("sfx_wired", true)
	var press_sfx := "ui_select"
	if btn == btn_confirm or btn == btn_start_game or btn.text in ["PLAY", "CREATE & PLAY", "CONFIRM"]:
		press_sfx = "ui_confirm"
	elif btn == btn_close_inspector or btn.text in ["BACK", "CLOSE", "EXIT TO MENU"]:
		press_sfx = "ui_back"
	# Committed actions and close handlers own their semantic feedback.
	if btn != btn_confirm and btn != btn_close_inspector and btn != btn_close_pause and btn != btn_add_biomass:
		btn.pressed.connect(func(): AudioManager.play_sfx(press_sfx))
	var nav_cb := func():
		if _ui_sfx_ready and btn.visible and not btn.disabled:
			AudioManager.play_sfx("ui_nav")
	btn.focus_entered.connect(nav_cb)
	btn.mouse_entered.connect(nav_cb)

func _attach_tab_sfx(node: Node) -> void:
	if node == null or node.get_meta("sfx_wired", false):
		return
	node.set_meta("sfx_wired", true)
	if node is TabContainer:
		node.tab_changed.connect(func(_idx: int):
			if _ui_sfx_ready and node.visible:
				AudioManager.play_sfx("ui_select")
		)
	elif node is TabBar:
		node.tab_changed.connect(func(_idx: int):
			if _ui_sfx_ready and node.visible:
				AudioManager.play_sfx("ui_select")
		)
		node.tab_hovered.connect(func(_idx: int):
			if _ui_sfx_ready and node.visible:
				AudioManager.play_sfx("ui_nav")
		)

func _attach_control_sfx(node: Control) -> void:
	if node == null or node.get_meta("sfx_wired", false):
		return
	node.set_meta("sfx_wired", true)
	var nav_cb := func():
		if _ui_sfx_ready and node.visible:
			AudioManager.play_sfx("ui_nav")
	node.focus_entered.connect(nav_cb)
	node.mouse_entered.connect(nav_cb)
	if node is Slider:
		node.drag_ended.connect(func(_changed: bool):
			if _ui_sfx_ready and node.visible:
				AudioManager.play_sfx("ui_select")
		)

func _wire_ui_button_sfx() -> void:
	for node in find_children("*", "Button", true, false):
		if node is Button:
			_attach_button_sfx(node)
	for node in find_children("*", "TabContainer", true, false):
		_attach_tab_sfx(node)
	for node in find_children("*", "TabBar", true, false):
		_attach_tab_sfx(node)
	for node in find_children("*", "Slider", true, false):
		if node is Control:
			_attach_control_sfx(node)
	for node in find_children("*", "LineEdit", true, false):
		if node is Control:
			_attach_control_sfx(node)
	if not get_tree().node_added.is_connected(_on_tree_node_added_sfx):
		get_tree().node_added.connect(_on_tree_node_added_sfx)
	set_deferred("_ui_sfx_ready", true)

func _on_tree_node_added_sfx(node: Node) -> void:
	if not is_ancestor_of(node):
		return
	if node is Button:
		_attach_button_sfx(node)
	elif node is TabContainer or node is TabBar:
		_attach_tab_sfx(node)
	elif node is Slider or node is LineEdit:
		_attach_control_sfx(node)

func hide_defeat_screen() -> void:
	if defeat_overlay:
		defeat_overlay.visible = false

func _setup_defeat_overlay() -> void:
	_wire_ui_button_sfx()
	defeat_stats_label.add_theme_constant_override("table_h_separation", 32)
	if btn_restart_run:
		btn_restart_run.pressed.connect(func():
			hide_defeat_screen()
			is_game_over_inspect = true
			get_tree().paused = false
			is_wave_active = false
			if btn_start_wave:
				btn_start_wave.disabled = true
				btn_start_wave.visible = false
			if btn_confirm:
				btn_confirm.disabled = true
				btn_confirm.visible = false
			if btn_recycle_defense:
				btn_recycle_defense.disabled = true
			focus_board()
		)
	if btn_defeat_quit:
		btn_defeat_quit.pressed.connect(func():
			hide_defeat_screen()
			quit_to_menu_requested.emit()
		)
	if btn_restart_run and btn_defeat_quit:
		btn_restart_run.focus_neighbor_right = btn_defeat_quit.get_path()
		btn_defeat_quit.focus_neighbor_left = btn_restart_run.get_path()
		btn_restart_run.focus_next = btn_defeat_quit.get_path()
		btn_restart_run.focus_previous = btn_defeat_quit.get_path()
		btn_defeat_quit.focus_next = btn_restart_run.get_path()
		btn_defeat_quit.focus_previous = btn_restart_run.get_path()
	if defeat_stats_label and btn_restart_run and btn_defeat_quit:
		defeat_stats_label.focus_next = btn_restart_run.get_path()
		defeat_stats_label.focus_previous = btn_defeat_quit.get_path()
		defeat_stats_label.focus_neighbor_bottom = btn_restart_run.get_path()
		btn_restart_run.focus_previous = defeat_stats_label.get_path()
		btn_defeat_quit.focus_next = defeat_stats_label.get_path()
		btn_restart_run.focus_neighbor_top = defeat_stats_label.get_path()
		btn_defeat_quit.focus_neighbor_top = defeat_stats_label.get_path()

func _ready() -> void:
	# Must keep processing while tree is paused so ESC can unpause / menus stay live.
	process_mode = Node.PROCESS_MODE_ALWAYS

	var movement_toggle: CheckButton = $PauseMenuOverlay/Center/Panel/VBox/Tabs/Audio/AudioPad/AudioInner/MovementToggle
	if movement_toggle:
		movement_toggle.visible = false

	buttons = [btn_turret, btn_artillery, btn_pylon, btn_tesla, btn_flak]
	_setup_defense_icons()
	for i in range(buttons.size()):
		var idx = i
		buttons[i].pressed.connect(func(): select_defense(idx))

	if btn_start_wave:
		btn_start_wave.pressed.connect(func(): start_wave_requested.emit())
	if btn_confirm:
		btn_confirm.pressed.connect(func(): confirm_action_requested.emit())
	if btn_recycle_defense:
		btn_recycle_defense.pressed.connect(func():
			if _has_inspected_defense:
				defense_recycle_requested.emit(inspected_defense_coord)
				close_inspector()
		)
	if btn_close_inspector:
		btn_close_inspector.pressed.connect(func(): close_inspector())

	_setup_board_focus_proxy()
	_setup_focus_neighbors()
	_setup_main_menu_buttons()
	_setup_defeat_overlay()
	_setup_menu_headers()
	_try_load_logo()
	set_process(true)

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
		btn_add_biomass.pressed.connect(func(): add_biomass_requested.emit(10000))

	btn_save_quit = Button.new()
	btn_save_quit.text = "SAVE & QUIT RUN"
	btn_save_quit.custom_minimum_size = Vector2(0, 40)
	btn_save_quit.pressed.connect(func():
		if is_wave_active:
			call("_confirm_abandon_run")
		else:
			toggle_pause()
			save_and_quit_requested.emit()
	)
	if btn_close_pause and btn_close_pause.get_parent():
		btn_close_pause.get_parent().add_child(btn_save_quit)
		btn_close_pause.get_parent().move_child(btn_save_quit, 0)

	if pause_tabs and not pause_tabs.tab_changed.is_connected(_on_pause_tab_changed):
		pause_tabs.tab_changed.connect(_on_pause_tab_changed)
	if pause_tabs and not GameBalance.DEBUG_TOOLS_ENABLED:
		for ti in range(pause_tabs.get_tab_count()):
			if pause_tabs.get_tab_title(ti) == "Debug":
				pause_tabs.set_tab_hidden(ti, true)
				break
	_setup_stat_bars()
	_setup_general_tab()
	_setup_statistics()
	_setup_reset_data_button()
	_setup_resource_yield_label()
	_setup_enemy_stat_bars()
	_rebuild_controls_panel()
	_rebuild_audio_panel()
	_setup_video_tab()
	_setup_pause_tab_hint()
	_setup_tutorial_panel()
	_focus_scroll = preload("res://assets/scripts/focus_scroll.gd").new()
	add_child(_focus_scroll)
	var ir := get_node_or_null("/root/InputRouter")
	if ir:
		ir.input_device_changed.connect(func(_d, _f): _refresh_input_prompts())
		ir.bindings_changed.connect(func():
			_rebuild_controls_panel()
			_refresh_input_prompts()
		)
	_collect_pause_focusables()
	_wire_pause_focus_chain()
	update_selection(0)
	_set_recycle_slot(false)
	_set_stats_bars_visible(false)
	_set_context_visible(false, true)
	_set_play_chrome_visible(false)
	if has_node("TopBar"):
		$TopBar.offset_top += 12.0
		$TopBar.offset_bottom += 12.0
	if has_node("TopLeftControls"):
		$TopLeftControls.offset_top += 12.0
		$TopLeftControls.offset_bottom += 12.0
	_refresh_input_prompts()
	_uppercase_ui_captions(self)
	_ui_ready = true
	call_deferred("_focus_main_menu_default")

func _setup_defense_icons() -> void:
	for i in range(mini(buttons.size(), DEFENSE_ICON_SHEETS.size())):
		if not ResourceLoader.exists(DEFENSE_ICON_SHEETS[i]):
			continue
		var tex: Texture2D = load(DEFENSE_ICON_SHEETS[i])
		if tex == null:
			continue
		var atlas := AtlasTexture.new()
		atlas.atlas = tex
		var fh := tex.get_height()
		atlas.region = Rect2(0, 0, fh, fh)
		buttons[i].icon = atlas
		buttons[i].expand_icon = true
		buttons[i].icon_alignment = HORIZONTAL_ALIGNMENT_CENTER
		buttons[i].add_theme_constant_override("icon_max_width", 36)
		buttons[i].text = ""

func _setup_main_menu_buttons() -> void:
	if btn_resume_run:
		btn_resume_run.visible = false
	if btn_start_game:
		btn_start_game.text = "PLAY"
	_wire_main_menu_focus_chain()
	if _menu_buttons_wired:
		return
	_menu_buttons_wired = true
	if btn_resume_run:
		btn_resume_run.pressed.connect(_on_resume_pressed)
	if btn_start_game:
		btn_start_game.pressed.connect(_on_start_game_pressed)
	if btn_open_how_to_play:
		btn_open_how_to_play.pressed.connect(open_options_from_main_menu)
	if btn_quit_game:
		btn_quit_game.pressed.connect(func(): get_tree().quit())

func _focus_main_menu_default() -> void:
	# Do not auto-focus PLAY on main menu; Tab focuses the first item on demand.
	pass

func _wire_main_menu_focus_chain() -> void:
	var menu_chain: Array[Control] = []
	for b in [btn_resume_run, btn_start_game, _btn_statistics, btn_open_how_to_play, btn_quit_game]:
		if b and b.visible:
			b.focus_mode = Control.FOCUS_ALL
			menu_chain.append(b)
	for i in range(menu_chain.size()):
		var mcur := menu_chain[i]
		var nxt := menu_chain[(i + 1) % menu_chain.size()]
		var prv := menu_chain[(i - 1 + menu_chain.size()) % menu_chain.size()]
		mcur.focus_neighbor_bottom = mcur.get_path_to(nxt)
		mcur.focus_neighbor_top = mcur.get_path_to(prv)
		mcur.focus_next = mcur.get_path_to(nxt)
		mcur.focus_previous = mcur.get_path_to(prv)

func _on_resume_pressed() -> void:
	_on_start_game_pressed()
	resume_run_requested.emit()

func _try_load_logo() -> void:
	if not logo_texture:
		return
	_logo_frames.clear()
	# Prefer frame-animated SpriteFrames strip (core pulse + tendril chase)
	if ResourceLoader.exists(LOGO_FRAMES_PATH):
		var sf = load(LOGO_FRAMES_PATH)
		if sf is SpriteFrames and sf.has_animation("default"):
			var n: int = sf.get_frame_count("default")
			for i in range(n):
				var tex: Texture2D = sf.get_frame_texture("default", i)
				if tex:
					_logo_frames.append(tex)
			if not _logo_frames.is_empty():
				_logo_frame_i = 0
				_logo_frame_timer = 0.0
				logo_texture.texture = _logo_frames[0]
				HexMath.apply_art_texture_filter(logo_texture)
				logo_texture.visible = true
				return
	# Fallback: still PNG
	var path := "res://assets/sprites/ui/ui_logo_hexsporia.png"
	if ResourceLoader.exists(path):
		var res = load(path)
		if res is Texture2D:
			logo_texture.texture = res
			HexMath.apply_art_texture_filter(logo_texture)
			logo_texture.visible = true
			return
	logo_texture.visible = false

func _process(delta: float) -> void:
	if is_instance_valid(_abandon_overlay):
		return
	if pause_menu_overlay and pause_menu_overlay.visible and pause_tabs:
		var ry := Input.get_joy_axis(0, JOY_AXIS_RIGHT_Y)
		if absf(ry) > 0.2:
			var active_scroll := pause_tabs.get_current_tab_control() as ScrollContainer
			if active_scroll:
				active_scroll.scroll_vertical = maxi(0, active_scroll.scroll_vertical + int(round(ry * 420.0 * delta)))
	if _logo_frames.is_empty() or logo_texture == null:
		return
	if main_menu_overlay == null or not main_menu_overlay.visible:
		return
	if main_menu_center and not main_menu_center.visible:
		return
	_logo_frame_timer += delta
	var frame_dur := 1.0 / LOGO_FPS
	while _logo_frame_timer >= frame_dur:
		_logo_frame_timer -= frame_dur
		_logo_frame_i = (_logo_frame_i + 1) % _logo_frames.size()
		logo_texture.texture = _logo_frames[_logo_frame_i]

func _setup_board_focus_proxy() -> void:
	board_focus_proxy = Control.new()
	board_focus_proxy.name = "BoardFocusProxy"
	board_focus_proxy.set_anchors_preset(Control.PRESET_FULL_RECT)
	board_focus_proxy.mouse_filter = Control.MOUSE_FILTER_IGNORE
	board_focus_proxy.focus_mode = Control.FOCUS_ALL
	board_focus_proxy.z_index = -1
	add_child(board_focus_proxy)
	move_child(board_focus_proxy, 0)
	board_focus_proxy.focus_entered.connect(func():
		if has_started and not is_paused and not _context_open:
			board_nav_mode_changed.emit(true)
	)

func _play_focusables() -> Array[Control]:
	var out: Array[Control] = []
	if btn_menu:
		out.append(btn_menu)
	if btn_start_wave:
		out.append(btn_start_wave)
	for b in buttons:
		if b:
			out.append(b)
	if btn_close_inspector:
		out.append(btn_close_inspector)
	if btn_confirm:
		out.append(btn_confirm)
	if btn_recycle_defense and btn_recycle_defense.modulate.a > 0.5:
		out.append(btn_recycle_defense)
	if _tutorial_panel and _tutorial_panel.visible:
		if _tutorial_btn_skip:
			out.append(_tutorial_btn_skip)
		if _tutorial_btn_next:
			out.append(_tutorial_btn_next)
	return out

func _link_focus(a: Control, b: Control, dir: String) -> void:
	## dir: left/right/up/down from a → b (and reverse opposite)
	if a == null or b == null:
		return
	match dir:
		"left":
			a.focus_neighbor_left = a.get_path_to(b)
			b.focus_neighbor_right = b.get_path_to(a)
		"right":
			a.focus_neighbor_right = a.get_path_to(b)
			b.focus_neighbor_left = b.get_path_to(a)
		"up":
			a.focus_neighbor_top = a.get_path_to(b)
			b.focus_neighbor_bottom = b.get_path_to(a)
		"down":
			a.focus_neighbor_bottom = a.get_path_to(b)
			b.focus_neighbor_top = b.get_path_to(a)

func _setup_focus_neighbors() -> void:
	## Play chrome: Menu ↔ Start Wave. Context column: X → types → Confirm → Recycle.
	_link_focus(btn_menu, btn_start_wave, "right")
	if btn_menu and btn_start_wave:
		btn_menu.focus_next = btn_menu.get_path_to(btn_start_wave)
		btn_menu.focus_previous = btn_menu.get_path_to(btn_start_wave)
		btn_start_wave.focus_next = btn_start_wave.get_path_to(btn_menu)
		btn_start_wave.focus_previous = btn_start_wave.get_path_to(btn_menu)
	_link_focus(btn_start_wave, btn_close_inspector, "down")
	_link_focus(btn_close_inspector, buttons[0] if buttons.size() > 0 else null, "down")

	for i in range(buttons.size()):
		if buttons[i] == null:
			continue
		if i > 0 and buttons[i - 1]:
			_link_focus(buttons[i - 1], buttons[i], "right")
		buttons[i].focus_neighbor_top = buttons[i].get_path_to(btn_close_inspector) if btn_close_inspector else NodePath()
		buttons[i].focus_neighbor_bottom = buttons[i].get_path_to(btn_confirm) if btn_confirm else NodePath()
		if i < buttons.size() - 1 and buttons[i + 1]:
			buttons[i].focus_next = buttons[i].get_path_to(buttons[i + 1])
		elif btn_confirm:
			buttons[i].focus_next = buttons[i].get_path_to(btn_confirm)
		if i > 0 and buttons[i - 1]:
			buttons[i].focus_previous = buttons[i].get_path_to(buttons[i - 1])
		elif btn_close_inspector:
			buttons[i].focus_previous = buttons[i].get_path_to(btn_close_inspector)

	if btn_close_inspector and buttons.size() > 0 and buttons[0]:
		btn_close_inspector.focus_next = btn_close_inspector.get_path_to(buttons[0])
	if btn_confirm and btn_recycle_defense:
		btn_confirm.focus_next = btn_confirm.get_path_to(btn_recycle_defense)
		btn_recycle_defense.focus_previous = btn_recycle_defense.get_path_to(btn_confirm)
		if btn_close_inspector:
			btn_recycle_defense.focus_next = btn_recycle_defense.get_path_to(btn_close_inspector)

	if buttons.size() > 0 and buttons[0] and btn_confirm:
		_link_focus(buttons[0], btn_confirm, "down")
	_link_focus(btn_confirm, btn_recycle_defense, "down")
	if btn_close_inspector and btn_start_wave:
		btn_close_inspector.focus_neighbor_left = btn_close_inspector.get_path_to(btn_start_wave)
	if btn_confirm and buttons.size() > 0 and buttons[2]:
		btn_confirm.focus_neighbor_top = btn_confirm.get_path_to(buttons[2])

	# Main menu vertical stack
	var menu_chain: Array[Control] = []
	if btn_resume_run:
		menu_chain.append(btn_resume_run)
	if btn_start_game:
		menu_chain.append(btn_start_game)
	if btn_open_how_to_play:
		menu_chain.append(btn_open_how_to_play)
	if btn_quit_game:
		menu_chain.append(btn_quit_game)
	for i in range(menu_chain.size()):
		var mcur = menu_chain[i]
		if i > 0:
			_link_focus(menu_chain[i - 1], mcur, "down")
		mcur.focus_next = mcur.get_path_to(menu_chain[(i + 1) % menu_chain.size()])
		mcur.focus_previous = mcur.get_path_to(menu_chain[(i - 1 + menu_chain.size()) % menu_chain.size()])

	_wire_pause_focus_chain()

func set_ui_nav_enabled(enabled: bool) -> void:
	_ui_nav_enabled = enabled
	for c in _play_focusables():
		c.focus_mode = Control.FOCUS_ALL if enabled else Control.FOCUS_NONE
	if board_focus_proxy:
		board_focus_proxy.focus_mode = Control.FOCUS_ALL if not enabled else Control.FOCUS_NONE

func focus_board() -> void:
	set_ui_nav_enabled(false)
	board_nav_mode_changed.emit(true)
	if board_focus_proxy and is_instance_valid(board_focus_proxy):
		board_focus_proxy.grab_focus()
	else:
		var focus_owner = get_viewport().gui_get_focus_owner()
		if focus_owner:
			focus_owner.release_focus()

func focus_context_or_build() -> void:
	set_ui_nav_enabled(true)
	board_nav_mode_changed.emit(false)
	# Prefer Confirm when actionable, else X / first type button
	call_deferred("_grab_context_focus")

func _auto_focus(control: Control) -> void:
	if _last_input_was_mouse:
		return
	if control and is_instance_valid(control) and control.is_visible_in_tree():
		control.grab_focus()

func _grab_context_focus() -> void:
	if not _ui_nav_enabled or _last_input_was_mouse:
		return
	# Prefer type row when placing/merging so arrows move between icons naturally
	if type_picker and type_picker.visible and buttons.size() > 0 and buttons[selected_type]:
		_auto_focus(buttons[selected_type])
	elif btn_confirm and btn_confirm.visible and not btn_confirm.disabled:
		_auto_focus(btn_confirm)
	elif btn_close_inspector and btn_close_inspector.visible:
		_auto_focus(btn_close_inspector)
	elif btn_start_wave:
		_auto_focus(btn_start_wave)

func _set_play_chrome_visible(vis: bool) -> void:
	if has_node("TopBar"):
		$TopBar.visible = vis
	# Bottom BuildBar retired — types live in context TypePicker only.
	if build_bar:
		build_bar.visible = false
	if btn_menu:
		btn_menu.get_parent().visible = vis
	if not vis:
		_set_context_visible(false, true)

func _set_type_picker_visible(vis: bool) -> void:
	if type_picker:
		type_picker.visible = vis

func _set_context_visible(vis: bool, instant: bool = false) -> void:
	if not context_rail:
		return
	_context_open = vis
	_refresh_resource_yield()
	_refresh_enemy_stats()
	_wire_context_focus()
	context_rail.visible = true
	var target_right := CONTEXT_VISIBLE_X if vis else CONTEXT_HIDDEN_X
	# Keep left edge consistent width (~288px)
	var width := absf(context_rail.offset_right - context_rail.offset_left)
	if width < 10.0:
		width = 288.0
	var target_left := target_right - width
	if instant:
		context_rail.offset_right = target_right
		context_rail.offset_left = target_left
		context_rail.visible = vis
		return
	if _context_tween and _context_tween.is_valid():
		_context_tween.kill()
	_context_tween = create_tween()
	_context_tween.set_parallel(true)
	_context_tween.tween_property(context_rail, "offset_right", target_right, 0.18).set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_OUT)
	_context_tween.tween_property(context_rail, "offset_left", target_left, 0.18).set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_OUT)
	if not vis:
		_context_tween.chain().tween_callback(func(): context_rail.visible = false)

var _runs_panel: PanelContainer = null
var _runs_list_vbox: VBoxContainer = null
var _new_run_name_edit: LineEdit = null
var _new_run_seed_edit: LineEdit = null
var _seed_error: Label = null
var _runs_back: Button = null
var _defeat_back: Button = null
var _copy_seed_button: Button = null
var _general_content: VBoxContainer = null


func _on_start_game_pressed() -> void:
	_open_runs_menu()


func _open_runs_menu() -> void:
	if main_menu_overlay == null:
		return
	if _runs_panel == null:
		_build_runs_menu()
	if main_menu_center:
		main_menu_center.visible = false
	_runs_panel.visible = true
	_refresh_runs_list()
	_auto_focus(_new_run_name_edit)


func _close_runs_menu() -> void:
	if _runs_panel:
		_runs_panel.visible = false
	if main_menu_center:
		main_menu_center.visible = true
	_focus_main_menu_default()


func _build_runs_menu() -> void:
	_runs_panel = PanelContainer.new()
	_runs_panel.name = "RunsPanel"
	_runs_panel.custom_minimum_size = Vector2(720, 440)
	_runs_panel.set_anchors_preset(Control.PRESET_CENTER)
	_runs_panel.grow_horizontal = Control.GROW_DIRECTION_BOTH
	_runs_panel.grow_vertical = Control.GROW_DIRECTION_BOTH
	var panel_tex_path := "res://assets/sprites/ui/ui_panel_frame.png"
	if ResourceLoader.exists(panel_tex_path):
		var sb := StyleBoxTexture.new()
		sb.texture = load(panel_tex_path)
		sb.texture_margin_left = 12
		sb.texture_margin_right = 12
		sb.texture_margin_top = 12
		sb.texture_margin_bottom = 12
		_runs_panel.add_theme_stylebox_override("panel", sb)
	main_menu_overlay.add_child(_runs_panel)

	var margin := MarginContainer.new()
	margin.add_theme_constant_override("margin_left", 20)
	margin.add_theme_constant_override("margin_right", 20)
	margin.add_theme_constant_override("margin_top", 18)
	margin.add_theme_constant_override("margin_bottom", 18)
	_runs_panel.add_child(margin)

	var vbox := VBoxContainer.new()
	vbox.add_theme_constant_override("separation", 12)
	margin.add_child(vbox)

	var header := HBoxContainer.new()
	vbox.add_child(header)
	var title := Label.new()
	title.text = "SAVED RUNS"
	_style_menu_title(title)
	title.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	title.add_theme_font_size_override("font_size", 22)
	header.add_child(title)
	var btn_back := Button.new()
	_runs_back = btn_back
	btn_back.custom_minimum_size = Vector2(110, 44)
	_apply_button_input_icon(btn_back, "back", "BACK")
	btn_back.pressed.connect(_close_runs_menu)
	header.add_child(btn_back)
	_apply_button_input_icon(btn_back, "back", "BACK")

	var create_row := HBoxContainer.new()
	create_row.add_theme_constant_override("separation", 8)
	vbox.add_child(create_row)
	_new_run_name_edit = LineEdit.new()
	_new_run_name_edit.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_new_run_name_edit.placeholder_text = "Enter new run name..."
	_new_run_name_edit.custom_minimum_size = Vector2(0, 38)
	create_row.add_child(_new_run_name_edit)
	_new_run_seed_edit = LineEdit.new()
	_new_run_seed_edit.name = "NewRunSeed"
	_new_run_seed_edit.placeholder_text = "Seed (optional)"
	_new_run_seed_edit.custom_minimum_size = Vector2(155, 38)
	_new_run_seed_edit.max_length = 20
	_new_run_seed_edit.visible = GameBalance.DEBUG_TOOLS_ENABLED
	_new_run_seed_edit.editable = GameBalance.DEBUG_TOOLS_ENABLED
	create_row.add_child(_new_run_seed_edit)
	_seed_error = Label.new()
	_seed_error.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_seed_error.add_theme_color_override("font_color", Color("f87171"))
	_seed_error.hide()
	vbox.add_child(_seed_error)
	var btn_create := Button.new()
	btn_create.name = "CreateRun"
	btn_create.text = "CREATE & PLAY"
	btn_create.custom_minimum_size = Vector2(140, 38)
	btn_create.pressed.connect(func():
		var seed_text := _new_run_seed_edit.text.strip_edges() if GameBalance.DEBUG_TOOLS_ENABLED else ""
		if not seed_text.is_empty() and not RunRng.is_valid_seed_text(seed_text):
			_seed_error.text = "Enter a whole-number seed between -9223372036854775808 AND 9223372036854775807."
			_seed_error.show()
			_new_run_seed_edit.grab_focus()
			return
		_seed_error.hide()
		var rname := _new_run_name_edit.text.strip_edges()
		if rname.is_empty():
			rname = _new_run_name_edit.placeholder_text
		_runs_panel.visible = false
		_start_new_run_confirmed()
		new_run_requested.emit(rname, seed_text)
	)
	create_row.add_child(btn_create)
	_new_run_seed_edit.text_submitted.connect(func(_text: String): btn_create.pressed.emit())

	var scroll := ScrollContainer.new()
	scroll.follow_focus = false
	scroll.size_flags_vertical = Control.SIZE_EXPAND_FILL
	scroll.custom_minimum_size = Vector2(0, 260)
	vbox.add_child(scroll)

	_runs_list_vbox = VBoxContainer.new()
	_runs_list_vbox.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_runs_list_vbox.add_theme_constant_override("separation", 8)
	var list_padding := MarginContainer.new()
	list_padding.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	for side in ["left", "top", "right", "bottom"]:
		list_padding.add_theme_constant_override("margin_" + side, 8)
	scroll.add_child(list_padding)
	list_padding.add_child(_runs_list_vbox)


func _refresh_runs_list() -> void:
	if _runs_list_vbox == null:
		return
	for child in _runs_list_vbox.get_children():
		child.queue_free()
	var runs := SaveManager.list_runs()
	if _new_run_name_edit:
		_new_run_name_edit.text = ""
		_new_run_name_edit.placeholder_text = "Run #%d" % (runs.size() + 1)
	if runs.is_empty():
		var empty_lbl := Label.new()
		empty_lbl.text = "No saved runs yet. Create one above!"
		empty_lbl.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		_runs_list_vbox.add_child(empty_lbl)
		return
	for run in runs:
		var rid: String = str(run.get("id", ""))
		var row_panel := PanelContainer.new()
		_runs_list_vbox.add_child(row_panel)
		var row := HBoxContainer.new()
		row.add_theme_constant_override("separation", 8)
		var row_padding := MarginContainer.new()
		for side in ["left", "top", "right", "bottom"]:
			row_padding.add_theme_constant_override("margin_" + side, 6)
		row_panel.add_child(row_padding)
		row_padding.add_child(row)

		var info_vbox := VBoxContainer.new()
		info_vbox.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		row.add_child(info_vbox)

		var name_edit := LineEdit.new()
		name_edit.text = str(run.get("name", rid))
		name_edit.custom_minimum_size = Vector2(0, 30)
		name_edit.text_submitted.connect(func(new_text: String):
			SaveManager.rename_run(rid, new_text)
			_refresh_runs_list()
		)
		info_vbox.add_child(name_edit)

		var stats_lbl := RichTextLabel.new()
		stats_lbl.bbcode_enabled = true
		stats_lbl.fit_content = true
		stats_lbl.scroll_active = false
		stats_lbl.mouse_filter = Control.MOUSE_FILTER_IGNORE
		var go_tag := "  [color=#ef4444]GAME OVER[/color]" if bool(run.get("is_game_over", false)) else ""
		stats_lbl.text = "WAVE %d  |  BIOMASS [color=#4ade80]%d[/color]  |  CORE HP %d%s" % [
			int(run.get("wave", 1)),
			int(run.get("biomass", 0)),
			int(run.get("core_hp", 0)),
			go_tag,
		]
		stats_lbl.add_theme_font_size_override("normal_font_size", 16)
		info_vbox.add_child(stats_lbl)

		var btn_play := Button.new()
		btn_play.text = "PLAY"
		btn_play.custom_minimum_size = Vector2(72, 36)
		btn_play.pressed.connect(func():
			_runs_panel.visible = false
			_start_new_run_confirmed()
			run_selected.emit(rid)
		)
		row.add_child(btn_play)

		var btn_del := Button.new()
		btn_del.name = "DeleteRun"
		btn_del.text = "DELETE"
		btn_del.custom_minimum_size = Vector2(130, 36)
		btn_del.pressed.connect(func():
			if btn_del.get_meta("confirming", false):
				SaveManager.delete_run(rid)
				_refresh_runs_list()
			else:
				btn_del.set_meta("confirming", true)
				btn_del.text = "CONFIRM?"
				btn_del.self_modulate = Color(1.0, 0.5, 0.5)
				for key in ["font_color", "font_hover_color", "font_pressed_color", "font_focus_color"]:
					btn_del.add_theme_color_override(key, Color("f87171"))
		)
		btn_del.focus_exited.connect(func(): _reset_delete_confirmation(btn_del))
		row.add_child(btn_del)


func _start_new_run_confirmed() -> void:
	has_started = true
	options_from_menu = false
	if pause_menu_overlay:
		pause_menu_overlay.visible = false
	if main_menu_center:
		main_menu_center.visible = true
	if main_menu_overlay:
		main_menu_overlay.visible = false
	_set_play_chrome_visible(true)
	focus_board()
	game_started.emit()
	maybe_show_tutorial()

func _on_close_pause_pressed() -> void:
	if options_from_menu or not has_started:
		close_options_to_main_menu()
	else:
		toggle_pause()

func open_options_from_main_menu() -> void:
	options_from_menu = true
	is_paused = false
	if main_menu_center:
		main_menu_center.visible = false
	# Keep MainMenuOverlay (and MenuBackdrop) visible under Options.
	if main_menu_overlay:
		main_menu_overlay.visible = true
	_refresh_statistics()
	_apply_pause_chrome()
	if pause_menu_overlay:
		pause_menu_overlay.visible = true
	if pause_tabs:
		pause_tabs.current_tab = 0
	_collect_pause_focusables()
	_wire_pause_focus_chain()
	await get_tree().process_frame
	_focus_pause_default()

func close_options_to_main_menu() -> void:
	AudioManager.play_sfx("ui_back", 0.0)
	options_from_menu = false
	is_paused = false
	if pause_menu_overlay:
		pause_menu_overlay.visible = false
	if main_menu_center:
		main_menu_center.visible = true
	if main_menu_overlay:
		main_menu_overlay.visible = true
	_setup_main_menu_buttons()
	await get_tree().process_frame
	if btn_resume_run and btn_resume_run.visible:
		_auto_focus(btn_resume_run)
	elif btn_start_game:
		_auto_focus(btn_start_game)

func _apply_pause_chrome() -> void:
	_reset_tutorial_feedback()
	if pause_title:
		pause_title.text = "OPTIONS" if options_from_menu else "PAUSED"
		pause_title.horizontal_alignment = HORIZONTAL_ALIGNMENT_LEFT
		pause_title.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	if btn_close_pause:
		btn_close_pause.custom_minimum_size = Vector2(110, 0)
		_apply_button_input_icon(btn_close_pause, "back", "BACK" if options_from_menu else "RESUME")
	if _view_summary_button:
		_view_summary_button.visible = is_game_over_inspect and has_started and not options_from_menu
	if _reset_game_over_button:
		_reset_game_over_button.visible = GameBalance.DEBUG_TOOLS_ENABLED and has_started and not options_from_menu
		_reset_game_over_button.disabled = not is_game_over_inspect
	if btn_save_quit:
		btn_save_quit.visible = has_started and not options_from_menu
		_apply_button_input_icon(btn_save_quit, "ui_accept", "EXIT TO MENU")
	if pause_dark_backdrop:
		pause_dark_backdrop.visible = not options_from_menu

func toggle_pause() -> void:
	if is_instance_valid(_abandon_overlay):
		_close_abandon_confirmation()
		return
	if options_from_menu:
		close_options_to_main_menu()
		return
	if not has_started:
		return
	is_paused = !is_paused
	AudioManager.play_sfx("ui_select" if is_paused else "ui_back", 0.0)
	options_from_menu = false
	if pause_menu_overlay:
		if is_paused:
			_apply_pause_chrome()
			pause_menu_overlay.visible = true
			if pause_tabs:
				pause_tabs.current_tab = 0
			_collect_pause_focusables()
			_wire_pause_focus_chain()
			await get_tree().process_frame
			_focus_pause_default()
		else:
			pause_menu_overlay.visible = false
			if _context_open:
				focus_context_or_build()
			else:
				focus_board()
	pause_toggled.emit(is_paused)

func _pause_cycle_tab(delta: int) -> void:
	if pause_tabs == null:
		return
	var n := pause_tabs.get_tab_count()
	if n <= 0:
		return
	var next_tab := pause_tabs.current_tab
	for _i in range(n):
		next_tab = (next_tab + delta + n) % n
		if not pause_tabs.is_tab_hidden(next_tab):
			break
	pause_tabs.current_tab = next_tab
	_collect_pause_focusables()
	_wire_pause_focus_chain()

func show_main_menu() -> void:
	_close_abandon_confirmation(false)
	has_started = false
	is_run_in_progress = false
	is_paused = false
	is_wave_active = false
	options_from_menu = false
	if pause_menu_overlay:
		pause_menu_overlay.visible = false
	if main_menu_overlay:
		main_menu_overlay.visible = true
	if main_menu_center:
		main_menu_center.visible = true
	_setup_main_menu_buttons()
	force_clear_context()
	_set_play_chrome_visible(false)
	_logo_frame_i = 0
	_logo_frame_timer = 0.0
	if not _logo_frames.is_empty() and logo_texture:
		logo_texture.texture = _logo_frames[0]
	if _tutorial_panel:
		_tutorial_panel.visible = false
	if btn_resume_run and btn_resume_run.visible:
		_auto_focus(btn_resume_run)
	elif btn_start_game:
		_auto_focus(btn_start_game)

func _input(event: InputEvent) -> void:
	if event is InputEventMouseButton and event.pressed:
		if not _last_input_was_mouse:
			_last_input_was_mouse = true
			Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	elif event is InputEventMouseMotion and event.relative.length_squared() > 1.0:
		if not _last_input_was_mouse:
			_last_input_was_mouse = true
			Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	elif (event is InputEventKey and event.pressed) or (event is InputEventJoypadButton and event.pressed) or (event is InputEventJoypadMotion and absf(event.axis_value) > 0.25):
		if _last_input_was_mouse:
			_last_input_was_mouse = false
			Input.mouse_mode = Input.MOUSE_MODE_HIDDEN
			var hovered := get_viewport().gui_get_hovered_control()
			if hovered:
				hovered.notification(Control.NOTIFICATION_MOUSE_EXIT)
			mouse_hidden.emit()
	# Built-in shortcut: deliberately excluded from rebindable controls.
	if event is InputEventKey and (event.keycode == KEY_F11 or event.physical_keycode == KEY_F11):
		if event.pressed and not event.echo:
			_set_fullscreen(not _is_fullscreen())
		get_viewport().set_input_as_handled()
		return
	if GameBalance.DEBUG_TOOLS_ENABLED and event is InputEventKey and (event.keycode == KEY_F10 or event.physical_keycode == KEY_F10):
		if event.pressed and not event.echo and main_menu_overlay.visible and not options_from_menu and not (_runs_panel and _runs_panel.visible):
			_set_menu_capture_mode(not _menu_capture_mode)
		get_viewport().set_input_as_handled()
		return
	if _menu_capture_mode:
		# Hidden menu buttons must not activate through keyboard/controller focus.
		get_viewport().set_input_as_handled()
		return
	if is_instance_valid(_abandon_overlay):
		if event.is_action_pressed("ui_cancel") or event.is_action_pressed("back") or event.is_action_pressed("pause"):
			_close_abandon_confirmation()
			get_viewport().set_input_as_handled()
		return
	if _listening_action != "":
		if not event.is_pressed() or event.is_echo():
			return
		if event is InputEventKey and event.keycode == KEY_ESCAPE:
			_cancel_listening()
			get_viewport().set_input_as_handled()
			return
		var valid := false
		if _listening_slot == "kbm" and (event is InputEventKey or event is InputEventMouseButton):
			valid = true
		elif _listening_slot == "gamepad" and (event is InputEventJoypadButton or (event is InputEventJoypadMotion and absf(event.axis_value) > 0.5)):
			valid = true
		if valid:
			var act := _listening_action
			var slot := _listening_slot
			_listening_action = ""
			_listening_slot = ""
			_listening_button = null
			var ir := get_node_or_null("/root/InputRouter")
			if ir:
				ir.rebind_action(act, slot, event)
			get_viewport().set_input_as_handled()
			return

	var text_input := get_viewport().gui_get_focus_owner() as LineEdit
	if event is InputEventJoypadButton and event.is_action_pressed("ui_accept") and text_input and text_input.editable:
		text_input.edit()
		text_input.caret_column = text_input.text.length()
		get_viewport().set_input_as_handled()
		return

	if event.is_action("focus_ui"):
		if event.is_pressed() and not event.is_echo():
			_advance_ui_focus(event is InputEventKey and event.shift_pressed)
		get_viewport().set_input_as_handled()
		return

	if get_viewport().gui_get_focus_owner() == null and (
		(main_menu_overlay and main_menu_overlay.visible)
		or (defeat_overlay and defeat_overlay.visible)
		or (_runs_panel and _runs_panel.visible)
		or (_context_open and not is_paused and not defeat_overlay.visible)
	):
		if event.is_action_pressed("ui_up") or event.is_action_pressed("ui_down") or event.is_action_pressed("ui_left") or event.is_action_pressed("ui_right") or event.is_action_pressed("ui_focus_next") or event.is_action_pressed("ui_focus_prev"):
			_advance_ui_focus(event.is_action_pressed("ui_focus_prev") or event.is_action_pressed("ui_up") or event.is_action_pressed("ui_left"))
			get_viewport().set_input_as_handled()
			return

	if event.is_action_pressed("ui_cancel") or event.is_action_pressed("back"):
		if _context_open and not is_paused and not defeat_overlay.visible:
			close_inspector()
			get_viewport().set_input_as_handled()
			return
		if _runs_panel and _runs_panel.visible:
			_close_runs_menu()
			get_viewport().set_input_as_handled()
			return
		if defeat_overlay and defeat_overlay.visible:
			btn_restart_run.pressed.emit()
			get_viewport().set_input_as_handled()
			return
		if pause_menu_overlay and pause_menu_overlay.visible:
			_on_close_pause_pressed()
			get_viewport().set_input_as_handled()
			return

	## Catch tab cycling before Control focus steals Left/Right.
	var pause_open := pause_menu_overlay != null and pause_menu_overlay.visible
	if not pause_open:
		return
	if not event.is_pressed() or event.is_echo():
		return
	if _handle_pause_nav(event):
		get_viewport().set_input_as_handled()

func _unhandled_input(event: InputEvent) -> void:
	if is_instance_valid(_abandon_overlay):
		get_viewport().set_input_as_handled()
		return
	var pause_open := pause_menu_overlay != null and pause_menu_overlay.visible
	var defeat_open := defeat_overlay != null and defeat_overlay.visible

	if defeat_open:
		return

	# Backspace skips the tutorial; controller Back is reserved for UI navigation.
	if _tutorial_panel and _tutorial_panel.visible:
		var skip_key: bool = event is InputEventKey and event.pressed and not event.echo and event.keycode == KEY_BACKSPACE
		if skip_key:
			_close_tutorial(true)
			get_viewport().set_input_as_handled()
			return

	# Gamepad Start = toggle pause
	if event.is_action_pressed("pause"):
		if has_started:
			toggle_pause()
			get_viewport().set_input_as_handled()
			return

	# ESC / back
	if event.is_action_pressed("ui_cancel") or (event is InputEventKey and event.pressed and not event.echo and event.keycode == KEY_ESCAPE):
		if pause_open:
			_on_close_pause_pressed()
			get_viewport().set_input_as_handled()
			return
		if _context_open and has_started and not is_paused:
			close_inspector()
			get_viewport().set_input_as_handled()
			return
		if _ui_nav_enabled and not _context_open and has_started and not is_paused:
			focus_board()
			get_viewport().set_input_as_handled()
			return
		if not has_started:
			return
		toggle_pause()
		get_viewport().set_input_as_handled()
		return
	# Gamepad B = deselect context or return to board (not while paused)
	if event is InputEventJoypadButton and event.pressed and event.button_index == JOY_BUTTON_B:
		if pause_open:
			_on_close_pause_pressed()
			get_viewport().set_input_as_handled()
			return
		if _context_open and has_started and not is_paused:
			close_inspector()
			get_viewport().set_input_as_handled()
			return
		if _ui_nav_enabled and not _context_open and has_started and not is_paused:
			focus_board()
			get_viewport().set_input_as_handled()
			return

func _on_tick_rate_slider_changed(val: float) -> void:
	if tick_rate_label:
		var tps = int(round(val * float(GameBalance.TICKS_PER_SECOND)))
		tick_rate_label.text = "SIMULATION SPEED: %.1fX (%d TPS)" % [val, tps]
	time_scale_changed.emit(val)

func select_defense(idx: int) -> void:
	selected_type = clampi(idx, 0, 4)
	update_selection(selected_type)
	defense_selected.emit(selected_type)
	_refresh_confirm_for_highlight()

func update_selection(idx: int) -> void:
	selected_type = clampi(idx, 0, 4)
	for index in range(buttons.size()):
		var button := buttons[index]
		button.modulate = Color.WHITE
		var outline := button.get_node_or_null("SelectedTypeOutline") as Panel
		if outline == null:
			outline = Panel.new()
			outline.name = "SelectedTypeOutline"
			outline.mouse_filter = Control.MOUSE_FILTER_IGNORE
			var border := StyleBoxFlat.new()
			border.bg_color = Color.TRANSPARENT
			border.border_color = Color("4ade80")
			border.set_border_width_all(2)
			outline.add_theme_stylebox_override("panel", border)
			button.add_child(outline)
			outline.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
		outline.visible = index == selected_type


func set_biomass(amount: int) -> void:
	current_biomass = amount
	_refresh_confirm_for_highlight()
	_wire_context_focus()

func update_core_status(current: int, max_hp: int, spawner_count: int) -> void:
	if not core_health_bar or not core_health_label:
		return
	core_health_bar.max_value = max_hp
	core_health_bar.value = current
	var pct = int((float(current) / float(max(1, max_hp))) * 100.0)
	core_health_label.text = "CORE HP: %d / %d  |  SPORES: %d" % [current, max_hp, spawner_count]
	if pct > 60:
		core_health_bar.modulate = Color(0.2, 0.9, 1.0, 1.0)
	elif pct > 25:
		core_health_bar.modulate = Color(1.0, 0.8, 0.2, 1.0)
	else:
		core_health_bar.modulate = Color(1.0, 0.25, 0.2, 1.0)

var _wave_status_key: Array = []
var _start_wave_ready_style: StyleBox = null

func set_build_actions_available(available: bool) -> void:
	if _start_wave_ready_style == null:
		_start_wave_ready_style = btn_start_wave.get_theme_stylebox("normal")
	var is_ready := not available and not is_wave_active and not is_game_over_inspect
	if is_ready:
		if not btn_start_wave.has_theme_stylebox_override("normal"):
			btn_start_wave.add_theme_stylebox_override("normal", _start_wave_ready_style)
	elif btn_start_wave.has_theme_stylebox_override("normal"):
		btn_start_wave.remove_theme_stylebox_override("normal")

func update_wave_status(wave_num: int, is_active: bool, remaining_spawns: int = 0, enemies_active: int = 0) -> void:
	is_wave_active = is_active
	var status_key := [wave_num, is_active, remaining_spawns, enemies_active, is_game_over_inspect]
	if status_key == _wave_status_key:
		return
	var phase_changed: bool = _wave_status_key.is_empty() or _wave_status_key[1] != is_active or _wave_status_key[4] != is_game_over_inspect
	_wave_status_key = status_key
	if not wave_label or not btn_start_wave:
		return
	if phase_changed:
		_refresh_confirm_for_highlight()
	btn_start_wave.visible = not is_active and not is_game_over_inspect
	if is_game_over_inspect:
		wave_label.text = "GAME OVER - WAVE %d" % wave_num
		btn_start_wave.disabled = true
		btn_start_wave.text = "GAME OVER"
	elif is_active:
		wave_label.text = "WAVE %d  ENEMIES: %d / %d" % [wave_num, enemies_active, remaining_spawns + enemies_active]
		wave_label.modulate = Color(1.0, 0.4, 0.4, 1.0)
		btn_start_wave.disabled = true
		btn_start_wave.icon = null
		btn_start_wave.text = "WAVE RUNNING"
	else:
		wave_label.text = "BUILD — WAVE %d" % wave_num
		wave_label.modulate = Color(0.4, 1.0, 0.6, 1.0)
		btn_start_wave.disabled = false
		_apply_button_input_icon(btn_start_wave, "start_wave", "START WAVE %d" % wave_num)

	_wire_context_focus()

func update_biomass_status(biomass_amount: int = 100) -> void:
	if biomass_label:
		biomass_label.text = "BIOMASS: %d" % biomass_amount
		if _resource_wave_active and not is_game_over_inspect:
			biomass_label.text += "  |  WAVE BIOMASS: %d / %d" % [_wave_resource_remaining, _wave_resource_total]
		biomass_label.add_theme_color_override("font_color", Color("4ade80"))
	set_biomass(biomass_amount)

func is_inspecting_route() -> bool:
	return _context_open and _context_mode == "info" and _inspected_tile_type == HexDAG.NodeType.ROUTE

func set_spike_counts(counts: Dictionary) -> void:
	if _spike_counts == counts:
		return
	_spike_counts = counts
	if _context_open and _context_mode == "info" and _inspected_tile_type == HexDAG.NodeType.ROUTE:
		inspector_stats.text = "[b]ROUTE:[/b] Enemy traversal lane toward the core.\n[b]SPIKE CHARGES:[/b] %d" % int(_spike_counts.get(inspected_defense_coord, 0))

func is_confirm_available() -> bool:
	return _context_open and _confirm_enabled and btn_confirm and btn_confirm.visible and not btn_confirm.disabled

static func _make_stat_bar(val: float, max_val: float, fill_color: String = "#38bdf8", total_pips: int = 10) -> String:
	var filled_count = clampi(int(round((val / max(0.001, max_val)) * total_pips)), 0, total_pips)
	filled_count = maxi(filled_count, 1 if val > 0.0 else 0)
	var filled_str = "[color=%s]%s[/color]" % [fill_color, "█".repeat(filled_count)]
	var empty_str = "[color=#334155]%s[/color]" % "░".repeat(total_pips - filled_count)
	return filled_str + empty_str

static func _fmt_delta(cur: float, nxt: float, as_int: bool = false) -> String:
	if is_equal_approx(cur, nxt):
		return ("%.0f" % cur) if as_int else ("%.1f" % cur)
	var arrow := "[color=#4ade80]→ %s[/color]" % (("%.0f" % nxt) if as_int else ("%.1f" % nxt))
	var base := ("%.0f" % cur) if as_int else ("%.1f" % cur)
	return "%s %s" % [base, arrow]

static func _stat_row(label: String, cur: float, nxt: float, max_val: float, color: String, as_int: bool = false) -> String:
	var show_preview := not is_equal_approx(cur, nxt)
	var bar_cur = _make_stat_bar(cur, max_val, color)
	var value_txt = _fmt_delta(cur, nxt, as_int)
	if show_preview:
		var bar_nxt = _make_stat_bar(nxt, max_val, "#86efac")
		return "[b]%s[/b]\n%s  %s\n[color=#64748b]after[/color] %s" % [label, bar_cur, value_txt, bar_nxt]
	return "[b]%s[/b]  %s  %s" % [label, bar_cur, value_txt]

static func _preview_merged_attributes(attr: DefenseAttributes, donor_type: int) -> DefenseAttributes:
	var dummy = DefenseAttributes.create_default(attr.base_archetype)
	dummy.donor_1 = attr.donor_1
	dummy.donor_2 = attr.donor_2
	dummy.tier = attr.tier
	dummy.merge_donor(DefenseAttributes.create_default(donor_type))
	return dummy

static func _format_defense_stats_bbcode(attr: DefenseAttributes, preview: DefenseAttributes = null) -> String:
	var current := attr.get_display_stats()
	var next := preview.get_display_stats() if preview else current
	var bounds := DefenseAttributes.get_display_stat_bounds()
	var lines: Array[String] = []
	for key in STAT_BAR_LABELS:
		lines.append(_stat_row(key, current[key], next[key], bounds[key]["max"], "#38bdf8", key in ["DAMAGE", "BURSTS", "PIERCE", "CHAIN", "SPIKE DAMAGE"]))
	return "\n".join(lines)

func open_tile_inspector(coord: Vector2i, node: HexDAG.HexNode, spawner_type: int = 0) -> void:
	inspected_defense_coord = coord
	_has_inspected_defense = true
	inspected_attributes = null
	_inspected_tile_type = node.type
	_set_recycle_slot(false)
	_context_mode = "info"
	inspector_stats.text = ""
	inspector_notice.text = ""
	_set_stats_bars_visible(false)

	if node.type == HexDAG.NodeType.CORE:
		_set_type_picker_visible(false)
		inspector_title.text = "CORE"
		inspector_title.modulate = Color(0.3, 0.9, 1.0, 1.0)
		inspector_stats.text = "[b]STATUS:[/b] OPERATIONAL\nDefend this tile. If core HP reaches 0, the run ends.\n[color=#4ade80]Produces a biomass deposit during each wave.[/color]"
		inspector_notice.text = "[color=#94a3b8]Core HP restores and its maximum increases after each completed wave.[/color]"
		_set_confirm(false)
	elif node.type == HexDAG.NodeType.SPAWNER:
		_set_type_picker_visible(false)
		var type_name := "ACID SPORE"
		var trait_desc := "Balanced escort squads with steady movement."
		var color := Color(0.4, 0.9, 0.3)
		if spawner_type == GameBalance.SpawnerType.MAGMA:
			type_name = "MAGMA SPORE"
			trait_desc = "Heavy, high-HP bruisers. High-damage single-target or AoE recommended."
			color = Color(1.0, 0.5, 0.2)
		elif spawner_type == GameBalance.SpawnerType.VOID:
			type_name = "VOID SPORE"
			trait_desc = "Fast, high-density swarms. Chain shock and shrapnel excel here."
			color = Color(0.8, 0.4, 1.0)
		elif spawner_type == GameBalance.SpawnerType.CRYSTAL:
			type_name = "CRYSTAL SPORE"
			trait_desc = "Armored vanguard units with high durability."
			color = Color(0.2, 0.7, 1.0)
		elif spawner_type == GameBalance.SpawnerType.FISSION:
			type_name = "FISSION SPORE"
			trait_desc = "Volatile runners that split into level-1 Fission slimes on death."
			color = Color(0.9, 0.8, 0.2)
		inspector_title.text = type_name
		inspector_title.modulate = color
		inspector_stats.text = "[b]ENEMY PROFILE:[/b]\n%s" % trait_desc
		inspector_notice.text = "[color=#fde047]Place defenses in range to harvest its biomass deposit for biomass.[/color]"
		_set_confirm(false)
	elif node.type == HexDAG.NodeType.FOUNDATION:
		_context_mode = "foundation"
		_set_type_picker_visible(true)
		inspector_title.text = "FOUNDATION"
		inspector_title.modulate = Color(0.7, 0.8, 0.9, 1.0)
		_refresh_confirm_for_highlight()
		advance_tutorial_on_action("select_tile")
	elif node.type == HexDAG.NodeType.ROUTE:
		_set_type_picker_visible(false)
		var spike_n = int(_spike_counts.get(coord, 0))
		inspector_title.text = "ROUTE"
		inspector_title.modulate = Color(0.65, 0.75, 0.85, 1.0)
		inspector_stats.text = "[b]ROUTE:[/b] Enemy traversal lane toward the core.\n[b]SPIKE CHARGES:[/b] %d" % spike_n
		inspector_notice.text = "[color=#94a3b8]Cannot build here. Flak defenses scatter spikes onto routes; each charge damages an enemy that crosses it. Unused spikes clear at wave end.[/color]"
		_set_confirm(false)

	_set_context_visible(true)

func open_fog_inspector(coord: Vector2i) -> void:
	_inspected_tile_type = -1
	inspected_defense_coord = coord
	_has_inspected_defense = true
	inspected_attributes = null
	_context_mode = "info"
	_set_type_picker_visible(false)
	_set_recycle_slot(false)
	_set_stats_bars_visible(false)
	inspector_title.text = "FOG"
	inspector_title.modulate = Color(0.55, 0.7, 0.85, 1.0)
	inspector_stats.text = "Unexplored tile. The frontier expands automatically after each completed wave."
	inspector_notice.text = "[color=#94a3b8]Cannot build here yet.[/color]"
	_set_confirm(false)
	_set_context_visible(true)

func open_inspector(coord: Vector2i, defense: Defense, donor_type: int = -1) -> void:
	if not is_instance_valid(defense) or defense.attributes == null:
		close_inspector()
		return
	_context_mode = "defense"
	_set_type_picker_visible(true)
	inspected_defense_coord = coord
	_has_inspected_defense = true
	inspected_attributes = defense.attributes
	var use_donor := donor_type if donor_type >= 0 else selected_type
	inspector_title.text = "TIER %d: %s" % [inspected_attributes.tier, inspected_attributes.hybrid_title.to_upper()]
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
	_fill_merge_preview(use_donor)
	_set_recycle_slot(true)
	_refresh_confirm_for_highlight()
	_set_context_visible(true)

func _fill_merge_preview(donor_type: int) -> void:
	if inspected_attributes == null:
		inspector_notice.text = ""
		_set_stats_bars_visible(false)
		return
	if inspected_attributes.tier >= 3:
		_apply_defense_stats_display(inspected_attributes, null)
		inspector_notice.text = "[color=#ef4444][b]MAX TIER REACHED[/b][/color]"
		return
	var preview = _preview_merged_attributes(inspected_attributes, donor_type)
	_apply_defense_stats_display(inspected_attributes, preview)
	inspector_notice.text = "[color=#fde047]Merge → %s (TIER %d)[/color]  [color=#94a3b8]+%s (−100)[/color]" % [
		preview.hybrid_title, preview.tier, WEAPON_NAMES[donor_type]
	]

func _refresh_confirm_for_highlight() -> void:
	if is_game_over_inspect:
		_set_type_picker_visible(false)
		_set_recycle_slot(false)
		_set_confirm(false)
		inspector_notice.text = ""
		if _context_mode == "foundation":
			inspector_stats.text = "An empty foundation. The run has ended."
			_set_stats_bars_visible(false)
		elif _context_mode == "defense" and inspected_attributes:
			_apply_defense_stats_display(inspected_attributes)
		if btn_start_wave:
			btn_start_wave.disabled = true
			btn_start_wave.visible = false
		return
	if _context_mode == "foundation":
		_set_type_picker_visible(true)
		_set_recycle_slot(false)
		var place_attr = DefenseAttributes.create_default(selected_type)
		inspector_stats.text = "[b]%s[/b]\n%s" % [WEAPON_NAMES[selected_type], WEAPON_ROLES[selected_type]]
		_apply_defense_stats_display(place_attr, null, false)
		if is_wave_active:
			inspector_notice.text = "[color=#ef4444]Cannot build during active wave.[/color]"
			_set_confirm(false, "WAVE IN PROGRESS")
		else:
			var can := current_biomass >= GameBalance.DEFENSE_COST
			inspector_notice.text = _format_biomass_cost(can)
			_set_confirm(can, "CONFIRM")
	elif _context_mode == "defense":
		_set_recycle_slot(true)
		_set_type_picker_visible(true)
		_fill_merge_preview(selected_type)
		if is_wave_active:
			inspector_notice.text = "[color=#ef4444]Cannot merge during active wave.[/color]"
			_set_confirm(false, "WAVE IN PROGRESS")
		else:
			var can_merge := inspected_attributes != null and inspected_attributes.tier < 3 and current_biomass >= GameBalance.DEFENSE_COST
			if inspected_attributes != null and inspected_attributes.tier < 3:
				inspector_notice.text += "\n" + _format_biomass_cost(current_biomass >= GameBalance.DEFENSE_COST)
			_set_confirm(can_merge, "CONFIRM")
	else:
		_set_type_picker_visible(false)
		_set_recycle_slot(false)
		_set_stats_bars_visible(false)
		_set_confirm(false)

func _set_confirm(enabled: bool, label: String = "CONFIRM") -> void:
	_confirm_enabled = enabled
	if btn_confirm:
		# Keep Confirm in layout for place/merge so Recycle appearing never shifts it.
		btn_confirm.visible = not is_game_over_inspect and (enabled or _context_mode in ["foundation", "defense"])
		btn_confirm.disabled = not enabled
		btn_confirm.text = label if enabled or label != "CONFIRM" else "UNAVAILABLE"

func close_inspector() -> void:
	var was_open = _context_open
	inspected_defense_coord = Vector2i.ZERO
	_has_inspected_defense = false
	inspected_attributes = null
	_context_mode = "none"
	_set_type_picker_visible(false)
	_set_recycle_slot(false)
	_set_stats_bars_visible(false)
	_set_confirm(false)
	_set_context_visible(false)
	if was_open:
		AudioManager.play_sfx("ui_back", 0.0)
		inspector_closed.emit()

func force_clear_context() -> void:
	## Clears context/selection UI even if already marked closed (menu/load boundaries).
	var was_open = _context_open
	inspected_defense_coord = Vector2i.ZERO
	_has_inspected_defense = false
	inspected_attributes = null
	_context_mode = "none"
	_set_type_picker_visible(false)
	_set_recycle_slot(false)
	_set_stats_bars_visible(false)
	_set_confirm(false)
	_set_context_visible(false, true)
	if was_open:
		inspector_closed.emit()

# Hover must never open context — keep stubs for compatibility.
func show_defense_tooltip(_attr: DefenseAttributes, _donor_type: int = -1) -> void:
	pass

func show_enemy_tooltip(_enemy: Enemy) -> void:
	pass

func show_resource_blob_tooltip(_blob: ResourceBlob) -> void:
	pass

func hide_tooltip() -> void:
	pass

func hide_defense_tooltip() -> void:
	pass

func _set_recycle_slot(available: bool) -> void:
	## Keep Recycle in the layout always so Confirm never jumps when it appears.
	available = available and not is_wave_active and not is_game_over_inspect and GameBalance.DEBUG_TOOLS_ENABLED and GameBalance.RECYCLE_ENABLED
	if btn_recycle_defense == null:
		return
	btn_recycle_defense.visible = available
	btn_recycle_defense.disabled = not available
	btn_recycle_defense.modulate = Color(1, 1, 1, 1) if available else Color(1, 1, 1, 0)
	btn_recycle_defense.mouse_filter = Control.MOUSE_FILTER_STOP if available else Control.MOUSE_FILTER_IGNORE
	btn_recycle_defense.focus_mode = Control.FOCUS_ALL if available and _ui_nav_enabled else Control.FOCUS_NONE

func _setup_stat_bars() -> void:
	DefenseAttributes.get_display_stat_bounds()
	_stat_bar_rows.clear()
	if stats_bars == null:
		return
	for child in stats_bars.get_children():
		child.queue_free()
	for label in STAT_BAR_LABELS:
		var row := StatCompareBar.new()
		row.name = "Bar_%s" % label.replace(" ", "_")
		row.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		row.set_values(label, 0.0, 0.0, 1.0)
		stats_bars.add_child(row)
		_stat_bar_rows.append(row)

func _set_stats_bars_visible(vis: bool) -> void:
	## Keep bars mounted for ground/defense so Confirm position stays stable.
	if stats_bars == null:
		return
	var reserved_h := float(STAT_BAR_LABELS.size()) * StatCompareBar.ROW_H + 4.0
	if _context_mode in ["foundation", "defense"]:
		stats_bars.visible = true
		stats_bars.modulate = Color(1, 1, 1, 1) if vis else Color(1, 1, 1, 0)
		stats_bars.custom_minimum_size = Vector2(0, reserved_h)
	else:
		stats_bars.visible = vis
		stats_bars.modulate = Color(1, 1, 1, 1)
		stats_bars.custom_minimum_size = Vector2.ZERO

func _apply_defense_stats_display(attr: DefenseAttributes, preview: DefenseAttributes = null, include_badge: bool = true) -> void:
	if attr == null:
		_set_stats_bars_visible(false)
		return
	var current := attr.get_display_stats()
	var next := preview.get_display_stats() if preview else current
	var bounds := DefenseAttributes.get_display_stat_bounds()
	for index in range(mini(_stat_bar_rows.size(), STAT_BAR_LABELS.size())):
		var key: String = STAT_BAR_LABELS[index]
		_stat_bar_rows[index].set_values(key, current[key], next[key], bounds[key]["max"], key in ["DAMAGE", "BURSTS", "PIERCE", "CHAIN", "SPIKE DAMAGE"])
	_set_stats_bars_visible(true)

	if inspector_stats and include_badge:
		var badge := ""
		match attr.base_archetype:
			Defense.Type.TURRET:
				badge = "[color=#fef08a][TURRET CHASSIS][/color]"
			Defense.Type.ARTILLERY:
				badge = "[color=#fed7aa][ARTILLERY CHASSIS][/color]"
			Defense.Type.PYLON:
				badge = "[color=#bae6fd][PYLON CHASSIS][/color]"
			Defense.Type.TESLA:
				badge = "[color=#e9d5ff][TESLA CHASSIS][/color]"
			Defense.Type.FLAK:
				badge = "[color=#fed7aa][FLAK CHASSIS][/color]"
		inspector_stats.text = badge
		stats_bars.tooltip_text = "Damage is per shot. Bursts is shots per burst. Fire rate is average shots per second during continuous fire."

func _rebuild_controls_panel() -> void:
	var root: VBoxContainer = pause_menu_overlay.get_node_or_null("Center/Panel/VBox/Tabs/Controls/ControlsPad/ControlsRoot") as VBoxContainer
	if root == null:
		return
	var ctrl_scroll := pause_menu_overlay.get_node_or_null("Center/Panel/VBox/Tabs/Controls") as ScrollContainer
	if ctrl_scroll:
		ctrl_scroll.follow_focus = false
	_rebind_kbm_buttons.clear()
	_rebind_pad_buttons.clear()
	for child in root.get_children():
		child.queue_free()

	root.add_child(_controls_section_title("REBINDABLE CONTROLS"))
	var hdr := HBoxContainer.new()
	hdr.add_theme_constant_override("separation", 8)
	var h_act := Label.new()
	h_act.text = "ACTION"
	h_act.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	h_act.add_theme_font_size_override("font_size", 16)
	h_act.add_theme_color_override("font_color", Color(0.58, 0.65, 0.72, 1.0))
	hdr.add_child(h_act)
	for col_name in ["KBM", "CONTROLLER"]:
		var h_col := Label.new()
		h_col.text = col_name
		h_col.custom_minimum_size = Vector2(92, 0)
		h_col.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		h_col.add_theme_font_size_override("font_size", 16)
		h_col.add_theme_color_override("font_color", Color(0.58, 0.65, 0.72, 1.0))
		hdr.add_child(h_col)
	root.add_child(hdr)

	var ir := get_node_or_null("/root/InputRouter")
	var actions_list: Array = ir.REBINDABLE_ACTIONS if ir else []
	for i in range(actions_list.size()):
		var entry: Dictionary = actions_list[i]
		var act: String = entry["action"]
		if act == "recycle" and not (GameBalance.DEBUG_TOOLS_ENABLED and GameBalance.RECYCLE_ENABLED):
			continue
		var lbl: String = entry["label"]
		root.add_child(_controls_rebind_row(act, lbl, i == 0))

	var tip := Label.new()
	tip.text = "CLICK OR PRESS ENTER/A ON ANY BINDING TO REBIND. ESC CANCELS."
	tip.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	tip.add_theme_font_size_override("font_size", 16)
	tip.add_theme_color_override("font_color", Color(0.58, 0.65, 0.72, 1.0))
	root.add_child(tip)

	var btn_row := HBoxContainer.new()
	btn_row.add_theme_constant_override("separation", 10)
	root.add_child(btn_row)

	_btn_reset_bindings = Button.new()
	_btn_reset_bindings.text = "RESET DEFAULTS"
	_btn_reset_bindings.custom_minimum_size = Vector2(0, 34)
	_btn_reset_bindings.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_btn_reset_bindings.pressed.connect(func():
		var ir_node := get_node_or_null("/root/InputRouter")
		if ir_node:
			ir_node.reset_to_defaults()
	)
	_btn_reset_bindings.set_meta("focus_scroll_edge", "end")
	btn_row.add_child(_btn_reset_bindings)

	if is_instance_valid(_btn_reset_tutorial):
		_btn_reset_tutorial.hide()
		_btn_reset_tutorial.queue_free()
	_btn_reset_tutorial = Button.new()
	_btn_reset_tutorial.text = "RESET TUTORIAL"
	_btn_reset_tutorial.custom_minimum_size = Vector2(0, 34)
	_btn_reset_tutorial.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_btn_reset_tutorial.pressed.connect(func():
		MetaProgression.set_tutorial_completed(false)
		if has_started:
			toggle_pause()
			maybe_show_tutorial()
		else:
			_btn_reset_tutorial.text = "TUTORIAL RESET!"
	)
	_btn_reset_tutorial.set_meta("focus_scroll_edge", "end")
	_general_content.add_child(_btn_reset_tutorial)
	_general_content.move_child(_btn_reset_tutorial, 0)
	if is_instance_valid(_copy_seed_button):
		_copy_seed_button.hide()
		_copy_seed_button.queue_free()
		_copy_seed_button = null
	if GameBalance.DEBUG_TOOLS_ENABLED:
		_copy_seed_button = Button.new()
		_copy_seed_button.name = "CopySeed"
		_copy_seed_button.text = "COPY SEED"
		_copy_seed_button.custom_minimum_size = Vector2(0, 34)
		_copy_seed_button.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		_copy_seed_button.pressed.connect(func():
			DisplayServer.clipboard_set(str(run_seed_display))
			_copy_seed_button.text = "SEED COPIED"
		)
		_copy_seed_button.set_meta("focus_scroll_edge", "end")
		_general_content.add_child(_copy_seed_button)

func _controls_rebind_row(action: String, label_text: String, is_first: bool = false) -> HBoxContainer:
	var row := HBoxContainer.new()
	row.add_theme_constant_override("separation", 8)
	row.custom_minimum_size = Vector2(0, 38)

	var lab := Label.new()
	lab.text = label_text
	lab.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	lab.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	lab.add_theme_font_size_override("font_size", 16)
	lab.add_theme_color_override("font_color", Color(0.85, 0.9, 0.96, 1.0))
	row.add_child(lab)

	var ir := get_node_or_null("/root/InputRouter")
	var btn_kbm := Button.new()
	btn_kbm.custom_minimum_size = Vector2(92, 40)
	_apply_rebind_btn_visual(btn_kbm, ir, action, "kbm")
	btn_kbm.pressed.connect(func(): _start_listening(action, "kbm", btn_kbm))
	if is_first:
		btn_kbm.set_meta("focus_scroll_edge", "start")
	row.add_child(btn_kbm)
	_rebind_kbm_buttons.append(btn_kbm)

	var btn_pad := Button.new()
	btn_pad.custom_minimum_size = Vector2(92, 40)
	_apply_rebind_btn_visual(btn_pad, ir, action, "gamepad")
	btn_pad.pressed.connect(func(): _start_listening(action, "gamepad", btn_pad))
	if is_first:
		btn_pad.set_meta("focus_scroll_edge", "start")
	row.add_child(btn_pad)
	_rebind_pad_buttons.append(btn_pad)
	if action == "space":
		for button in [btn_kbm, btn_pad]:
			button.disabled = true
			button.tooltip_text = "Reserved for selecting tiles and activating focused UI controls (A / Enter / Space)."
	return row

func _apply_rebind_btn_visual(btn: Button, ir: Node, action: String, slot: String) -> void:
	if btn == null:
		return
	var icon_path: String = ir.get_action_icon_path(action, slot) if ir else ""
	if icon_path != "" and ResourceLoader.exists(icon_path):
		btn.icon = load(icon_path)
		btn.expand_icon = true
		btn.icon_alignment = HORIZONTAL_ALIGNMENT_CENTER
		btn.add_theme_constant_override("icon_max_width", 38 if action == "space" and slot == "kbm" else 26)
		btn.text = ""
	else:
		btn.icon = null
		btn.text = ir.get_action_label(action, slot) if ir else "—"

func _start_listening(action: String, slot: String, btn: Button) -> void:
	_cancel_listening()
	_listening_action = action
	_listening_slot = slot
	_listening_button = btn
	if btn:
		btn.icon = null
		btn.text = "PRESS KEY..." if slot == "kbm" else "PRESS BTN..."

func _cancel_listening() -> void:
	if _listening_button and is_instance_valid(_listening_button):
		var ir := get_node_or_null("/root/InputRouter")
		_apply_rebind_btn_visual(_listening_button, ir, _listening_action, _listening_slot)
	_listening_action = ""
	_listening_slot = ""
	_listening_button = null

func _apply_button_input_icon(btn: Button, action: String, label_text: String) -> void:
	if btn == null:
		return
	# Generic activation is focus-dependent, not a direct action shortcut.
	if action == "ui_accept":
		btn.icon = null
		btn.text = label_text.strip_edges().to_upper()
		return
	var ir := get_node_or_null("/root/InputRouter")
	var icon_path: String = ir.get_action_icon_path(action) if ir else ""
	if icon_path != "" and ResourceLoader.exists(icon_path):
		btn.icon = load(icon_path)
		btn.expand_icon = true
		btn.add_theme_constant_override("icon_max_width", 28)
		btn.custom_minimum_size.y = maxf(btn.custom_minimum_size.y, 44)
		btn.text = " " + label_text.strip_edges().to_upper() + " "
		var font := btn.get_theme_font("font")
		var font_size := btn.get_theme_font_size("font_size")
		var caption_width := font.get_string_size(btn.text, HORIZONTAL_ALIGNMENT_LEFT, -1, font_size).x
		btn.custom_minimum_size.x = maxf(btn.custom_minimum_size.x, caption_width + 28 + 32)
	else:
		btn.icon = null
		var lbl: String = ir.get_action_label(action) if ir else ""
		btn.text = ("%s %s" % [lbl, label_text.strip_edges()]) if lbl != "" else label_text

func _confirm_abandon_run(reset_data: bool = false) -> void:
	if reset_data and not GameBalance.DEBUG_TOOLS_ENABLED:
		return
	if is_instance_valid(_abandon_overlay) or (not reset_data and (not is_wave_active or not is_paused)):
		return
	_abandon_return_focus = get_viewport().gui_get_focus_owner()
	_abandon_overlay = Control.new()
	_abandon_overlay.name = "AbandonRunOverlay"
	_abandon_overlay.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	_abandon_overlay.process_mode = Node.PROCESS_MODE_ALWAYS
	add_child(_abandon_overlay)
	var backdrop := ColorRect.new()
	backdrop.color = Color(0.01, 0.02, 0.04, 0.88)
	backdrop.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	_abandon_overlay.add_child(backdrop)
	var center := CenterContainer.new()
	center.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	_abandon_overlay.add_child(center)
	var panel := PanelContainer.new()
	panel.custom_minimum_size = Vector2(420, 0)
	center.add_child(panel)
	var padding := MarginContainer.new()
	for side in ["left", "top", "right", "bottom"]:
		padding.add_theme_constant_override("margin_" + side, 24)
	panel.add_child(padding)
	var column := VBoxContainer.new()
	column.add_theme_constant_override("separation", 18)
	padding.add_child(column)
	var modal_header := HBoxContainer.new()
	column.add_child(modal_header)
	var title := Label.new()
	title.text = "RESET ALL DATA?" if reset_data else "ABANDON RUN?"
	_style_menu_title(title)
	modal_header.add_child(title)
	var modal_back := Button.new()
	modal_back.name = "ModalBack"
	_apply_button_input_icon(modal_back, "back", "BACK")
	modal_back.pressed.connect(_close_abandon_confirmation)
	modal_header.add_child(modal_back)
	var message := Label.new()
	message.text = "This permanently deletes every saved run, lifetime statistic, tutorial progress, key binding, and audio/video setting, including the current run." if reset_data else "Abandoning this wave ends your run permanently.\nYou can still inspect the board afterward."
	message.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	message.custom_minimum_size.x = 360
	column.add_child(message)
	var row := HBoxContainer.new()
	row.add_theme_constant_override("separation", 16)
	column.add_child(row)
	var cancel := Button.new()
	cancel.name = "Cancel"
	cancel.text = "CANCEL" if reset_data else "KEEP PLAYING"
	cancel.custom_minimum_size = Vector2(0, 42)
	cancel.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	row.add_child(cancel)
	var confirm := Button.new()
	confirm.name = "ConfirmResetAllData" if reset_data else "ConfirmAbandon"
	confirm.text = "RESET ALL DATA" if reset_data else "ABANDON RUN"
	if not reset_data:
		for color_name in ["font_color", "font_hover_color", "font_pressed_color", "font_focus_color"]:
			confirm.add_theme_color_override(color_name, Color("f87171"))
	confirm.custom_minimum_size = Vector2(0, 42)
	confirm.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	row.add_child(confirm)
	var modal_buttons: Array[Button] = [cancel, confirm, modal_back]
	for index in range(modal_buttons.size()):
		var button := modal_buttons[index]
		var next := modal_buttons[(index + 1) % modal_buttons.size()]
		var previous := modal_buttons[(index + modal_buttons.size() - 1) % modal_buttons.size()]
		button.focus_neighbor_left = button.get_path_to(previous)
		button.focus_neighbor_right = button.get_path_to(next)
		button.focus_next = button.get_path_to(next)
		button.focus_previous = button.get_path_to(previous)
	cancel.pressed.connect(_close_abandon_confirmation)
	confirm.pressed.connect(func():
		_close_abandon_confirmation(false)
		# Stay paused through the terminal transition; never resume combat first.
		if reset_data:
			reset_all_data_requested.emit()
		else:
			abandon_run_requested.emit()
	)
	cancel.grab_focus()


func _close_abandon_confirmation(restore_focus: bool = true) -> void:
	if is_instance_valid(_abandon_overlay):
		_abandon_overlay.hide()
		_abandon_overlay.queue_free()
	_abandon_overlay = null
	if restore_focus and is_instance_valid(_abandon_return_focus) and _abandon_return_focus.is_visible_in_tree():
		_abandon_return_focus.grab_focus()
	_abandon_return_focus = null


func _setup_pause_tab_hint() -> void:
	var hint := pause_menu_overlay.get_node_or_null("Center/Panel/VBox/TabHint")
	if hint:
		hint.hide()
	pause_tabs.get_tab_bar().focus_mode = Control.FOCUS_ALL
	pause_tabs.get_tab_bar().clip_tabs = true


func _refresh_input_prompts() -> void:
	if is_instance_valid(_abandon_overlay):
		_apply_button_input_icon(_abandon_overlay.find_child("ModalBack", true, false), "back", "BACK")
	for button in [_runs_back, _defeat_back]:
		if is_instance_valid(button):
			_apply_button_input_icon(button, "back", "BACK")
	_apply_button_input_icon(btn_close_inspector, "back", "CLOSE")
	if btn_restart_run:
		_apply_button_input_icon(btn_restart_run, "ui_accept", "VIEW BOARD")
	if btn_quit_game:
		_apply_button_input_icon(btn_quit_game, "ui_accept", "QUIT GAME")
	if btn_defeat_quit:
		_apply_button_input_icon(btn_defeat_quit, "ui_accept", "EXIT TO MENU")
	if _tab_hint_rtl:
		_tab_hint_rtl.text = "[center]%s %s to switch tabs[/center]" % [_fmt_input_badge("prev_defense", "Q"), _fmt_input_badge("next_defense", "E")]
	if pause_menu_overlay and pause_menu_overlay.visible:
		_apply_pause_chrome()
	if _tutorial_panel and _tutorial_panel.visible:
		_refresh_tutorial_step()
	if btn_menu:
		var ir := get_node_or_null("/root/InputRouter")
		var menu_act := "back" if (ir == null or ir.active_device == "kbm") else "pause"
		if menu_act == "pause":
			# Use Start button icon on controller
			var start_icon := "res://assets/sprites/ui/input_prompts/xbox/xbox_button_start.png"
			if ResourceLoader.exists(start_icon):
				btn_menu.icon = load(start_icon)
				btn_menu.expand_icon = true
				btn_menu.add_theme_constant_override("icon_max_width", 28)
				btn_menu.text = " MENU "
			else:
				btn_menu.icon = null
				btn_menu.text = " [START] MENU "
		else:
			_apply_button_input_icon(btn_menu, "back", "MENU")
	if btn_start_wave and not is_wave_active:
		var txt := btn_start_wave.text
		var idx := txt.find(" [")
		var base := txt.substr(0, idx) if idx != -1 else txt
		_apply_button_input_icon(btn_start_wave, "start_wave", base)

func _is_fullscreen() -> bool:
	return get_window().mode in [Window.MODE_FULLSCREEN, Window.MODE_EXCLUSIVE_FULLSCREEN]

func _set_fullscreen(enabled: bool) -> void:
	get_window().mode = Window.MODE_FULLSCREEN if enabled else Window.MODE_WINDOWED
	var cfg := ConfigFile.new()
	cfg.load("user://video_settings.cfg")
	cfg.set_value("video", "fullscreen", enabled)
	cfg.save("user://video_settings.cfg")
	var toggle := pause_menu_overlay.find_child("FullscreenToggle", true, false) as BaseButton
	if toggle:
		toggle.set_pressed_no_signal(_is_fullscreen())

func _setup_video_tab() -> void:
	if pause_tabs == null:
		return
	var scroll := ScrollContainer.new()
	scroll.name = "Video"
	var pad := MarginContainer.new()
	pad.add_theme_constant_override("margin_left", 16)
	pad.add_theme_constant_override("margin_right", 16)
	pad.add_theme_constant_override("margin_top", 14)
	pad.add_theme_constant_override("margin_bottom", 14)
	pad.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	scroll.add_child(pad)

	var vbox := VBoxContainer.new()
	vbox.add_theme_constant_override("separation", 10)
	vbox.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	pad.add_child(vbox)

	vbox.add_child(_controls_section_title("DISPLAY & EFFECTS"))

	var cfg := ConfigFile.new()
	var crt_on := true
	if cfg.load("user://video_settings.cfg") == OK:
		crt_on = bool(cfg.get_value("video", "crt_enabled", true))
		if cfg.has_section_key("video", "fullscreen"):
			get_window().mode = Window.MODE_FULLSCREEN if bool(cfg.get_value("video", "fullscreen")) else Window.MODE_WINDOWED

	var fullscreen_toggle := CheckButton.new()
	fullscreen_toggle.name = "FullscreenToggle"
	fullscreen_toggle.text = "FULLSCREEN"
	fullscreen_toggle.set_pressed_no_signal(_is_fullscreen())
	fullscreen_toggle.toggled.connect(_set_fullscreen)
	vbox.add_child(fullscreen_toggle)

	var crt_toggle := CheckButton.new()
	crt_toggle.name = "CrtToggle"
	crt_toggle.text = "CRT / ARCADE FILTER"
	crt_toggle.set_pressed_no_signal(crt_on)
	crt_toggle.toggled.connect(func(enabled: bool):
		var c := ConfigFile.new()
		c.load("user://video_settings.cfg")
		c.set_value("video", "crt_enabled", enabled)
		c.save("user://video_settings.cfg")
		crt_toggled.emit(enabled)
	)
	vbox.add_child(crt_toggle)
	pause_tabs.add_child(scroll)
	var debug_tab := pause_tabs.get_node_or_null("Debug")
	if debug_tab:
		pause_tabs.move_child(debug_tab, pause_tabs.get_child_count() - 1)
	var stats_tab := pause_tabs.get_node_or_null("Statistics")
	if stats_tab:
		pause_tabs.move_child(stats_tab, pause_tabs.get_tab_count() - 2)

func _rebuild_audio_panel() -> void:
	var root: VBoxContainer = pause_menu_overlay.get_node_or_null("Center/Panel/VBox/Tabs/Audio/AudioPad/AudioInner") as VBoxContainer
	if root == null:
		return
	for child in root.get_children():
		if child.name == "MovementToggle":
			child.visible = false
		else:
			child.queue_free()

	root.add_child(_controls_section_title("AUDIO MIXER"))
	var sliders: Array[HSlider] = []
	for bus_name in AudioManager.MIXER_BUSES:
		var row := HBoxContainer.new()
		row.add_theme_constant_override("separation", 10)
		var lab := Label.new()
		lab.text = bus_name.to_upper()
		lab.custom_minimum_size = Vector2(90, 0)
		lab.add_theme_font_size_override("font_size", 16)
		lab.add_theme_color_override("font_color", Color(0.85, 0.9, 0.96, 1.0))
		row.add_child(lab)

		var slider := HSlider.new()
		slider.min_value = 0.0
		slider.max_value = 2.0
		slider.step = 0.01
		slider.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		slider.value = AudioManager.get_bus_linear(bus_name)
		var pct := Label.new()
		pct.custom_minimum_size = Vector2(44, 0)
		pct.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
		pct.text = "%d%%" % int(round(slider.value * 100.0))
		pct.add_theme_font_size_override("font_size", 16)
		slider.value_changed.connect(func(val: float):
			AudioManager.set_bus_linear(bus_name, val)
			pct.text = "%d%%" % int(round(val * 100.0))
		)
		row.add_child(slider)
		row.add_child(pct)
		root.add_child(row)
		sliders.append(slider)


	var btn_reset_audio := Button.new()
	btn_reset_audio.text = "RESET AUDIO"
	btn_reset_audio.custom_minimum_size = Vector2(0, 34)
	btn_reset_audio.pressed.connect(func():
		AudioManager.reset_mixer_defaults()
		for i in range(mini(sliders.size(), AudioManager.MIXER_BUSES.size())):
			sliders[i].value = AudioManager.get_bus_linear(AudioManager.MIXER_BUSES[i])
	)
	root.add_child(btn_reset_audio)

func _controls_section_title(text: String) -> Label:
	var lab := Label.new()
	lab.text = text
	lab.add_theme_font_size_override("font_size", 16)
	lab.add_theme_color_override("font_color", Color(0.22, 0.74, 0.97, 1.0))
	return lab

func _controls_binding_row(action: String, keys: String) -> HBoxContainer:
	var row := HBoxContainer.new()
	row.focus_mode = Control.FOCUS_ALL
	row.add_theme_constant_override("separation", 10)
	row.custom_minimum_size = Vector2(0, 28)

	var chip_wrap := PanelContainer.new()
	chip_wrap.custom_minimum_size = Vector2(100, 24)
	var chip_bg := StyleBoxFlat.new()
	chip_bg.bg_color = Color(0.06, 0.09, 0.14, 1.0)
	chip_bg.set_corner_radius_all(3)
	chip_bg.content_margin_left = 8
	chip_bg.content_margin_right = 8
	chip_bg.content_margin_top = 4
	chip_bg.content_margin_bottom = 4
	chip_wrap.add_theme_stylebox_override("panel", chip_bg)
	var chip := Label.new()
	chip.text = action
	chip.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	chip.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	chip.add_theme_font_size_override("font_size", 16)
	chip.add_theme_color_override("font_color", Color(0.98, 0.88, 0.35, 1.0))
	chip_wrap.add_child(chip)
	row.add_child(chip_wrap)

	var bind := Label.new()
	bind.text = keys
	bind.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	bind.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	bind.add_theme_font_size_override("font_size", 16)
	bind.add_theme_color_override("font_color", Color(0.82, 0.88, 0.94, 1.0))
	row.add_child(bind)
	return row

func _on_pause_tab_changed(_tab: int) -> void:
	_reset_tutorial_feedback()
	if _ui_ready and pause_menu_overlay.is_visible_in_tree():
		AudioManager.play_sfx("ui_select", 0.04, 0.0)
	_collect_pause_focusables()
	_wire_pause_focus_chain()

func _collect_pause_focusables() -> void:
	_pause_focusables.clear()
	if btn_close_pause:
		_pause_focusables.append(btn_close_pause)
	if pause_tabs == null:
		return
	_pause_focusables.append(pause_tabs.get_tab_bar())
	# Prefer in-tab controls; TabContainer itself is awkward for KBM.
	var tab_control := pause_tabs.get_current_tab_control()
	var tab_name := String(tab_control.name) if tab_control else ""
	match tab_name:
		"Statistics":
			_pause_focusables.append(_statistics_tabs.get_tab_bar())
			_pause_focusables.append(_statistics_labels[_statistics_tabs.current_tab])
		"General":
			for child in _general_content.get_children():
				if child is Button and child.visible:
					_pause_focusables.append(child)
		"Controls":
			var ctrl_root: VBoxContainer = pause_menu_overlay.get_node_or_null("Center/Panel/VBox/Tabs/Controls/ControlsPad/ControlsRoot") as VBoxContainer
			if ctrl_root:
				for child in ctrl_root.get_children():
					if child is Control:
						for sub in child.get_children():
							if sub is Button:
								_pause_focusables.append(sub as Control)
		"Audio":
			var audio_root: VBoxContainer = pause_menu_overlay.get_node_or_null("Center/Panel/VBox/Tabs/Audio/AudioPad/AudioInner") as VBoxContainer
			if audio_root:
				for child in audio_root.get_children():
					if child is Button and child.visible:
						_pause_focusables.append(child as Control)
					elif child is HBoxContainer:
						for sub in child.get_children():
							if sub is HSlider:
								_pause_focusables.append(sub as Control)
		"Video":
			var crt_t: Control = pause_menu_overlay.get_node_or_null("Center/Panel/VBox/Tabs/Video")
			if crt_t:
				for toggle_name in ["FullscreenToggle", "CrtToggle"]:
					var btn: Control = crt_t.find_child(toggle_name, true, false) as Control
					if btn:
						_pause_focusables.append(btn)
		"Debug":
			for path in [
				"Center/Panel/VBox/Tabs/Debug/DebugPad/DebugInner/TickRateSlider",
				"Center/Panel/VBox/Tabs/Debug/DebugPad/DebugInner/HBoxReset/BtnReset1",
				"Center/Panel/VBox/Tabs/Debug/DebugPad/DebugInner/HBoxReset/BtnReset2",
				"Center/Panel/VBox/Tabs/Debug/DebugPad/DebugInner/HBoxReset/BtnReset3",
				"Center/Panel/VBox/Tabs/Debug/DebugPad/DebugInner/BtnAddBiomass",
				"Center/Panel/VBox/Tabs/Debug/DebugPad/DebugInner/ResetAllData",
			]:
				var c: Control = pause_menu_overlay.get_node_or_null(path)
				if c:
					_pause_focusables.append(c)
		_:
			pass

func _wire_pause_focus_chain() -> void:
	for i in range(_pause_focusables.size()):
		var cur := _pause_focusables[i]
		if cur == null:
			continue
		cur.focus_mode = Control.FOCUS_ALL
		var nxt := _pause_focusables[(i + 1) % _pause_focusables.size()]
		var prv := _pause_focusables[(i - 1 + _pause_focusables.size()) % _pause_focusables.size()]
		if nxt:
			cur.focus_neighbor_bottom = cur.get_path_to(nxt)
			cur.focus_neighbor_right = cur.get_path_to(nxt)
			cur.focus_next = cur.get_path_to(nxt)
		if prv:
			cur.focus_neighbor_top = cur.get_path_to(prv)
			cur.focus_neighbor_left = cur.get_path_to(prv)
			cur.focus_previous = cur.get_path_to(prv)
	if pause_tabs and btn_close_pause:
		var bar := pause_tabs.get_tab_bar()
		btn_close_pause.focus_neighbor_bottom = btn_close_pause.get_path_to(bar)
		bar.focus_neighbor_top = bar.get_path_to(btn_close_pause)
		if _pause_focusables.size() > 2:
			bar.focus_neighbor_bottom = bar.get_path_to(_pause_focusables[2])
	# Horizontal row groups (header Save/Resume, Debug reset branches): prefer true left/right siblings.
	if pause_tabs and pause_tabs.get_current_tab_control().name == "Controls" and not _rebind_kbm_buttons.is_empty():
		var n := mini(_rebind_kbm_buttons.size(), _rebind_pad_buttons.size())
		for i in range(n):
			var k := _rebind_kbm_buttons[i]
			var p := _rebind_pad_buttons[i]
			k.focus_neighbor_right = k.get_path_to(p)
			p.focus_neighbor_left = p.get_path_to(k)
			if i > 0:
				k.focus_neighbor_top = k.get_path_to(_rebind_kbm_buttons[i - 1])
				p.focus_neighbor_top = p.get_path_to(_rebind_pad_buttons[i - 1])
			elif btn_close_pause:
				k.focus_neighbor_top = k.get_path_to(pause_tabs.get_tab_bar())
				p.focus_neighbor_top = p.get_path_to(pause_tabs.get_tab_bar())
			if i < n - 1:
				k.focus_neighbor_bottom = k.get_path_to(_rebind_kbm_buttons[i + 1])
				p.focus_neighbor_bottom = p.get_path_to(_rebind_pad_buttons[i + 1])
			else:
				if _btn_reset_bindings:
					k.focus_neighbor_bottom = k.get_path_to(_btn_reset_bindings)
					_btn_reset_bindings.focus_neighbor_top = _btn_reset_bindings.get_path_to(k)
				if _btn_reset_bindings:
					p.focus_neighbor_bottom = p.get_path_to(_btn_reset_bindings)
	_wire_pause_hbox_neighbors([
		pause_menu_overlay.get_node_or_null("Center/Panel/VBox/Tabs/Debug/DebugPad/DebugInner/HBoxReset/BtnReset1") as Control,
		pause_menu_overlay.get_node_or_null("Center/Panel/VBox/Tabs/Debug/DebugPad/DebugInner/HBoxReset/BtnReset2") as Control,
		pause_menu_overlay.get_node_or_null("Center/Panel/VBox/Tabs/Debug/DebugPad/DebugInner/HBoxReset/BtnReset3") as Control,
	])

func _wire_pause_hbox_neighbors(row: Array) -> void:
	var items: Array[Control] = []
	for c in row:
		if c is Control and c.visible and c in _pause_focusables:
			items.append(c as Control)
	for i in range(items.size()):
		var cur := items[i]
		if i > 0:
			cur.focus_neighbor_left = cur.get_path_to(items[i - 1])
		if i < items.size() - 1:
			cur.focus_neighbor_right = cur.get_path_to(items[i + 1])

func _focus_pause_default() -> void:
	if is_instance_valid(_abandon_overlay):
		return
	_collect_pause_focusables()
	if _pause_focusables.is_empty():
		return
	# Prefer Resume/Back over Save when opening.
	if btn_close_pause and btn_close_pause in _pause_focusables:
		_auto_focus(btn_close_pause)
	else:
		_auto_focus(_pause_focusables[0])

func _handle_pause_nav(event: InputEvent) -> bool:
	# Mouse wheel scrolling inside pause menu tabs
	if event is InputEventMouseButton and event.pressed:
		var active_scroll := pause_tabs.get_current_tab_control() as ScrollContainer if pause_tabs else null
		if active_scroll:
			if event.button_index == MOUSE_BUTTON_WHEEL_UP:
				active_scroll.scroll_vertical = maxi(0, active_scroll.scroll_vertical - 45)
				return true
			elif event.button_index == MOUSE_BUTTON_WHEEL_DOWN:
				active_scroll.scroll_vertical = active_scroll.scroll_vertical + 45
				return true

	## Q/E (and LB/RB via prev/next_defense) cycle tabs. Arrow keys move within the tab.
	var focused := get_viewport().gui_get_focus_owner()
	var cycle_left: bool = event.is_action_pressed("prev_defense") or (event is InputEventKey and event.pressed and (event.keycode == KEY_Q or event.physical_keycode == KEY_Q))
	var cycle_right: bool = event.is_action_pressed("next_defense") or (event is InputEventKey and event.pressed and (event.keycode == KEY_E or event.physical_keycode == KEY_E))
	if cycle_left:
		_pause_cycle_tab(-1)
		_focus_pause_default()
		return true
	if cycle_right:
		_pause_cycle_tab(1)
		_focus_pause_default()
		return true

	# Keyboard PageUp / PageDown / Up / Down scrolling for active tab scroll container
	if event is InputEventKey and event.pressed:
		var active_scroll := pause_tabs.get_current_tab_control() as ScrollContainer if pause_tabs else null
		if active_scroll:
			if event.keycode == KEY_PAGEUP:
				active_scroll.scroll_vertical = maxi(0, active_scroll.scroll_vertical - 150)
				return true
			elif event.keycode == KEY_PAGEDOWN:
				active_scroll.scroll_vertical = active_scroll.scroll_vertical + 150
				return true

	if event.is_action_pressed("ui_up") or event.is_action_pressed("ui_down") or event.is_action_pressed("ui_left") or event.is_action_pressed("ui_right") or event.is_action_pressed("ui_focus_next") or event.is_action_pressed("ui_focus_prev"):
		if focused is HSlider and (event.is_action_pressed("ui_left") or event.is_action_pressed("ui_right")):
			return false
		if focused == null or not (focused in _pause_focusables):
			_focus_pause_default()
			return true
	return false

func _setup_tutorial_panel() -> void:
	_tutorial_panel = PanelContainer.new()
	_tutorial_panel.name = "TutorialBriefingPanel"
	_tutorial_panel.visible = false
	_tutorial_panel.set_anchors_preset(Control.PRESET_BOTTOM_LEFT)
	_tutorial_panel.offset_left = 28.0
	_tutorial_panel.offset_right = 410.0
	_tutorial_panel.offset_top = -185.0
	_tutorial_panel.offset_bottom = -28.0

	var bg := StyleBoxFlat.new()
	bg.bg_color = Color(0.04, 0.07, 0.11, 0.94)
	bg.border_color = Color(0.22, 0.74, 0.97, 0.85)
	bg.set_border_width_all(2)
	bg.set_corner_radius_all(6)
	bg.content_margin_left = 14
	bg.content_margin_right = 14
	bg.content_margin_top = 10
	bg.content_margin_bottom = 10
	_tutorial_panel.add_theme_stylebox_override("panel", bg)

	var vbox := VBoxContainer.new()
	vbox.add_theme_constant_override("separation", 6)
	_tutorial_panel.add_child(vbox)

	_tutorial_title = Label.new()
	_tutorial_title.add_theme_font_size_override("font_size", 16)
	_tutorial_title.add_theme_color_override("font_color", Color(0.22, 0.74, 0.97, 1.0))
	vbox.add_child(_tutorial_title)

	_tutorial_body = RichTextLabel.new()
	_tutorial_body.bbcode_enabled = true
	_tutorial_body.fit_content = true
	_tutorial_body.scroll_active = false
	_tutorial_body.custom_minimum_size = Vector2(350, 56)
	_tutorial_body.add_theme_font_size_override("normal_font_size", 16)
	_tutorial_body.add_theme_font_size_override("bold_font_size", 16)
	vbox.add_child(_tutorial_body)

	var hbox := HBoxContainer.new()
	hbox.add_theme_constant_override("separation", 10)
	hbox.alignment = BoxContainer.ALIGNMENT_END
	vbox.add_child(hbox)

	_tutorial_btn_skip = Button.new()
	_tutorial_btn_skip.text = "SKIP"
	_tutorial_btn_skip.custom_minimum_size = Vector2(80, 30)
	_tutorial_btn_skip.pressed.connect(func(): _close_tutorial(true))
	hbox.add_child(_tutorial_btn_skip)

	_tutorial_btn_next = Button.new()
	_tutorial_btn_next.text = "NEXT"
	_tutorial_btn_next.custom_minimum_size = Vector2(96, 30)
	_tutorial_btn_next.pressed.connect(func():
		if _tutorial_step < TUTORIAL_STEPS.size() - 1:
			_tutorial_step += 1
			_refresh_tutorial_step()
		else:
			_close_tutorial(true)
	)
	hbox.add_child(_tutorial_btn_next)

	_tutorial_btn_skip.focus_neighbor_right = _tutorial_btn_skip.get_path_to(_tutorial_btn_next)
	_tutorial_btn_next.focus_neighbor_left = _tutorial_btn_next.get_path_to(_tutorial_btn_skip)
	_tutorial_btn_skip.focus_next = _tutorial_btn_skip.get_path_to(_tutorial_btn_next)
	_tutorial_btn_next.focus_previous = _tutorial_btn_next.get_path_to(_tutorial_btn_skip)

	add_child(_tutorial_panel)
	if pause_menu_overlay:
		move_child(_tutorial_panel, pause_menu_overlay.get_index())

func maybe_show_tutorial() -> void:
	if MetaProgression.is_tutorial_completed():
		return
	_tutorial_step = 0
	_refresh_tutorial_step()
	if _tutorial_panel:
		_tutorial_panel.visible = true
	_wire_tutorial_hud_neighbors()

func _wire_tutorial_hud_neighbors() -> void:
	_wire_context_focus()


func _fmt_input_badge(action: String, fallback: String) -> String:
	var ir := get_node_or_null("/root/InputRouter")
	if ir:
		var icon_path: String = ir.get_action_icon_path(action)
		if icon_path != "":
			var texture: Texture2D = load(icon_path)
			var height := 20 if action == "space" else 28
			var width := roundi(float(height) * texture.get_width() / texture.get_height())
			return "[img=%dx%d]%s[/img]" % [width, height, icon_path]
	var lbl: String = ir.get_action_label(action) if ir else fallback
	return "[color=#f8fafc][b]%s[/b][/color]" % lbl

func _refresh_tutorial_step() -> void:
	if _tutorial_step < 0 or _tutorial_step >= TUTORIAL_STEPS.size():
		return
	var step: Dictionary = TUTORIAL_STEPS[_tutorial_step]
	if _tutorial_title:
		_tutorial_title.text = str(step.get("title", ""))
	if _tutorial_body:
		match _tutorial_step:
			0:
				_tutorial_body.text = "Select any green [color=#4ade80]foundation[/color] hex with %s to inspect it." % _fmt_input_badge("space", "Space")
			1:
				_tutorial_body.text = "Pick a defense (%s / %s) and confirm to deploy. [color=#fde047]Place defenses in range of the core or spores to harvest biomass deposits![/color]" % [_fmt_input_badge("prev_defense", "Q"), _fmt_input_badge("next_defense", "E")]
			2:
				_tutorial_body.text = "Select an existing defense and merge a donor defense into it to evolve hybrid traits (up to [color=#facc15]tier 3[/color])."
			3:
				_tutorial_body.text = "Press %s to launch the wave. [color=#94a3b8]Note: Save & Quit is only available between waves.[/color]" % _fmt_input_badge("start_wave", "F")
			_:
				_tutorial_body.text = str(step.get("body", ""))
	if _tutorial_btn_next:
		_tutorial_btn_next.text = "GOT IT" if _tutorial_step == TUTORIAL_STEPS.size() - 1 else "NEXT"

func _close_tutorial(mark_completed: bool) -> void:
	if _tutorial_panel:
		_tutorial_panel.visible = false
	if mark_completed:
		AudioManager.play_sfx("tutorial_complete", 0.0)
		MetaProgression.set_tutorial_completed(true)
	_wire_context_focus()
	focus_board()

func advance_tutorial_on_action(action_name: String) -> void:
	if _tutorial_panel == null or not _tutorial_panel.visible:
		return
	match _tutorial_step:
		0:
			if action_name == "select_tile":
				_tutorial_step = 1
				_refresh_tutorial_step()
		1:
			if action_name == "place":
				_tutorial_step = 2
				_refresh_tutorial_step()
		2:
			if action_name == "merge":
				_tutorial_step = 3
				_refresh_tutorial_step()
		3:
			if action_name == "start_wave":
				_close_tutorial(true)


func _style_menu_title(title: Label) -> void:
	title.horizontal_alignment = HORIZONTAL_ALIGNMENT_LEFT
	title.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	title.add_theme_color_override("font_color", Color("38bdf8"))
	title.add_theme_font_size_override("font_size", 22)


func _setup_menu_headers() -> void:
	_style_menu_title(pause_title)
	var column: VBoxContainer = defeat_overlay.get_node("Center/Panel/VBox")
	var header: HBoxContainer = column.get_node("HeaderBox")
	var title: Label = header.get_node("Title")
	title.text = "GAME OVER"
	_style_menu_title(title)
	_defeat_back = Button.new()
	_defeat_back.name = "BackToBoard"
	_defeat_back.custom_minimum_size = Vector2(100, 36)
	_apply_button_input_icon(_defeat_back, "back", "BACK")
	_defeat_back.pressed.connect(func(): btn_restart_run.pressed.emit())
	header.add_child(_defeat_back)
	for button in [btn_restart_run, btn_defeat_quit]:
		button.custom_minimum_size.x = 150
	# Explicit focus loop includes the header, summary, and every action.
	btn_restart_run.remove_theme_stylebox_override("normal")
	var controls: Array[Control] = [_defeat_back, defeat_stats_label, btn_restart_run, btn_defeat_quit]
	for index in range(controls.size()):
		var item := controls[index]
		var next := controls[(index + 1) % controls.size()]
		var previous := controls[(index - 1 + controls.size()) % controls.size()]
		item.focus_mode = Control.FOCUS_ALL
		item.focus_next = item.get_path_to(next)
		item.focus_previous = item.get_path_to(previous)
		item.focus_neighbor_bottom = item.get_path_to(next)
		item.focus_neighbor_top = item.get_path_to(previous)


func _setup_general_tab() -> void:
	var scroll := ScrollContainer.new()
	scroll.name = "General"
	scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	pause_tabs.add_child(scroll)
	pause_tabs.move_child(scroll, 0)
	var margin := MarginContainer.new()
	margin.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	for side in ["left", "top", "right", "bottom"]:
		margin.add_theme_constant_override("margin_" + side, 16)
	scroll.add_child(margin)
	_general_content = VBoxContainer.new()
	_general_content.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_general_content.add_theme_constant_override("separation", 12)
	margin.add_child(_general_content)
	if btn_save_quit:
		btn_save_quit.reparent(_general_content)
	_view_summary_button = Button.new()
	_view_summary_button.name = "ViewSummary"
	_view_summary_button.text = "VIEW SUMMARY"
	_view_summary_button.custom_minimum_size = Vector2(0, 40)
	_view_summary_button.hide()
	_general_content.add_child(_view_summary_button)
	_view_summary_button.pressed.connect(func():
		if is_game_over_inspect and not _last_defeat_stats.is_empty():
			get_tree().paused = true
			show_defeat_screen(_last_defeat_stats)
	)
	if GameBalance.DEBUG_TOOLS_ENABLED:
		_reset_game_over_button = Button.new()
		_reset_game_over_button.name = "ResetGameOver"
		_reset_game_over_button.text = "RESET GAME OVER (DEBUG)"
		_reset_game_over_button.tooltip_text = "Restore core health and retry the current wave on this board. Recorded results remain unchanged."
		_reset_game_over_button.custom_minimum_size = Vector2(0, 40)
		_reset_game_over_button.hide()
		_general_content.add_child(_reset_game_over_button)
		_reset_game_over_button.pressed.connect(func(): reset_game_over_requested.emit())
	pause_tabs.current_tab = 0


func _set_menu_capture_mode(enabled: bool) -> void:
	if enabled == _menu_capture_mode:
		return
	_menu_capture_mode = enabled
	var panel: PanelContainer = main_menu_center.get_node("Panel")
	if enabled:
		_menu_capture_panel_style = panel.get_theme_stylebox("panel")
		_menu_capture_panel_size = panel.custom_minimum_size
		panel.add_theme_stylebox_override("panel", StyleBoxEmpty.new())
		panel.custom_minimum_size = Vector2.ZERO
		var candidates: Array[Node] = get_children()
		candidates.append_array(main_menu_overlay.get_children())
		candidates.append_array(panel.get_node("VBox").get_children())
		for child in candidates:
			if not child is Control or child in [main_menu_overlay, main_menu_center, logo_texture] or child.name in ["MenuBackdrop", "GameTitle"]:
				continue
			_menu_capture_visibility[child] = child.visible
			child.hide()
		var focused := get_viewport().gui_get_focus_owner()
		if focused:
			focused.release_focus()
	else:
		for child in _menu_capture_visibility:
			if is_instance_valid(child):
				child.visible = _menu_capture_visibility[child]
		_menu_capture_visibility.clear()
		panel.add_theme_stylebox_override("panel", _menu_capture_panel_style)
		panel.custom_minimum_size = _menu_capture_panel_size
		if btn_resume_run.visible:
			_auto_focus(btn_resume_run)
		else:
			_auto_focus(btn_start_game)


func reset_game_over_debug_ui() -> void:
	is_game_over_inspect = false
	is_run_in_progress = true
	_last_defeat_stats.clear()
	hide_defeat_screen()
	_apply_pause_chrome()


func _reset_tutorial_feedback() -> void:
	if is_instance_valid(_btn_reset_tutorial):
		_btn_reset_tutorial.text = "RESET TUTORIAL"
	if is_instance_valid(_copy_seed_button):
		_copy_seed_button.text = "COPY SEED"


func _reset_delete_confirmation(button: Button) -> void:
	if not is_instance_valid(button):
		return
	button.set_meta("confirming", false)
	button.text = "DELETE"
	button.self_modulate = Color.WHITE
	for key in ["font_color", "font_hover_color", "font_pressed_color", "font_focus_color"]:
		button.remove_theme_color_override(key)


var _focus_layout_key: Array = []

func _wire_context_focus() -> void:
	# Tab follows reading order; arrow keys follow the actual rows.
	var types: Array[Control] = []
	var actions: Array[Control] = []
	if _context_open and type_picker.visible:
		for button in buttons:
			if button.visible and not button.disabled:
				types.append(button)
	if _context_open:
		for button in [btn_confirm, btn_recycle_defense]:
			if button.visible and not button.disabled and button.modulate.a > 0.5:
				actions.append(button)
	var chrome: Array[Control] = [btn_menu]
	if btn_start_wave.visible and not btn_start_wave.disabled:
		chrome.append(btn_start_wave)
	var layout_key := [_context_open, types, actions, chrome, _tutorial_panel.visible if is_instance_valid(_tutorial_panel) else false]
	if layout_key == _focus_layout_key:
		return
	_focus_layout_key = layout_key
	var controls: Array[Control] = []
	controls.append_array(chrome)
	if _context_open:
		controls.append(btn_close_inspector)
	controls.append_array(types)
	controls.append_array(actions)
	var tutorial_visible := _tutorial_panel != null and _tutorial_panel.visible
	if tutorial_visible:
		controls.append(_tutorial_btn_skip)
		controls.append(_tutorial_btn_next)
	for index in range(controls.size()):
		var item := controls[index]
		item.focus_next = item.get_path_to(controls[(index + 1) % controls.size()])
		item.focus_previous = item.get_path_to(controls[(index - 1 + controls.size()) % controls.size()])
	# Right enters the context rail. Vertical movement stays in the HUD/tutorial column.
	btn_menu.focus_neighbor_left = btn_menu.get_path_to(btn_menu)
	btn_menu.focus_neighbor_right = btn_menu.get_path_to(btn_close_inspector if _context_open and chrome.size() == 1 else chrome[-1])
	btn_start_wave.focus_neighbor_left = btn_start_wave.get_path_to(btn_menu)
	btn_start_wave.focus_neighbor_right = btn_start_wave.get_path_to(btn_close_inspector if _context_open else btn_start_wave)
	for item in chrome:
		item.focus_neighbor_bottom = item.get_path_to(_tutorial_btn_skip if item == btn_menu else _tutorial_btn_next) if tutorial_visible else item.get_path_to(item)
		item.focus_neighbor_top = item.get_path_to(item)
	if tutorial_visible:
		_tutorial_btn_skip.focus_neighbor_top = _tutorial_btn_skip.get_path_to(btn_menu)
		_tutorial_btn_next.focus_neighbor_top = _tutorial_btn_next.get_path_to(chrome[-1])
		_tutorial_btn_skip.focus_neighbor_bottom = _tutorial_btn_skip.get_path_to(_tutorial_btn_skip)
		_tutorial_btn_next.focus_neighbor_bottom = _tutorial_btn_next.get_path_to(_tutorial_btn_next)
		_tutorial_btn_skip.focus_neighbor_left = _tutorial_btn_skip.get_path_to(_tutorial_btn_skip)
		_tutorial_btn_skip.focus_neighbor_right = _tutorial_btn_skip.get_path_to(_tutorial_btn_next)
		_tutorial_btn_next.focus_neighbor_left = _tutorial_btn_next.get_path_to(_tutorial_btn_skip)
		_tutorial_btn_next.focus_neighbor_right = _tutorial_btn_next.get_path_to(_tutorial_btn_next)
	if not _context_open:
		return
	var first_content: Control = types[0] if not types.is_empty() else (actions[0] if not actions.is_empty() else chrome[-1])
	btn_close_inspector.focus_neighbor_top = btn_close_inspector.get_path_to(btn_close_inspector)
	btn_close_inspector.focus_neighbor_bottom = btn_close_inspector.get_path_to(first_content)
	btn_close_inspector.focus_neighbor_left = btn_close_inspector.get_path_to(chrome[-1])
	for index in range(types.size()):
		var item := types[index]
		var below: Control = actions[0] if not actions.is_empty() else btn_close_inspector
		item.focus_neighbor_top = item.get_path_to(btn_close_inspector)
		item.focus_neighbor_bottom = item.get_path_to(below)
		item.focus_neighbor_left = item.get_path_to(types[maxi(0, index - 1)])
		item.focus_neighbor_right = item.get_path_to(types[mini(types.size() - 1, index + 1)])
	for index in range(actions.size()):
		var item := actions[index]
		var above: Control = types[selected_type] if types.size() > selected_type else btn_close_inspector
		item.focus_neighbor_top = item.get_path_to(above if index == 0 else actions[index - 1])
		item.focus_neighbor_bottom = item.get_path_to(actions[index + 1] if index + 1 < actions.size() else btn_close_inspector)


func _uppercase_ui_captions(node: Node) -> void:
	if node is Label:
		node.uppercase = true
	elif node is Button:
		node.text = node.text.to_upper()
	if node is TabContainer:
		for index in range(node.get_tab_count()):
			node.set_tab_title(index, node.get_tab_title(index).to_upper())
	for child in node.get_children():
		_uppercase_ui_captions(child)


func _advance_ui_focus(backwards: bool = false) -> void:
	var playing := has_started and not is_paused and not defeat_overlay.visible and not pause_menu_overlay.visible
	if playing and not _ui_nav_enabled:
		set_ui_nav_enabled(true)
		board_nav_mode_changed.emit(false)
		_wire_context_focus()
		if btn_start_wave.visible and not btn_start_wave.disabled:
			btn_start_wave.grab_focus()
		else:
			btn_menu.grab_focus()
		return
	var focused := get_viewport().gui_get_focus_owner()
	if focused and focused.is_visible_in_tree():
		var next := focused.find_prev_valid_focus() if backwards else focused.find_next_valid_focus()
		if next:
			next.grab_focus()
		return
	if _context_open and not is_paused and not defeat_overlay.visible:
		_grab_context_focus()
	elif _runs_panel and _runs_panel.visible:
		_new_run_name_edit.grab_focus()
	elif defeat_overlay.visible:
		btn_restart_run.grab_focus()
	elif pause_menu_overlay.visible:
		_focus_pause_default()
	elif main_menu_overlay.visible:
		if btn_resume_run and btn_resume_run.visible:
			btn_resume_run.grab_focus()
		else:
			btn_start_game.grab_focus()


func _setup_statistics() -> void:
	_btn_statistics = Button.new()
	_btn_statistics.text = "STATISTICS"
	_btn_statistics.custom_minimum_size = Vector2(0, 38)
	btn_start_game.get_parent().add_child(_btn_statistics)
	btn_start_game.get_parent().move_child(_btn_statistics, btn_open_how_to_play.get_index())
	_btn_statistics.pressed.connect(func():
		open_options_from_main_menu()
		pause_tabs.current_tab = _statistics_tabs.get_parent().get_parent().get_index()
	)
	var scroll := ScrollContainer.new()
	scroll.name = "Statistics"
	scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	pause_tabs.add_child(scroll)
	pause_tabs.move_child(scroll, pause_tabs.get_tab_count() - 2)
	var padding := MarginContainer.new()
	padding.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	for side in ["left", "top", "right", "bottom"]:
		padding.add_theme_constant_override("margin_" + side, 24)
	scroll.add_child(padding)
	_statistics_tabs = TabContainer.new()
	_statistics_tabs.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_statistics_tabs.get_tab_bar().focus_mode = Control.FOCUS_ALL
	padding.add_child(_statistics_tabs)
	for caption in ["TOTALS", "BESTS"]:
		var grid := GridContainer.new()
		var table_padding := MarginContainer.new()
		table_padding.name = caption
		for side in ["left", "top", "right", "bottom"]:
			table_padding.add_theme_constant_override("margin_" + side, 20)
		_statistics_tabs.add_child(table_padding)
		grid.name = "StatsTable"
		grid.columns = 2
		grid.focus_mode = Control.FOCUS_ALL
		grid.custom_minimum_size = Vector2.ZERO
		grid.size_flags_vertical = Control.SIZE_SHRINK_BEGIN
		grid.add_theme_constant_override("h_separation", 32)
		grid.add_theme_constant_override("v_separation", defeat_stats_label.get_theme_constant("table_v_separation"))
		table_padding.add_child(grid)
		_statistics_labels.append(grid)
	_statistics_tabs.tab_changed.connect(func(_index: int):
		_collect_pause_focusables()
		_wire_pause_focus_chain()
	)
	_refresh_statistics()
	_wire_main_menu_focus_chain()


func _refresh_statistics() -> void:
	if _statistics_labels.is_empty():
		return
	var meta := MetaProgression.load_meta()
	var totals: Dictionary = meta.get("totals", {})
	var bests: Dictionary = meta.get("bests", {})
	var rows := [
		[["RUNS STARTED", totals.get("runs", 0)], ["RUNS COMPLETED", totals.get("completed_runs", 0)], ["ENEMIES DEFEATED", totals.get("kills", 0)], ["BIOMASS COLLECTED", totals.get("biomass_collected", 0)], ["DEFENSES PLACED", totals.get("defenses_placed", 0)], ["WAVES COMPLETED", totals.get("waves_completed", 0)], ["TIME PLAYED", _format_play_time(float(totals.get("run_time", 0)))]],
		[["HIGHEST WAVE", maxi(MetaProgression.get_high_wave(), int(bests.get("wave", 1)))], ["MOST ENEMIES DEFEATED", bests.get("kills", 0)], ["MOST BIOMASS COLLECTED", bests.get("biomass_collected", 0)], ["MOST DEFENSES", bests.get("defenses_placed", 0)], ["MOST WAVES COMPLETED", bests.get("waves_completed", 0)], ["LONGEST RUN", _format_play_time(float(bests.get("run_time", 0)))]]
	]
	for index in range(2):
		var grid := _statistics_labels[index]
		for child in grid.get_children():
			grid.remove_child(child)
			child.queue_free()
		for row in rows[index]:
			for column in range(2):
				var label := Label.new()
				var row_height := ceilf(defeat_stats_label.get_theme_font("normal_font").get_height(defeat_stats_label.get_theme_font_size("normal_font_size")))
				label.custom_minimum_size = Vector2(0, row_height)
				label.clip_text = true
				label.add_theme_font_size_override("font_size", defeat_stats_label.get_theme_font_size("normal_font_size"))
				label.size_flags_horizontal = Control.SIZE_EXPAND_FILL
				label.size_flags_stretch_ratio = 3.0 if column == 0 else 1.0
				label.text = str(int(row[column])) if row[column] is float else str(row[column])
				label.add_theme_color_override("font_color", Color("94a3b8") if column == 0 else (Color("4ade80") if str(row[0]).contains("BIOMASS") else Color.WHITE))
				grid.add_child(label)


static func _format_play_time(seconds: float) -> String:
	var total := int(seconds)
	return "%dh %02dm %02ds" % [floori(total / 3600.0), floori(total / 60.0) % 60, total % 60]


static func _format_biomass_cost(affordable: bool) -> String:
	return "[color=%s]COST:[/color] [color=#4ade80]%d BIOMASS[/color]" % ["#4ade80" if affordable else "#ef4444", GameBalance.DEFENSE_COST]


func _setup_resource_yield_label() -> void:
	_resource_yield_label = RichTextLabel.new()
	_resource_yield_label.name = "ResourceYield"
	_resource_yield_label.bbcode_enabled = true
	_resource_yield_label.fit_content = true
	_resource_yield_label.scroll_active = false
	_resource_yield_label.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_resource_yield_label.hide()
	inspector_stats.get_parent().add_child(_resource_yield_label)
	inspector_stats.get_parent().move_child(_resource_yield_label, inspector_stats.get_index() + 1)


func set_resource_preview(biomass_yields: Dictionary, wave_num: int, active: bool, remaining: Dictionary = {}, totals: Dictionary = {}) -> void:
	_resource_yields = biomass_yields
	_resource_remaining = remaining
	_resource_totals = totals
	_wave_resource_remaining = 0
	_wave_resource_total = 0
	for amount in remaining.values():
		_wave_resource_remaining += int(amount)
	for amount in totals.values():
		_wave_resource_total += int(amount)
	_resource_wave = wave_num
	_resource_wave_active = active
	_refresh_resource_yield()


func _refresh_resource_yield() -> void:
	if not is_instance_valid(_resource_yield_label):
		return
	_resource_yield_label.visible = _context_open and _context_mode == "info" and _inspected_tile_type in [HexDAG.NodeType.CORE, HexDAG.NodeType.SPAWNER] and not is_game_over_inspect
	if not _resource_yield_label.visible:
		return
	var amount := int(_resource_yields.get(inspected_defense_coord, 0))
	var heading := "THIS WAVE" if _resource_wave_active else "NEXT WAVE"
	_resource_yield_label.text = "[b]%s (%d):[/b] [color=#4ade80]%d BIOMASS[/color]" % [heading, _resource_wave, amount]
	if _resource_wave_active:
		var remaining := int(_resource_remaining.get(inspected_defense_coord, 0))
		var total := int(_resource_totals.get(inspected_defense_coord, 0))
		_resource_yield_label.text = "[b]THIS WAVE (%d):[/b] [color=#4ade80]%d / %d BIOMASS[/color]" % [_resource_wave, remaining, total]
		_resource_yield_label.text += "\nRemaining / total. Next-wave yield updates after the frontier expands."
	elif amount == 0:
		_resource_yield_label.text += "\nNo biomass deposit will spawn here next wave."


func _setup_reset_data_button() -> void:
	if not GameBalance.DEBUG_TOOLS_ENABLED:
		return
	_reset_data_button = Button.new()
	_reset_data_button.name = "ResetAllData"
	_reset_data_button.text = "RESET ALL DATA"
	_reset_data_button.custom_minimum_size = Vector2(0, 40)
	_reset_data_button.add_theme_color_override("font_color", Color("ef4444"))
	btn_add_biomass.get_parent().add_child(_reset_data_button)
	_reset_data_button.pressed.connect(func(): _confirm_abandon_run(true))


func refresh_after_data_reset(success: bool) -> void:
	_refresh_statistics()
	if _runs_list_vbox:
		_refresh_runs_list()
	_rebuild_controls_panel()
	_rebuild_audio_panel()
	var video_toggle := pause_menu_overlay.find_child("CrtToggle", true, false) as BaseButton
	if video_toggle:
		video_toggle.set_pressed_no_signal(true)
	if is_instance_valid(_reset_data_button):
		_reset_data_button.text = "RESET ALL DATA" if success else "RESET INCOMPLETE - CHECK LOG"


func _setup_enemy_stat_bars() -> void:
	_enemy_stats_container = VBoxContainer.new()
	_enemy_stats_container.name = "EnemyStats"
	inspector_stats.get_parent().add_child(_enemy_stats_container)
	inspector_stats.get_parent().move_child(_enemy_stats_container, _resource_yield_label.get_index() + 1)
	_enemy_profile_label = RichTextLabel.new()
	_enemy_profile_label.bbcode_enabled = true
	_enemy_profile_label.fit_content = true
	_enemy_profile_label.scroll_active = false
	_enemy_stats_container.add_child(_enemy_profile_label)
	_enemy_potential_damage_label = Label.new()
	_enemy_potential_damage_label.name = "PotentialCoreDamage"
	_enemy_potential_damage_label.add_theme_font_size_override("font_size", 16)
	_enemy_potential_damage_label.tooltip_text = "Total core damage if every enemy scheduled from this spore reaches the core intact. Killing Fission Slime parents can change this total."
	_enemy_stats_container.add_child(_enemy_potential_damage_label)
	for key in ["MAX HP", "SPEED", "ARMOR"]:
		var row := StatCompareBar.new()
		row.set_values(key, 0, 0, 1)
		_enemy_stats_container.add_child(row)
		_enemy_stat_rows.append(row)
	_enemy_stats_container.hide()


func set_enemy_profiles(profiles: Dictionary, bounds: Dictionary) -> void:
	_enemy_profiles = profiles
	_enemy_stat_bounds = bounds
	_refresh_enemy_stats()


func _refresh_enemy_stats() -> void:
	if not is_instance_valid(_enemy_stats_container):
		return
	_enemy_stats_container.visible = _context_open and _context_mode == "info" and _inspected_tile_type == HexDAG.NodeType.SPAWNER
	if not _enemy_stats_container.visible:
		return
	var profile: Dictionary = _enemy_profiles.get(inspected_defense_coord, {})
	_enemy_potential_damage_label.text = "POTENTIAL CORE DAMAGE: %d" % int(profile.get("potential_core_damage", 0))
	_enemy_profile_label.text = "ENEMY STATS — WAVE %d\n%d ENEMIES · LEVELS %d–%d" % [_resource_wave, profile.get("count", 0), profile.get("min_level", 0), profile.get("max_level", 0)]
	var keys := ["MAX HP", "SPEED", "ARMOR"]
	for index in range(keys.size()):
		var key: String = keys[index]
		var value := float(profile.get(key, 0))
		_enemy_stat_rows[index].set_values(key, value, value, _enemy_stat_bounds.get(key, 1), key != "SPEED")
