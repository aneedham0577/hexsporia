# Hexsporia Theme & Design Bible

Vocabulary reference: [glossary.md](../glossary.md). Current runtime terms and definitions take precedence over historical examples below.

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

Hexsporia's score is **mysterious, expansive electronic game music**: Mindustry
and Terraria atmosphere with a restrained amount of Doom-like synth weight.
Bass and percussion maintain momentum underneath a spacious melody. The sound
should support exploration and tactical play, with gradual changes in texture.

### 5.1 Instrument Palette

* **Ambient chords:** long, mostly clean synth voices; common notes hold across changes.
* **Gritty chords:** deep, open triads struck once per two-bar chord change. Fast attack, brief hold, long decay/release; no four-times-per-bar retriggering.
* **Main motif:** low rounded-pulse synth with vibrato and controlled grit; one note per beat in four-note cells following the chords. Section dropouts create space.
* **Upper accents:** occasional three-note rising/falling answers, with a softer 32 ms attack, rounded saw/triangle blend and restrained distortion. Supporting color, never a competing lead.
* **Bass:** deep, consistent held roots and a clean mono low end.
* **Percussion:** restrained steady movement in build; sixteenth-note hats and stronger kick/snare movement in combat.
* **Avoid:** flute, marimba/celesta/bell leads, cheerful fantasy colors, piercing brass-like synths and self-playing sequence presets.

### 5.2 Selected Tracks

**Build - 104 BPM, 3:04.615.** Cinematic ambient chords, deep bass, low four-note motif and softened upper accents. Main harmony: Dm - Bb - F - C - Dm - G - C - Dm.

**Combat - 140 BPM, 2:17.143.** The same synth family, with a firmer repeated-note motif, stronger drums and sixteenth-note hats. G minor replaces build's G major for a darker turn.

Each has 80 bars: eight-bar intro, sixteen-bar theme, sixteen-bar contrast, eight-bar breakdown, twenty-four-bar return and eight-bar coda. Contrasting passages reorder the motif and harmony. The main line rests during intro, breakdown and coda; upper accents appear selectively.

### 5.3 Pipeline & Playback

`python/compose_soundtrack.py` invokes `python/install_soundtrack.py`, which renders `python/compose_full_length.py` and installs this approved pair. `--reuse-rendered` installs existing approved exports exactly without recomposing. The bundled MIDI generator supplies scores; Pedalboard hosts portable Surge XT for synthesis. No soundfont is required.

Full-length OGG exports and WAV masters: `docs/audio/full_length/softened_accents/`. Selected listening copies and shorter previews: `docs/audio/final/`. Disposable scores: ignored `temp/audio/full_length_softened_accents/`.

Godot uses `bgm_build_phase.ogg`, `bgm_wave_combat.ogg` and the existing `bgm_defeat.wav`. Each phase loops all 80 bars natively from zero, retaining intro and coda. Release/effect tails wrap into the opening, with a 12 ms endpoint treatment. Existing phase changes fade out, pause briefly, then fade in; their timing is preserved. Repeated requests do not restart an active phase.

Wave cues retain fixed pitch, protected playback and brief music ducking. Existing weapon effects and defeat behavior remain. See `docs/audio.md` for installation and verification commands.

---

## 6. Sound Effects (SFX) Guidelines

**Approved warm gameplay palette:** rounded synth bodies, short filtered-noise attacks, and controlled decays. Turret shots are compact kinetic pops; artillery has a low launch thump and a deeper impact with decaying debris. Pylon uses a short falling FM bolt, while Tesla uses clustered electrical snaps with a higher, lighter chain cue. Flak combines a warm body with noisy grit and delayed ticks. Keep these weapon identities distinct when layering them in combat.

Core damage uses a low, hollow impact, with a separate low two-tone warning when health reaches 25% (once per wave). Biomass harvesting uses soft ascending FM plucks. Slime deaths distinguish materials through bubbling acid, rumbling magma, hollow void tones, brittle crystal partials, and dusty spore puffs. These sounds connect the organic enemies to the electronic defense palette without piercing sustained tones.

Board expansion adds a soft organic/electronic reveal after the wave-clear chord. Fission splitting uses one double-pop, Flak landing uses a tiny metallic tick, and spike triggers use a brief crunch. Keep resource hits and modifier layers quieter than the firing sounds. Tier 3 completion gets a fuller rising gesture, and tutorial completion gets a small resolution.

The existing UI and building cues retain warm filtered square-wave tones and two-note gestures. Wave and defeat cues retain detuned saw chords. Preserve their current designs when regenerating gameplay audio. Use existing `ui_back` feedback consistently for inspector and pause/options closing; avoid stacking a generic click over semantic actions.

Generate the selected sounds with `python/audio/sfx/generate_audio.py`; it writes directly to `godot/assets/audio/sfx/` without temporary assets or external sample layers. The 15 approved gameplay files and 14 additional interaction layers use deterministic seeds, mono 44.1 kHz PCM16 output, short edge fades, and a 0.82 peak ceiling. The warm/sharp/organic auditions in ignored `temp/audio/` are comparison material. See [audio.md](audio.md) for the catalog and regeneration command.

Use event-specific gains and voice limits to keep overlapping shots readable. Keep attacks mostly dry and tails short so repeated fire leaves room for music and tactical feedback.

All SFX live in `godot/assets/audio/sfx/` and are managed by [`AudioManager`](file:///c:/Users/needhama/Local_Documents/GitHub/hexsporia/godot/assets/scripts/audio_manager.gd):
* **Polyphonic Voice Limiting**: Concurrency caps prevent audio clipping when dozens of towers fire simultaneously (`MAX_CONCURRENT_VOICES`).
* **Anti-Machine-Gunning**: Four alternatives for frequent weapon sounds, avoiding immediate repeats, with pitch variation capped at ±3.5%. Musical cues stay at fixed pitch.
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
* **Phase Music**: `bgm_<phase>.ogg` (e.g., `bgm_build_phase.ogg`, `bgm_wave_combat.ogg`). Defeat retains `bgm_defeat.wav`.
* **Generated Sound Effects**: `<event_key>.wav` (e.g., `turret_fire.wav`, `defense_place.wav`, `enemy_pop_acid.wav`). Legacy assets may retain an `sfx_` prefix; preserve existing registry keys when replacing sounds.
