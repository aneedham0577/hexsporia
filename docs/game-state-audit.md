# Game state and persistence audit

Vocabulary reference: [glossary.md](../glossary.md). Current runtime terms and definitions take precedence over historical examples below.

Scope: run creation/loading, defeat and inspection, wave transitions, command handlers, build controller, board model/view, save parsing/writing, and regression coverage. This is a targeted gameplay-state audit, not a claim that all rendering, balance, assets, or tools have been exhaustively verified.

## Findings fixed

| Failure | Change |
| --- | --- |
| Starting combat deleted the save and run ID | Retain identity and persist an interrupted-combat marker before spawning. A failed write prevents wave start. |
| Defeat only paused the scene | Stop both wave flags, cancel scheduled spawns, clear enemies/resources/projectiles, reset defense attack state, stop further simulation ticks. |
| Inspection unpaused combat and allowed mutations | Simulation and command handlers reject defeated runs independently of the scene pause and button state. Debug reset, secondary recycle, merge, and wave hotkeys are covered. |
| HUD refresh re-enabled Start Wave | Refresh derives defeat permissions from the coordinator and preserves disabled commands. |
| Defeated-run loading skipped board restoration | Restore seed, graph, defenses, counters, and health before showing defeat. Reopening defeat does not grant progression again. |
| First breached enemy could end a wave with enemies still scheduled | Only actual core HP loss ends the run; enemies breaching never triggers an independent automatic defeat. |
| Saves used inconsistent health keys and omitted defeat | Unified snapshot includes canonical core_health, defeat, wave status, graph, defenses, statistics, and version 5. Legacy core_hp remains readable. |
| Writes could truncate the previous save | Write and flush a sibling temporary file, then rename into place; report failures. Quit only follows a successful save. |
| Unvalidated IDs could escape the runs directory | Restrict IDs to bounded ASCII letters, digits, underscores, and hyphens. |
| Malformed JSON could reach typed restoration | Bound file/container sizes; validate scalars, enums, graph references, duplicate defenses, edge adjacency, and graph acyclicity before loading. Future save versions are rejected. |
| Map expansion diverged after loading | Preserve map RNG state as a decimal string to avoid JSON number precision loss. |
| Old visuals/selection survived board replacement | Clear selection/preview, hide queued old board visuals immediately, prune stale spawner sprites, reject duplicate/invalid defense restoration. |
| Placement implicitly toggled existing defenses off | Recall now requires the explicit -1 operation. |

## Persistence semantics

Runs save at creation, wave launch, wave completion, defeat, and Save & Quit. This preserves the existing Ironman rule: an interrupted combat checkpoint loads as defeated, rather than allowing a replay or pretending to support full mid-wave resume. Between-wave saves are playable; defeated saves restore an inspectable board. Old saves missing full graph data cannot reconstruct information that was never recorded.

## Verification

Run with an isolated APPDATA directory to keep tests away from real saves:

```powershell
$env:APPDATA = (Resolve-Path temp/test-profile).Path
& 'C:/Users/needhama/Godot/Godot_v4.7.2-stable_win64_console.exe' --headless --path godot --script res://tests/test_run_lifecycle.gd
```

The integration test covers lethal damage during an actual simulation tick, cancellation, read-only inspection, command/HUD refresh, defeat reload, retained defenses, duplicate-result prevention, fresh-run recovery, playable between-wave loading, completed-wave checkpoints, interrupted-wave defeat, path traversal, malformed data, rejected writes retaining prior data, cyclic graph rejection, and generated-board validation over 10 seeds and 20 expansions each.

Existing audio integration assertions refer to obsolete music filenames and do not currently pass. Godot also reports pre-existing sprite UID fallback warnings. Visual/gamepad navigation still needs an interactive playtest.

## Follow-up architecture

1. Replace duplicated run/wave/menu booleans with a RunSession phase enum and explicit transitions; expose immutable permissions to HUD and BuildController.
2. Split the large HUD into menu, pause, inspector, and defeat components. Keep model mutations in coordinator command handlers.
3. Extract versioned snapshot validation/migration into its own module, separate from file IO; return actionable load/save errors to a visible HUD status.
4. Separate authoritative graph data from derived caches and validate connectivity/distances against edges. Current validation checks shape, bounds, references, adjacency, and cycles; it is not authentication or protection against deliberate local save editing.
5. Add interactive mouse/gamepad focus coverage and repair the obsolete audio regression suite. A transactional profile/run result ledger would make progression awards resilient to crashes between the separate run and profile writes.


## Placement, ghosts, enemies, and accelerated simulation follow-up

The speed-dependent combat failure was caused by mixed clocks: firing waited for the visible head rotation updated in `_process`, while enemy movement and attack cooldowns ran on each fixed simulation tick. A frame processing many ticks could move enemies through the defense band before a head was rendered/rotated. Enemy spawn completion also depended on `AnimatedSprite2D.animation_finished`, so emergence/invulnerability timings changed with frame batching and simulation speed. The previous tick accumulator retained its debt; this was not evidence of lost ticks in that accumulator.

Changes:

- Authoritative defense aim now advances by fixed simulation steps and is saved separately. Visual idle scans, ghost pose, recoil, and interpolation do not decide whether a shot may fire. Visual angular interpolation is clamped to prevent overshoot on large engine deltas. Burst continuation checks the engagement band.
- Emergence duration is converted from the authored spawn animation into ticks; completion and post-spawn grace no longer wait for an animation callback. Shock pauses movement strategy progression. Void dashes now use the documented three movement slices. Fusion recomputes movement speed. Targeting positions are updated after edge crossings.
- Merge previews use render-only attributes. Inspection cannot alter damage, fire rate, tier, donor slots, or serialized upgrades; clearing previews cannot undo a purchased upgrade. Ghost idle pose transfers only to a matching tile/type, and queued old modular parts hide immediately. Placement/merge reject invalid types and mismatched defense instances. Read-only board inspection hides placement/merge ghosts while retaining range information.
- Dead/queued enemies cannot move, receive further damage, or emit death repeatedly within a frame. Split children are preserved and join the next tick. Split children are counted in the wave population. Target arrays and projectile passes use stable snapshots, so newly spawned hazards/children cannot unexpectedly run halfway through the current pass.
- Projectile spread and crater trap positions use the seeded combat RNG, separate from cosmetic global randomness. Phased/emerging enemies no longer consume ground traps, chain selections, or piercing capacity as though they had been damaged. Flak seed anchors ignore cosmetic parent scale transforms.
- Catch-up work is capped at 256 fixed steps per frame independently of speed. Unexecuted time remains as debt, exposed as `pending_ticks`; invalid frame times/speeds cannot poison the clock. Zero simulation speed freezes debt as well. Extreme acceleration can fall behind wall time rather than sacrifice combat steps. The supported simulation multiplier is bounded to 0–1000; Godot engine speed compounds with it through the delivered frame delta.

Verification: `godot/tests/test_simulation_determinism.gd` compares every tick of the same seeded mixed-enemy/hybrid-defense wave across 60 FPS input, 0.5-second hitch frames, 100x simulation speed, combined 10x simulation/20x Godot speed, and extreme backlog. Real engine frames are allowed between batches to exercise animations and deferred frees. Traces include enemy state, defense fire rate/aim, health, currency, kills, projectile/hazard state, and combat RNG state. The clock test executes exactly 200 ticks for 10 seconds at 60 FPS and drains a 20,000-tick hitch without loss. Additional cases check affordability, ghost immutability, merge persistence, repeated placement, all five spawn animations without rendered frames, and repeated lethal hits.

These fixes intentionally change previously frame-dependent balance and the erroneous four-slice void dash. They establish deterministic behavior for the tested layouts; they do not establish that every possible layout is balanced. Full mid-wave save/resume is still outside the current Ironman persistence model.


Final follow-up results: all seven speed/layout scenarios passed tick-for-tick comparison. The defended layout won in 351 ticks with 18 kills across all five speed/frame configurations; the unguarded layout lost in 277 ticks at both baseline and combined high speed. Both regression scripts exited successfully with zero failed checks. The simulation harness reports only the existing asset UID fallback warnings; the lifecycle harness additionally reports shutdown resource warnings.
