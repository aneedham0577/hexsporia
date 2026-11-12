# Intermittent upper harmony

Adds a higher synth counter-melody to the approved decaying-chord build and combat mixes. The original ambience, struck gritty chords, steady quarter-note motif, bass and percussion remain intact at their original levels.

The new line enters after four bars (about 9 seconds in build, 7 seconds in combat), using offbeat entries and answering phrases. It plays during bars 5–8, rests for two bars, returns during bars 11–14, and leaves the final two bars clear. A short effect tail softens each exit.

The upper synth blends triangle and saw waves with gentle vibrato, a little parallel distortion, dotted-eighth delay and reverb. Its phrases follow each version's harmony, including G major in build and G minor in combat.

`build.ogg` and `combat.ogg` are full mixes; `*_upper_alone.ogg` isolate the added line. These are standalone auditions; installed game audio is unchanged.

Reproduce from the repository root with `.venv/Scripts/python.exe python/compose_upper_harmony.py`. This uses the approved PCM mixes in `temp/audio/three_layer_decaying_chords` and the portable Surge XT runtime. If the cache has been removed, first run `python/compose_three_layer_study.py --decaying-chords` with the same Python environment.
