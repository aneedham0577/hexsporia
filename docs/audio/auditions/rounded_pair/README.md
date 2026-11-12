# Selected rounded-pulse pair: expression and darker combat

Both cues use the selected **rounded pulse main lead, one octave below the first
round**. The layered roles remain: main motif, lower pulse, answering line,
occasional upper accents, cinematic chords, bass and percussion.

- **Build:** B2's melody and progression remain. The melodic synths gain audible,
  controlled vibrato and more parallel distortion. The lower lead retains more
  body through a 110 Hz low cut instead of the earlier 220 Hz cut.
- **Combat:** the main motif is more grounded and minor; high, ascending answers
  are replaced by lower or descending responses. The G-major lift becomes G minor
  in the chords, inner pulse, answer and accent so the voices stay compatible.
  F and C provide contrast rather than making the entire cue uniformly dark.
- **Combat bass:** sustained root notes replace the gated eighth-note part.
  The bass envelope has full sustain, a short attack/release, mono output and a
  higher target level (.058 versus .043 pre-phase RMS). The sub is not given
  vibrato; it is kept stable beneath the moving upper instruments.

Main-lead vibrato is 14 cents in build and 18 cents in combat at 5.1 Hz. The
supporting synth parts have 8–16 cents of vibrato. Small time-varying sample
offsets implement continuous pitch modulation without changing the score length
or event positions. Stronger filtered parallel distortion adds harmonics to
melodic parts. The pad and master do not receive blanket saturation.

Full tracks: `build.ogg` and `combat.ogg`. Shorter `*_preview.ogg` excerpts include
multiple sections; lossless mixes, separate melodic stems and MIDI are in
`temp/audio/rounded_pair/`. Exact settings are in `manifest.json`.

```powershell
.venv/Scripts/python.exe python/compose_rounded_pair.py
```

This is a new standalone revision. Previous accepted arrangements and the game's
installed audio are preserved.
