# Hexsporia audio

## Approved music

`music/` contains six approved lossless WAV masters for export and future mixing.
Compressed OGG files live only in the game's assets. Build tracks are 80 bars at
104 BPM (184.62 seconds); combat tracks are 80 bars at 140 BPM (137.14 seconds).
Each variation has its own ambient sound, repeating motif, and accent phrases.
Combat includes prominent kick/snare, claps, hats, shakers, and tom fills.

The game loads `godot/assets/audio/music/bgm_build_1.ogg` through
`bgm_build_3.ogg` and `bgm_combat_1.ogg` through `bgm_combat_3.ogg`.
Defeat audio remains separate. `music/manifest.json` records approved master
hashes and runtime names; the runtime folder also contains an install manifest.

## Generate and install

From the repository root:

```powershell
# Render fresh auditions; does not install them:
.venv/Scripts/python.exe python/compose_soundtrack.py --audition-variants 3
# Export six runtime OGG tracks from the approved WAV masters:
.venv/Scripts/python.exe python/compose_soundtrack.py --install
# Rebuild sound effects separately:
.venv/Scripts/python.exe python/generate_audio.py
```

`compose_soundtrack.py` is the entry point, `install_soundtrack.py` validates
and installs, `compose_full_length.py` composes/renders, and `music_support.py`
holds shared MIDI and instrument helpers. `surge_renderer.py` hosts Surge XT;
`audio_palette.py` provides audio utilities. The bundled MIDI generator in
`external/midi-agent-skill` and the local Surge XT installation are required
for composing, but not for installing approved masters. Scratch renders and
MIDI are under ignored `temp/audio/`.

## Sound effects and composition notes

See [selected sound effects](sfx/README.md), [sound-effect design notes](SFX_REBUILD_PLAN.md),
and [listening lessons](LESSONS.md). Sample sources and their licenses remain
in their existing locations. Runtime sound effects are under
`godot/assets/audio/sfx/`.

Superseded music auditions, duplicate old exports, archive placeholders, and
obsolete soundtrack/cleanup reports were removed with approval.
The six approved WAV masters and current SFX documentation are retained.
