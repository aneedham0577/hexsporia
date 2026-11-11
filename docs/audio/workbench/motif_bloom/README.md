# Signal Bloom — lighter harmony, developing motif

Standalone soundtrack audition. Godot and earlier tracks are unchanged.

This retains Iron Signal's triangle-hybrid lead, foreground melody balance,
distorted bass/pad weight, tempo and percussion. The harmony and phrase structure
are revised to add life and reduce repetition.

- **Main:** Dm → G major → F major → C major. D minor remains home, but three
  major chords replace the chain of transposed minor chords. G major adds a
  brighter modal color.
- **Answer:** Bb major → F major → G major → Dm. A separate, longer answering
  melody gives the main hook a break.
- **Bridge:** the original hook is stretched over Dm → F major.
- **Return:** the initial hook returns, then new endings and longer holds develop it.

The first two cells retain the recognizable rhythm; later cells change contour,
ending and duration. It no longer restates an identical six-note cell on every
chord. The extra distortion and clear lead are retained from the preceding study.

`signal_bloom_theme.ogg` starts at the main melody and continues into the answer.
`signal_bloom_full.ogg` is the approximately 1:07 full arrangement, with a lossless
WAV companion. Metadata is in `signal_bloom.json`.

Rebuild with `.venv/Scripts/python.exe python/compose_motif_bloom.py`.
The bundled skill writes all MIDI, and original synthesis renders the sound.
The script checks that earlier auditions and Godot audio/scripts are unchanged.
