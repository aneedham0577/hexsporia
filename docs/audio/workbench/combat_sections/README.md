# Combat sections — standalone revision

Godot scripts, installed music and the approved build track are unchanged.
The full listening track is `combat_sections_v2.ogg` (about 1:12); a lossless
WAV version is alongside it. Each section also has a separate Ogg file.

1. **0:00 Intro:** filtered atmosphere, sparse low impacts and a rising transition.
2. **0:07 Theme A:** driving syncopated drums, sixteenth-note sequence, active
   Reese bass and the combat hook.
3. **0:21 Theme B:** a distinct, lower/longer melody over F → Bb → Gm → Asus4 → A;
   half-time drums and much less sequencing give it a different identity.
4. **0:34 Breakdown:** slow D-minor/G-minor/Bb movement and a foreground answering
   voice. No running bass, sequence, snare or hats; a held sub and sparse impacts.
5. **0:48 Return:** theme A and its full groove return after the empty space.
6. **1:02 Outro:** rhythm drops out; a sustained D-minor chord closes the piece.

The original track also had six sections; the issue was insufficient contrast
between its layers and grooves. This version changes harmony, melodic pacing,
drum feel and density across sections rather than relying on small mix changes.
Breakdown loudness is controlled so it remains audible while feeling spacious.

The lead is brought forward about 2.6 dB relative to the original section mix,
with a stronger dry signal and slightly less reverb. A small 250–1050 Hz dip in
the pad and sequencer leaves room for the melody. Its soft triangle timbre and
note phrasing are unchanged.

Run `.venv/Scripts/python.exe python/compose_combat_sections.py` to regenerate.
It uses the bundled MIDI skill and original synthesis, writes only to this
workbench folder and ignored `temp/audio/workbench/combat_sections/`, and checks
that installed music and the Godot audio manager have not changed.
