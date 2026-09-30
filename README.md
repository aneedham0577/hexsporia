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

| Action | Keyboard / Mouse | Controller |
| :--- | :--- | :--- |
| Move / Select Tile | Mouse hover | Left Stick / D-Pad |
| Place Defense | Left Click | A |
| Cycle Defenses | `Q` / `E` or keys `1`-`3` | `LB` / `RB` |
| Pan Camera | Middle / Right Mouse Drag | Right Stick |
| Zoom Camera | Mouse Wheel | `LT` / `RT` |
| Advance Growth Step | `Space` / `Enter` (`+Shift` x10, `+Ctrl` x100) | X |
| Reset Board | `Ctrl + 1`, `Ctrl + 2`, `Ctrl + 3` | Back / Select |

## License

MIT
