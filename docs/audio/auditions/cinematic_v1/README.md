# Hexsporia: Cinematic Auditions, Volume 1

Twenty original instrumental songs: ten Build auditions and ten Combat auditions,
approximately three minutes apiece. This collection is for selection and does not
replace the installed soundtrack.

Open **audition.html** in a browser. Filter by phase, jump to the named sections,
and save ratings and comments. Ratings are stored locally by your browser; use
**Export listening notes** to save a portable JSON copy. Only one song plays at
a time. The OGG files also work in ordinary audio players.

## The ten musical worlds

| # | Build | Combat | Musical direction | Build / Combat BPM |
|---|---|---|---|---|
| 01 | The Living Frontier | Hold the Living Line | Hopeful Dorian theme, warm synth horns, answering guitar | 94 / 128 |
| 02 | Beneath the Biolights | Bioluminescent Breakout | Glass melody, submerged space pads, elastic breakbeat | 100 / 136 |
| 03 | A Garden of Machines | The Clockwork Canopy | Lydian electric keys, triple meter, rolling toms | 84 / 114 |
| 04 | Signals Across the Mycelium | No Signal Lost | Delayed guitar calls, synth strings, syncopation | 106 / 142 |
| 05 | Glass Beneath the Ash | The Crystal Offensive | Crystal plucks, synthetic choir, lilting triple meter | 92 / 124 |
| 06 | The Last Quiet Sector | Sector Under Siege | Intimate keys, minor-key siege theme, half-time groove | 88 / 120 |
| 07 | Orbital Rain | Storm Over the Hexfield | Rounded lead, orbital textures, broken-beat propulsion | 110 / 148 |
| 08 | Roots Remember | Ancient Systems Awake | Synthetic choir and horns, ceremonial triple-meter march | 78 / 108 |
| 09 | A Light in the Void | Against the Null Tide | Harmonic minor, hollow lead, tense ascent and final resolution | 96 / 132 |
| 10 | Tomorrow Takes Root | Until the Core Goes Dark | Defiant Dorian anthem, wide strings and brass, final melodic lift | 112 / 152 |

## Composing approach

- Longer melodic statements with answering phrases and rests, rather than the
  existing score's uninterrupted quarter-note four-note cells.
- Separate A, B and development material. The main theme returns after a sparse
  middle passage and receives a lower-octave string doubling in the final ascent.
- Two-bar harmonies with open voicings and smooth inversion changes. Root/fifth
  bass movement, register separation and consonance checks keep the synth layers
  from becoming unnecessarily abrasive.
- Build and Combat are related compositions within each world, with different
  rhythmic readings, bass writing, drum density, orchestral weight and pacing.
- Each song has an opening, A theme, B answer, development, stillness, return,
  final ascent and tonic coda. Section lengths adapt to tempo and meter.
- These are complete nonlooping songs. Their codas resolve and fade, with room
  for reverb tails. The files carry no embedded loop instruction.

## Mindustry reference study

Reference recordings were retrieved from the developer's
[v146 music assets](https://github.com/Anuken/Mindustry/tree/v146/core/assets/music):
**game1**, **game4**, **game8**, **boss1** and **boss2**. Their measured durations
are approximately 1:34, 3:12, 2:46, 3:12 and 3:03 respectively. The temporary
analysis records four-second energy envelopes and spectral measurements, alongside
the current Hexsporia tracks. This was a structural and signal-analysis reference
study, not a transcription or a claim of an attended listening session.

The compositional brief takes spacious electronic texture, contrasting calm and
battle intensity, gradual layering, and a strong low-register foundation as its
reference goals. The new note sequences, patches and drum synthesis are original
arrangements. **No Mindustry recording or melody was sampled or transcribed.**

## Production and verification

- Stereo 44.1 kHz OGG/Vorbis listening exports.
- Genuine Surge XT 1.3.4 factory patches, locally multisampled; synthesized
  percussion, room reverbs and a restrained dotted-eighth melody echo.
- Twelve source patches span pads, synth strings, synth choir, electric keys,
  plucks, synth horns, leads and bass. These are electronic instruments rather
  than recordings of a live orchestra.
- The renderer decodes every delivered OGG and checks duration, finite samples,
  peak headroom, and a quiet ending. Per-song JSON includes the measured values,
  section timestamps and file hashes. The manifest lists the native preset hashes.
- These exports have automated technical checks. Musical preference and listening
  fatigue still need evaluation in the audition player and during gameplay.

The original composer is `python/audio/music/compose_cinematic_auditions.py`.
The `themes/` directory contains editable MIDI **theme phrases**, written through
the project's existing MIDI helper, rather than complete multitrack song sessions.

From the repository root:

```powershell
.\.venv\Scripts\python.exe python/audio/music/compose_cinematic_auditions.py --resume
```

Dependencies are in `python/requirements.txt` and `python/requirements-surge.txt`.
The instrument installer downloads the pinned, hash-verified official portable
Surge XT release if absent. The renderer uses ignored `temp/audio/cinematic_v1/`
for its reusable multisample bank. Exact rerenders require that same bank because
some native patches have free-running/randomized oscillator behavior.

To regenerate only one audition, use `--index 4 --phase combat`. Omit `--resume`
to replace existing exports. Use `--gallery-only` to rebuild the player/manifest
without rendering audio.
