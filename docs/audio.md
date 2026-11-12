# Hexsporia audio

**SFX status:** palette A is selected and installed across all five defense families, modifiers, UI/actions, enemy deaths and resource feedback. Optional enemy movement is available under Pause -> Audio and starts off. See [selected SFX](audio/sfx/README.md) and [rebuild plan/history](audio/SFX_REBUILD_PLAN.md).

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

The selected sample-layered A library defines 30 events / 96 WAVs. Every defense family is covered; pylon and tesla remain shot-only. Acid, magma and void have distinct deaths and optional movement. UI, construction, merge/denial and harvesting have their own feedback.

The event registry centralizes mix policy. Runtime removes the old stacked attenuation, limits zoom reduction to 6 dB, uses category buses and priority admission, and plays music with a -6 dB internal mix offset. Approved music files and phase transitions remain unchanged. Protected wave cues retain their fixed pitch and 7 dB temporary ducking. Movement is off by default, saved via the pause-menu Audio switch and limited to two simultaneous voices when enabled.

Kenney sources are tracked editable sample layers with their original licenses, not a runtime dependency or online service. No new download is needed to play the game or rebuild the current library.


## Playback checks

```powershell
Godot --headless --path godot --editor --import --quit
Godot --headless --path godot --script res://tests/test_audio.gd
Godot --headless --path godot --script res://tests/test_audio_game.gd
```

Checks cover installed track lengths, SFX assets, fade/pause/fade transitions, native loop boundaries/restart offsets, repeated phase requests, voice caps, protected cues, ducking and defeat.

Obsolete auditions, historical LMMS/audio exports, temporary renders and retired hit sounds were removed after approval on 2026-11-12. Selected OGG/WAV masters and their generators remain. See [asset cleanup](ASSET_CLEANUP.md) for the inventory and preserved assets.
