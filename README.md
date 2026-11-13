# Hexsporia

A slime-mold themed, procedurally generated, hexagonal, tower defense, roguelite game.

## Overview

**Hexsporia** combines hexagonal grid tactics with the organic growth patterns of slime mold. The player defends an expanding network of frontier spores against waves of slimes emerging from a central hive spawner and traversing an outward-growing Directed Acyclic Graph (DAG) network across a hex grid.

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

Primary loop is one finger / one action at a time: **tap tile → pick type → Confirm**. Mouse, hotkeys, and chords are convenience only.

| Action | Keyboard / Mouse | Controller | Touch |
| :--- | :--- | :--- | :--- |
| Select tile | Click / Space on hover | A on cursor | Tap hex |
| Choose tower type | Context icons / `1`–`5` / `Q` `E` | `LB` / `RB` | Context icons |
| Place or Merge | Confirm in right context | A again on selected tile / Confirm | Tap Confirm |
| Deselect | Context X / Esc | B | Tap X |
| Recycle tower | Recycle in context (Shift+click optional) | Recycle button / Y | Recycle button |
| Start Wave | Top bar / Enter (when no Confirm) | X | Top Start Wave |
| Pan / Zoom | MMB·RMB / wheel | Right stick / `LT` `RT` | Drag / pinch |
| Recenter | `R` | Right Stick Click | — |
| Pause / Menu | Esc (when nothing selected) | Start | Menu button |

## License

MIT
