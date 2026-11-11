# Clear chord comparison

Same melody, timing, and longer-note sections as the evolving cinematic study.
The chord layer uses clean mid-register triads, open stereo voicings, and quiet
reflections. Pad distortion and master saturation are removed; bass and drums
are quieter to leave room for the harmony. The previous mix is preserved.

- `clear_chords_preview.ogg`: first 28 seconds, including the longer-note section.
- `clear_chords_full.ogg` / `.wav`: complete 52-second arrangement.
- `clean_chord_layer.ogg`: opening chord layer alone.
- `clear_chords.json`: rendering settings.

Regenerate from the repository root:

```powershell
.venv/Scripts/python.exe python/compose_clear_chords.py
```

Godot audio and scripts are unchanged. MIDI is generated through the provided
external MIDI skill; the sounds are original synthesized oscillators.
