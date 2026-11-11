# Iron Signal — repeating-motif study

Standalone soundtrack work only. Godot scripts, installed audio and the approved
build track are unchanged.

The previous melodies changed contour and rhythm frequently. This version uses
one original two-bar cell: D–D–F–A–F–D, with a fixed rhythm. Every statement keeps
that rhythm and interval pattern, transposing the entire cell together with its
minor chord bed. The main sequence moves through D minor, C minor, Bb minor and
back to D minor. The lifted section moves through F minor, Eb minor, C minor and
D minor. A half-time bridge stretches the same phrase, then the main form returns.

The triangle-hybrid melody has a small distorted saw layer for definition and a
stronger dry signal. Its average stem level is explicitly above the complete
backing. Pads and Reese bass have more parallel distortion, with a midrange dip
in the pad and a quieter sequencer to leave space for the theme.

Files:

- `motif_solo.ogg`: the two-bar musical idea alone.
- `iron_signal_theme.ogg`: main and lifted statements, directly at the melody.
- `iron_signal_full.ogg`: complete approximately 1:07 study, with a WAV companion.
- `iron_signal.json`: rhythm, transposition and level information.

Sections: intro (0:00), main statement (0:07), lifted statement (0:21), half-time
bridge (0:35), main return (0:42), outro (0:56).

## Reference inspection

Official v146 recordings were obtained from
[Mindustry's music assets](https://github.com/Anuken/Mindustry/tree/v146/core/assets/music).
The older LMMS archive used for Menu/Launch does not contain Boss1/Boss2. The
additional note-level references were fan transcriptions:
[Boss1](https://onlinesequencer.net/2247094) and
[Boss2](https://onlinesequencer.net/2073901). These are not original composer
projects and may differ from the recordings.

Inspection found repeated blocks in both transcriptions and transposed repeated
blocks in Boss2. This informed the use of consistent motifs and planned pitch
shifts rather than freely changing the melody every bar. No reference notes,
audio or presets were copied; Iron Signal's phrase and sounds are original.

Rebuild with `.venv/Scripts/python.exe python/compose_motif_study.py`.
All MIDI writing uses the bundled skill. Source scores and downloaded references
remain in ignored `temp/audio/` folders. The script verifies that Godot files are
not changed.
