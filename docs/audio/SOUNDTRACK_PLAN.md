# Cohesive soundtrack plan

## Approved and installed: 2026-11-12

The full-length softened-accent pair is selected and installed. Build is 104 BPM / 80 bars / 3:04.615; combat is 140 BPM / 80 bars / 2:17.143. The shared palette is ambient held chords, deep struck/decaying gritty chords, a quarter-note rounded-pulse motif, consistent held bass and occasional softened three-note upper accents. Each track develops through intro, theme, contrast, breakdown, return and coda. `compose_full_length.py` renders the selected pair; `compose_soundtrack.py` renders and installs it. Use `--reuse-rendered` for exact installation of approved exports. See [active soundtrack](final/README.md).

The planning stages below record the exploration that led here; their earlier standalone-only restriction has been superseded by approval to integrate the full-length pair. Existing phase-transition behavior, SFX, wave cues and defeat audio are preserved.


Status: first audition round rendered, 2026-11-12. Six new studies are in
the former `docs/audio/auditions/round1/` folder (removed after final selection); those studies were not installed. Read `LESSONS.md`
before composing. The structure below remains the direction for later refinement.

## Creative brief

An original electronic score for building and defending a strange industrial
world. Mindustry supplies the main direction: atmosphere, restrained synth
color, purposeful repetition and mechanical momentum. Terraria supplies a
secondary sense of exploration and memorable, varied phrasing. Use these as
listening references, not note templates or claims about identical instruments.

The score must work behind gameplay for long sessions. Cinematic depth comes
from harmonic movement, voice leading, register and section development, rather
than constant large crescendos or permanently maximal layers. Build feels
mysterious, spacious and quietly productive. Combat feels urgent and focused,
with controlled energy and moments to breathe.

## One musical world, two phase identities

Begin in a shared D-centered harmonic language. Alternate natural-minor color
with Dorian brightness in separate phrases; avoid placing B and Bb against each
other accidentally. Keep compatible arrival chords so phase changes feel related.
Do not transpose the entire composition to manufacture development.

Two initial harmonic directions to sketch, not automatic final progressions:

- Spacious/minor: Dm → Bb → F → C. Try common tones and inversions before adding
  extensions. This builds on the previously successful clear chord treatment.
- Brighter/modal: Dm → C → G → Dm. The G major chord supplies contrast. A later
  Bb/F passage can darken the return without changing every instrument or motif.

Make chord rhythm purposeful: some two-bar holds, a longer tonic/drone passage,
and selected one-bar changes at an arrival. Use suspensions/add9 colors only where
they remain readable. Rich harmony does not mean adding sevenths to every chord.

Give build and combat related interval shapes or an answering gesture, but distinct
themes and rhythms. Combat should be recognizable without being the build MIDI
played faster. Honor the two-identical-cycle limit and exclude F–D–A–D.

## Shared palette and orchestration

Use actual Surge instruments with our own MIDI. Exclude the Sequences category,
autonomous arpeggiators, preset-generated pitch patterns and patches whose hidden
sequencing overrides our intended notes. Slow non-pitched filter motion is fine.

Keep five intentional roles:

1. **Cinematic chord bed:** warm, open sustained synth voices, low-mid body and
   restrained stereo width. Hold common tones; minimize voice jumps. Give chords
   enough dry signal to hear the progression. Preserve clear attacks at changes
   without retriggering every voice mechanically.
2. **Bass:** a mono low foundation plus controlled harmonics audible on small
   speakers. Mostly roots/fifths; reserve passing notes for transitions. Build
   uses longer pulses, combat uses a more active rhythm. Keep bass distortion
   out of the sub and out of the chord bus.
3. **Foreground synth:** rounded triangle/saw or a softened detuned saw. No
   piercing brass edge, flute-like hollow tone or bell attack. Start in a middle
   register. Tune attack, sustain and release to actual phrase lengths. Try a
   quiet parallel distorted layer only after the clean sound works.
4. **Percussion:** solid low kick, restrained snare/clap, hats/shaker and a small
   tom/metal accent family. Keep a stable pulse. Use density, accent placement
   and fills for energy, with velocity variation rather than every hit at maximum.
5. **Atmosphere/FX:** distant synth texture, short transition swells, filtered
   noise or a quiet rhythmic echo. Effects mark structure and depth; they should
   not become a competing lead or mask chord changes.

Limit simultaneous foreground elements. When the melody plays, upper motion and
FX step back. When it rests, an inner chord voice, bass response or restrained
texture can carry interest. Do not fill every gap simply because space exists.

## Build composition

Sketch near 104 BPM, 4/4; adjust within roughly 96–112 after hearing the groove.
Use a steady light pulse, clear pads and deep bass. Melody is intermittent:
short calls, longer held answers, and several whole bars with no lead.

For melodic option B1, write a concise, singable phrase with a clear arrival,
followed by a contrasting answer. For B2, compose a small rhythmic figure that
selects chord tones as harmony changes; introduce longer-note versions and
rests. B2 may feel sequence-like, but every note is explicitly composed, and the
instrument itself does not generate a sequence. Avoid random notes and endless
four-note looping in both options.

For chord-led option B0, remove the need for a main hook: develop the bass,
inner voices, chord register and gentle texture across sections. Keep a credible
beginning, middle and return. Do not simply turn up the remaining stems after
muting the lead.

After selection, aim for about 2–2.5 minutes before repeating. A possible 64-bar
form is 8 bars of introduction, 16 of first statement, 8 of instrumental space,
16 of a related contrast and 16 of developed return. This is a guide, not a
requirement to fill all 64 bars with material.

## Combat composition

Sketch near 140 BPM, 4/4; adjust within roughly 132–148. Keep chord identity and
synth family consistent with build, with firmer bass rhythm and stronger drums.
Eighth/sixteenth-note hats and secondary pulses can keep speed beneath a more
legible melody. Do not halve every note length or introduce accidental 32nds.

For C1, write a separate accented combat hook, a recognizable rhythm and strong
landing notes. For C2, use a compact chord-following rhythmic figure, then a
broader held-note response. Neither should be uniformly frantic or uniformly
minor. The bass and beat can continue through a sustained melodic passage.

C0 is an intentional chord-led combat cue: rhythmic bass, moving cinematic
harmony, evolving percussion and selected accents carry the energy. It should
feel complete without a solo synth.

After selection, aim for about 1.5–2 minutes of developed music. A possible form
has a short entry, hook, reduced-density passage, contrasting answer and fuller
return. Keep the main combat pulse alive through the reduction.

## Controlled audition process

Do not create ten unrelated full tracks or another restricted part mixer.

First make two 30–40 second foundations: B0 and C0. Confirm the chord clarity,
bass balance and groove before adding a foreground instrument. Audition no more
than two or three sensible lead patches on the same short MIDI phrase, with
matched gain; include sustained notes as well as short notes when evaluating tone.

Then produce a focused set of six 40–60 second studies: B0/B1/B2 and C0/C1/C2.
Within each phase, keep the basic palette, harmonic passage, backing gain and
preview start consistent. B1/B2 and C1/C2 should isolate the composition choice.
If a chord-only arrangement is developed differently, label that difference
explicitly rather than presenting it as a pure lead-mute comparison.

The sequence of decisions is: foundation and groove, instrument tone, melodic
idea, arrangement, then final mix. Do not change several rejected dimensions at
once. Listening feedback, not the choice of library, determines what advances.
Render full-length cues only after the direction is selected. No new Godot
integration is part of this planning pass.

## Mixing principles

- Make chord changes readable in the full mix and at low playback volume.
- Separate the bass/sub register from the pad body. Carve only as much as needed;
  the earlier broad midrange notch weakened the harmony.
- Keep pads mostly clean and reasonably dry. Use reverb sends for depth instead
  of washing out every layer. Tie rhythmic delays to the cue tempo explicitly.
- A lead can be intelligible without being the loudest or brightest element.
  Reduce competing upper-mid material before increasing its gain.
- Add distortion in context, at matched gain, and preserve a clean low end.
  No blanket saturation on the entire chord bed or master as a default.
- Match listening levels across auditions; retain headroom. Do not independently
  normalize alternate stems or every mix in a way that invalidates comparisons.
- Check stereo and mono, quiet passages, and small-speaker bass audibility.
  Chord-only arrangements need to remain interesting without becoming louder.

## Implementation and acceptance gates

Reuse the portable Surge runtime and Pedalboard host, not the rejected musical
material. Store composition, orchestration/patch settings, render logic and
export/install logic separately. Use a clear output directory per audition round.
Keep only the current audition set and selected masters; store intermediate WAV,
MIDI and probes in a single disposable cache. Retain reproducible source and
patch metadata instead of every historical render.

Before delivery, verify MIDI pitch/count/timing, chord/phrase boundaries, rests,
polyphony, native preset identity, finite audio, headroom and clean edits. Confirm
that no self-playing pitch sequence is active. Technical checks must not be
reported as proof of artistic quality.

Before installation, verify full-length development, musical loop boundaries,
intro/outro separation, consistent phase levels and clarity alongside weapon
sounds. Preserve the existing wave cues and defeat behavior unless asked to
rework them. Inspect the current audio manager before integration because its
phase-transition behavior has been edited independently of this soundtrack work.

The creative gate is simple: the user should like the sound of the foundation,
recognize the melodic identity where present, and want to hear the cue repeat.
