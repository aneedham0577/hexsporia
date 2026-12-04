# Ten trailer music auditions

## Purpose

Write a one-minute reveal trailer cue with its own dramatic story. Sell the pleasure of building a defense, the surprise of merging capabilities, and the pressure of surviving. The picture should establish what the game is in its first few seconds, show a legible before/after merge, then earn a spectacular final montage. Music supplies momentum and editorial landmarks while leaving room for meaningful gameplay sounds.

This is a fresh composition pass. No Build/Combat progression, phase arranger, Aurora melody or previous trailer recording is used. Existing synth instrument recordings and drum synthesis are reused as sound sources. The ten directions deliberately test different emotional pitches rather than five orchestrations of the same song.

## Composing and editing plan

1. State a recognizable musical gesture immediately. Give the opening a complete phrase instead of an isolated note or a long ambient wait.
2. Establish a memorable theme with rhythmic identity, an answering phrase and a final cadence. Use harmonic support for long notes; reserve dissonance for tension.
3. Introduce momentum under BUILD / COLLECT. Change texture around the MERGE demonstration so the mechanic has an audible reveal.
4. Escalate through bass, register, subdivisions, percussion and orchestration. Use a contrasting section to make the final return feel larger. Keep an active musical gesture in that contrast.
5. Deliver a complete final melodic statement over the fastest action montage. Land the logo on a separately composed chord/impact, followed by a resolved tail for the call to action.
6. Use sustained, voice-led harmony beneath the rhythmic material. Tie common notes across bar lines; do not interrupt the ambient bed every measure.
7. Keep brass out. Retain electronic/organic character through synths, guitar-like plucks, electric piano, strings, choir-like pads and designed low percussion. Maintain dry percussion and moderate reverb on melodic layers.

## Audition directions

| Cue | Tempo | Musical identity | Contrast and payoff |
| --- | --- | --- | --- |
| Chain Reaction | 144 BPM | Syncopated industrial breakbeat, clipped plucked theme, offbeat bass | Riff/percussion pivot; octave-lift final hook |
| A World Worth Defending | 108 BPM | Lyrical electric-piano theme, warmer harmony and spacious drums | Answering pluck passage; string-doubled theme and major-tonic title chord |
| Overgrowth | 120 BPM | Low rounded lead, ominous chromatic harmony, half-time impacts | Intimate melodic contrast; heavier sustained final statement |
| Critical Mass | 150 BPM | Electronic rock pulse, bass riff and assertive lead | Stripped bass/tom riff; dense final rhythmic drive |
| Against All Odds | 132 BPM | Broad rising anthem, choir-like bed and rolling toms | Piano recollection; octave theme and hopeful final chord |
| Zero Hour | 156 BPM | Fast plucked theme, galloping triplets, offbeat bass | Bass/tom riff pivot; rapid octave melody return |
| Neon Uprising | 128 BPM | Syncopated rounded synth hook, dance pulse and offbeat open hats | Piano breakdown; full four-on-the-floor drop |
| Last Stand | 112 BPM | Weighty low melody, deliberate half-time stomps and snare rolls | Intimate piano answer; heavy final defense march |
| Spark to Supernova | 136 BPM | Lyrical electric piano, plucked responses and rolling toms | Discovery motif grows into a string-doubled finale |
| Beyond the Breach | 140 BPM | Long rising synth phrases and broad choir-like support | Piano recollection; triumphant octave return |

Each cue lasts exactly 60 seconds. Section timings differ with its musical phrases; the player and MIDI markers list the actual edit points. The logo hit falls between 53 and 56 seconds. Treat the existing storyboard as a shot plan and move cuts to fit the selected recording rather than forcing every song onto identical timestamps.

## Melody-forward mix revision

The first five compositions are retained and remixed; five new compositions bring the comparison to ten. Lead note gains rise by 1.8 (about 5.1 dB), pad normalization drops from .085 to .034 RMS (about 8 dB), supporting ostinatos drop to .72 gain, and lead reverb is drier. A gently smoothed envelope reduces pad level by up to 28% during written melody without cutting sustained notes. A per-cue harmony-bus trim guarantees at least 6 dB of melodic-bus RMS prominence over the combined harmony bus across active melody windows, before master processing. This measurement is a useful balance check, not a substitute for listening or a claim about moment-to-moment perceived loudness.

## Deliverables and checks

Open index.html to compare the ten cues. Each includes a stereo 48 kHz / 24-bit WAV for editing, OGG preview, multitrack MIDI and composition JSON. MIDI approximates the rendered synth timbres. The JSON retains event timing, synth patch identities, continuous pad schedule and production information.

Check exact durations, finite samples, clipping headroom, complete MIDI output, section timing and peak/final audio statistics. Gameplay audio and main-menu behavior stay unchanged. These checks establish technical integrity; the auditions still need listening and comparison against real footage.

Source: python/audio/music/compose_trailer_auditions.py.

## Reference

[Universal Production Music — Trailer and Teaser Production Music](https://www.universalproductionmusic.com/en-us/discover/collections/trailers) describes establishing curiosity within seconds, building anticipation, and using dramatic pivots to follow the picture's emotional arc. Those principles inform the structure here; none of its music is sampled or copied.
