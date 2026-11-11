# Evolving original figures

This replaces the F–D–A–D reference figure with original four-note cells. Each
exact cell plays twice, then something changes: its ending, contour, rhythm,
register or harmonic context. The opening D–A–G–E cell becomes D–A–G–F on its
next bar, preserving a recognizable connection while changing the phrase.

The demonstration retains the 136 BPM triangle-hybrid sound, distorted synth
backing, changing chords, later whole-section pitch shift and short return.
The main statement begins immediately; the shifted section starts around 0:14
and the developed return at 0:28. Full length is approximately 38 seconds.

`evolving_figures.ogg` is the listening version with a lossless WAV companion.
JSON records every cell and its two-repeat limit. The generator checks both the
repeat limit and the exclusion of the F–D–A–D pitch sequence, including across
cell boundaries and after transposition.

Rebuild with `.venv/Scripts/python.exe python/compose_evolving_ostinato.py`.
The bundled skill writes all MIDI. Godot scripts/audio and earlier versions are
unchanged. Source scores are in ignored `temp/audio/workbench/evolving_ostinato/`.
