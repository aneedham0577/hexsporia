# Full-length build and combat

Original 80-bar arrangements developed from the approved decaying-chord theme and softened three-note synth accents.

- Build: 104 BPM, approximately 3:05, with the brighter G-major turn from the approved build theme.
- Combat: 140 BPM, approximately 2:17, with G minor, consistent deep bass and faster percussion.

Each track has six sections: an eight-bar introduction, sixteen-bar main theme, sixteen-bar contrasting passage, eight-bar breakdown, twenty-four-bar return, and eight-bar coda. See manifest.json for exact section times. The main motif retains quarter-note timing; contrasting passages change its ordering while following the harmony. Short rising/falling accents appear near selected phrase endings and retain the softened attack, reduced brightness and lower level from the latest audition.

The introduction gradually establishes the arrangement through layer entries; the breakdown removes the main motif and reduces drums and gritty chords. The coda returns to the quieter texture of the opening. Native release/effect tails wrap into the opening, with a 12 ms boundary treatment for looping. There is no long fade to silence.

OGG files are listening/game-ready exports; WAV files are stereo 44.1 kHz, 16-bit masters. Approved and installed on 2026-11-12. Runtime OGG files and selected copies in docs/audio/final exactly match these OGG exports. Godot loops all 80 bars from zero; the existing phase-transition timing is preserved.

Reproduce from the repository root: `.venv/Scripts/python.exe python/compose_full_length.py`. Requires the existing portable Surge XT runtime and project Python environment. MIDI composition uses the bundled external MIDI generation skill through the existing score helpers. This generator renders the entire arrangement and does not depend on temporary audition WAV files. Scratch composition data lives under temp/audio/full_length_softened_accents.
