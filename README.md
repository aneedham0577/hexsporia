# Hexsporia

A slime-mold themed, procedurally generated, hexagonal, tower defense, roguelite game.

[Play Hexsporia on itch.io](https://aneedham0577.itch.io/hexsporia)

[GitHub Repository](https://github.com/aneedham0577/hexsporia)

## Overview

**Hexsporia** combines hexagonal board tactics with an expanding biological route network. Place and merge defenses on foundations, harvest biomass from biomass deposits, and stop enemies traveling inward from frontier spores to the core. The frontier expands after each completed wave.

Use [glossary.md](glossary.md) for player-facing names, internal identifiers, exact stat definitions and compatibility conventions.

The name comes from a combination of the words "hexagon" and "spore" and the Greek word "poreia" ("πορεία") which means "journey", "march", or "path".

## Project Structure

- `godot/`: Main game project developed in Godot 4.
  - `assets/scenes/`: Scenes for the main game, UI/HUD, defenses, and enemies.
  - `assets/scripts/`: GDScript files handling hex math, procedural DAG generation, defenses, enemies, and camera controls.
  - `assets/sprites/` & `assets/animations/`: Exported sprite sheets and Godot `SpriteFrames` resources.
- `python/`: Asset generation pipeline and prototyping tools.
  - `assets/templates/`: Source SVG templates.
  - `generate_sprites.py` & `export_sprites.py`: Parametric animation and rasterization pipeline using `resvg-py`.
  - `generate_spriteframes.py`: Compiles Godot `.tres` animation resources.
  - `export.py`: Single command script to build and export all assets into the Godot project.

## Requirements & Setup

### Godot Game Client

- **Godot Engine 4.3+**
- Open Godot, click **Import**, select `godot/project.godot`, and run the project (`F5`).

### Python Sprite Pipeline (Optional)

Only required if you want to generate or modify sprites from the SVG templates.

1. Install dependencies:

   ```bash
   pip install -r python/requirements.txt
   ```

2. Export sprite sheets and `.tres` animation files to Godot:

   ```bash
   python python/export.py
   ```

## Controls

The build loop is **select tile → choose defense type → CONFIRM**. Start the wave when ready. Input shortcuts are device-aware and shown in-game; rebindable actions are listed under OPTIONS → CONTROLS.

| Action | Meaning |
| --- | --- |
| SELECT TILE / ACTIVATE | Select the board cursor's tile or activate the focused UI control. A / Enter / Space are activation controls. |
| PLACE / MERGE | Use CONFIRM to place a defense on a foundation or add a donor type to an existing defense. |
| CLOSE | Close the context menu with its button or the displayed back shortcut. |
| START WAVE | Begin combat; unavailable while a wave is active or the run is over. |
| RECYCLE | Debug-only removal of a defense for a biomass refund. |
| UI NAVIGATION | Move focus between board controls, the context menu and the tutorial using the rebindable Tab/controller action. |
| MENU | Pause an active run and open options. SAVE & QUIT is available during the build phase; abandoning combat ends the run. |

A run saves at creation, wave launch, wave completion, game over, and SAVE & QUIT. Closing during combat makes that checkpoint game over on reload. Closing during the build phase restores the latest checkpoint; unsaved build changes are lost.

## License

MIT
