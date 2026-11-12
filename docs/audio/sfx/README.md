# Restrained weapons and tactile UI

Installed 2026-11-12. Rebuild with `.venv/Scripts/python.exe python/generate_audio.py`, then let Godot reimport the WAV files. Random variation is seeded. Music, defeat and wave cues are preserved; use `--wave-cues` only to explicitly rebuild the existing musical cues.

## Sound identities

- Turret: short mechanical report and a quieter dry bullet impact.
- Artillery: cannon muzzle crack/body, then a separate deeper bomb explosion with a low debris tail.
- Pylon: compact descending laser shot; no per-target impact sound.
- Tesla: irregular electrical zap on firing; no target or chain-hit sound stacking.
- Flak: short scatter discharge, muted spike landing and a distinct compact trigger crunch.
- Modifiers: quiet arc, pierce, explosive and corrosive layers, subordinate to the weapon identity.
- UI: low, dry tactile clicks; placement has extra weight, selling a small release, denial a muted double click. Menu buttons use a dedicated click with no hover noise.
- Gameplay: softened core-hit thud and distinct restrained slime pops.

68 WAV assets are generated: four variants for fifteen weapon/modifier families, plus eight UI/gameplay files. Legacy pylon-hit and tesla-chain assets remain loadable for compatibility but are no longer triggered by projectile impacts/chains.

## Mixing

Family-specific active RMS targets and peak ceilings replace equal peak normalization. Most shots peak at 0.30-0.36, bullet/spike impacts near 0.21-0.29, UI near 0.28, cannon/explosion at 0.48-0.50 maximum before runtime attenuation. Band limiting and short envelopes reduce high-frequency fatigue and overlapping tails. Existing spatial attenuation, voice caps, retrigger limits, pitch variation and quiet modifier/impact playback remain. UI feedback within 60 ms is combined into one click so button handlers and action feedback do not double-trigger.

## Preview

`weapon_ui_preview.ogg` plays one sound every 1.5 seconds in this order: turret shot, bullet hit, cannon shot, bomb explosion, laser, tesla zap, flak shot, spike landing, spike trigger, UI click, placement, sell, denial. Preview sounds retain their relative exported levels; runtime applies its existing additional attenuation.

`manifest.json` records the preview order, exported filenames, durations and peaks. Native Godot audio/gameplay checks cover loading, button click registration, silent laser/tesla impact payloads, weapon families, phase loops, cue protection and defeat.
