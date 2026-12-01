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
signal restart_run_requested()
signal quit_to_menu_requested()
signal defense_recycle_requested(coord: Vector2i)
signal inspector_closed()
signal board_nav_mode_changed(enabled: bool)
signal abandon_run_requested()
signal crt_toggled(enabled: bool)

const WEAPON_NAMES := ["TURRET", "ARTILLERY", "PYLON", "TESLA", "FLAK"]
const WEAPON_ROLES := [
	"Kinetic DPS — single-target vulcan",
	"Siege lob — AoE mortar with min range",
	"Pierce beam — lane clear optics",
	"Chain shock — voltaic crowd control",
	"Shrapnel + path traps — swarm denial",
]
const TOWER_SHEETS := [
	"res://assets/sprites/ui_icon_tower_turret/sheet.png",
	"res://assets/sprites/ui_icon_tower_artillery/sheet.png",
	"res://assets/sprites/ui_icon_tower_pylon/sheet.png",
	"res://assets/sprites/ui_icon_tower_tesla/sheet.png",
	"res://assets/sprites/ui_icon_tower_flak/sheet.png",
]

const CONTEXT_HIDDEN_X := 340.0
const CONTEXT_VISIBLE_X := -24.0
const STAT_BAR_LABELS := [
	"FIREPOWER", "CADENCE", "RANGE", "MIN RANGE",
	"PIERCE", "CHAIN", "BLAST", "CALTROPS",
]

var is_run_in_progress: bool = false

@onready var spore_health_label: Label = $TopBar/Panel/VBox/CoreHealthLabel
@onready var spore_health_bar: ProgressBar = $TopBar/Panel/VBox/CoreHealthBar
@onready var wave_label: Label = $TopBar/Panel/VBox/HBoxStatus/WaveLabel
@onready var step_label: Label = $TopBar/Panel/VBox/HBoxStatus/StepLabel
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
@onready var btn_sell_defense: Button = $ContextRail/Panel/VBox/BtnSell
@onready var btn_close_inspector: Button = $ContextRail/Panel/VBox/HeaderHBox/BtnCloseInspector

var inspected_defense_coord: Vector2i = Vector2i(-999, -999)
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
var is_wave_running: bool = false
var run_seed_display: int = 0
var _menu_buttons_wired: bool = false
var _context_tween: Tween = null
var _ui_nav_enabled: bool = false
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
var _controls_scroll_tween: Tween = null
var _tab_hint_rtl: RichTextLabel = null
var _tutorial_step: int = 0
const TUTORIAL_STEPS := [
	{
		"title": "TACTICAL BRIEFING (1/4) — SELECT TILE",
		"body": "Click, press [b]Space[/b], or press Gamepad [b]A[/b] on any green [color=#4ade80]Foundation[/color] hex to inspect it.",
	},
	{
		"title": "TACTICAL BRIEFING (2/4) — PLACE DEFENSE",
		"body": "Choose a turret with [b]1–5[/b], [b]Q/E[/b], or [b]LB/RB[/b], then press [b]Confirm[/b] ([b]Enter[/b] / [b]A[/b]) to deploy.",
	},
	{
		"title": "TACTICAL BRIEFING (3/4) — MERGE & UPGRADE",
		"body": "Select an existing defense and merge another turret into it to evolve hybrid traits (up to [color=#facc15]Tier 3[/color]).",
	},
	{
		"title": "TACTICAL BRIEFING (4/4) — LAUNCH WAVE",
		"body": "Press [b]START WAVE[/b] ([b]F[/b] / [b]X[/b]) when ready. [color=#94a3b8]Note: Save & Quit is only available between waves.[/color]",
	},
]

func show_defeat_screen(stats: Dictionary) -> void:
	var wave = int(stats.get("wave", 1))
	var biomass_harvested = int(stats.get("biomass", 0))
	var kills = int(stats.get("kills", 0))
	var peak_defenses = int(stats.get("peak_defenses", 0))
	var run_time = float(stats.get("run_time", 0.0))
	var seed_val = int(stats.get("run_seed", run_seed_display))
	var mins = int(run_time / 60.0)
	var secs = int(run_time) % 60
	var high_wave = MetaProgression.get_high_wave()
	var new_best_txt = " [color=#facc15]★ NEW PERSONAL BEST ★[/color]" if wave >= high_wave and wave > 1 else ""

	if defeat_stats_label:
		defeat_stats_label.text = "[font_size=15][color=#f87171][b]TACTICAL DEFEAT ANALYSIS[/b][/color]%s[/font_size]\n\n" % new_best_txt + \
			"[table=2]" + \
			"[cell][color=#94a3b8]SECTOR WAVE REACHED:[/color][/cell][cell][b]%d[/b][/cell]" % wave + \
			"[cell][color=#94a3b8]ALL-TIME RECORD:[/color][/cell][cell][color=#38bdf8][b]WAVE %d[/b][/color][/cell]" % high_wave + \
			"[cell][color=#94a3b8]BIO-CORRUPTIONS PURGED:[/color][/cell][cell][b]%d[/b][/cell]" % kills + \
			"[cell][color=#94a3b8]BIOMATTER HARVESTED:[/color][/cell][cell][color=#4ade80][b]%d[/b][/color][/cell]" % biomass_harvested + \
			"[cell][color=#94a3b8]PEAK STRUCTURE NETWORK:[/color][/cell][cell][b]%d[/b][/cell]" % peak_defenses + \
			"[cell][color=#94a3b8]TIME IN OPERATIONAL FIELD:[/color][/cell][cell][b]%02d:%02d[/b][/cell]" % [mins, secs] + \
			"[cell][color=#94a3b8]CARTOGRAPHIC SEED:[/color][/cell][cell][color=#cbd5e1]%d[/color][/cell]" % seed_val + \
			"[/table]\n\n" + \
			"[color=#ef4444]The Hive swarm has breached the inner containment ring. All defenses decommissioned.[/color]"
	if defeat_overlay:
		defeat_overlay.visible = true
	if btn_restart_run:
		btn_restart_run.grab_focus()

func hide_defeat_screen() -> void:
	if defeat_overlay:
		defeat_overlay.visible = false

func _setup_defeat_overlay() -> void:
	if btn_restart_run:
		btn_restart_run.pressed.connect(func():
			hide_defeat_screen()
			restart_run_requested.emit()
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

func _ready() -> void:
	# Must keep processing while tree is paused so ESC can unpause / menus stay live.
	process_mode = Node.PROCESS_MODE_ALWAYS

	var movement_toggle: CheckButton = $PauseMenuOverlay/Center/Panel/VBox/Tabs/Audio/AudioPad/AudioInner/MovementToggle
	if movement_toggle:
		movement_toggle.visible = false

	buttons = [btn_turret, btn_artillery, btn_pylon, btn_tesla, btn_flak]
	_setup_tower_icons()
	for i in range(buttons.size()):
		var idx = i
		buttons[i].pressed.connect(func(): select_defense(idx))

	if btn_start_wave:
		btn_start_wave.pressed.connect(func(): start_wave_requested.emit())
	if btn_confirm:
		btn_confirm.pressed.connect(func(): confirm_action_requested.emit())
	if btn_sell_defense:
		btn_sell_defense.pressed.connect(func():
			if inspected_defense_coord != Vector2i(-999, -999):
				defense_recycle_requested.emit(inspected_defense_coord)
				close_inspector()
		)
	if btn_close_inspector:
		btn_close_inspector.pressed.connect(func(): close_inspector())

	_setup_board_focus_proxy()
	_setup_focus_neighbors()
	_setup_main_menu_buttons()
	_setup_defeat_overlay()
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
		btn_add_biomass.pressed.connect(func(): add_biomass_requested.emit(500))

	btn_save_quit = Button.new()
	btn_save_quit.text = "SAVE & QUIT RUN"
	btn_save_quit.custom_minimum_size = Vector2(0, 40)
	btn_save_quit.pressed.connect(func():
		if is_wave_running:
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
	_rebuild_controls_panel()
	_rebuild_audio_panel()
	_setup_video_tab()
	_setup_pause_tab_hint()
	_setup_tutorial_panel()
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
	call_deferred("_focus_main_menu_default")

func _setup_tower_icons() -> void:
	for i in range(mini(buttons.size(), TOWER_SHEETS.size())):
		if not ResourceLoader.exists(TOWER_SHEETS[i]):
			continue
		var tex: Texture2D = load(TOWER_SHEETS[i])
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
	var has_save := SaveManager.has_save_file()
	if btn_resume_run:
		btn_resume_run.visible = has_save
	if btn_start_game:
		if has_save:
			btn_start_game.text = "ABANDON & NEW RUN"
		else:
			btn_start_game.text = "NEW RUN"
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
	if main_menu_overlay == null or not main_menu_overlay.visible:
		return
	if btn_resume_run and btn_resume_run.visible:
		btn_resume_run.grab_focus()
	elif btn_start_game:
		btn_start_game.grab_focus()

func _wire_main_menu_focus_chain() -> void:
	var menu_chain: Array[Control] = []
	for b in [btn_resume_run, btn_start_game, btn_open_how_to_play, btn_quit_game]:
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
	if pause_menu_overlay and pause_menu_overlay.visible and pause_tabs:
		var ry := Input.get_joy_axis(0, JOY_AXIS_RIGHT_Y)
		if absf(ry) > 0.2:
			var active_scroll: ScrollContainer = null
			match pause_tabs.current_tab:
				0: active_scroll = pause_menu_overlay.get_node_or_null("Center/Panel/VBox/Tabs/Controls") as ScrollContainer
				1: active_scroll = pause_menu_overlay.get_node_or_null("Center/Panel/VBox/Tabs/Audio") as ScrollContainer
				2: active_scroll = pause_menu_overlay.get_node_or_null("Center/Panel/VBox/Tabs/Debug") as ScrollContainer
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
	if btn_sell_defense and btn_sell_defense.modulate.a > 0.5:
		out.append(btn_sell_defense)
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
	if btn_confirm and btn_sell_defense:
		btn_confirm.focus_next = btn_confirm.get_path_to(btn_sell_defense)
		btn_sell_defense.focus_previous = btn_sell_defense.get_path_to(btn_confirm)
		if btn_close_inspector:
			btn_sell_defense.focus_next = btn_sell_defense.get_path_to(btn_close_inspector)

	if buttons.size() > 0 and buttons[0] and btn_confirm:
		_link_focus(buttons[0], btn_confirm, "down")
	_link_focus(btn_confirm, btn_sell_defense, "down")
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

func _grab_context_focus() -> void:
	if not _ui_nav_enabled:
		return
	# Prefer type row when placing/merging so arrows move between icons naturally
	if type_picker and type_picker.visible and buttons.size() > 0 and buttons[selected_type]:
		buttons[selected_type].grab_focus()
	elif btn_confirm and btn_confirm.visible and not btn_confirm.disabled:
		btn_confirm.grab_focus()
	elif btn_close_inspector and btn_close_inspector.visible:
		btn_close_inspector.grab_focus()
	elif btn_start_wave:
		btn_start_wave.grab_focus()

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

func _on_start_game_pressed() -> void:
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
		btn_resume_run.grab_focus()
	elif btn_start_game:
		btn_start_game.grab_focus()

func _apply_pause_chrome() -> void:
	if pause_title:
		pause_title.text = "OPTIONS" if options_from_menu else "PAUSED"
		pause_title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		pause_title.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	if btn_close_pause:
		btn_close_pause.custom_minimum_size = Vector2(110, 0)
		_apply_button_input_icon(btn_close_pause, "back", "BACK" if options_from_menu else "RESUME")
	if btn_save_quit:
		btn_save_quit.visible = not options_from_menu
		if is_wave_running:
			btn_save_quit.text = "ABANDON RUN"
		else:
			btn_save_quit.text = "SAVE & QUIT RUN"
	if pause_dark_backdrop:
		pause_dark_backdrop.visible = not options_from_menu

func toggle_pause() -> void:
	if options_from_menu:
		close_options_to_main_menu()
		return
	if not has_started:
		return
	is_paused = !is_paused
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
	has_started = false
	is_run_in_progress = false
	is_paused = false
	is_wave_running = false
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
		btn_resume_run.grab_focus()
	elif btn_start_game:
		btn_start_game.grab_focus()

func _input(event: InputEvent) -> void:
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

	## Catch tab cycling before Control focus steals Left/Right.
	var pause_open := pause_menu_overlay != null and pause_menu_overlay.visible
	var defeat_open := defeat_overlay != null and defeat_overlay.visible
	if not pause_open and not defeat_open and has_started and not is_paused:
		var toggle_hud_nav: bool = event.is_action_pressed("ui_focus_next") or (event is InputEventJoypadButton and event.pressed and event.button_index == JOY_BUTTON_BACK)
		if toggle_hud_nav and not _ui_nav_enabled:
			set_ui_nav_enabled(true)
			board_nav_mode_changed.emit(false)
			if btn_start_wave and not btn_start_wave.disabled:
				btn_start_wave.grab_focus()
			elif btn_menu:
				btn_menu.grab_focus()
			get_viewport().set_input_as_handled()
			return
	if not pause_open:
		return
	if not event.is_pressed() or event.is_echo():
		return
	if _handle_pause_nav(event):
		get_viewport().set_input_as_handled()

func _unhandled_input(event: InputEvent) -> void:
	var pause_open := pause_menu_overlay != null and pause_menu_overlay.visible
	var defeat_open := defeat_overlay != null and defeat_overlay.visible

	if defeat_open:
		return

	# Direct Skip Tutorial shortcut (Backspace or Gamepad Select/Back)
	if _tutorial_panel and _tutorial_panel.visible:
		var skip_key: bool = event is InputEventKey and event.pressed and not event.echo and event.keycode == KEY_BACKSPACE
		var skip_pad: bool = event is InputEventJoypadButton and event.pressed and event.button_index == JOY_BUTTON_BACK
		if skip_key or skip_pad:
			_close_tutorial(true)
			get_viewport().set_input_as_handled()
			return

	# Gamepad Start = toggle pause
	if event is InputEventJoypadButton and event.pressed and event.button_index == JOY_BUTTON_START:
		if has_started:
			toggle_pause()
			get_viewport().set_input_as_handled()
			return

	# Tab on board = focus TopBar (btn_start_wave / btn_menu) so all buttons are reachable without mouse
	if event.is_action_pressed("ui_focus_next") and has_started and not is_paused and not pause_open:
		if not _ui_nav_enabled:
			set_ui_nav_enabled(true)
			board_nav_mode_changed.emit(false)
			if btn_start_wave and not btn_start_wave.disabled:
				btn_start_wave.grab_focus()
			elif btn_menu:
				btn_menu.grab_focus()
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
		tick_rate_label.text = "SIMULATION SPEED: %.1fx (%d TPS)" % [val, tps]
	time_scale_changed.emit(val)

func select_defense(idx: int) -> void:
	selected_type = clampi(idx, 0, 4)
	update_selection(selected_type)
	defense_selected.emit(selected_type)
	_refresh_confirm_for_highlight()

func update_selection(idx: int) -> void:
	selected_type = clampi(idx, 0, 4)
	for i in range(buttons.size()):
		if i == selected_type:
			buttons[i].modulate = Color(1.25, 1.25, 0.45, 1.0)
		else:
			buttons[i].modulate = Color(0.85, 0.85, 0.9, 0.9)

func set_biomass(amount: int) -> void:
	current_biomass = amount
	_refresh_confirm_for_highlight()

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
	elif pct > 25:
		spore_health_bar.modulate = Color(1.0, 0.8, 0.2, 1.0)
	else:
		spore_health_bar.modulate = Color(1.0, 0.25, 0.2, 1.0)

func update_wave_status(wave_num: int, is_active: bool, remaining_spawns: int = 0, enemies_active: int = 0) -> void:
	is_wave_running = is_active
	if not wave_label or not btn_start_wave:
		return
	if is_active:
		wave_label.text = "WAVE %d [IN: %d | FOES: %d]" % [wave_num, remaining_spawns, enemies_active]
		wave_label.modulate = Color(1.0, 0.4, 0.4, 1.0)
		btn_start_wave.disabled = true
		btn_start_wave.text = "WAVE RUNNING"
	else:
		wave_label.text = "BUILD — WAVE %d" % wave_num
		wave_label.modulate = Color(0.4, 1.0, 0.6, 1.0)
		btn_start_wave.disabled = false
		_apply_button_input_icon(btn_start_wave, "start_wave", "START WAVE %d" % wave_num)

func update_core_health(current: int, max_hp: int) -> void:
	update_spore_health(current, max_hp, 1)

func update_step_count(_steps: int, biomass_amount: int = 100) -> void:
	if step_label:
		step_label.text = "BIOMATTER: %d" % biomass_amount
	set_biomass(biomass_amount)

func set_spike_counts(counts: Dictionary) -> void:
	_spike_counts = counts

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
	dummy.merge_level = attr.merge_level
	dummy.merge_donor(DefenseAttributes.create_default(donor_type))
	return dummy

static func _format_defense_stats_bbcode(attr: DefenseAttributes, preview: DefenseAttributes = null) -> String:
	var tps: float = float(GameBalance.TICKS_PER_SECOND)
	var lines: Array[String] = []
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
	var cur_dmg := float(attr.damage * attr.burst_count)
	var nxt_dmg := cur_dmg
	var cur_cad := tps / float(max(1, attr.inter_burst_cooldown_ticks))
	var nxt_cad := cur_cad
	var cur_rng := attr.range_tiles
	var nxt_rng := cur_rng
	if preview:
		nxt_dmg = float(preview.damage * preview.burst_count)
		nxt_cad = tps / float(max(1, preview.inter_burst_cooldown_ticks))
		nxt_rng = preview.range_tiles
	lines.append(_stat_row("FIREPOWER", cur_dmg, nxt_dmg, 220.0, "#fbbf24", true))
	lines.append(_stat_row("CADENCE /s", cur_cad, nxt_cad, 6.0, "#34d399", false))
	var min_txt := ""
	if attr.min_range_tiles > 0.0:
		min_txt = "\n[color=#94a3b8]min range %.1f[/color]" % attr.min_range_tiles
	lines.append(_stat_row("RANGE", cur_rng, nxt_rng, 8.0, "#38bdf8", false) + min_txt)
	var payload = attr.create_projectile_payload()
	var extras: Array[String] = []
	if payload.pierce_count > 1:
		extras.append("Pierce %d" % payload.pierce_count)
	if payload.chain_count > 0:
		extras.append("Chain %d" % payload.chain_count)
	if payload.aoe_radius_tiles > 0.0:
		extras.append("Blast %d@%.1f" % [payload.aoe_damage, payload.aoe_radius_tiles])
	if payload.ground_hazard_type == "caltrop_spike":
		extras.append("Caltrops %d" % payload.ground_hazard_damage)
	if not extras.is_empty():
		lines.append("[color=#94a3b8]%s[/color]" % " · ".join(extras))
	return "\n".join(lines)

func open_tile_inspector(coord: Vector2i, node: HexDAG.HexNode, spawner_type: int = 0) -> void:
	inspected_defense_coord = coord
	inspected_attributes = null
	_set_recycle_slot(false)
	_set_stats_bars_visible(false)
	_context_mode = "info"

	if node.type == HexDAG.NodeType.CORE:
		_set_type_picker_visible(false)
		inspector_title.text = "REACTOR CORE"
		inspector_title.modulate = Color(0.3, 0.9, 1.0, 1.0)
		inspector_stats.text = "[b]STATUS:[/b] OPERATIONAL\nHeart of the colony. If Core HP reaches 0, the run ends.\n[color=#4ade80]Spawns a reliable Resource Blob during each wave.[/color]"
		inspector_notice.text = "[color=#94a3b8]Core HP restores and scales up after each cleared wave.[/color]"
		_set_confirm(false)
	elif node.type == HexDAG.NodeType.SPAWNER:
		_set_type_picker_visible(false)
		var type_name := "ACID SPAWNER"
		var trait_desc := "Balanced escort squads with steady movement."
		var color := Color(0.4, 0.9, 0.3)
		if spawner_type == GameBalance.SpawnerType.MAGMA:
			type_name = "MAGMA SPAWNER"
			trait_desc = "Heavy, high-HP bruisers. High-damage single-target or AoE recommended."
			color = Color(1.0, 0.5, 0.2)
		elif spawner_type == GameBalance.SpawnerType.VOID:
			type_name = "VOID SPAWNER"
			trait_desc = "Fast, high-density swarms. Chain shock and shrapnel excel here."
			color = Color(0.8, 0.4, 1.0)
		elif spawner_type == GameBalance.SpawnerType.CRYSTAL:
			type_name = "CRYSTAL SPAWNER"
			trait_desc = "Armored vanguard units with high durability."
			color = Color(0.2, 0.7, 1.0)
		elif spawner_type == GameBalance.SpawnerType.SPORE:
			type_name = "SPORE SPAWNER"
			trait_desc = "Volatile runners that split into mini-spores on death."
			color = Color(0.9, 0.8, 0.2)
		inspector_title.text = type_name
		inspector_title.modulate = color
		inspector_stats.text = "[b]THREAT PROFILE:[/b]\n%s" % trait_desc
		inspector_notice.text = "[color=#fde047]Place defenses in range to harvest its Resource Blob for Biomatter.[/color]"
		_set_confirm(false)
	elif node.type == HexDAG.NodeType.GROUND:
		_context_mode = "ground"
		_set_type_picker_visible(true)
		inspector_title.text = "EMPTY FOUNDATION"
		inspector_title.modulate = Color(0.7, 0.8, 0.9, 1.0)
		_refresh_confirm_for_highlight()
		advance_tutorial_on_action("select_tile")
	elif node.type == HexDAG.NodeType.PATH:
		_set_type_picker_visible(false)
		var spike_n = int(_spike_counts.get(coord, 0))
		inspector_title.text = "BIOLOGICAL TRAIL"
		inspector_title.modulate = Color(0.65, 0.75, 0.85, 1.0)
		inspector_stats.text = "[b]ROUTE:[/b] Enemy traversal lane toward the Core.\n[b]FLAK CALTROPS:[/b] %d / 3" % spike_n
		inspector_notice.text = "[color=#94a3b8]Cannot build here. Flak towers can scatter caltrops onto this trail.[/color]"
		_set_confirm(false)

	_set_context_visible(true)

func open_fog_inspector(coord: Vector2i) -> void:
	inspected_defense_coord = coord
	inspected_attributes = null
	_context_mode = "info"
	_set_type_picker_visible(false)
	_set_recycle_slot(false)
	_set_stats_bars_visible(false)
	inspector_title.text = "FOG FRONTIER"
	inspector_title.modulate = Color(0.55, 0.7, 0.85, 1.0)
	inspector_stats.text = "Unexplored hex — the colony frontier expands automatically after each cleared wave."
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
	inspected_attributes = defense.attributes
	var use_donor := donor_type if donor_type >= 0 else selected_type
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
	_fill_merge_preview(use_donor)
	_set_recycle_slot(true)
	_refresh_confirm_for_highlight()
	_set_context_visible(true)

func _fill_merge_preview(donor_type: int) -> void:
	if inspected_attributes == null:
		inspector_notice.text = ""
		_set_stats_bars_visible(false)
		return
	if inspected_attributes.merge_level >= 3:
		_apply_defense_stats_display(inspected_attributes, null)
		inspector_notice.text = "[color=#ef4444][b]MAX TIER REACHED[/b][/color]"
		return
	var preview = _preview_merged_attributes(inspected_attributes, donor_type)
	_apply_defense_stats_display(inspected_attributes, preview)
	inspector_notice.text = "[color=#fde047]Merge → %s (Tier %d)[/color]  [color=#94a3b8]+%s (−100)[/color]" % [
		preview.hybrid_title, preview.merge_level, WEAPON_NAMES[donor_type]
	]

func _refresh_confirm_for_highlight() -> void:
	if not _context_open:
		return
	if _context_mode == "ground":
		_set_type_picker_visible(true)
		_set_recycle_slot(false)
		var place_attr = DefenseAttributes.create_default(selected_type)
		inspector_stats.text = "[b]%s[/b]\n%s" % [WEAPON_NAMES[selected_type], WEAPON_ROLES[selected_type]]
		_apply_defense_stats_display(place_attr, null, false)
		if is_wave_running and not GameBalance.DEBUG_TOOLS_ENABLED:
			inspector_notice.text = "[color=#ef4444]Cannot build during active wave.[/color]"
			_set_confirm(false, "WAVE IN PROGRESS")
		else:
			inspector_notice.text = "[color=#94a3b8]Pick a type, then Confirm Place (100).[/color]"
			var can := current_biomass >= GameBalance.DEFENSE_COST
			_set_confirm(can, "CONFIRM PLACE — %s (100)" % WEAPON_NAMES[selected_type])
	elif _context_mode == "defense":
		_set_type_picker_visible(true)
		_fill_merge_preview(selected_type)
		if is_wave_running and not GameBalance.DEBUG_TOOLS_ENABLED:
			inspector_notice.text = "[color=#ef4444]Cannot merge during active wave.[/color]"
			_set_confirm(false, "WAVE IN PROGRESS")
		else:
			var can_merge := inspected_attributes != null and inspected_attributes.merge_level < 3 and current_biomass >= GameBalance.DEFENSE_COST
			_set_confirm(can_merge, "CONFIRM MERGE — +%s (100)" % WEAPON_NAMES[selected_type])
	else:
		_set_type_picker_visible(false)
		_set_recycle_slot(false)
		_set_stats_bars_visible(false)
		_set_confirm(false)

func _set_confirm(enabled: bool, label: String = "CONFIRM") -> void:
	_confirm_enabled = enabled
	if btn_confirm:
		# Keep Confirm in layout for place/merge so Recycle appearing never shifts it.
		btn_confirm.visible = enabled or _context_mode in ["ground", "defense"]
		btn_confirm.disabled = not enabled
		btn_confirm.text = label if enabled else "CONFIRM (UNAVAILABLE)"

func close_inspector() -> void:
	var was_open = _context_open
	inspected_defense_coord = Vector2i(-999, -999)
	inspected_attributes = null
	_context_mode = "none"
	_set_type_picker_visible(false)
	_set_recycle_slot(false)
	_set_stats_bars_visible(false)
	_set_confirm(false)
	_set_context_visible(false)
	if was_open:
		inspector_closed.emit()

func force_clear_context() -> void:
	## Clears context/selection UI even if already marked closed (menu/load boundaries).
	var was_open = _context_open
	inspected_defense_coord = Vector2i(-999, -999)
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
	available = available and GameBalance.DEBUG_TOOLS_ENABLED and GameBalance.RECYCLE_ENABLED
	if btn_sell_defense == null:
		return
	btn_sell_defense.visible = true
	btn_sell_defense.disabled = not available
	btn_sell_defense.modulate = Color(1, 1, 1, 1) if available else Color(1, 1, 1, 0)
	btn_sell_defense.mouse_filter = Control.MOUSE_FILTER_STOP if available else Control.MOUSE_FILTER_IGNORE
	btn_sell_defense.focus_mode = Control.FOCUS_ALL if available and _ui_nav_enabled else Control.FOCUS_NONE

func _setup_stat_bars() -> void:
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
	var reserved_h := float(STAT_BAR_LABELS.size()) * 20.0 + 4.0
	if _context_mode in ["ground", "defense"]:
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
	var tps: float = float(GameBalance.TICKS_PER_SECOND)
	var cur_p := attr.create_projectile_payload()
	var nxt_p := cur_p
	var cur_dmg := float(attr.damage * attr.burst_count)
	var nxt_dmg := cur_dmg
	var cur_cad := tps / float(max(1, attr.inter_burst_cooldown_ticks))
	var nxt_cad := cur_cad
	var cur_rng := attr.range_tiles
	var nxt_rng := cur_rng
	var cur_min := attr.min_range_tiles
	var nxt_min := cur_min
	if preview:
		nxt_p = preview.create_projectile_payload()
		nxt_dmg = float(preview.damage * preview.burst_count)
		nxt_cad = tps / float(max(1, preview.inter_burst_cooldown_ticks))
		nxt_rng = preview.range_tiles
		nxt_min = preview.min_range_tiles

	var cur_pierce := float(maxi(0, cur_p.pierce_count - 1)) # 0 = no pierce bonus
	var nxt_pierce := float(maxi(0, nxt_p.pierce_count - 1))
	var cur_chain := float(cur_p.chain_count)
	var nxt_chain := float(nxt_p.chain_count)
	var cur_blast := cur_p.aoe_radius_tiles
	var nxt_blast := nxt_p.aoe_radius_tiles
	var cur_cal := 1.0 if cur_p.ground_hazard_type == "caltrop_spike" else 0.0
	var nxt_cal := 1.0 if nxt_p.ground_hazard_type == "caltrop_spike" else 0.0

	if _stat_bar_rows.size() >= 8:
		_stat_bar_rows[0].set_values("FIREPOWER", cur_dmg, nxt_dmg, 320.0, true, false)
		_stat_bar_rows[1].set_values("CADENCE", cur_cad, nxt_cad, 8.0, false, false)
		_stat_bar_rows[2].set_values("RANGE", cur_rng, nxt_rng, 9.0, false, false)
		_stat_bar_rows[3].set_values("MIN RANGE", cur_min, nxt_min, 4.0, false, false)
		_stat_bar_rows[4].set_values("PIERCE", cur_pierce, nxt_pierce, 6.0, true, false)
		_stat_bar_rows[5].set_values("CHAIN", cur_chain, nxt_chain, 6.0, true, false)
		_stat_bar_rows[6].set_values("BLAST", cur_blast, nxt_blast, 3.5, false, false)
		_stat_bar_rows[7].set_values("CALTROPS", cur_cal, nxt_cal, 1.0, false, true)
	_set_stats_bars_visible(true)

	if inspector_stats and include_badge:
		var badge := ""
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
		inspector_stats.text = badge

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
	h_act.add_theme_font_size_override("font_size", 11)
	h_act.add_theme_color_override("font_color", Color(0.58, 0.65, 0.72, 1.0))
	hdr.add_child(h_act)
	for col_name in ["KBM", "CONTROLLER"]:
		var h_col := Label.new()
		h_col.text = col_name
		h_col.custom_minimum_size = Vector2(92, 0)
		h_col.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		h_col.add_theme_font_size_override("font_size", 11)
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
	tip.text = "Click or press Enter/A on any binding to rebind. Esc cancels."
	tip.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	tip.add_theme_font_size_override("font_size", 11)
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
	_btn_reset_bindings.focus_entered.connect(func(): _scroll_controls_to(_btn_reset_bindings, false, true))
	btn_row.add_child(_btn_reset_bindings)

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
	_btn_reset_tutorial.focus_entered.connect(func(): _scroll_controls_to(_btn_reset_tutorial, false, true))
	btn_row.add_child(_btn_reset_tutorial)

func _controls_rebind_row(action: String, label_text: String, is_first: bool = false) -> HBoxContainer:
	var row := HBoxContainer.new()
	row.add_theme_constant_override("separation", 8)
	row.custom_minimum_size = Vector2(0, 38)

	var lab := Label.new()
	lab.text = label_text
	lab.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	lab.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	lab.add_theme_font_size_override("font_size", 12)
	lab.add_theme_color_override("font_color", Color(0.85, 0.9, 0.96, 1.0))
	row.add_child(lab)

	var ir := get_node_or_null("/root/InputRouter")
	var btn_kbm := Button.new()
	btn_kbm.custom_minimum_size = Vector2(92, 34)
	_apply_rebind_btn_visual(btn_kbm, ir, action, "kbm")
	btn_kbm.pressed.connect(func(): _start_listening(action, "kbm", btn_kbm))
	btn_kbm.focus_entered.connect(func(): _scroll_controls_to(btn_kbm, is_first, false))
	row.add_child(btn_kbm)
	_rebind_kbm_buttons.append(btn_kbm)

	var btn_pad := Button.new()
	btn_pad.custom_minimum_size = Vector2(92, 34)
	_apply_rebind_btn_visual(btn_pad, ir, action, "gamepad")
	btn_pad.pressed.connect(func(): _start_listening(action, "gamepad", btn_pad))
	btn_pad.focus_entered.connect(func(): _scroll_controls_to(btn_pad, is_first, false))
	row.add_child(btn_pad)
	_rebind_pad_buttons.append(btn_pad)
	return row

func _apply_rebind_btn_visual(btn: Button, ir: Node, action: String, slot: String) -> void:
	if btn == null:
		return
	var icon_path: String = ir.get_action_icon_path(action, slot) if ir else ""
	if icon_path != "" and ResourceLoader.exists(icon_path):
		btn.icon = load(icon_path)
		btn.expand_icon = true
		btn.icon_alignment = HORIZONTAL_ALIGNMENT_CENTER
		btn.add_theme_constant_override("icon_max_width", 32)
		btn.text = ""
	else:
		btn.icon = null
		btn.text = ir.get_action_label(action, slot) if ir else "—"

func _scroll_controls_to(ctrl: Control, is_first: bool, is_last: bool) -> void:
	var ctrl_scroll := pause_menu_overlay.get_node_or_null("Center/Panel/VBox/Tabs/Controls") as ScrollContainer
	if ctrl_scroll == null or ctrl == null:
		return
	var target := ctrl_scroll.scroll_vertical
	var vbar := ctrl_scroll.get_v_scroll_bar()
	var max_scroll := int(vbar.max_value) if vbar else 9999
	if is_first:
		target = 0
	elif is_last:
		target = max_scroll
	else:
		var pad := 16.0
		var top := ctrl.global_position.y - ctrl_scroll.global_position.y
		var bot := top + ctrl.size.y
		if top < pad:
			target = maxi(0, target - int(pad - top))
		elif bot > ctrl_scroll.size.y - pad:
			target = mini(max_scroll, target + int(bot - (ctrl_scroll.size.y - pad)))
	if target == ctrl_scroll.scroll_vertical:
		return
	if _controls_scroll_tween and _controls_scroll_tween.is_valid():
		_controls_scroll_tween.kill()
	_controls_scroll_tween = create_tween()
	_controls_scroll_tween.set_pause_mode(Tween.TWEEN_PAUSE_PROCESS)
	_controls_scroll_tween.tween_property(ctrl_scroll, "scroll_vertical", target, 0.10).set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_OUT)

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
	var ir := get_node_or_null("/root/InputRouter")
	var icon_path: String = ir.get_action_icon_path(action) if ir else ""
	if icon_path != "" and ResourceLoader.exists(icon_path):
		btn.icon = load(icon_path)
		btn.expand_icon = true
		btn.add_theme_constant_override("icon_max_width", 22)
		btn.text = " " + label_text.strip_edges() + " "
	else:
		btn.icon = null
		var lbl: String = ir.get_action_label(action) if ir else ""
		btn.text = ("%s %s" % [lbl, label_text.strip_edges()]) if lbl != "" else label_text

func _confirm_abandon_run() -> void:
	var dlg := ConfirmationDialog.new()
	dlg.title = "ABANDON RUN?"
	dlg.dialog_text = "Abandoning during an active wave will end your current run. Are you sure?"
	dlg.ok_button_text = "ABANDON"
	dlg.cancel_button_text = "CANCEL"
	dlg.process_mode = Node.PROCESS_MODE_ALWAYS
	dlg.confirmed.connect(func():
		dlg.queue_free()
		toggle_pause()
		abandon_run_requested.emit()
	)
	dlg.canceled.connect(func(): dlg.queue_free())
	add_child(dlg)
	dlg.popup_centered()

func _setup_pause_tab_hint() -> void:
	if pause_menu_overlay == null:
		return
	var vbox: VBoxContainer = pause_menu_overlay.get_node_or_null("Center/Panel/VBox") as VBoxContainer
	if vbox == null:
		return
	for child in vbox.get_children():
		if child is Label and "switch tabs" in child.text:
			var idx := child.get_index()
			child.visible = false
			_tab_hint_rtl = RichTextLabel.new()
			_tab_hint_rtl.bbcode_enabled = true
			_tab_hint_rtl.fit_content = true
			_tab_hint_rtl.scroll_active = false
			_tab_hint_rtl.add_theme_font_size_override("normal_font_size", 12)
			vbox.add_child(_tab_hint_rtl)
			vbox.move_child(_tab_hint_rtl, idx)
			break

func _refresh_input_prompts() -> void:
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
				btn_menu.add_theme_constant_override("icon_max_width", 22)
				btn_menu.text = " MENU "
			else:
				btn_menu.icon = null
				btn_menu.text = " [START] MENU "
		else:
			_apply_button_input_icon(btn_menu, "back", "MENU")
	if btn_start_wave and not is_wave_running:
		var txt := btn_start_wave.text
		var idx := txt.find(" [")
		var base := txt.substr(0, idx) if idx != -1 else txt
		_apply_button_input_icon(btn_start_wave, "start_wave", base)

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

	var crt_toggle := CheckButton.new()
	crt_toggle.name = "CrtToggle"
	crt_toggle.text = "CRT / Arcade Filter"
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
		lab.add_theme_font_size_override("font_size", 12)
		lab.add_theme_color_override("font_color", Color(0.85, 0.9, 0.96, 1.0))
		row.add_child(lab)

		var slider := HSlider.new()
		slider.min_value = 0.0
		slider.max_value = 2.0
		slider.step = 0.05
		slider.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		slider.value = AudioManager.get_bus_linear(bus_name)
		var pct := Label.new()
		pct.custom_minimum_size = Vector2(44, 0)
		pct.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
		pct.text = "%d%%" % int(round(slider.value * 100.0))
		pct.add_theme_font_size_override("font_size", 12)
		slider.value_changed.connect(func(val: float):
			AudioManager.set_bus_linear(bus_name, val)
			pct.text = "%d%%" % int(round(val * 100.0))
		)
		row.add_child(slider)
		row.add_child(pct)
		root.add_child(row)
		sliders.append(slider)

	var arcade_toggle := CheckButton.new()
	arcade_toggle.text = "Arcade / 8-Bit Audio Filter"
	arcade_toggle.set_pressed_no_signal(AudioManager.arcade_audio_enabled)
	arcade_toggle.toggled.connect(func(enabled: bool): AudioManager.set_arcade_audio_enabled(enabled))
	root.add_child(arcade_toggle)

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
	lab.add_theme_font_size_override("font_size", 12)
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
	chip.add_theme_font_size_override("font_size", 11)
	chip.add_theme_color_override("font_color", Color(0.98, 0.88, 0.35, 1.0))
	chip_wrap.add_child(chip)
	row.add_child(chip_wrap)

	var bind := Label.new()
	bind.text = keys
	bind.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	bind.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	bind.add_theme_font_size_override("font_size", 12)
	bind.add_theme_color_override("font_color", Color(0.82, 0.88, 0.94, 1.0))
	row.add_child(bind)
	return row

func _on_pause_tab_changed(_tab: int) -> void:
	AudioManager.play_sfx("ui_click", 0.04, 0.0)
	_collect_pause_focusables()
	_wire_pause_focus_chain()

func _collect_pause_focusables() -> void:
	_pause_focusables.clear()
	if btn_save_quit and btn_save_quit.visible:
		_pause_focusables.append(btn_save_quit)
	if btn_close_pause:
		_pause_focusables.append(btn_close_pause)
	if pause_tabs == null:
		return
	# Prefer in-tab controls; TabContainer itself is awkward for KBM.
	var tab_control := pause_tabs.get_current_tab_control()
	var tab_name := String(tab_control.name) if tab_control else ""
	match tab_name:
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
				var btn: Control = crt_t.find_child("CrtToggle", true, false) as Control
				if btn:
					_pause_focusables.append(btn)
		"Debug":
			for path in [
				"Center/Panel/VBox/Tabs/Debug/DebugPad/DebugInner/TickRateSlider",
				"Center/Panel/VBox/Tabs/Debug/DebugPad/DebugInner/HBoxReset/BtnReset1",
				"Center/Panel/VBox/Tabs/Debug/DebugPad/DebugInner/HBoxReset/BtnReset2",
				"Center/Panel/VBox/Tabs/Debug/DebugPad/DebugInner/HBoxReset/BtnReset3",
				"Center/Panel/VBox/Tabs/Debug/DebugPad/DebugInner/BtnAddBiomass",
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
	# Horizontal row groups (header Save/Resume, Debug reset branches): prefer true left/right siblings.
	_wire_pause_hbox_neighbors([btn_save_quit, btn_close_pause])
	_wire_pause_hbox_neighbors([_btn_reset_bindings, _btn_reset_tutorial])
	if pause_tabs and pause_tabs.current_tab == 0 and not _rebind_kbm_buttons.is_empty():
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
				k.focus_neighbor_top = k.get_path_to(btn_close_pause)
				p.focus_neighbor_top = p.get_path_to(btn_close_pause)
			if i < n - 1:
				k.focus_neighbor_bottom = k.get_path_to(_rebind_kbm_buttons[i + 1])
				p.focus_neighbor_bottom = p.get_path_to(_rebind_pad_buttons[i + 1])
			else:
				if _btn_reset_bindings:
					k.focus_neighbor_bottom = k.get_path_to(_btn_reset_bindings)
					_btn_reset_bindings.focus_neighbor_top = _btn_reset_bindings.get_path_to(k)
				if _btn_reset_tutorial:
					p.focus_neighbor_bottom = p.get_path_to(_btn_reset_tutorial)
					_btn_reset_tutorial.focus_neighbor_top = _btn_reset_tutorial.get_path_to(p)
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
	_collect_pause_focusables()
	if _pause_focusables.is_empty():
		return
	# Prefer Resume/Back over Save when opening.
	if btn_close_pause and btn_close_pause in _pause_focusables:
		btn_close_pause.grab_focus()
	else:
		_pause_focusables[0].grab_focus()

func _handle_pause_nav(event: InputEvent) -> bool:
	# Mouse wheel scrolling inside pause menu tabs
	if event is InputEventMouseButton and event.pressed:
		var active_scroll: ScrollContainer = null
		if pause_tabs:
			match pause_tabs.current_tab:
				0: active_scroll = pause_menu_overlay.get_node_or_null("Center/Panel/VBox/Tabs/Controls") as ScrollContainer
				1: active_scroll = pause_menu_overlay.get_node_or_null("Center/Panel/VBox/Tabs/Audio") as ScrollContainer
				2: active_scroll = pause_menu_overlay.get_node_or_null("Center/Panel/VBox/Tabs/Debug") as ScrollContainer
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
		var active_scroll: ScrollContainer = null
		if pause_tabs:
			match pause_tabs.current_tab:
				0: active_scroll = pause_menu_overlay.get_node_or_null("Center/Panel/VBox/Tabs/Controls") as ScrollContainer
				1: active_scroll = pause_menu_overlay.get_node_or_null("Center/Panel/VBox/Tabs/Audio") as ScrollContainer
				2: active_scroll = pause_menu_overlay.get_node_or_null("Center/Panel/VBox/Tabs/Debug") as ScrollContainer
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
	_tutorial_title.add_theme_font_size_override("font_size", 14)
	_tutorial_title.add_theme_color_override("font_color", Color(0.22, 0.74, 0.97, 1.0))
	vbox.add_child(_tutorial_title)

	_tutorial_body = RichTextLabel.new()
	_tutorial_body.bbcode_enabled = true
	_tutorial_body.fit_content = true
	_tutorial_body.scroll_active = false
	_tutorial_body.custom_minimum_size = Vector2(350, 56)
	_tutorial_body.add_theme_font_size_override("normal_font_size", 13)
	_tutorial_body.add_theme_font_size_override("bold_font_size", 13)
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
	if _tutorial_btn_skip == null or _tutorial_btn_next == null:
		return
	if btn_menu and btn_start_wave:
		btn_menu.focus_next = btn_menu.get_path_to(btn_start_wave)
		btn_menu.focus_previous = btn_menu.get_path_to(_tutorial_btn_next)
	if btn_menu:
		btn_menu.focus_neighbor_bottom = btn_menu.get_path_to(_tutorial_btn_skip)
		_tutorial_btn_skip.focus_neighbor_top = _tutorial_btn_skip.get_path_to(btn_menu)
		_tutorial_btn_skip.focus_previous = _tutorial_btn_skip.get_path_to(btn_start_wave if btn_start_wave else btn_menu)
	if btn_start_wave:
		btn_start_wave.focus_neighbor_bottom = btn_start_wave.get_path_to(_tutorial_btn_next)
		btn_start_wave.focus_next = btn_start_wave.get_path_to(_tutorial_btn_skip)
		_tutorial_btn_next.focus_neighbor_top = _tutorial_btn_next.get_path_to(btn_start_wave)
	if btn_menu:
		_tutorial_btn_next.focus_next = _tutorial_btn_next.get_path_to(btn_menu)

func _fmt_input_badge(action: String, fallback: String) -> String:
	var ir := get_node_or_null("/root/InputRouter")
	if ir:
		var icon_path: String = ir.get_action_icon_path(action)
		if icon_path != "":
			return "[img=22x22]%s[/img]" % icon_path
	var lbl: String = ir.get_action_label(action) if ir else fallback
	return "[bgcolor=#0f172a][color=#f8fafc][b] %s [/b][/color][/bgcolor]" % lbl

func _refresh_tutorial_step() -> void:
	if _tutorial_step < 0 or _tutorial_step >= TUTORIAL_STEPS.size():
		return
	var step: Dictionary = TUTORIAL_STEPS[_tutorial_step]
	if _tutorial_title:
		_tutorial_title.text = str(step.get("title", ""))
	if _tutorial_body:
		match _tutorial_step:
			0:
				_tutorial_body.text = "Select any green [color=#4ade80]Foundation[/color] hex with %s to inspect it." % _fmt_input_badge("space", "Space")
			1:
				_tutorial_body.text = "Pick a turret (%s / %s) and confirm to deploy. [color=#fde047]Place defenses in range of the Core or Spawners to harvest resource blobs![/color]" % [_fmt_input_badge("prev_defense", "Q"), _fmt_input_badge("next_defense", "E")]
			2:
				_tutorial_body.text = "Select an existing defense and merge a donor turret into it to evolve hybrid traits (up to [color=#facc15]Tier 3[/color])."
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
		MetaProgression.set_tutorial_completed(true)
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
