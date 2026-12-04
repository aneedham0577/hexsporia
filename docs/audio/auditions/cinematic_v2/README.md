# Hexsporia — Cinematic Auditions V2

Ten rewritten Build songs and ten independent Combat songs, around three minutes
each. These are now the installed game soundtrack. V1 remains available for comparison.
Full-song MIDI and composition records are in [the approved archive](../../soundtrack/README.md).

Open **audition.html**. Each song now also has a **Check the melody: piano + harmony**
expander: a short eight-bar study without the drums, effects and orchestration.
Use this to evaluate whether the hook works as a melody before judging its mix.
The player supports phase filtering, section jumps, ratings, and exported notes.

### Build pad revision

Build background pads now use native sustained Surge rendering, with shared tones
tied across bars and chord changes. They no longer retrigger and release every
measure. The opening moves through four slow, two-bar harmonies instead of eight
attacks on a tonic chord. Each Build card includes a **Check the sustained
background chords** solo excerpt. A subsequent Combat revision applies sustained
background rendering there as well, preserving its approved melodies, harmony,
drums, bass, rhythmic stabs, tempo and song form. Both phases retain pad-only previews.

## What changed

The V1 renderer could nudge notes chromatically after composing them, compress
triple-meter phrases, cut phrases before their endings, and mechanically invert
the contrasting material. Those mechanisms have been removed in this new pass.

V2 uses explicitly notated bars with exact durations and rests. Every main theme
is an eight-bar period: two-bar hook, contrasting answer, recognizable hook return,
then a stronger dominant-to-tonic ending. Each B theme develops that song's own
answering material and returns to a written cadence. There is no runtime pitch
snapping or automatic inversion of the melody.

The phrasing references are [Open Music Theory: the period](https://openmusictheory.github.io/period.html)
and [Music Theory for the 21st-Century Classroom: the sentence](https://musictheory.pugetsound.edu/mt21c/SentenceStructure.html).
They inform repetition, continuation, and cadential goals; no example melody is copied.
These are useful composing frameworks, not guarantees of listener preference.

**A Garden of Machines** has been recomposed in **F major, 4/4, 92 BPM**, replacing
the earlier Lydian triple-meter experiment. Its opening piano idea outlines the
tonic, gives an answer, returns recognizably, and resolves at the end of the period.

## Build auditions

| # | Song | BPM |
|---|---|---|
| 01 | The Living Frontier | 96 |
| 02 | Beneath the Biolights | 100 |
| 03 | A Garden of Machines — Rewritten | 92 |
| 04 | Signals Across the Mycelium | 108 |
| 05 | Glass Beneath the Ash | 94 |
| 06 | The Last Quiet Sector | 88 |
| 07 | Orbital Rain | 110 |
| 08 | Roots Remember | 84 |
| 09 | A Light in the Void | 98 |
| 10 | Tomorrow Takes Root | 112 |

## Independent Combat auditions

The numbers are listening-list identifiers, **not pairings with Build tracks**.
These have separately authored hooks, independent tonal centers and distinct
grooves. Five rhythm families span electro drive, broken beat, gallop,
four-on-floor, and drum-and-bass influence.

| # | Song | BPM |
|---|---|---|
| 01 | Breach Protocol | 148 |
| 02 | Sporebreaker | 164 |
| 03 | Core Overdrive | 156 |
| 04 | Neon Counterattack | 144 |
| 05 | Flakstorm | 172 |
| 06 | No Ground Given | 152 |
| 07 | Arc Runner | 160 |
| 08 | Redline Bloom | 146 |
| 09 | Containment Zero | 168 |
| 10 | We Hold the Core | 154 |

Combat production uses short bass releases, clipped chord stabs, much drier lead
and pad reverbs, stronger kick/snare balance, sixteenth-note percussion, and
brief accompaniment ducking. Build retains a wider, gentler background. Both
phases still have openings, contrast, returns, and closing resolutions/fades.

## Files and regeneration

- `build/` and `combat/`: full stereo 44.1 kHz OGG songs and metadata.
- `melody_studies/`: twenty short piano-and-harmony studies.
- `scores/`: exact note timing, rests, harmony, and full-song lead schedules in
  JSON. MIDI files contain pitch/duration material from the bundled score writer;
  the JSON retains the exact authored rests and song placement.
- `manifest.json` and `verification.json`: track catalog and automated checks.

Render from the repository root:

```powershell
.\.venv\Scripts\python.exe python/audio/music/compose_cinematic_v2.py --resume
.\.venv\Scripts\python.exe python/audio/music/validate_cinematic_auditions.py --version v2
```

Use `--index 3 --phase build` to regenerate one song; omit `--resume` when revising
an existing export. `--gallery-only` rebuilds the listening player. This composer
reuses V1's verified Surge XT instrument bank and synthesis/mixing primitives,
but supplies new musical content, form and phase-specific production.

The checks validate actual decoded audio, independent theme signatures, legal
bar lengths, scale membership, written tonic endings, complete phrase placement,
player links and the ZIP. They do not replace listening or prove a melody is good.
