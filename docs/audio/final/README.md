# Selected soundtrack

**Build — Clear Chords, 108 BPM.** Clean, open synth chords, long triangle-hybrid
melody notes, sparse percussion and quarter-note bass pulses. Full listening
version: about 65 seconds.

**Combat — Combat Strike, 148 BPM.** A dedicated repeated-note combat melody,
sixteenth-note bass and hats, offset shakers, stronger drums and tom fills.
Clear accents and longer landing notes keep the hook audible. Full listening
version: about 48 seconds.

Both develop through Dm → Bb → F → C, a shifted Em → C → G → D section, and a
final return. Chords and master have no added saturation. The theme OGG files
preserve the selected listening renders exactly; previews are shorter auditions.

## Playback

Godot uses `bgm_build_phase.ogg` and `bgm_wave_combat.ogg`. Each loops all 28 bars
from zero, excluding the listening fade/tail. A 120 ms continuation blend at the
loop head avoids an abrupt waveform seam without shortening the musical cycle.
Runtime lengths are about 62.2 seconds for build and 45.4 seconds for combat.

Build plays on startup and after wave clear; combat starts with a wave. Phase
changes crossfade. Protected wave cues, music ducking and defeat audio remain.
Rejected auditions do not rotate into playback.

## Rebuild and backup

```powershell
.venv/Scripts/python.exe python/compose_soundtrack.py
```

This regenerates the selected chill build and Combat Strike, then installs them.
`--reuse-rendered` reinstalls the retained masters here without recomposing.
Generation scripts use the bundled MIDI skill and original synthesis; no
soundfont is required. MIDI/intermediate files go to `temp/audio/workbench/`.
The manifest records tempo, loop lengths, seam treatment and source hashes.
Earlier standalone comparisons remain in `docs/audio/workbench/`.
