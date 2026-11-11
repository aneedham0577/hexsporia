# Hexsporia audio

The selected soundtrack and previews are in [audio/final](audio/final/README.md).
Build uses the chill Clear Chords version at 108 BPM. Combat uses Combat Strike
at 148 BPM with its own accented melody and rapid bass/percussion. Both retain
the approved clean synth chord palette.

Runtime music is `bgm_build_phase.ogg`, `bgm_wave_combat.ogg` and the existing
`bgm_defeat.wav`. Each phase Ogg loops its full 28-bar arrangement natively from zero,
with the listening fade/tail excluded and a short seam blend. The
phase manager crossfades between them. Rejected variations and duplicate legacy
music assets have been removed.

Rebuild the selected soundtrack and sound effects:

```powershell
.venv/Scripts/python.exe python/compose_soundtrack.py
.venv/Scripts/python.exe python/generate_audio.py
```

Scores and intermediate audio go to ignored `temp/audio/workbench/`. No extra
soundfont is required for the selected score. The bundled MIDI skill writes
scores; the original synth renderer creates the sounds.

Weapon sounds have four alternatives, no immediate repeat, small pitch changes,
retrigger limits and enforced concurrency caps. Dedicated UI and wave-cue players
protect important sounds. Musical wave cues stay at fixed pitch in D minor and
briefly lower music by 7 dB. A master limiter controls coincident peaks.

Playback checks:

```powershell
Godot --headless --path godot --script res://tests/test_audio.gd
Godot --headless --path godot --script res://tests/test_audio_game.gd
```

The checks cover SFX assets, phase transitions, real native loop boundaries,
correct restart points on subsequent loops, repeated phase requests, voice limits,
wave-cue protection, ducking and defeat behavior.
