# Struck gritty chords with long tails

Each deep chord triggers once per harmony change (every two bars), with a strong
5 ms attack. It decays over .75 beat to 65% sustain, stays held briefly, then the
MIDI note releases at 1.6 beats. A 6.4-beat linear release carries the fading tail
toward the next chord. All three chord voices retrigger together at a change;
there are no repeated quarter-note or half-note chord hits.

The ambient bed, rounded-pulse lead motif, bass, drums, progression and tempos
use the same composition/settings as the preceding three-layer test. The main
lead still has one onset per beat and equal note lengths. Vibrato and gravelly
parallel distortion remain on the deeper chord synth.

- `build.ogg` and `combat.ogg`: full short auditions.
- `*_gravelly_chords.ogg`: the revised chord envelope alone.
- Other stems and `manifest.json`: layer inspection and exact settings.

```powershell
.venv/Scripts/python.exe python/compose_three_layer_study.py --decaying-chords
```

Previous held/pulsed versions and installed game audio remain unchanged. New
MIDI and WAV intermediates use `temp/audio/three_layer_decaying_chords/`.
