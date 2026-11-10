# Hexsporia Theme & Design Bible

A comprehensive reference for visual aesthetics, color palettes, UI styling, music production, sound effects, and project naming conventions to maintain creative and technical consistency across Hexsporia.

---

## 1. Visual & Graphic Theme

Hexsporia blends **organic biological contamination (alien fungal spores)** with **cold, high-tech cybernetic defense infrastructure**.

### 1.1 Aesthetic Pillars
* **High-Tech Tactical Defense**: Clean geometric silhouettes, brushed dark-steel chassis, angular mechanical joints, and vibrant neon status indicators.
* **Alien Biological Hazard**: Organic slime paths, spore-producing alien pods, and glowing bioluminescent fungal tissue encroaching across the terrain.
* **Vector-Rendered Crisp Pixel Art**: Visual assets are authored as resolution-independent SVGs in `python/assets/templates/` and compiled to 32×32 / 64×64 pixel-crisp PNG sheets using `resvg-py` and `export_sprites.py`.

---

## 2. Color Palette Guide

| Role / Element | Hex Code | Swatch & Usage |
| :--- | :--- | :--- |
| **Deep Void / Background** | `#0b0f19` | Map ground void, deep UI panels, shadowed borders |
| **Grid Surface / Unexplored** | `#161e2e` | Hex tile surface, panel backdrops, base foundation plates |
| **Active Tech Cyan (Player)** | `#00e5ff` | Core nucleus energy, UI highlights, Gatling lasers, valid placement |
| **Amber Gold (Economy / Warnings)** | `#ffb300` | Energy/Crystal resources, sell buttons, alert icons, heavy artillery |
| **Emerald Neon (Bio-Energy)** | `#00e676` | Prismatic pylon beams, energy wings, life indicators |
| **Tesla Violet (Arc / Plasma)** | `#b388ff` | Tesla coils, electric discharge, plasma shockwaves |
| **Flak Crimson (Kinetic Impact)** | `#ff5252` | Flak explosions, heavy hazard borders, core under-attack warnings |
| **Acid Slime (Bio Hazard)** | `#76ff03` | Acid slimes, toxic splatter, corrupt spore tiles |
| **Magma Slime (Thermal Hazard)** | `#ff3d00` | Magma crawlers, lava conduits, thermal damage |
| **Void Slime (Null Hazard)** | `#9c27b0` | Void anomalies, null rifts, phase-shifted threats |
| **UI High-Contrast White** | `#e8f0fe` | Primary font, active button text, HUD numbers |

---

## 3. UI Styling & Theme System

All in-game UI is styled through the centralized Godot theme file:
[`godot/assets/theme_hexsporia.tres`](file:///c:/Users/needhama/Local_Documents/GitHub/hexsporia/godot/assets/theme_hexsporia.tres)

### 3.1 Typography
* **Global Font**: `PixelifySans-VariableFont_wght.ttf` located in `res://assets/fonts/PixelifySans/`.
* **Font Sizes**:
  - `Default / Body`: 14 px (`#e8f0fe`)
  - `Labels & Headers`: 16 px – 18 px (`#ffffff`, Bold)
  - `Small Annotations / Tooltips`: 11 px – 12 px (`#90a4ae`)

### 3.2 9-Slice StyleBox Frames
All interactive elements use responsive 9-slice textures (`margin: 8px`) compiled from SVGs to PNGs:
* `ui_button_normal.png`: Dark navy body (`#131a29`), subtle tech-cyan border (`#00e5ff` @ 30%).
* `ui_button_hover.png`: Glowing cyan border (`#00e5ff` @ 90%), elevated interior.
* `ui_button_pressed.png`: Deep navy inset, active cyan rim.
* `ui_button_disabled.png`: Muted steel plate (`#1e2535`), 40% font alpha.
* `ui_panel_frame.png`: Deep tactical backdrop frame (`#0c121e`), outer bevel border.
* `ui_button_wave.png`: Amber warning border (`#ffb300`) with pulse animation for combat wave trigger.

---

## 4. Defense Modular Visual Assembly

Defenses feature a **3-part modular composite system** (5 archetypes $\times$ 5 donor wings $\times$ 5 donor outriggers = **125 visual combinations**) managed by [`DefensePartRegistry`](file:///c:/Users/needhama/Local_Documents/GitHub/hexsporia/godot/assets/scripts/defense_part_registry.gd):

1. **Slot 1 (Base Mount)**: Ground foundation plate (`part_foundation_standard` for Tier 1–2, `part_foundation_reinforced` for Tier 3).
2. **Slot 2 (Center Swivel Head)**: The main firing head of the base archetype:
   - `0: Turret` (Rapid kinetic dual-barrel)
   - `1: Artillery` (Heavy mortar launcher)
   - `2: Pylon` (Prismatic crystal emitter)
   - `3: Tesla` (Toroidal spark coil head)
   - `4: Flak` (Rotary explosive canister cannon)
3. **Slot 3 (Left Module - Donor 1)**: Visual outrigger representing the primary donor archetype when merged.
4. **Slot 4 (Right Module - Donor 2)**: Visual outrigger representing the secondary donor archetype when merged to Tier 3.

---

## 5. Music & Audio Direction

Hexsporia's soundscape follows a **Mindustry-inspired minimalist industrial automation & cyber-warfare** aesthetic. It prioritizes hypnotic mechanical clockwork sequences, heavy sub-bass weight, and calculated tactical tension, deliberately avoiding orchestral cheese, carnival-like melodies, or static repetitive loops.

### 5.1 Architecture & Pipeline
* **Engine**: Driven by [`external/midi-agent-skill`](file:///c:/Users/needhama/Local_Documents/GitHub/hexsporia/external/midi-agent-skill) submodule using `midiutil` and FluidSynth.
* **SoundFont**: **`GeneralUser-GS.sf2`** (`soundfonts/GeneralUser-GS.sf2`) providing master-balanced, punchy General MIDI samples.
* **Automated Generator**: [`python/compose_soundtrack.py`](file:///c:/Users/needhama/Local_Documents/GitHub/hexsporia/python/compose_soundtrack.py) compiles all music targets directly into Godot.

### 5.2 Sound Targets & Specifications

| Target File | BPM | Duration | Key / Style | Instrumentation |
| :--- | :---: | :---: | :--- | :--- |
| **`bgm_build_phase_loop.wav`** | 96 | 80.00s (32 bars) | **C Minor / Modal Industrial**<br>Dynamic 32-bar chord cycle (Cm $\to$ A♭ $\to$ Fm $\to$ G7 $\to$ E♭ $\to$ B♭ $\to$ Dm7♭5 $\to$ G) | Square Sequencer Clockwork Pluck (80), Moog Sub-Bass (38), Cold Analog Pad (89), Electric Piano (4), GM Drums (Ch 9) |
| **`bgm_wave_combat_loop.wav`** | 134 | 57.31s (32 bars) | **C Minor / Heavy Industrial Siege**<br>Relentless 4-movement war engine | Double-Kick & Snare (Ch 9), Machine Sequencer (80), Overdriven Sub-Bass (38), Bass+Lead Alarm Siren (87), Dark Tension Pads (89) |
| **`bgm_defeat.wav`** | — | 3.00s | **Stinger**<br>High-to-low analog pitch swing + sub drop | Exponential frequency dive (900 Hz $\to$ 45 Hz), 25 Hz sub impact, power-down electrical sparkle decay |
| **`bgm_ambient_spores.wav`** | — | 39.40s | **Deep Sub-Atmospheric Drone**<br>Standalone planetary hum | 35 Hz – 320 Hz Butterworth bandpassed noise, 43.65 Hz low sub drone with 0.45 Hz organic binaural beating |

### 5.3 Anti-Repetition & Looping Principles
* **Bar-by-Bar Harmonic Modulations**: Neither the build nor the combat phase repeats static bars; the mechanical sequencer transposes dynamically to match every bar's unique harmonic degree.
* **4 Distinct Musical Movements**:
  - *Movement A (Bars 1–8)*: Minimal setup (clockwork sequencer + deep sub drone).
  - *Movement B (Bars 9–16)*: Full mechanical hats, punchier kicks, warm chord echoes.
  - *Movement C (Bars 17–24)*: Half-time breakdown with acoustic ride cymbals and harmonic bridge expansion.
  - *Movement D (Bars 25–32)*: Full driving groove, velocity accent waves, and a turnaround drum roll resolving into Bar 1.
* **No Baked Atmosphere in Music**: Music tracks are rendered bone-dry of low-frequency rumble; ambient planetary noise lives in its own dedicated `bgm_ambient_spores.wav` track.
* **Zero Dead Air (200ms Tail Crossfade)**: FluidSynth reverb tails are trimmed to exact bar boundaries and crossfaded back into the head so Godot loops tracks seamlessly with 0ms silence.
* **Spatial Reverb & Chorus**: Rendered with FluidSynth DSP enabled (`reverb=True`, `chorus=False`) for clean spatial depth without phase smearing.
* **Godot Import Setting**: All loop tracks must have `edit/loop_mode=1` in their `.wav.import` metadata.

---

## 6. Sound Effects (SFX) Guidelines

All SFX live in `godot/assets/audio/sfx/` and are managed by [`AudioManager`](file:///c:/Users/needhama/Local_Documents/GitHub/hexsporia/godot/assets/scripts/audio_manager.gd):
* **Polyphonic Voice Limiting**: Concurrency caps prevent audio clipping when dozens of towers fire simultaneously (`MAX_CONCURRENT_VOICES`).
* **Anti-Machine-Gunning**: Micro-pitch variation ($\pm 4\%$) is applied on every trigger to prevent audio fatigue.
* **Bus Separation**:
  - `UI Bus`: Dry, clean clicks with zero reverb.
  - `SFX Bus`: Game world actions routed through spatial room reverb.
  - `Music Bus`: Dynamic ducking during intense combat stingers.

---

## 7. Naming Conventions

Maintain strict naming consistency across all assets and code:

### 7.1 Files & Directories
* **Scripts (GDScript)**: `snake_case.gd` (e.g., `build_controller.gd`, `audio_manager.gd`)
* **Classes**: `PascalCase` matching file role (e.g., `class_name DefensePartRegistry`)
* **Scenes**: `snake_case.tscn` (e.g., `turret.tscn`, `tesla.tscn`, `flak.tscn`)
* **Vector Templates**: `snake_case.svg` in `python/assets/templates/` with prefixes:
  - `tower_*`: Base archetype sprites (`tower_turret.svg`, `tower_flak.svg`)
  - `part_module_*`: Donor wing modules (`part_module_armored_wing_l.svg`)
  - `part_foundation_*`: Base mounts (`part_foundation_standard.svg`)
  - `slime_*`: Enemy archetypes (`slime_acid.svg`, `slime_magma.svg`)
  - `ui_*`: UI 9-slice textures (`ui_button_normal.svg`, `ui_panel_frame.svg`)
  - `projectile_*`: Ammunition sprites (`projectile_laser.svg`, `projectile_flak.svg`)
* **Compiled Sprite Sheets**: `res://assets/sprites/<element_name>/sheet.png`

### 7.2 Music & SFX Assets
* **Music Tracks**: `bgm_<phase>_<type>.wav` (e.g., `bgm_build_phase_loop.wav`, `bgm_wave_combat_loop.wav`, `bgm_ambient_spores.wav`, `bgm_defeat.wav`)
* **Sound Effects**: `sfx_<category>_<action>.wav` (e.g., `sfx_turret_fire.wav`, `sfx_defense_place.wav`, `sfx_slime_pop_acid.wav`)
