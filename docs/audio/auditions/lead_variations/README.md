# Main melody sound comparisons

The approved B2/C2 layered arrangements and main melody notes stay fixed. Only
the foreground instrument changes. The pulse, answering melody, upper accents,
chords, bass and drums are retained from the existing rendered arrangements.

1. **Soft saw ensemble:** 70% saw / 30% triangle, five detuned voices, a softer
   65 ms attack and 300 ms release. Broader and less pointed.
2. **Rounded pulse:** 10% saw / 50% pulse / 40% triangle, two lightly detuned
   voices, a 30 ms attack and 190 ms release. A more compact electronic color.
3. **Warm mono with grit:** 75% saw / 25% triangle, one voice, a 35 ms attack,
   240 ms release and a stronger quiet parallel distortion layer. More focused.

All are native Surge Modern oscillator patches. The same melody, delay and
reverb are used. Leads are matched by active-note RMS against the approved lead;
one shared phase gain keeps accompaniment levels identical across options.

`compare_*.ogg` clips play the build excerpt, one second of silence, then combat.
Separate `B2_*_preview.ogg` and `C2_*_preview.ogg` files permit independent checks.
The corresponding files without `_preview` contain the full arrangements.

The old lead is recovered from the approved base mix and its retained foundation
by subtraction, then removed from the layered mix. This preserves the exact
rendered accompaniment apart from pre-existing PCM rounding; supporting parts
are not regenerated, and no new arrangement is introduced.

```powershell
.venv/Scripts/python.exe python/audition_layered_leads.py
```

The previous round-one and layered WAVs must be retained for this controlled
comparison. New MIDI/WAV intermediates live in `temp/audio/lead_variations/`.
The original auditions and installed game music remain unchanged.
