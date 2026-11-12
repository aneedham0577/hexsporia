# Audio reset cleanup — 2026-11-12

Removed 1,928 disposable files, reclaiming 514.2 MiB.
Archived 134 generated audition/export files (125.0 MiB)
intact under `docs/audio/archive/2026-11-12/`.

Automatic cleanup review blocked deleting the retained audition and LMMS
folders because they contained tracked files. They were moved intact instead;
only disposable audio caches were deleted. Nothing remains blocked for this
planning/reset pass.

Removed caches include historical MIDI/WAV renders, synth probes, validation
logs, downloaded Mindustry reference audio/transcription data, and the duplicate
302 MB Surge installer archive. No broad `temp/` deletion was performed.

Preserved and hash-verified 152 installed audio, import/manifest and
final-master files. The final README was deliberately updated to point to the
archive; its before/after hashes are recorded separately. The extracted portable
Surge instrument and factory library remain, along with the Python environment
and tracked generation source. Existing game code, tactical UI/sprites and
`temp/godot-user/` were left alone.

The archived exports are excluded from Git as historical generated files;
reproducible source remains tracked. The machine-readable inventory, byte
counts and preserved hashes are in `cleanup_manifest.json`.

No new soundtrack was composed, rendered or installed during this pass.
