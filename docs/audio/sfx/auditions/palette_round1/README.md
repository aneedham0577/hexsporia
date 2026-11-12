# SFX palette: first listening gate

Two treatments of nine representative events. These are standalone auditions; installed music, SFX and gameplay code are unchanged.

- A: dry mechanical/organic material layers with compact envelopes and clean electronic accents.
- B: heavier material attacks, additional low-mid body and restrained parallel grit/early reflections. Alternate crunch/slime layers provide a different articulation, not just a louder copy.

Both use selected Kenney sample layers with original processing and an additional FM electrical layer for the tesla zap. They do not use the old generator's weapon recipes. These are designed game-audio source samples, not a claim that each sound is a field recording of the physical object.

## Listening files

`A_music.ogg` and `B_music.ogg` use the combat soundtrack. `A_build.ogg` and `B_build.ogg` use build music. All four are 26 seconds long, start at the same 24-second position in the respective score, and use music at -6 dB as a proposed mix comparison. This gain is not installed in the game. Events are mixed directly without the existing stacked runtime attenuation.

Each event starts 0.3 seconds into a two-second slot: turret shot (0.3), bullet impact (2.3), cannon shot (4.3), bomb explosion (6.3), pylon laser (8.3), tesla zap (10.3), acid movement (12.3), acid death (14.3), UI click (16.3). Seconds 19-25 combine the same bounded battle sequence for each treatment. The music excerpts contain the approved underlying arrangements.

`A_solo.ogg` and `B_solo.ogg` isolate the same nine-event sequence without music (18 seconds). The individual `A_*.wav` / `B_*.wav` files make each event independently inspectable. A/B early RMS levels are matched per event, and all reels share one master headroom gain. Movement stays subordinate to weapons and alerts.

This is a palette selection, not a final simulated gameplay mix: category/zoom policies and priority handling are still proposed in the SFX rebuild plan. A passing audio validation check is not a listening endorsement. Choose the overall treatment and flag individual exceptions before extending it to all enemy types, flak, construction, resource and alert families.

## Reproduction and provenance

Run `.venv/Scripts/python.exe python/audition_sfx_palette.py`. The tracked source subset and original licenses are under `python/assets/audio_sources/kenney/`. `sources.json` records creator, original pack pages, pinned mirror revision, individual URLs and SHA-256 hashes; the renderer verifies every source hash. No download or temporary audition cache is required to rerender.

Official source pages: https://kenney.nl/assets/impact-sounds, https://kenney.nl/assets/rpg-audio, https://kenney.nl/assets/sci-fi-sounds. The original pack licenses included with the selected files identify them as CC0. Direct download responses returned HTML in this environment, so the selected files were fetched from a pinned public mirror with the corresponding original licenses.
