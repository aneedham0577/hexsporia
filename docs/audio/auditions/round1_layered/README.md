# B2 and C2: interlocking arrangements

These keep the selected B2/C2 melodies, chord beds, bass and percussion intact.
The original PCM mixes are the base; no existing part is recomposed or replaced.
Three new composed tracks add musical interaction:

- **Inner pulse:** a lower-register, shorter-envelope synth line, alternating
  offbeat figures with broader responses as the chords change.
- **Answer line:** a quieter, contrasting register/pan that responds in gaps in
  the main motif. It carries a longer phrase through part of the middle passage.
- **Upper accents:** occasional sustained chord tones at structural arrivals,
  rather than continuous unison doubling or an always-on harmony.

The parts have separate registers, envelopes and panning. The inner pulse is
darker; the answers are clearer; upper accents are quieter and intermittent.
Their delay times follow the cue tempo. The original lead, backing levels and
arrangement remain; only a shared linear gain is used if peak headroom requires
it. No master/chord saturation or autonomous sequence instrument is added.

- `B2_layered.ogg`: 104 BPM, about 58 seconds.
- `C2_layered.ogg`: 140 BPM, about 44 seconds.
- `manifest.json`: added part counts, levels, panning, source hashes and gain.

Regenerate after rendering the round-one studies:

```powershell
.venv/Scripts/python.exe python/compose_layered_round1.py
```

New MIDI, separate lossless added tracks and assembled WAVs are confined to
`temp/audio/round1_layered/`. The originals in `round1/` and the installed game
audio remain unchanged.
