# Three-layer musical engine

A direct test of the clarified arrangement idea:

1. **Ambient chords:** long, clear native synth voices with common tones held.
2. **Gravelly chord progression:** open low triads, a punchier envelope, 23-cent
   vibrato, and filtered parallel distortion. Build articulates every two beats;
   combat articulates every beat.
3. **Main motif:** the selected lower rounded-pulse lead plays exactly four
   quarter notes per bar, one onset per beat, all with the same .88-beat gate.
   There are no dotted notes, pickups, long landing notes or answering melodies.

Every four-note cell repeats twice, then follows the next chord. The final
build figure changes its ending. Build uses root/fifth/third/fifth; combat uses
root/fifth/third/root, with a darker G-minor passage. The progression is Dm → Bb
→ F → C → Dm → G (Gm in combat) → C → Dm, two bars per chord.

Deep sustained root bass and a steady drum part support the three musical roles.
No autonomous sequence preset or random note generation is involved.

- `build.ogg`: 104 BPM, about 40 seconds.
- `combat.ogg`: 140 BPM, about 30 seconds.
- `*_ambient_chords.ogg`, `*_gravelly_chords.ogg`, `*_quarter_motif.ogg`: the three
  musical layers alone, at lower listening gain for inspection.
- `manifest.json`: every motif cell, note-count and timing specification.

```powershell
.venv/Scripts/python.exe python/compose_three_layer_study.py
```

MIDI and lossless mixes use `temp/audio/three_layer_study/`. Previous versions and
installed game audio are preserved. This is a structural audition, not a new
installation or finished long-form arrangement.
