# Selected soundtrack

Approved full-length softened-accent pair, installed on 2026-11-12.

- Build: 104 BPM, 80 bars, 3:04.615. Expansive ambient chords, struck gritty triads, rounded-pulse motif, deep held bass and restrained percussion.
- Combat: 140 BPM, 80 bars, 2:17.143. Darker modal harmony, stronger kick/snare movement and sixteenth-note hats, with the same synth family.

Both include intro, theme, contrast, breakdown, return and coda. Occasional softened three-note rising/falling accents answer the main motif. Full arrangement details and lossless WAV masters are in [the source folder](../full_length/softened_accents/README.md).

`build_theme.ogg` and `combat_theme.ogg` exactly match the approved full-length OGG exports and installed game tracks. `*_preview.ogg` are 40-second listening excerpts with a two-second fade, never runtime assets.

## Playback

Godot uses `bgm_build_phase.ogg` and `bgm_wave_combat.ogg`, each looping all 80 bars natively from zero. Release/effect tails are wrapped into the opening and endpoints receive a 12 ms smoothing treatment. There is no fade to silence on a runtime loop.

Existing transitions fade out, pause briefly, then fade in. Build plays on startup/after wave clear; combat starts with a wave. Protected cues, music ducking, existing effects and defeat audio remain unchanged.

## Rebuild and backup

```powershell
.venv/Scripts/python.exe python/compose_soundtrack.py
```

This renders `python/compose_full_length.py` with portable Surge XT through Pedalboard, then installs the selected pair. Add `--reuse-rendered` to install approved exports without recomposing. The bundled MIDI skill supplies score generation; no soundfont is required. Intermediate compositions go to ignored `temp/audio/full_length_softened_accents/`. The full generator works without previous audition WAV caches.

The manifest records arrangement sections, tempos, duration, loop offsets and matching source/installed hashes. Earlier Clear Chords/Combat Strike generators remain as source backups; superseded audition exports were removed in the approved asset cleanup. They are no longer the active soundtrack pipeline.
