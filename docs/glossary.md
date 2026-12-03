# Hexsporia glossary

This is the vocabulary reference for current gameplay, UI copy, code and documentation. When an older design document conflicts with this glossary, use this glossary and the current implementation. Definitions describe implemented behavior, not planned features.

## Writing and naming rules

- Buttons, headers, tabs and short labels use ALL CAPS. Descriptions and tooltips use sentence case. Capitalize proper names such as Hexsporia; ordinary gameplay nouns remain lowercase in sentences.
- Use the player-facing term in explanatory text. Use `snake_case` for fields/functions, `PascalCase` for classes and `UPPER_SNAKE_CASE` for constants/enums. A type-specific identifier can be more precise than a label.
- Use **defense** generically. **Turret** is one specific defense type. Use **tier** for defenses and **level** for enemies. **Spore** is an enemy-origin tile; **Fission Slime** is the splitting enemy family. **Biomass Deposit** is the harvestable resource target.
- Health is measured in hit points (**HP**). Code uses `health` / `max_health` for live state and `*_hp` for stat formulas/legacy records. Damage is an amount, fire rate is shots per second, range is a Euclidean distance, and threat is a sum of enemy levels.
- The genre name "tower defense", filesystem paths and visual-art stages are technical/descriptive terms, not alternate gameplay labels.
- Do not rename numeric enum values, saved field names, InputMap IDs or asset paths without a compatibility migration. The compatibility table below explicitly maps retained identifiers; they are not alternative player-facing vocabulary.

## World and run state

| Canonical term | Player-facing name | Internal names | Definition / usage | Avoid / distinction |
| --- | --- | --- | --- | --- |
| Run | RUN | `active_run_id`, `is_run_in_progress` | One seeded game from creation until game over. A saved run preserves that identity. | Session is an app visit, not a run. |
| Saved run | SAVED RUNS | `SaveManager`, `run_id`, `user://runs` | A persisted run checkpoint; completed runs remain inspectable. | Save slot is not a separate game concept. |
| Wave | WAVE | `wave_num`, `WaveManager.current_wave` | One scheduled enemy attack plus its resource-harvest cleanup. | Not a frame or a map-growth operation. |
| Build phase | BUILD PHASE (BUILD in the compact HUD) | `not is_wave_active` while an unfinished run is active | Between waves; place/merge defenses and inspect the next wave. | Not paused combat. |
| Combat phase | COMBAT PHASE | `is_wave_active` | Spawning, combat and end-of-wave harvesting. Build actions are locked. | Use wave active consistently for the flag. |
| Wave completed | WAVES COMPLETED | `waves_completed`, `_on_wave_cleared()` | A wave that finishes without game over, counted once. | The highest wave reached is a different statistic. |
| Game over | GAME OVER | `is_game_over`, `_on_game_over()` | The run has ended; board inspection is read-only. Interrupted combat loads as game over under the current save rules. | Defeat may describe the outcome; never a playable phase. |
| Run summary | RUN SUMMARY / VIEW SUMMARY | `defeat_stats_label`, `_last_defeat_stats` | Statistics for one ended run. | All-time totals/bests belong in Statistics. |
| Statistics | STATISTICS | `MetaProgression`, `_statistics_tabs` | All-time statistics: cumulative TOTALS and per-run BESTS. | Runs completed means ended runs, not game victories. |
| Tile | TILE | `Vector2i coord`, `HexDAG.HexNode` | One hexagonal board location. | Node is the graph representation. |
| Core | CORE / CORE HP | `dag.core`, `core_health`, `core_max_health`, `core_health_label`, `update_core_status()` | Central defended tile. Enemies travel inward to it; reaching zero HP ends the run. HP restores and maximum HP becomes `25 * wave_num` each wave. | Reactor core, heart and spore health are not UI synonyms. |
| Spore | SPORE | `NodeType.SPAWNER`, `dag.spawners`, `spawner_count`, `get_max_spawners()` | A frontier tile that releases enemies of one family and may produce a biomass deposit. Types are Acid, Magma, Void, Crystal and Fission spores. | Spawner is its technical role, not its player-facing name. |
| Route | ROUTE | `NodeType.ROUTE`, `dag.dag`, `dist_from_core` | A traversable tile/lane leading from spores toward the core. Graph edges point inward. | Path/trail/creep are not alternative tile names. |
| Foundation | FOUNDATION | `NodeType.FOUNDATION` | An explored, unoccupied tile on which a defense can be placed. | Not ground/empty tile when naming this tile type. |
| Frontier | FRONTIER | `dag.spawners`, `cached_boundary` | The expanding outer edge of the board. | Not an enemy family. |
| Fog | FOG | `cached_boundary`, `open_fog_inspector()` | An unexplored frontier location. Selectable/hoverable for information; cannot be built on yet. | Not a foundation. |
| Growth step | No separate normal-play label | `dag.step_count`, `dag.step()` | A procedural board-expansion operation. Used in wave/map progression, including initial setup. | Do not equate every growth step with a completed wave. |
| Branch | BRANCH | `num_branches`, `dag.dag` | A branch of the generated route network. | Map branch splits/merges are distinct from enemy splits and defense merges. |
| Seed | SEED / COPY SEED | `run_seed`, `RunRng` | Reproducible input to separate map, wave and combat random streams. | Loop variables use `run_seed`/`seed_value`, never bare `seed`. |

## Economy and actions

| Canonical term | Player-facing name | Internal names | Definition / usage | Avoid / distinction |
| --- | --- | --- | --- | --- |
| Biomass | BIOMASS | `biomass`, `current_biomass`, `biomass_label`, `STARTING_BIOMASS` | Spendable currency for placing/merging defenses. Display amounts in green; affordability can color the surrounding cost label red. | Biomatter, bio-matter, credits. |
| Biomass deposit | BIOMASS DEPOSIT | `ResourceBlob`, `active_resource_blobs` | A damageable resource target on the core or a qualifying spore. Shooting it harvests biomass proportionally to damage dealt. | Resource spore, bloom, enemy, loot pickup. |
| Biomass yield | BIOMASS / NEXT WAVE BIOMASS | `biomass_yield`, `harvested_amount`, `CORE_BLOB_YIELD`, `get_spawner_biomass_budget()` | Biomass available from a deposit. During combat show remaining / total; previews show the next wave's scheduled yield. | Use yield for allocation; the unused enemy-bounty helper is legacy tuning, not an active kill reward. |
| Biomass collected | BIOMASS COLLECTED | `biomass_collected` | Biomass actually harvested during a run. | Excludes starting currency, debug grants and recycle refunds; differs from biomass remaining. |
| Place | PLACE / CONFIRM | `place_defense()`, `confirm_action()` | Spend biomass to put a tier-1 defense on a foundation. | Deploy is prose only if its meaning is placement. |
| Merge | MERGE / CONFIRM | `merge_donor()`, `merge_with()` | Spend biomass to add a selected donor type to an existing defense, up to tier 3. | Not enemy fusion or graph merging. |
| Recycle | RECYCLE | `_on_defense_recycle_requested()`, `btn_recycle_defense`, action `recycle` | Debug-only removal of a defense with a biomass refund. | Sell, scrap, delete. Delete is reserved for saved runs/data. |
| Delete | DELETE / CONFIRM? | Saved-run deletion handlers | Permanently remove a saved run or confirmed data. | Not recycling a defense. |
| Close | CLOSE | `btn_close_inspector`, action `back` | Dismiss the context menu. Shortcut badges reflect the current input device. | Do not label the button X; X can be a controller glyph. |
| Select / focus / hover | SELECT TILE / ACTIVATE | `selected_tile`, UI focus, `hovered_coord` | Selection chooses a board tile; focus chooses a UI control; hover follows the pointer. | A focused defense type is not necessarily the selected defense type. |
| Context menu | Context menu in descriptions | `context_rail`, `inspector_*` | Tile-dependent details and actions. Content changes with the selected tile and wave phase. | Inspector is an internal UI component name, not a separate menu. |

## Defenses and combat statistics

| Canonical term | Player-facing name | Internal names | Definition / units | Avoid / distinction |
| --- | --- | --- | --- | --- |
| Defense | DEFENSE | `Defense`, `active_defenses`, `defense_type` | Generic placed weapon. Types: Turret, Artillery, Pylon, Tesla, Flak. | Tower; turret as the generic noun. |
| Defense type | TURRET / ARTILLERY / PYLON / TESLA / FLAK | `Defense.Type`, `base_archetype`, `selected_type` | Weapon family. The chassis keeps its base type after donor modules are added. Hybrid titles keep TURRET / ARTILLERY rather than renaming them Vulcan / Mortar. | Element does not determine an independent damage-type system. |
| Chassis | CHASSIS | `base_archetype` | The base defense type that determines initial stats and delivery behavior. | Core is reserved for the defended tile. |
| Donor | Donor defense/type in descriptions | `donor_1`, `donor_2` | A purchased defense type contributing chassis stats and projectile effects to a merge. | Not a separate deployed defense consumed from the board. |
| Module | MODULE | Donor slots and `DefensePartRegistry` | The visual/behavioral contribution of a donor. Three gameplay slots (chassis + two donors) render as four visual parts (mount, head, left module, right module). | A visual asset's level is not enemy level. |
| Tier | TIER | `DefenseAttributes.tier` | Defense progression: 1 = base, 2 = one donor, 3 = two donors. | Defense level / merge level in new runtime code. |
| Damage | DAMAGE | `damage`, `ProjectilePayload.direct_damage` | Damage per direct hit before armor. | Not total burst damage or DPS. |
| Bursts | BURSTS | `burst_count` | Number of shots fired in one burst. The short UI label is retained deliberately. | Not the sum of damage in that burst. |
| Fire rate | FIRE RATE | `shots_per_second`, burst timing fields | Average shots per second during continuous fire, including inter- and intra-burst delays. | Cadence; shots per burst; targeting delay. |
| Cooldown | No separate context row | `inter_burst_cooldown_ticks`, `intra_burst_ticks` | Delay between bursts / between shots in a burst. | Not fire rate; smaller delays generally mean faster fire. |
| Range | RANGE | `range_tiles`, `range_px` | Maximum Euclidean center distance in tile-distance units. One unit is adjacent hex-center spacing (`sqrt(3) * 16` world pixels). | Not Manhattan distance or edge-to-edge distance. |
| Minimum range | MIN RANGE | `min_range_tiles`, `min_range_px` | Inner firing deadzone. A defense can track targets inside it without firing. | Smaller is better for the comparison bar. |
| Resource target radius | Tooltip detail | `RESOURCE_BLOB_TARGET_RADIUS_TILES` | A blob extends 0.4 tile-distance units beyond its center for defense targeting, including deadzone overlap. | Does not enlarge enemy hitboxes. |
| Pierce | PIERCE | `pierce_count` | Context value is extra direct targets beyond the first; payload count includes the first. | Not spike charges even though an existing simulation field stores both. |
| Chain | CHAIN | `chain_count`, `chain_damage`, `chain_range_px` | Number of secondary lightning hops; each hop selects a nearby eligible target. | Not piercing or splash. |
| Blast radius | BLAST | `aoe_radius_tiles`, `aoe_damage` | Radius of splash damage, in tile-distance units. | Not splash damage amount. |
| Spike damage | SPIKE DAMAGE | `direct_damage` for spike impact | Damage dealt when one spike charge triggers, before applicable armor. | `ground_hazard_damage` is legacy payload metadata; it does not currently drive spike-hit damage. |
| Spike pile | Spike pile in descriptions | Grounded `SimProjectile`, `ground_hazard_type == "caltrop_spike"` | Spike landings are projected onto route centerlines (including core/spore connections). Nearby compatible spikes share a visual and a counter. No charge cap; landed charges and airborne spikes are removed at wave end. | Caltrop is a legacy technical identifier, not a second trap type. |
| Spike charge | SPIKE CHARGES | Grounded pile's `pierce_remaining`, `get_spike_counts()` | One remaining spike trigger. Route UI sums landed charges on the tile. Different payloads remain separate piles. | Not piles, capacity, damage or projectiles still in flight. |
| Armor | ARMOR | `flat_armor` | Subtracts a flat amount from each kinetic hit (ballistic bullets and scatter pellets), minimum 1 damage. Splash and chain damage bypass it. | Not percentage reduction; not extra HP. |
| Slow / shock / poison | SLOW / SHOCK / POISON | `slowdown_*`, `shock_ticks`, `poison_*` | Slow reduces movement; shock halts movement; poison deals periodic damage. | Do not call every status effect stun. |
| Projectile | Projectile in descriptions | `SimProjectile`, `ProjectilePayload` | A simulated shot in flight; payload describes damage, delivery and secondary effects. | A spike pile is the grounded hazard state, not a moving enemy. |

## Enemies, wave strength and statistics

| Canonical term | Player-facing name | Internal names | Definition / usage | Avoid / distinction |
| --- | --- | --- | --- | --- |
| Enemy | ENEMIES | `Enemy`, `active_enemies` | A living hostile unit traveling toward the core. Families: Acid, Magma, Void, Crystal, Fission. | Foes, creeps, invaders as interchangeable labels. Slime is valid descriptive prose. |
| Enemy family | ACID / MAGMA / VOID / CRYSTAL / FISSION | `slime_type`, `SpawnerType.FISSION`, `SLIME_BASE_STATS` | Family-specific health, speed, armor, movement and split behavior. | Blue slime is Crystal; Fission Slime replaces the former Spore Slime name; use Fission Slime in descriptions. |
| Level | LEVEL / LEVELS | `Enemy.level`, `SpawnEvent.level` | Enemy strength multiplier. Maximum HP = base HP × level; core damage = 10 × level for every family. | Not defense tier. |
| Maximum HP | MAX HP | `max_health`, `base_hp`, `get_enemy_max_hp()` | Full enemy health at its level. Spore context bars show the highest scheduled level's stats. | Not the total health of the entire wave. |
| Speed | SPEED | `speed`, `subunits_per_tick`, movement strategies | Base movement speed in tile distances per simulation second; movement strategies can pause/surge/warp. | Does not promise uniform instantaneous speed. |
| Enemy split | Split in descriptions | `split_on_death`, `_on_enemy_died()` | A level-2+ Fission Slime produces two ordinary level-1 Fission Slimes when defeated. Level-1 Fission Slimes do not split; Fission Slimes cannot merge with each other. | Mini-spore is not a distinct enemy family or asset. |
| Wave strength (technical threat budget) | Not displayed | `total_threat`, `get_total_threat()` | Internal sum of scheduled enemy levels: `max(ceil(2.5 * spawner_count), round(3 * wave_num^1.6))`. | Not enemy count, total HP, DPS or potential damage. Keep THREAT out of player-facing labels; show enemies, levels and potential core damage instead. |
| Core damage | Core damage in descriptions | `get_enemy_core_damage()` | HP lost if one enemy reaches the core: 10 × level. | Independent of enemy family and enemy armor. |
| Potential core damage | POTENTIAL CORE DAMAGE | `potential_core_damage` | Sum of scheduled core damage for one spore, assuming every scheduled enemy reaches the core intact. | Not remaining damage during combat; killing/splitting parents can change it. |
| Enemy count | ENEMIES: alive / remaining | `active_enemies.size()`, `remaining_spawns` | Numerator = alive units; denominator = alive + not-yet-spawned units. Deaths/breaches reduce the denominator; splits can increase it. | Remaining includes units already alive, not only future spawns. |
| Defenses placed | DEFENSES PLACED / MOST DEFENSES | `defenses_placed` | Number of successful placements during one run; Most Defenses is the best such run. | Merges are not placements; differs from peak concurrent defenses. |
| Peak defenses | Internal only | `peak_defenses` | Maximum number of defenses present simultaneously. | Not the displayed Most Defenses statistic. |
| Tick / frame | Debug TPS / FPS | `TickManager`, `_simulation_tick()`, `_process()` | Tick = deterministic 1/20 simulation second; frame = one render update. | Fast-forward retains tick debt; it does not drop simulation time. |
| Spatial cell | Internal only | `SpatialIndex.cell_size` | A 128×128-world-pixel square used for broad-phase queries, about 4.6 tile-distance units across. Exact hit tests still use game geometry. | Not a hex tile, range limit or enemy capacity. |

## Compatibility and authored asset identifiers

| Retained identifier | Canonical meaning | Reason / rule |
| --- | --- | --- |
| Save key `merge_level` | Defense `tier` | Version-5 save format remains readable/writable. Runtime code uses `tier`; do not silently reinterpret stored values. |
| Save key `core_hp` | `core_health` | Legacy saves and run-list metadata still expose this alias. Live state uses `core_health`. |
| Save keys `step_count`, `kills`, `run_time`, `bounty_value` | Growth step, enemies defeated, elapsed run time, `ResourceBlob.biomass_yield` | Stable wire keys; definitions above govern interpretation. |
| InputMap action `space` | Select tile / activate | Persisted input ID; never render the raw action ID as a label. |
| InputMap action `focus_ui` | UI navigation | Rebindable Tab/controller-equivalent action; unrelated to board selection. |
| `slime_spore`, `spore_slime.tscn`, `slime_spore*` art | Fission Slime | Legacy serialized enemy family and authored asset IDs. Runtime family enum is `SpawnerType.FISSION` (unchanged numeric value 4). Never display these IDs as enemy names. |
| `SpawnerType`, `NodeType.SPAWNER`, `dag.spawners`, `spawner_types` | Spore tile and enemy family | Spawner remains the technical role; these internal/save names do not supply UI labels. |
| `ResourceBlob`, `resource_blob.gd`, `active_resource_blobs`, blob-related helpers | Biomass Deposit | Technical class/path identities retained; use biomass deposit in all player-facing text. |
| `tower_*`, `ui_icon_tower_*`, `*_lvl*`, `part_foundation_*` | Defense art, visual progression, chassis mount | Authored asset IDs/paths remain stable across Godot and Python. A foundation sprite on a defense is its mount, not an empty buildable tile. |
| Audio IDs `defense_sell`, `sfx_defense_sell.wav` | Recycle sound | Stable authored sound IDs; user-facing action is RECYCLE. |
| `caltrop_spike`, `ground_hazard_damage`, `pierce_remaining` | Spike pile type, legacy damage metadata, remaining spike charges | Existing payload/save representation. Use SPIKE DAMAGE and SPIKE CHARGES in UI; do not expose storage names. |
| `NodeType.ROUTE = 1`, `NodeType.FOUNDATION = 3` | Route and foundation tile kinds | Numeric ordinals preserve earlier PATH/GROUND save records. Other tile ordinals remain unchanged. |
| `inspector_*`, `defeat_*`, node `UpgradeNotice` | Context menu, game-over UI, context notice | UI implementation identities retained where clear and harmless. They do not introduce alternative gameplay nouns. |

Unused tuning helpers such as `get_enemy_current_bounty()`, `BASE_BOUNTY_PER_LEVEL` and `WAVE_CLEAR_BONUS` are legacy formulas, not active income sources. Keep that distinction explicit when discussing balance.
