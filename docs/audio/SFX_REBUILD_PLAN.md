# SFX rebuild plan

Status: palette A selected and expanded on 2026-11-12. The selected library covers all five defenses, modifiers, enemy deaths, optional movement and action/UI/resource feedback. Runtime category mixing, priority handling, reduced stacked attenuation and a default-off persistent movement toggle are installed. Music assets, phase transitions and existing wave/defeat cues are preserved. See [selected SFX](sfx/README.md); the design and original findings below document the rebuild rationale.

## What exists and why it falls short

`python/generate_audio.py` creates 44.1 kHz, 16-bit WAV files using NumPy/SciPy and the helpers in `audio_palette.py`. Effects combine filtered random noise, sine/harmonic pitch sweeps, exponential envelopes and occasional frequency modulation. Random seeds make exports repeatable. No recordings, soundfonts, or Surge XT patches are used for the current SFX. Four versions of each weapon family mostly vary pitch and random noise, rather than articulation or material.

This is useful for prototypes and electronic accents, but shared primitives make weapons, clicks and organic effects too similar. Low-pass filtering and restrained levels also removed useful identifying transients. A passing loading/clipping test does not establish convincing sound or audibility.

There is excessive attenuation in multiple places:

- Exported onset RMS targets are low: e.g. turret 0.065, bullet hit 0.045.
- `AudioManager.play_sfx()` subtracts 7 dB from ordinary sounds, including UI.
- Projectile impacts usually request another -7 dB; modifier layers request -9/-10 dB.
- Camera zoom can subtract another 14 dB. Offscreen world events are discarded.
- World effects share a reverb bus; lower-priority events can occupy the shared 24-player pool because there is no priority-based voice stealing.
- Music starts with its bus at 0 dB; temporary ducking is currently reserved for wave cues.

For illustration, a 0.045 onset RMS is approximately -27 dBFS before playback. Two stacked -7 dB gains make it approximately -41 dBFS at close zoom and -55 dBFS at maximum zoom attenuation. These are arithmetic onset-level estimates, not perceptual loudness measurements or proof of the final in-game balance.

Acid/magma movement has no regular audio hook. Void teleport departure reuses `pylon_beam` at +3 dB. Enemy death families are very similar synthesized pops. Resource harvesting reuses the acid death sound. Some build/merge and damage events share unrelated feedback sounds.

## Overall direction

Industrial, tactile science fiction with organic slime contrast. Restrained means controlled overlap, duration and spectral balance, not uniformly inaudible assets. Give each important event a distinct attack and recognizable body; reserve low-frequency weight for cannon/explosion/core damage. Avoid piercing pings, comedy squelches and a wall of per-unit footsteps.

Use a hybrid palette: recordings/sample layers for physical mechanisms, cannon blasts, debris, tactile clicks and wet organic motion; synth layers for lasers, electricity, void transitions and alert identity. Process and combine these into original game cues, with source/license records for any external recordings. Select and verify those sources during production. The existing synth/Python processing setup can handle layering, envelopes, filters and exports; do not solve every sound with the same `tone()`/`noise()` recipe. No need to change the music synthesizer or install another DAW to begin.

## Event inventory and intended identities

### Defenses and projectile delivery

- Turret shot: tight mechanical clack with a short kinetic crack/body. Bullet impact: smaller dull material tick; occasional subtle ricochet variation, never a loud ring for every hit.
- Artillery shot: recognizable cannon pressure blast, low body and brief breech/recoil detail. Shell impact: separate bomb detonation with attack, bass body and restrained debris tail. Keep impact/shot identities distinct; no flight whistle for every shell.
- Pylon: focused electronic laser impulse, a little grit and a short energy tail. Retain shot-only behavior, without per-target impact sounds.
- Tesla: electrical snap followed by a brief irregular buzz/crackle. Retain one zap per firing event, without one additional sound per chain target.
- Flak: compact scatter/mechanical discharge. Distinguish pellet contact, quiet ground-spike landing and trap trigger crunch. Batch clustered pellet/landing events rather than sounding every fragment.
- Modifiers: arc, corrosive, explosive and pierce colors remain subordinate; use a restrained timbral layer or alternate shot variant, not a second full-volume weapon. Weight changes by merge/upgrade tier without multiplying voices per donor.
- Defensive construction: separate placement thump, merge/upgrade assembly/energy lock, recycle release and destruction crunch. Do not use core damage as a generic defense-destruction cue.

### Enemies

- Acid: soft wet adhesion/release movement, with a short liquid rupture on death.
- Magma: heavier viscous shuffle and quiet grit; death combines a low rupture with brief ember/crust breakup, distinct from artillery.
- Void: dedicated short inhale/phase departure and subdued arrival; death is a compressed spectral collapse. Stop borrowing the weapon laser sound.
- Spawn/emergence: brief organic emergence cues, throttled by spawn groups, not every spawned unit at once.
- Damage/status: reserve quiet reaction accents for meaningful conditions or selected nearby enemies; do not add another sound on top of every projectile hit. Shock, corrosive and slow effects should not each loop on every unit.
- Larger/elite units, if present: weight/texture variants in the same families; a distinct warning only when the event warrants one.

Movement scheduling must be tied to actual movement/stride or teleport events, not per-frame callbacks or a global synchronized loop. Stopped, shocked, emerging and dead units do not emit ordinary movement. Use camera relevance and nearest few representatives, with a starting budget of 2-3 simultaneous movement voices and roughly 4-6 audible movement events per second across the scene. Tune those numbers by listening. Scale simulation speed through event throttling, not indiscriminately speeding up/pitching up sounds.

### UI, economy and game state

- Common button activation: crisp, low-mid tactile click with a short body. Menus/selection can use lighter versions of the same material.
- Confirm/placement/upgrade/recycle: distinct restrained confirmation shapes. Invalid action: muted double knock, with an actual denied-action hook.
- Menu open/close and pause/resume: subtle complementary cues; prevent an action cue and generic button click doubling up.
- Slider drag: silent by default or rate-limited detents only where useful. No sound on every hover, animation frame or value update. Debug-only controls need no new gameplay alerts.
- Resource/spore hit and harvest completion: separate organic break/collection identity from enemy death. Group small repeated payouts into one feedback event; expiration can remain silent unless actionable.
- Core hit: clear protected warning thud/pulse, distinct from defense destruction; escalating danger only if the game state supports it.
- Wave start, major wave and wave clear: short related sci-fi signals that remain recognizable beside the score, without becoming miniature competing songs. Preserve protected cue playback and brief music ducking.
- Defeat: cohesive short end-state cue, free of wave-clear overlap. Revisit its balance after the main palette is accepted.

Not every visual effect needs another sound. Map every actual gameplay event, explicitly marking intentionally silent cases.

## Runtime mix redesign

1. Centralize per-event gain, category, priority, cooldown, voice budget and spatial policy in one sound-event registry. Remove arbitrary attenuation split across file exports, call sites and a global -7 dB constant. Keep user volume controls separate from mix calibration.
2. Separate UI, weapons, impacts, enemies and important alerts into child buses/categories. Make transients predominantly dry; use a subtle optional environmental reverb send rather than putting every effect through the same wash.
3. Audition a slightly lower music playback level first (try -3 and -6 dB as comparison presets). Keep approved music files unchanged. Avoid increasing all SFX gains until the shared headroom and dense-battle behavior are measured.
4. Use priority-based admission/voice stealing: critical alerts and important UI first, distinctive shots next, selected impacts/deaths below them, movement/texture last. Preserve per-family caps and no-immediate-repeat selection, but give each family a sensible cooldown instead of relying solely on one 40 ms rule.
5. Reduce the camera-zoom attenuation range and audition it at normal tactical zoom. Keep routine offscreen effects silent. Critical core/wave alerts need their own non-spatial policy; ordinary enemy motion must not bypass spatial rules.
6. If music still masks important effects, add gentle category-specific spectral space or short bounded ducking for significant events. Never duck on every bullet or chain hit; avoid continuous pumping during sustained combat.
7. Produce genuinely different variants: several transients/material details/envelopes per family, not just four pitches. Starting counts: 4-6 frequent shot variants, 3-4 impact/death variants, 4-6 organic movement variants, and 1-3 controlled UI/alert variants as appropriate. Final count follows audible benefit.

## Production sequence and review gates

### 1. Calibrate and choose the palette

Capture a repeatable sparse skirmish and dense battle at close, normal and far zoom, including the real build/combat music. Inventory every emitter and each gain stage. Create candidate sounds in a separate audition folder, preserving installed audio for comparison.

Start with one representative of each material: turret shot/hit, cannon/explosion, laser, tesla zap, acid movement/death and UI click. Offer two coherent treatments on the same representative events, level matched. Play each both solo and against the actual score. Select the sound character before producing the full library.

### 2. Expand the approved families

Produce all weapon/impact variants, then enemy movement/deaths/spawn/void events, then construction, UI, economy and game-state cues. Record source provenance, generation/processing settings and the explicit event inventory. Do not add more layering to a rejected base sound.

### 3. Integrate event behavior and mixing

Implement the registry/bus hierarchy, semantic event hooks, movement/cluster scheduling and priority handling. Keep the existing weapon delivery logic and phase-transition behavior intact. Install only selected assets. Confirm one laser/zap per shot, bounded flak/death bursts, real denied-action feedback and no sound from paused/stopped enemies.

### 4. Validate in context

Technical checks: every mapped event loads, variants differ and avoid immediate repeats, no missing hooks, clean sample boundaries, no clipping, sensible headroom, no obsolete exports recreated, and correct cleanup when units die/despawn or the scene resets.

Listening checks: at default game volume the player can identify each weapon and hear its meaningful feedback over the score at normal zoom; cannon shot and bomb explosion are distinct; slime movement/death is recognizable without dominating; UI is satisfying without ringing. Compare sparse/dense battles, build phase, headphones/speakers and quiet playback. Confirm nearby enemies remain readable while distant swarms do not fill the mix. Wave/core alerts survive the dense mix and the music does not audibly pump under every shot.

Do not declare success from audio-file validation or headless tests alone. User listening feedback is the final gate. Revise character or balance before broad asset generation or installation.

## Intended implementation files

- `python/generate_audio.py` and `audio_palette.py`: replace monolithic prototype recipes with reusable layered sound definitions and measured exports.
- New SFX source/provenance manifest and event registry: processing settings, category, variation and mix policy.
- `godot/assets/scripts/audio_manager.gd` and `godot/default_bus_layout.tres`: category mixing, priority and spatial budgets.
- `enemy.gd`, `combat_system.gd`, `projectile_payload.gd`, `main.gd`, `hud.gd`, `build_controller.gd` and resource-harvest hooks: semantic emitters and throttling.
- Audio/gameplay tests and the SFX audition documentation: technical coverage and repeatable listening scenarios.

Do not revive retired laser/tesla target-impact sounds or obsolete sprite/audio exports. Retain the current soundtrack masters and their generation pipeline.
