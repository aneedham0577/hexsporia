# Soundtrack reset: first six auditions

New compositions following `docs/audio/SOUNDTRACK_PLAN.md`. No prior lead melody,
arpeggiator patch, or Game On sequence is reused. These are 24-bar studies, not
the final full-length score. The installed game soundtrack is unchanged.

## Build — 104 BPM, about 58 seconds

- **B0 — Chord-led:** open cinematic harmony, sustained common tones, deep bass
  pulses and a steady light beat. No foreground melody. A four-bar tonic hold
  and later modal contrast develop the harmony.
- **B1 — Spacious theme:** a new call/answer melody, held notes, clear landings
  and complete passages without a lead.
- **B2 — Rhythmic figure:** explicitly composed chord-tone patterns, changing
  endings, longer-note answers and rests. The synth does not generate a sequence.

Build's harmony starts Dm → Bb → F → C, settles into a longer Dm passage, then
moves through a brighter G/C contrast and a developed return.

## Combat — 140 BPM, about 44 seconds

- **C0 — Chord-led:** moving harmony, active bass, eighth/sixteenth-note
  percussion and periodic fills, without a foreground melody.
- **C1 — Accented hook:** a new combat theme with repeated-note attacks, a
  recognizable contour and longer arrival notes.
- **C2 — Rhythmic answer:** compact figures repeated at most twice, then changed;
  broader held-note responses arrive later.

Combat's harmony has its own route through Dm, Bb, Gm, C and F, with a later
G-major lift. It is not the build MIDI sped up. Both phase arrangements include
a reduced-density middle passage before returning.

## Fair comparison and palette

All three variants within each phase share the exact rendered backing and one
common output gain. B0/C0 are not turned up after removing a lead. Common chord
tones are held across changes instead of retriggered. Listen to the foundations
first to decide whether the harmony, bass and beat work on their own.

The new native Surge lead starts from Init Modern, with a 32% saw / 68% triangle
mix, three gently detuned voices, a 45 ms attack and 220 ms release. It uses a
small parallel distorted layer, quiet tempo-derived delay and restrained reverb.
Both melodic approaches use that same sound. Pads use Pad 1, bass uses Plain,
and kick/snare/tom use native Surge drum patches. Chords and master have no
additional saturation. Noise provides the hat sample.

The source patches are audited for step LFOs and pitch modulation beyond subtle
vibrato before rendering; Sequences presets are excluded. Exact patch hashes,
lead edits, tempos, shared gains and progressions are in `manifest.json`.

```powershell
.venv/Scripts/python.exe python/compose_reset_round1.py
```

Intermediate MIDI, lossless foundations and WAVs use only
`temp/audio/reset_round1/`. `--reuse-foundations` keeps those backing renders
fixed while recomposing/re-rendering melodies. Delivered auditions here are OGG.
The supplied MIDI skill writes the pitched composition files, and native Surge
XT renders their events through Pedalboard.
