# Selected soundtrack

**Build — Flowing Horizon, 118 BPM.** `build_theme.ogg` is the approved clearer
build mix, preserved exactly. It combines continuously moving chord voices, a
separate rhythmic synth, deep bass and a spacious triangle-hybrid melody.
`build_preview.ogg` starts at the main section. Full duration: about 1:08.

**Combat — Reactor Assault, 140 BPM.** `combat_theme.ogg` has its own melody and
answering theme, stronger syncopated drums, tom fills, metallic accents, dense
hats and a more active bass/sequence. A half-time middle section provides contrast.
The synth palette and smooth chord bed remain related to build.
`combat_preview.ogg` starts at the main theme. Full duration: about 1:18.

## Playback

Godot uses `bgm_build_phase.ogg` and `bgm_wave_combat.ogg` under
`godot/assets/audio/music/`. Each includes its intro once, then loops its active
middle section natively, without entering the listening version's outro or fade.
The boundary folds a short continuation into the loop head, preserving musical
timing and avoiding an abrupt waveform jump.

Build plays on startup and after wave clear. Combat begins with a wave. Music
crossfades between phases. Wave cues have a protected player and briefly duck
music. Defeat stops phase music and plays the existing defeat cue once. There is
no rotation back to the rejected audition tracks.

## Rebuild and backup

```powershell
.venv/Scripts/python.exe python/compose_soundtrack.py
.venv/Scripts/python.exe python/generate_audio.py
```

The first command recreates and installs both selected phases using the bundled
MIDI skill and original synthesis. Scores and lossless/intermediate renders go to
ignored `temp/audio/final/`; selected compressed masters and runtime assets remain
in the project. No soundfont is required. `soundtrack_manifest.json` records tempo,
loop offsets, lengths and source hashes. `--reuse-rendered` reinstalls from these
retained masters without rendering.

Old auditions, duplicate phase WAV/intro files, the unused ambient drone, the
duplicate SFX defeat file and obsolete audio caches were removed. Generation
scripts and active weapon/UI/event sounds are retained.
