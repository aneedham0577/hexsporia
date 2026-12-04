# Approved Hexsporia soundtrack

Twenty full songs are installed under their actual titles in
`godot/assets/audio/music/build/` and `godot/assets/audio/music/combat/`.
The runtime manifest records their titles, lengths, tempo and approved audio hashes.
The audio files are byte-for-byte copies of the approved V2 auditions, including
the sustained Build and Combat pad revisions. Combat's melodies, rhythms,
drums, bass, and short chord stabs retain their approved event schedules; its
background pad alone now sustains and ties shared notes across bar lines.

This archive contains a full-song multitrack `.mid` and companion `.json` for
every song, grouped into `build/` and `combat/`. The files use song titles.

The MIDI contains tempo, 4/4 meter, section markers, exact note onsets and gated
durations, polyphonic parts, sustained pads and GM-mapped percussion. JSON retains
all captured events, original Surge instrument roles, gains, pan, releases,
native pad schedules, source notes and effects triggers. Production scripts live
only in `python/audio/music/`; Git preserves their version history.
The `instruments/` directory preserves the native Surge XT 1.3.4 factory presets
used for the instrument roles, with original names and hashes in the manifest.
These presets originate from the official Surge Synth Team portable distribution.
Use the scripts under `python/audio/music/` to run the pipeline.

MIDI uses approximate General MIDI program mappings so it opens in ordinary DAWs.
It does not embed the Surge patches, oscillator behavior, synthesized drum audio,
reverbs, ducking or mastering, so playing the MIDI through a GM synth will have
different timbres. The OGG files are the exact approved production recordings.

Playback randomly selects a song from the active phase, plays it once, and selects
a different random song on completion. It never immediately repeats the previous
song. Phase changes crossfade, then pause the inactive phase player; repeated
requests for the current phase keep its current song running. Menu/pause use Build.

Reinstall and regenerate the archive without re-rendering approved audio:

```powershell
.\.venv\Scripts\python.exe python/audio/music/install_cinematic_soundtrack.py --install
```

The installer validates each audition hash, captures the exact approved composition
schedule without synthesizing replacement audio, validates MIDI note counts and
song lengths, installs the twenty named files, then removes only the eight
superseded legacy music files.

Engine verification:

```powershell
Godot --headless --path godot --script res://tests/test_music_playlist.gd
```

This checks all twenty imports, disabled loops, actual song-end transitions,
random choices without immediate repeats, phase crossfades and inactive players.
