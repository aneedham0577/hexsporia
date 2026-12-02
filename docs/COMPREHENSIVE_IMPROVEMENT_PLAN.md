# Comprehensive Hexsporia Engineering & Execution Plan

Historical design proposal: mechanics and controls described here are not a current specification. Saves remain available at game over; Fission Slime splits produce level-1 Fission Slimes.

Vocabulary reference: [glossary.md](../glossary.md). Current runtime terms and definitions take precedence over historical examples below.
*Detailed breakdown across all 15 user-requested issues and subsystems*

---

## 1. Interaction, Selection & Inspection UX Overhaul
**Current Problems:**
- Currently, players select a defense from the left HUD bar, changing the cursor mode, then hover over the board to place it.
- Tooltips and selection cards are split: a floating `entity_tooltip` follows the mouse, while an `inspector_dock` slides out on the right.
- Non-defense hexes (empty build tiles, enemy spawners, core tile, path tiles) cannot be clicked to view information.
- Floating tooltip over enemies frequently gets in the way of placing/upgrading defenses.

**Engineered Solution:**
1. **Tile-First Interaction Model (`build_controller.gd` & `main.gd`):**
   - Click any tile to make it the **`selected_tile`**. The board cursor brackets snap to this tile.
   - **Empty Buildable Hex Selected:**
     - The bottom/side HUD transforms into a **"Build On Tile" radial or dock menu**, displaying the 5 build options with costs, icons, and short descriptions.
     - Hovering over a build option in the menu draws that weapon's range preview overlay centered on the selected tile.
     - Clicking an option places it immediately (if player has $\ge 100$ Biomass).
   - **Occupied Defense Hex Selected:**
     - Displays the **Unified Inspector Card** showing the defense's archetype, tier, current level, modules, and target priority.
     - Shows the **Upgrade/Merge Palette**: clicking any of the 5 defense types previews/executes a merge.
     - Shows a prominent **[ Recycle (+50 Biomass) ]** action button.
   - **Spawner Hex Selected:**
     - Shows the spawner node inspector: Spawner Element (Acid, Magma, Void, Crystal, Spore), spawn cadence, incoming wave count, and scheduled enemy stats (speed, HP, immunities).
     - **Eliminate the intrusive hover enemy tooltip:** enemy details are read predictably from the spawner or by clicking a spawner.
   - **Core Hex Selected:**
     - Shows Core Reactor status: Current Health / Max Health (e.g. 100/100), shield status, biomass reserve, and total waves survived.
   - **Path / Spore Hex Selected:**
     - Shows tile status (e.g., Active Creep, Resource Spore health, Flak Spike density count).
2. **Unified Inspector & Tooltip Card (`hud.gd` & `hud.tscn`):**
   - Eliminate the redundant floating tooltip box (`entity_tooltip`) entirely.
   - Standardize on a single, beautifully formatted **Inspector Panel** docked cleanly on the right or bottom-right of the viewport.
   - Use fixed grid rows and consistent margins:
     - Header: Tier, Icon, Title, and Element Modulate.
     - Stat Row: 2-column tabular alignment (`Damage`, `Range`, `Cadence`, `Volley`).
     - Upgrade Diff Column: Displays exact deltas in green with aligned arrows (`Damage: 25 -> 40 (+15)`).
   - Clicking off the board or pressing `ESC` deselects the tile and closes the card.

---

## 2. Menu Navigation, Escape Key & Session Persistence
**Current Problems:**
- Pressing `ESC` when the pause menu is open does not close the pause menu.
- When opening the game, the board/graph nodes render in the background behind the main menu before clicking "Start Game".
- No way to save and exit mid-run; closing the window loses the entire run.

**Engineered Solution:**
1. **ESC Key Flow (`hud.gd` `_unhandled_input`):**
   - If `pause_menu_overlay.visible == true`: pressing `ESC` directly calls `toggle_pause()`, hiding the pause menu and resuming the game tree.
   - If a tile or defense is selected: pressing `ESC` clears selection and closes inspector first.
   - If in normal gameplay: pressing `ESC` opens pause menu.
2. **Main Menu Clean State (`main.gd` & `hud.gd`):**
   - In `_ready()`, set `board_view.visible = false` and pause/suppress enemy spawner processing until `btn_start_game.pressed` fires.
   - Transitioning from Main Menu triggers a clean fade-in of the board and HUD.
3. **Save, Quit & Resume Architecture (`save_manager.gd`):**
   - Implement `SaveManager` singleton / helper:
     - Serializes: Current wave index, current phase (`build` or `combat`), Biomass count, Core HP, DAG topology (spawners, paths, tiles), and placed defenses (coordinates, types, donor modules, merge levels).
     - Saves to `user://savegame.json` with version header and SHA256 integrity checksum.
   - In `PauseMenuOverlay`, add **[ SAVE & QUIT TO MENU ]** button.
   - In `MainMenuOverlay`, dynamically display **[ RESUME RUN (Wave X) ]** if a valid `savegame.json` exists, plus **[ NEW RUN ]**.
   - On game over or manual reset, delete `user://savegame.json`.

---

## 3. Game Over Screen & Roguelite Progression Foundation
**Current Problems:**
- Reaching 0 Core HP plays a defeat cue and music, but lacks a dedicated Game Over UI with run stats or a restart button.

**Engineered Solution:**
1. **Game Over Modal (`hud.tscn` & `hud.gd`):**
   - Create `DefeatOverlay` node with dark animated vignette.
   - Header: `"REACTOR COMPROMISED - SIGNAL LOST"`.
   - Run Summary Grid:
     - Waves Completed / Highest Wave Reached.
     - Total Enemies Dissolved.
     - Total Biomass Harvested.
     - Peak Defenses Constructed.
     - Run Time.
   - Action Buttons:
     - **[ RESTART NEW RUN ]** (resets board, regenerates seed, restarts from Wave 1).
     - **[ QUIT TO MAIN MENU ]**.
2. **Roguelite Meta-Progression Hook:**
   - Store meta-currency (e.g., `Dark Biomass` or `Data Cores`) calculated as `waves_cleared * 10 + enemies_killed`.
   - Save to `user://meta_progression.json`.
   - Stub the metaprogression interface in `main_menu_overlay` for unlocking permanent perks (e.g. +10 starting biomass, +5% core shield).

---

## 4. Visual Cohesion, Pixel Density & Sprite Reworks
**Current Problems:**
- **Range Indicator**: High-res smoothed crosshair texture (`ui_range_ring.png`) clashes with pixel art, and the crosshairs obstruct the board.
- **Artillery Base Sprite**: Looks like a generic flat grey hex without physical weight or hydraulic recoil anchors.
- **Artillery Explosion**: Uses an outdated sprite sheet that looks weak and low-detail.
- **Pixel Density Mismatches**: Some sprites are 16x16, others 32x32, 64x64, or scaled arbitrarily, causing mismatched texel density on screen at 1.0 zoom.

**Engineered Solution:**
1. **Pixel Density Standard (`1.0` Zoom Baseline):**
   - Standardize game world pixel density: 1 tile radius = 28 virtual screen pixels ($56 \times 48$ hex bounding box).
   - Every sprite asset must conform to a strict 1:1 or 1:2 texel grid (no non-integer scaling factors at normal 1.0 zoom).
   - Configure all Godot texture import presets to `Filter: Nearest` (point sampling).
2. **Defense Range Indicator Overhaul (`defense.gd` & `board_view.gd`):**
   - Retire `ui_range_ring.png` and `ui_min_range_hazard.png`.
   - Generate a procedural pixel-perfect hex or circular dashed boundary overlay using Godot's 2D canvas draw functions (`draw_arc` / `draw_polyline` with rounded pixel thickness) or a dedicated 1-pixel-wide dashed border sprite.
   - Replace the interior crosshairs with a soft, semi-transparent colored radar tint matching the defense's element (Turret: Amber, Pylon: Cyan, Tesla: Violet, Artillery: Red-Orange, Flak: Emerald).
3. **Artillery Base Chassis Redesign (`python/compile_modular_sprites.py`):**
   - Redraw `tower_artillery_base` / `part_foundation_artillery_lvl1..3`:
   - Features: Thick heavy-gauge riveted steel octagonal skirt, heavy ground-stake outriggers, shock-absorber hydraulic pistons, and dark heat-venting radiator slits.
4. **Artillery Explosion Overhaul (`assets/animations/explosion.tres`):**
   - Generate a new 7-frame pixel-art explosion sheet (`assets/sprites/explosion/sheet.png`):
     - Frame 0–1: High-intensity white/yellow nuclear flash core.
     - Frame 2–3: High-pressure spherical fireball expansion with expanding shockwave ring.
     - Frame 4–5: Fiery breakup into turbulent orange/red flame lobes and spinning dark shrapnel pixels.
     - Frame 6: Lingering black smoke dissipation and settling ground scorch.
   - Pair with screen shake and the concussive sub-bass sound already synthesized.

---

## 5. Combat Balance & Roster Expansion (2 New Enemies & Flak Rework)
**Current Problems:**
- Flak fires much faster into empty space/paths than at enemies; spikes scatter too wide outside the lane; players can't stack spikes effectively.
- Enemy roster only has 3 types (Acid, Magma, Void), which leads to repetitive wave patterns.

**Engineered Solution:**
1. **Flak Cannon Pacing & Area Denial (`defense.gd` & `flak_projectile.gd`):**
   - **Equalized Fire Rate:** Unify target firing and path-seeding onto the same `inter_burst_cooldown_ticks` and `intra_burst_delay`. Flak fires at the exact same measured cadence regardless of target presence.
   - **Centerline Path Clustering:** In `_seed_area_denial_spikes()`, compute the exact Catmull-Rom or linear centerline vector of the path segment; constrain scatter jitter to $\pm 1.5$ px perpendicular to path direction (spikes line the middle of the trail).
   - **Spike Stacking System:**
     - Allow spikes on the same hex to accumulate stack charges (up to 3 stacks).
     - Each stack increases spike trap damage and trigger count before expiring.
2. **Two New Enemy Types (`game_balance.gd`, `enemy.gd`, `python/generate_sprites.py`):**
   - **Enemy 4: Armored Crust Slime (`slime_crystal`):**
     - *Visuals:* Deep cobalt blue with jagged crystalline/chitinous quartz spikes.
     - *Stats:* Speed: 0.65 (very slow), HP: 220 (tanky).
     - *Mechanic:* **Chitin Armor** — Flat -4 damage reduction against kinetic projectiles (makes standard Turrets weak against it). Vulnerable to Tesla (arcs bypass armor) and Artillery (explosions crack armor).
   - **Enemy 5: Swarm Spore Slime (`slime_spore`):**
     - *Visuals:* Neon toxic chartreuse pulsating cluster with micro-satellite nodules.
     - *Stats:* Speed: 1.30 (fast), HP: 45 (fragile).
     - *Mechanic:* **Mitosis on Rupture** — Upon death, splits into 2 mini-spores (`slime_spore_mini`, 20 HP, 1.45 speed). Pressures defenses by flooding the lane with high target counts, making Flak spike fields and AoE Artillery high-priority counters.

---

## 6. Audio Mix, Dynamic Throttling & Music Variations
**Current Problems:**
- Combat music is too chill and sounds too close to build phase.
- Only 1 build and 1 combat track creates ear fatigue across 20+ waves.
- Large swarms create a loud cacophony of overlapping death pops, impacts, and shots.

**Engineered Solution:**
1. **Audio Clutter Suppression & Priority Ducking (`audio_manager.gd`):**
   - **Density Monitor:** Track sound occurrences in a sliding 100ms window.
   - If active sound count $> 6$:
     - Dynamically duck lower-priority impact channels (`bullet_hit`, `mod_corrosive`) by -4.0 dB.
   - **Enemy Death Hard Cap:** Limit simultaneous enemy death sounds to maximum 2 concurrent voices, with a 70ms re-trigger cooldown per enemy family.
2. **Combat Music Redesign & 3 Unique Variations per Phase:**
   - **Combat Tone Overhaul:** Increase tempo, drive, and rhythm. Add driving punchy 4-on-the-floor synth basslines, syncopated industrial percussion, and aggressive filter sweeps so combat feels unmistakable from the relaxed build phase.
   - **3 Variations of Build Phase:**
     - `build_1` (Analytical Ambience): Soft analog pads, marimba ostinatos, minimalist clicks.
     - `build_2` (Modular Research): Evolving chord sweeps, subtle sequence blips, deep sub pulse.
     - `build_3` (Strategic Calm): Acoustic/warm resonance, slow melodic bloom.
   - **3 Variations of Combat Phase:**
     - `combat_1` (Tactical Surge): Driving 124 BPM electro-industrial rhythm, rolling bassline.
     - `combat_2` (Overdrive): Syncopated breakbeat layers, urgent synth stabs, rising risers.
     - `combat_3` (Apex Swarm): Heavy sub-heavy percussion, aggressive acid synth modulations, high-intensity brass accents.
   - **Phase Integration:** `AudioManager` cycles or randomly selects one of the 3 variations per wave, crossfading without interrupting game flow.

---

## Execution Phasing Roadmap

| Phase | Milestone | Key Modules Affected |
| :--- | :--- | :--- |
| **Phase 1** | **UI/UX & Tile-First System** | `build_controller.gd`, `main.gd`, `hud.gd`, `hud.tscn`, `board_view.gd` |
| **Phase 2** | **Pause, ESC, & Save/Resume System** | `hud.gd`, `save_manager.gd`, `main.gd` |
| **Phase 3** | **Visuals & Pixel Art Overhaul** | `ui_range_ring`, `tower_artillery_base`, `explosion.tres`, `compile_modular_sprites.py` |
| **Phase 4** | **Flak Mechanics & 2 New Enemies** | `defense.gd`, `game_balance.gd`, `enemy.gd`, `generate_sprites.py` |
| **Phase 5** | **Audio Clutter Ducking & Music Variations** | `audio_manager.gd`, `python/compose_combat_theme.py`, `install_soundtrack.py` |
| **Phase 6** | **Game Over Modal & Meta-Progression Hook** | `hud.tscn`, `hud.gd`, `main.gd` |
