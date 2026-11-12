# Selected SFX palette A

Installed after palette A selection on 2026-11-12. The complete library contains 30 defined sound events / 96 WAV files. Existing wave cues and defeat music remain separate and unchanged.

## Defense coverage

- Turret: dry mechanical/kinetic shot and small bullet hit.
- Artillery: cannon shot and separate heavier bomb explosion.
- Pylon: electronic laser shot; no per-target impact.
- Tesla: electrical zap on firing; no per-target/chain-hit sound stacking.
- Flak: scatter discharge, spike landing and trap-trigger crunch.
- Merge modifiers: subordinate arc, pierce, explosive and corrosive layers.

Additional families include acid/magma/void deaths, optional movement, void arrival, spawn emergence, placement, merge success, recycling, denial, core damage and resource hit/harvest. `defense_destroy` is a reserved asset: normal selling/reset does not falsely emit a destruction sound, and the current game has no separate defense-damage/destruction event to attach it to.

All nine original A audition sounds are retained byte-for-byte as their primary WAV variants. Frequent families have four variants with layer-level gain, rate, timing, duration and selected alternate crunch-source changes; common action/UI events have one deliberately consistent version.

## Optional enemy movement

Pause menu -> Audio -> Enemy movement sounds. Off by default, saved locally in user://audio_settings.cfg. This controls acid/magma motion and void departure/arrival; it does not mute deaths or weapons. Switching off stops movement voices immediately.

Acid/magma emit only after meaningful actual travel, outside emergence/shrink/stun states. Void has dedicated phase sounds rather than borrowing the pylon laser. A shared 0.20-second admission interval and two-voice movement cap bound crowds; per-event caps/cooldowns also apply. Offscreen events remain culled and paused gameplay does not emit movement.

## Mix and runtime policy

`godot/assets/audio/sfx/events.json` centralizes file names, group, gain, priority, cooldown and voice limits. The same generator emits `sound_events.gd`, preloaded by the audio manager so registry data is included as a Godot resource during export. Weapons, Impacts, Enemies, Movement and Actions feed the parent SFX bus; UI remains dry. Parent environmental reverb is reduced to 4% wet. Priority admission can replace lower-priority background voices when the shared pool is full; enemy and movement group caps prevent swarms filling it.

Removed the old blanket -7 dB playback subtraction and repeated -7 dB impact call-site cuts. Modifier levels live in the registry rather than duplicate call-site cuts. Camera zoom attenuation is capped at 6 dB instead of 14 dB. The internal MusicPlayback mix offset is -6 dB beneath the user Music bus; original soundtrack assets and phase-transition timing remain intact. Existing wave cues retain their protected player, fixed pitch and temporary ducking.

## Sources and regeneration

Kenney is source material, not a runtime service, plugin or required synthesizer. Packaged WAV files play normally in Godot; the game never accesses the internet. Sources can be replaced independently of event hooks. The approved A sound character currently uses a small tracked Kenney sample subset, original processing and a synthesized FM electrical layer.

Rebuild with `.venv/Scripts/python.exe python/generate_audio.py` (or `python/compose_sfx_library.py`). `--wave-cues` explicitly regenerates the retained musical cues; otherwise they are protected, as is installed music. Source audio, original CC0 licenses, download provenance and checksums live under `python/assets/audio_sources/kenney/`.

`selected_A_full_preview.ogg` plays turret shot/hit, cannon/explosion, laser, zap, flak shot/landing/trigger, three slime deaths, three optional movement sounds, UI click, placement, merge, recycle, denial, harvest and core hit, one every 1.8 seconds. Movement is included for auditioning despite being disabled in game by default. This preview applies registry gains; runtime also applies caller/zoom adjustments where appropriate.

The manifest describes all exports. Godot checks cover family loading/variants, shot-only energy weapons, movement enable/disable/budget, UI toggle wiring, priority replacement, phase loops, voice caps, wave-cue protection, ducking and defeat. Technical checks do not replace listening during real combat.
