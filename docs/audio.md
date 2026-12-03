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
| `defense_place` | Placing a new defense | Heavy mechanical lock-in thud + metallic latch. |
| `defense_merge` | Merging a donor into a defense | Rising harmonic power-up + mechanical snap. |
| `defense_sell` | Recycling a defense | Crisp disassembly clink + resource chime. |
| `resource_harvest` | Collecting a resource blob | Bright crystalline pop/chime. |

### Combat & Waves
| Key | Trigger | Description |
| :--- | :--- | :--- |
| `wave_start` | Starting a wave | Detuned sawtooth chordal swell. |
| `wave_clear` | Clearing all enemies in a wave | Tense, resolute minor-relief detuned saw chord. |
| `defeat` | Game Over | Dramatic descending minor detuned-saw stinger. |
| `core_hit` | Enemy reaches the core | Low-end impact + warning alarm pulse. |
| `turret_fire` | Turret firing | Crisp kinetic snap. |
| `artillery_fire` | Artillery firing | Crunchy low-end cannon blast. |
| `artillery_hit` | Artillery shell explosion | Deep saturated explosion impact. |
| `pylon_fire` | Pylon firing | Focused sine-wave beam hum. |
| `tesla_fire` | Tesla firing | Sharp electric zap. |
| `tesla_chain` | Tesla lightning chain hop | High-voltage electric arc hop. |
| `flak_fire` | Flak firing | Spiky multi-pellet burst. |
| `enemy_pop` | Enemy defeated | Wet/bubbly sine-wave slime pop (with `acid`, `magma`, `void`, `crystal`, `spore` variants). |
