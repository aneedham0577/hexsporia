# Hexsporia audio

The approved full-length **Pedalboard + Surge XT** pair is now installed: build at 104 BPM (3:04.615) and combat at 140 BPM (2:17.143). Both develop over 80 bars with intro, theme, contrast, breakdown, return and coda. Cinematic ambience, struck gritty chords, a steady rounded-pulse motif and deep held bass form the shared palette. Brief softened rising/falling synth accents appear selectively; combat adds stronger drums and sixteenth-note hats.

See [selected soundtrack](audio/final/README.md), [full-length masters](audio/full_length/softened_accents/README.md), [theme](theme.md), [listening lessons](audio/LESSONS.md) and [composition plan](audio/SOUNDTRACK_PLAN.md).

Runtime uses `bgm_build_phase.ogg`, `bgm_wave_combat.ogg` and existing `bgm_defeat.wav`. Phase tracks match approved OGG exports byte-for-byte and loop all 80 bars from zero using native Vorbis looping. Release tails wrap into the opening, with 12 ms endpoint smoothing. The existing fade-out, short pause and fade-in transition behavior is preserved.

## Rebuild and installation

```powershell
# Reinstall approved full-length exports without rendering again:
.venv/Scripts/python.exe python/compose_soundtrack.py --reuse-rendered
# Recompose, render and install the selected pair:
.venv/Scripts/python.exe python/compose_soundtrack.py
# Rebuild sound effects separately, only when needed:
.venv/Scripts/python.exe python/generate_audio.py
```

`compose_full_length.py` uses the bundled MIDI generator and portable Surge XT hosted by Pedalboard. No soundfont is required. Intermediate scores live in ignored `temp/audio/full_length_softened_accents/`; full-length OGG/WAV exports live under `docs/audio/full_length/softened_accents/`. Selected OGG copies, 40-second previews and installation metadata live under `docs/audio/final/`.

Weapon sounds now use restrained mechanical turret/flak reports, cannon-and-bomb artillery, laser pylon shots and electrical tesla zaps. Pylon and tesla have no per-target/chain-hit sounds. UI buttons use low tactile clicks, with duplicate feedback suppressed. Core hits and slime pops have also been softened. See [SFX palette and preview order](audio/sfx/README.md). Weapon sounds retain four alternatives, no immediate repeats, small pitch changes, retrigger limits and concurrency caps. Separate UI/wave-cue players protect important sounds. Fixed-pitch D-minor wave cues briefly duck music by 7 dB. The soundtrack, musical wave cues and defeat audio are preserved when regenerating effects; use `generate_audio.py --wave-cues` only when explicitly rebuilding wave cues.

## Playback checks

```powershell
Godot --headless --path godot --editor --import --quit
Godot --headless --path godot --script res://tests/test_audio.gd
Godot --headless --path godot --script res://tests/test_audio_game.gd
```

Checks cover installed track lengths, SFX assets, fade/pause/fade transitions, native loop boundaries/restart offsets, repeated phase requests, voice caps, protected cues, ducking and defeat.

Obsolete auditions, historical LMMS/audio exports, temporary renders and retired hit sounds were removed after approval on 2026-11-12. Selected OGG/WAV masters and their generators remain. See [asset cleanup](ASSET_CLEANUP.md) for the inventory and preserved assets.
