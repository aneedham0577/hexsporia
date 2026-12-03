# Hexsporia Audio Reference

Complete catalog of all music tracks and sound effects used in Hexsporia, their in-game triggers, and sound design descriptions.

---

## Music Tracks (`godot/assets/audio/music/`)

| File | Phase / Context | Description |
| :--- | :--- | :--- |
| `bgm_build_1.ogg` | Build Phase / Main Menu / Pause | Warm ambient synth pad and gentle arpeggiated pulse; calm planning mood. |
| `bgm_build_2.ogg` | Build Phase / Main Menu / Pause | Atmospheric harmonic bed with soft rhythmic plucking; reflective pacing. |
| `bgm_build_3.ogg` | Build Phase / Main Menu / Pause | Deep evolving pad with subtle melodic motifs; steady strategic tension. |
| `bgm_combat_1.ogg` | Wave Combat | Driving bassline, crisp percussion, and energetic synth leads (+3 dB). |
| `bgm_combat_2.ogg` | Wave Combat | Syncopated ostinato with layered mid-range tension and punchy drums (+3 dB). |
| `bgm_combat_3.ogg` | Wave Combat | High-energy rhythmic drive with urgent harmonic swells (+3 dB). |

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
| `defense_sell` | Recycling a defense | Soft descending two-note cue (440 to 293.66 Hz). |
| `resource_harvest` | Harvesting a biomass deposit | Soft ascending FM plucks (330, 495, 660 Hz), with a subtle initial tick. |

### Combat & Waves
| Key | Trigger | Description |
| :--- | :--- | :--- |
| `wave_start` | Starting a wave | Detuned sawtooth chordal swell. |
| `wave_clear` | Clearing all enemies in a wave | Tense, resolute minor-relief detuned saw chord. |
| `defeat` | Game Over | Dramatic descending minor detuned-saw stinger. |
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

## SFX Generation

From the repository root, run:

```powershell
.\.venv\Scripts\python.exe python/audio/sfx/generate_audio.py
```

Requires `numpy`, `scipy`, and `soundfile`. The generator writes directly to `godot/assets/audio/sfx/`, including the existing UI, building, wave, and defeat cues. It has no dependency on the temporary audition script.

The 15 approved gameplay files reproduce the `01_warm` auditions exactly using fixed per-event seeds. They are mono, 44.1 kHz PCM16, with a 0.7 ms onset fade, a 12 ms endpoint fade, and peaks capped at 0.82 full scale. Artillery impact lasts 0.65 s; artillery fire and core hit last 0.38 s; the remaining gameplay files last 0.23 s, including their decay tails.

Temporary comparison material lives in ignored `temp/audio/`: `audition.html`, `generate_variations.py`, and warm/sharp/organic candidate folders. The main generator is the source of truth for the selected warm set; temporary previews are optional.
