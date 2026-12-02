# Asset cleanup - 2026-11-12

Vocabulary reference: [glossary.md](../glossary.md). Current runtime terms and definitions take precedence over historical examples below.

User approved removal of all identified obsolete audio and generated assets, including previously retained historical exports.

Removed 1,380 files, approximately 788 MiB: superseded soundtrack auditions, historical audio/LMMS exports, disposable audio caches and logs, the Python sprite-preview cache, eight retired pylon/tesla impact WAVs with import sidecars, and 68 unused generated sprite folders. Exact paths, sizes and pre-cleanup hashes of preserved game assets are in [the manifest](asset_cleanup_2026-11-12.json).

Sprite retirement was determined conservatively against all Godot scripts, scenes, animation/resource files and project settings, including the dynamic defense-part registry's texture paths. Active level-specific heads, foundations, donor modules, enemy animations, projectiles, tiles and UI sprites remain. Source SVG artwork is retained. `python/retired_sprites.json` lists retired generated names; both sprite exporters skip them so an ordinary export cannot recreate them.

The audio manager and generator no longer register/export pylon-hit or tesla-chain effects. Their tests reflect shot-only laser/zap behavior. Existing unrelated gameplay and phase-transition edits are preserved.

Kept: selected full-length OGG/WAV masters, installed phase music and defeat, current wave cues and SFX, active sprites/animations/fonts, source generators and artwork, Python environment, and portable Surge XT with its factory library. Historical composition scripts remain as source backups; some old audition chains need their prerequisite renders regenerated. The active full-length generator renders independently of removed audition caches.

The earlier audio/CLEANUP.md and cleanup_manifest.json document the previous cleanup, including archives that existed then. This cleanup supersedes their archive-retention status. Godot's import cache was retained to avoid unnecessary rebuilds during ongoing sprite work.

Validation passed: all remaining literal runtime asset references resolve, all 68 retired names are skipped by the exporter, preserved assets match pre-cleanup hashes after import, Python sources compile, and Godot audio/gameplay checks pass (phase loops, five weapon families, UI click registration, wave cues and defeat).
