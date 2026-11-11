# Evolving cinematic figures

Standalone revision of the original evolving figures. Godot and earlier versions
are unchanged. Exact cells still repeat no more than twice, and F–D–A–D remains
excluded.

Changes:

- **Louder cinematic chords:** four smooth synth voices have their own prominent
  level, rather than being normalized together with the bass and percussion.
  Dm(add9) → Bbmaj7 → F(add9) → Csus2 adds width and color. Bass is restrained
  enough to leave the chords audible; a smaller pad notch retains chord body.
- **Double-length section:** around 0:14, each written lead duration doubles,
  with longer note gates and half-time drums. Each figure plays twice over its
  chord, then changes. The fast figures resume around 0:28.
- **Sharper lead:** the triangle hybrid gains a parallel filtered/saturated saw
  layer. It stays a clear foreground voice without becoming a pure saw lead.

Form: evolving figures (0:00), longer-note section (0:14), shifted figures (0:28),
developed return (0:42), final tail. Duration: approximately 52 seconds at 136 BPM.

`cinematic_figures.ogg` is the complete clip, with a lossless WAV companion.
`cinematic_chords.ogg` exposes the chord bed alone for a balance check.

Rebuild with `.venv/Scripts/python.exe python/compose_evolving_cinematic.py`.
All MIDI is written by the bundled skill; original synthesis renders the audio.
The generator checks that Godot and the previous evolving-figure clip are intact.
