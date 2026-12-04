# Hexsporia Audio Reference

Complete catalog of all music tracks and sound effects used in Hexsporia, their in-game triggers, and sound design descriptions.

## New cinematic soundtrack auditions

**Latest:** [V2 listening player](audio/auditions/cinematic_v2/audition.html) —
rewritten melodies, an F-major replacement for the Lydian track, ten independent
Combat songs, and separate piano/harmony melody studies. See the
[V2 guide](audio/auditions/cinematic_v2/README.md) for the revised composing approach.

The [Cinematic Auditions player](audio/auditions/cinematic_v1/audition.html) contains
ten full Build songs and ten full Combat songs, approximately three minutes each.
Each has contrasting sections and a closing coda/fade rather than a loop.
See the [audition guide](audio/auditions/cinematic_v1/README.md) for the track list,
Mindustry reference study, listening notes, and regeneration instructions.
The twenty V2 tracks, including the sustained Build pad revision, are now installed.
Full-song MIDI files and detailed composition records are preserved in
[the approved soundtrack archive](audio/soundtrack/README.md).

---

## Music Tracks (`godot/assets/audio/music/`)

| File | Phase / Context | Description |
| :--- | :--- | :--- |
| `build/<Song Title>.ogg` | Build / Main Menu / Pause | Ten cinematic songs with sustained background chords and authored melodies. |
| `combat/<Song Title>.ogg` | Wave Combat | Ten independent, upbeat songs with tighter bass and punchier drums (+3 dB). |

Songs are named by title, with all twenty listed in `soundtrack_manifest.json`.
Each song plays once, then the active phase chooses a different random song.
Native looping is disabled. Crossfades pause inactive playlists after the transition.
Both phase background pads sustain across measures; Combat retains its approved
short rhythmic stabs, melodies, drum patterns and bass articulation.
See [the soundtrack archive](audio/soundtrack/README.md) for MIDI details,
installation and the engine playback regression test.

---

## Sound Effects (`godot/assets/audio/sfx/`)

The approved gameplay palette is **warm**: rounded synth bodies, short filtered-noise attacks, and fast decays. UI, building, wave, and defeat cues retain their existing designs. Keys below correspond to `<key>.wav` unless otherwise noted.

### UI & Board Navigation

| Key | Trigger | Description |
| :--- | :--- | :--- |
| `tile_hover` | Hovering a new hex on the board | Ultra-brief, soft muted tick/blip. |
| `tile_select` | Clicking/selecting a hex on the board | Crisp low-mid resonant click. |
| `ui_nav` | Moving focus between UI buttons (Tab/D-pad) | Light, airy high tick. |
| `ui_select` | Pressing standard UI buttons or tabs | Clean mid-tone tactile click. |
| `ui_confirm` | Confirming defense placement or merge | Confident two-tone upward chime. |
| `ui_back` | Closing menus or inspector (`X` / `Esc`) | Soft downward two-note tone. |
| `error_deny` | Invalid action or insufficient biomass | Low buzz/thud denial cue. |

### Building & Economy
| Key | Trigger | Description |
| :--- | :--- | :--- |
| `defense_place` | Placing a new defense | Low, filtered square-wave two-note rise (180 to 270 Hz). |
| `defense_merge` | Merging a donor into a defense | Warm two-note rise (293.66 to 440 Hz), longer than placement. |
| `defense_max_tier` | Completing a Tier 3 defense | Fuller three-note ascending warm FM cue; replaces the normal merge cue. |
| `defense_sell` | Recycling a defense | Soft descending two-note cue (440 to 293.66 Hz). |
| `resource_harvest` | Harvesting a biomass deposit | Soft ascending FM plucks (330, 495, 660 Hz), with a subtle initial tick. |

### Combat & Waves
| Key | Trigger | Description |
| :--- | :--- | :--- |
| `wave_start` | Starting a wave | Detuned sawtooth chordal swell. |
| `wave_clear` | Clearing all enemies in a wave | Tense, resolute minor-relief detuned saw chord. |
| `defeat` | Game Over | Dramatic descending minor detuned-saw stinger. |
| `core_warning` | Core drops to 25% health or below while still alive | Low two-tone warning, once per wave; no looping alarm. |
| `board_expand` | Board gains tiles after clearing a wave | Soft organic rustle and rising electronic reveal, delayed 0.65 s after clear and suppressed outside build. |
| `core_hit` | Enemy reaches the core | Rounded low impact with descending tones, a hollow FM layer, and a short noise attack. |
| `turret_fire` | Turret firing | Compact, rounded kinetic pop; descending 310-to-115 Hz body with a brief filtered-noise snap. |
| `artillery_fire` | Artillery firing | Warm low cannon thump with a fast noise attack and a descending 180-to-48 Hz body. |
| `artillery_hit` | Artillery shell explosion | Deep descending impact, decaying noise, and three small delayed debris bursts; no sustained noise plateau. |
| `pylon_fire` | Pylon firing | Short rounded FM bolt with a falling pitch and a light high-frequency attack; no sustained hum. |
| `tesla_fire` | Tesla firing | Three closely spaced FM/noise snaps over a small low-frequency body. |
| `tesla_chain` | Tesla lightning chain hop | Higher, shorter electrical snaps with a lighter body than the initial Tesla shot. |
| `flak_fire` | Flak firing | Warm low burst with filtered-noise grit and two delayed metallic ticks. |
| `enemy_pop` | Enemy defeated | Acid-style bubbling fallback; material variants are listed below. |


### Slime Death Materials

| Key | Material / Character |
| :--- | :--- |
| `enemy_pop_acid` | Bubbling descending FM pop with a short fizz. |
| `enemy_pop_magma` | Low, heavy pop with a bass rumble and gritty noise. |
| `enemy_pop_void` | Hollow, falling FM tone. |
| `enemy_pop_crystal` | Two inharmonic ringing partials with a brief brittle noise attack. |
| `enemy_pop_spore` | Dusty filtered-noise puff and a small descending resonant pop; legacy asset key retained. |

### Additional Interaction & Combat Layers

| Key | Trigger | Description / Limits |
| :--- | :--- | :--- |
| `bullet_hit` | Kinetic projectile hits an enemy | Small rounded impact with a short noise tick; quieter than firing. |
| `resource_hit` | Direct projectile hits a biomass deposit | Soft hollow knock; shared 160 ms cooldown. |
| `flak_land` | Flak spike lands on the path | Tiny metallic tick; shared 120 ms cooldown. |
| `flak_trigger` | Landed spike hits an enemy | Short warm crunch; shared 100 ms cooldown. |
| `tesla_chain` | A lightning chain finds a target | One higher secondary snap per resolution, rather than one sound per hop; shared 100 ms cooldown. |
| `mod_arc` | Upgraded non-Tesla defense fires with chain capability | Quiet electrical layer. |
| `mod_pierce` | Upgraded non-Pylon defense fires with piercing capability | Quiet falling metallic zip. |
| `mod_explosive` | Upgraded non-Artillery defense fires with area damage | Quiet low thump. |
| `mod_corrosive` | Upgraded defense fires with poison capability | Quiet bubbling fizz. |
| `void_arrive` | Void Slime completes a warp | Brief hollow FM arrival; shared 300 ms cooldown. |
| `fission_split` | Level 2+ Fission Slime dies and splits | Double bubble/pop replaces its ordinary death cue; once for the parent, not each child. |
| `tutorial_complete` | Tutorial is marked complete | Small three-note warm resolution. |

Modifier layers share a 120 ms cooldown per key, use a -6 dB event trim, and only one modifier is selected per shot (corrosive, arc, explosive, then pierce). Impacts and deaths use category voice limits and density attenuation. Enemy movement remains disabled; damage-over-time ticks, camera movement, and individual biomass payouts stay silent.

Gameplay and payloads use canonical keys (`artillery_fire`, `artillery_hit`, `pylon_fire`, `enemy_pop_*`) matching the generated filenames. UI navigation and confirmation route through the dry UI bus. Explicit HUD feedback owns its buttons; a deferred generic fallback covers buttons without their own handler. Generic navigation/select/confirm cues wait until the current callbacks finish; a semantic action cancels them regardless of signal order, and confirm takes precedence over select when no semantic action occurs. Committed placement and merge actions play their semantic cues, and closing the inspector or pause/options plays `ui_back` for mouse, keyboard, and controller paths.

## SFX Generation

From the repository root, run:

```powershell
.\.venv\Scripts\python.exe python/audio/sfx/generate_audio.py
```

Requires `numpy`, `scipy`, and `soundfile`. The generator writes directly to `godot/assets/audio/sfx/`, including the existing UI, building, wave, and defeat cues. It has no dependency on the temporary audition script.

The 15 original approved gameplay files reproduce the `01_warm` auditions exactly using fixed per-event seeds. They are mono, 44.1 kHz PCM16, with a 0.7 ms onset fade, a 12 ms endpoint fade, and peaks capped at 0.82 full scale. Artillery impact lasts 0.65 s; artillery fire and core hit last 0.38 s; the remaining gameplay files last 0.23 s, including their decay tails.

Temporary comparison material lives in ignored `temp/audio/`: `audition.html`, `generate_variations.py`, and warm/sharp/organic candidate folders. The main generator is the source of truth for the selected warm set; temporary previews are optional.

The same generator also creates 14 warm interaction layers. Regenerate all of them with the command above. Validate runtime routing and interaction triggers with:

```powershell
Godot --headless --path godot --script res://tests/test_sfx_interactions.gd
```
