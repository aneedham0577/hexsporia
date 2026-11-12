# Three layers: sustained deep chord correction

The deeper gravelly synth now holds each chord for its full two-bar harmonic
duration. Common tones remain held across changes. Its envelope has full sustain
and the MIDI has no rhythmic gating or repeated chord hits. Vibrato and filtered
distortion provide the movement within each held chord.

The ambient pad, bass, drums, rounded-pulse lead, motif notes and tempos keep the
same composition and settings. The lead still plays four quarter notes per bar,
one note per beat at the same .88-beat gate. No other melody roles are added.

`build.ogg` and `combat.ogg` are the complete short auditions. Separate files
expose the ambient, gravelly and lead layers for inspection.

```powershell
.venv/Scripts/python.exe python/compose_three_layer_study.py --held-chords
```

The previous pulsed-chord studies and installed game audio are preserved.
