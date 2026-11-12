# Soundtrack lessons and reset

## Accepted palette and arrangement (2026-11-12)

The full-length softened-accent pair is approved and installed. Preserve three readable musical layers: ambient held chords, deep gritty chords with a sharp initial attack followed by decay/release until the next change, and a low rounded-pulse four-note motif at one note per beat. Held bass provides consistency. Short upper-register rising/falling answers work better here than an independent busy counter-melody. Their first bright/loud version was overpowering: the approved revision lowers them 3.5 dB, softens attack to 32 ms, reduces distortion and filters brightness at 3.6 kHz. Let these accents enter selectively and disappear again.

Full-length development comes from section dropouts, a contrasting harmonic passage, motif reorderings, breakdown and return. Keep the main motif out of the intro, breakdown and coda. See [selected pair](final/README.md) for the active pipeline; older standalone-only notes below describe the reset stage rather than an ongoing restriction.


Recorded 2026-11-12. This is the durable record of the listening feedback so old
auditions and intermediate renders do not need to remain in the workspace.

## Current direction

Create an original, cohesive game score with Mindustry as the main reference
and Terraria as a secondary reference. The desired ingredients are cinematic
ambient chords, a steady beat, deep bass and expressive synths, with tasteful
distortion and effects. Build should feel mysterious and expansive. Combat
should have more momentum and its own musical identity within the same world.
Some cues should have recognizable melodies; others should let harmony and
texture carry the music. Do not use self-playing sequence instrument presets.

## What the user actually liked

- The clean chord revision was explicitly approved. Removing stacked saturation,
  opening the voicings, and reducing bass/drum masking improved the direction.
- A triangle/saw hybrid was preferred to hollow, flute-like or brass-like leads.
  This is a useful starting family, not approval of every subsequent patch.
- Long ambient chords with a separate rhythmic layer worked better than making
  the whole accompaniment punch through every note.
- A slower melodic surface over a moving rhythm section was preferred.
- Repeated figures with recognizable relationships worked better than apparently
  random melodies. Changes in register, ending, rhythm and phrase length helped.
- The installed Clear Chords build and Combat Strike pair was approved at that
  point. Preserve it as a fallback; the present request resets future composition.
- The user liked the motion of Surge's Game On 3 while browsing presets. The
  newest instruction explicitly rejects using sequence instruments themselves.
  Preserve the musical lesson—an identifiable pattern that follows harmony—but
  write our own notes and rests.

## What did not work

- Marimba, celesta/bell, acoustic-flute and cheerful fantasy colors missed the
  intended setting. Hollow, piercing, punchy or brass-like synth leads also failed.
- Turning the lead up did not fix an unconvincing melody or an irritating timbre.
- Pads can be loud by meter yet musically unreadable when they overlap bass,
  contain excessive distortion, or disappear into reverb. More gain alone is not
  the answer. Chord roots and changing upper voices must remain perceptible.
- Doubling every lead duration into a faster subdivision compressed pickups into
  very short notes and changed phrase alignment against the chords. That version
  sounded as if notes were missing even though MIDI counts were intact.
- Exact figures repeated too long became tedious. The standing preference is no
  more than two identical adjacent cycles before something meaningful changes.
- The F–D–A–D figure was explicitly excluded because of its Gravity Falls likeness.
- Ten isolated theme sketches did not identify a convincing direction. A limited
  mixer of already-rendered parts did not provide the expected experimentation.
- The newer native Surge lead was still described as annoying. A professional
  synth and factory patch name do not establish that an instrument suits the cue.
- LMMS was explored and rejected as the desired working interface. Keep the
  workflow programmatic; do not build more LMMS projects unless requested.

## Why the process needs to change

Too many iterations changed motif, harmony, lead patch, rhythm and mix at once.
That made listening comparisons weak and produced many disposable artifacts.
RMS matching prevented some level bias, but did not prove melody clarity, good
orchestration, an appropriate patch, or a pleasing mix. Technical validation
checks correctness; it cannot substitute for listening feedback.

For the reset: establish one shared palette and clear harmonic bed, then compare
two deliberate melody approaches while holding the backing and gain constant.
Only expand the selected direction into full-length cues. A chord-only version
must be composed as a complete arrangement, not merely an empty song with its
lead muted.

## What we established about the references

Archived Mindustry Menu and Launch LMMS project files were inspected. Their
instrument tracks used ZynAddSubFX. Menu track labels included SuperSaw 1/4,
Organ and Saw, Bass 1 and Resonance Pad2. Launch labels included additional
supersaws, Rhodes Space1, Choir Pad4/6, Synth Pad1/3, Long SpaceChoir1/2,
Flanged Pad1 and Emptyness1/2. These are evidence of instrument families in those
archived projects, not proof of unmodified presets or of all current OST patches.
The exact Boss1/Boss2 instrument settings were not established.

Mindustry reference audio and fan transcriptions were used previously for
structural ideas. No reference melody should be copied into the new score.
The preset families suggest detuned saws, soft organ/saw blends, resonant pads,
space textures and synth bass. They do not require a General MIDI soundfont.

Terraria is a secondary artistic reference for memorable phrasing, contrasts in
texture and a sense of exploration. We have not verified its original synth
patches or production setup; do not claim otherwise or default to bright chiptune.

Primary synth references:

- https://github.com/LMMS/zynaddsubfx
- https://zynaddsubfx.sourceforge.io/doc_1.html
- https://surge-synthesizer.github.io/manual-xt/

## Technical foundation to retain

- Pedalboard 0.9.26 successfully hosts the portable Surge XT 1.3.4 VST3.
- The wrapper eagerly scans parameter ranges. The scoped construction shim in
  `python/surge_renderer.py` avoids that scan and restores the wrapper immediately.
- Surge MIDI program loading is asynchronous. Warm the instrument and verify its
  returned preset metadata before sending composition notes. Never silently render
  the default patch when the requested patch did not load.
- Keep native preset selection, effect processing and composition separate.
  Record exact patch/version/hash and important parameter edits for repeatability.
- Use the supplied `external/midi-agent-skill` generator for MIDI files. Preserve
  timing, polyphony and rests explicitly, and verify its output before rendering.
- Do not depend on a preset's internal sequencer or a fixed host tempo. Schedule
  rhythmic notes in MIDI; calculate effect delays from the chosen cue tempo.
- Keep chords/master free of added saturation initially. Distort a controlled
  lead or bass layer, and compare it with a clean alternative at matched gain.
- Native Vorbis loops and phase playback already work for the installed pair.
  Current game scripts also have concurrent user edits. Preserve them during
  the audio reset; reassess integration only after new music is selected.

## Cleanup boundary

Archive rejected audition renders and LMMS exports intact. Remove intermediate
MIDI/WAV files, probe logs, downloaded reference audio/transcription caches, and
the duplicate Surge download archive. Preserve installed game music/SFX, selected final masters,
source generators, reference findings in this document, the Python environment,
and the extracted portable Surge runtime/preset library. Keep unrelated game,
UI, sprite and test-profile files untouched.

Cleanup review rejected deleting retained audition/LMMS directories because they
contained tracked files. The safe alternative was to move them intact into a
dated local archive and delete only the disposable caches. See `CLEANUP.md`.
