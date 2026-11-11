# Combat Strike

A new combat melody at 148 BPM over the approved clean chord palette.
Sixteenth-note bass and hats, offset shakers, kicks, snares and tom fills retain
the rapid pulse. The lead uses short repeated-note attacks, chord-tone accents,
and longer landing notes rather than compressing the previous melody wholesale.
Every melody bar is four beats and follows its corresponding chord change.
The triangle/saw hybrid remains, with slightly less reverb for rhythmic clarity.

Sections: opening hook, answering contour, shifted hook, and final return.
No melody bar repeats immediately. The excluded F-D-A-D figure is absent.
Chords and master remain free of added saturation.

- `combat_strike_preview.ogg`: opening and answering sections.
- `combat_strike_full.ogg` / `.wav`: full arrangement.
- `combat_strike.json`: notes, rhythm, and settings.

Regenerate:

```powershell
.venv/Scripts/python.exe python/compose_combat_strike.py
```

Build, previous mixes and Godot files are preserved. MIDI is written by the
provided external MIDI generator and voiced by the existing original synths.
