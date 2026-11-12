# Main lead: one octave lower

The same three lead sounds and B2/C2 arrangements as `lead_variations/`, with
only the main melody shifted down exactly 12 semitones. Rhythms, velocities,
supporting musical parts, synth settings and effect settings are unchanged.
Active lead RMS is matched using the same comparison method as before.

Each `compare_*.ogg` plays build, a one-second pause, then combat. Separate full
and preview files are also included. The original register versions are retained.

```powershell
.venv/Scripts/python.exe python/audition_layered_leads.py --octave-down
```

Game audio is unchanged. MIDI/WAV intermediates are confined to
`temp/audio/lead_variations_octave_down/`.
