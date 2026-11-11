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

Hexsporia defenses use a **unified industrial base material palette** so that modular components from different donor types blend together seamlessly, with **vibrant archetype-specific energy & sensor accents** providing immediate visual identification.

### 2.1 Unified Mechanical Chassis Palette (Shared by all Defenses & Modules)
* **Chassis Slate Armor Plate**: `#1e293b` (primary structural armor)
* **Shadow Seams & Joint Insets**: `#0f172a` (borders, recess cuts, inner sockets)
* **Secondary Armor & Plating**: `#334155` (stepped faceplates, hatch cowlings)
* **Mechanical Struts & Linkages**: `#475569` (hydraulic arms, pivots, mounting brackets)
* **Machined Steel & Fasteners**: `#64748b` / `#94a3b8` (pins, piston rods, casing chutes)

### 2.2 Archetype Accent Highlights (Energy Cores, Lenses, & Status Beacons)
| Role / Element | Hex Code | Swatch & Usage |
| :--- | :--- | :--- |
| **Turret / Core Tech (Cyan)** | `#00e5ff` / `#38bdf8` | Kinetic ammo hub lights, optic sensor slits, targeting pods |
| **Artillery (Amber Gold)** | `#f97316` / `#ffb300` | Mortar bore heat, exposed rocket warhead rings, radar beacons |
| **Pylon (Bio-Emerald)** | `#00e676` / `#10b981` | Resonator crystals, laser focus lenses, plasma capacitor columns |
| **Tesla (Voltaic Violet)** | `#b388ff` / `#c084fc` | Spark coil windings, high-voltage plasma bridging arcs, grounding diodes |
| **Flak (Hazard Bronze/Amber)** | `#f59e0b` / `#d97706` | Spent shell links, flak drum rings, muzzle blast louvers |
| **Deep Void / Background** | `#0b0f19` | Map ground void, deep UI panels, shadowed borders |
| **Grid Surface / Unexplored** | `#161e2e` | Hex tile surface, panel backdrops, base foundation plates |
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

## 4. Defense Modular Visual Assembly & Level Progression

Defenses feature an extensible **3-part modular composite system with full visual progression across Tier 1, Tier 2, and Tier 3** managed by [`DefensePartRegistry`](file:///c:/Users/needhama/Local_Documents/GitHub/hexsporia/godot/assets/scripts/defense_part_registry.gd):

### 4.1 Visual Assembly Slots
1. **Slot 1 (Base Mount)**: Ground hex foundation plate that visually matches each archetype across 3 upgrade levels:
   - `0: Turret`: *L1* Steel hex plate with corner anchor bolts $\to$ *L2* Stepped rim with corner clamps $\to$ *L3* Heavy armored plate with high-cadence cyan raceway ring
   - `1: Artillery`: *L1* Heavy stone/charcoal foundation with anchor spikes $\to$ *L2* Dual hydraulic recoil cylinders $\to$ *L3* Massive siege bunker foundation with quad anchor spades and thermal exhaust vents
   - `2: Pylon`: *L1* Dark obsidian platform with emerald power nodes $\to$ *L2* Inlaid hex circuit ring with 6 corner capacitors $\to$ *L3* Overcharged resonance matrix platform with concentric orbital harmonic rings
   - `3: Tesla`: *L1* Grounding platform with radial copper busbars $\to$ *L2* Ceramic standoff insulators with connecting hex busbar $\to$ *L3* Heavy Faraday grounding grid with arcing spark gap terminals
   - `4: Flak`: *L1* Treadplate hex with spent brass casing grates $\to$ *L2* Angled blast deflectors with bronze rivets $\to$ *L3* Heavy reinforced blast bunker pad with dual shell collection troughs
2. **Slot 2 (Center Swivel Head)**: The core rotating weapon head evolves visually across all 3 Tiers:
   - `0: Turret`: *L1* Standard kinetic twin barrels $\to$ *L2* Extended rifled barrels with muzzle brakes & forward mantlet $\to$ *L3* Quad heavy rotary Vulcan cluster
   - `1: Artillery`: *L1* Short-bore siege mortar $\to$ *L2* Long-barrel mortar with hydraulic rams $\to$ *L3* "Colossus" monolithic heavy siege bombardier with thermal bore & recoil spades
   - `2: Pylon`: *L1* Single crystal lens $\to$ *L2* Dual magnetic accelerator rings $\to$ *L3* Tripartite prismatic projector with orbiting containment horns
   - `3: Tesla`: *L1* Dual induction electrodes $\to$ *L2* Quad arc towers with plasma corona $\to$ *L3* Faraday cage sphere with mega spark horns
   - `4: Flak`: *L1* Twin scatter barrels with muzzle brakes $\to$ *L2* Quad scatter barrels with louvered brakes $\to$ *L3* 6-cluster rotary gatling cannon
3. **Slot 3 (Left Module - Donor 1)**: Visual outrigger representing the primary donor archetype. Appears at Tier 2 and has **2 levels of visual progression** (*L1* at Tier 2, *L2* at Tier 3).
4. **Slot 4 (Right Module - Donor 2)**: Visual outrigger representing the secondary donor archetype. Appears exclusively at Tier 3 as a **heavy 1-level capstone attachment**.

### 4.2 Module Visual Matrix

Every donor module features **radically distinct visual geometries tailored to each defense type**:

| Archetype | Left Module (Donor 1: 2 Levels) | Right Module (Donor 2: 1 Capstone Level) |
| :--- | :--- | :--- |
| **0: Turret** | **Ammo Link System**<br>• *L1*: Cylindrical belt-fed ammo canister (`part_module_turret_l_lvl1`)<br>• *L2*: Motorized articulated ammo chute with high-velocity drive (`part_module_turret_l_lvl2`) | **Ballistic Mantlet Shield**<br>• Heavy multi-plate ballistic deflector shield with cyan optical targeting pod (`part_module_turret_r_lvl1`) |
| **1: Artillery** | **External Mortar Pod**<br>• *L1*: 2-tube vertical rocket mortar pod (`part_module_artillery_l_lvl1`)<br>• *L2*: 4-tube angled heavy missile rack with exposed amber warheads (`part_module_artillery_l_lvl2`) | **Targeting Radar Array**<br>• Rotating parabolic radar dish with amber tracking beacon & antenna mast (`part_module_artillery_r_lvl1`) |
| **2: Pylon** | **Prism Focus Calipers**<br>• *L1*: Sharp floating emerald crystal shard in caliper mount (`part_module_pylon_l_lvl1`)<br>• *L2*: Dual faceted resonance crystals inside electromagnetic containment ring (`part_module_pylon_l_lvl2`) | **Plasma Capacitor Column**<br>• Vertical glowing emerald plasma capacitor cylinder with arcing power conduits (`part_module_pylon_r_lvl1`) |
| **3: Tesla** | **Spark Coil Tower**<br>• *L1*: Copper-wound vertical Tesla coil tower with spherical top electrode (`part_module_tesla_l_lvl1`)<br>• *L2*: Dual Tesla spark towers with bridging purple plasma arc (`part_module_tesla_l_lvl2`) | **Grounding Surge Claw**<br>• Articulated hydraulic grounding spike and dissipation louvers (`part_module_tesla_r_lvl1`) |
| **4: Flak** | **Rotary Shell Hopper**<br>• *L1*: Fluted heavy rotary shell drum (`part_module_flak_l_lvl1`)<br>• *L2*: Dual oversized hopper canisters with bronze casing ejection chute (`part_module_flak_l_lvl2`) | **Blast Louver Mantlet**<br>• Multi-tier vented blast baffle shield with hydraulic recoil dampeners (`part_module_flak_r_lvl1`) |

---

## 5. Projectiles & Munitions System

All munitions behave with tactical identity and area-denial dynamics in [`combat_system.gd`](file:///c:/Users/needhama/Local_Documents/GitHub/hexsporia/godot/assets/scripts/combat_system.gd):
* **Turret Bullet**: Direct-fire high-velocity kinetic round (`projectile_ticks = 2`).
* **Artillery Shell**: Parabolic ballistic shell with high-arc shadow (`projectile_ticks = 20`, `arc_elevation = 30.0`). Explodes upon impact and creates a lingering burn hazard if upgraded.
* **Pylon Laser**: High-velocity piercing prismatic lance (`projectile_ticks = 4`) that slices through up to 8 targets in transit.
* **Tesla Arc**: High-voltage electrical arc that leaps between up to 3 nearby enemies with stun/slow effects.
* **Flak Shrapnel Caltrops (Spike Traps)**: Scatter burst of jagged shrapnel pellets (`projectile_ticks = 4`). If a pellet does not hit a slime directly, **it embeds in the hex path as a sharp caltrop spike trap** (`lifetime_after_landing_ticks = 60`). When any approaching enemy walks over the spike, it detonates and shreds the enemy on contact!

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
