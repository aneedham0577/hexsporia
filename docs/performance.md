# Combat performance

Vocabulary reference: [glossary.md](../glossary.md). Current runtime terms and definitions take precedence over historical examples below.

## Implementation

- `spatial_index.gd` provides a world-space uniform grid (128 px cells). Radius and segment-box queries are conservative; callers retain exact range, deadzone, radius and segment tests. Query results preserve source-array order so nearest-target ties and piercing hit order remain deterministic. Small populations, dense candidate sets and very large query rectangles fall back to a linear scan.
- Combat builds its enemy index before resolving projectiles. Defenses use a separate index rebuilt after movement. Resource indexes persist until their static entity membership changes. Death/damageability predicates remain at query consumers; newly split enemies keep the original phase semantics.
- Defenses retain valid enemy targets without acquisition queries. Harvesting and flak seeding still yield to nearby enemies. Flak caches eligible route tiles, but generates jitter and chooses weighted seeds on each acquisition to preserve gameplay RNG calls.
- Enemy edge endpoints and core distances are cached until the edge changes. Cosmetic movement accents are applied at most once per rendered frame; authoritative positions and aiming remain on simulation ticks.
- Camera limits use the DAG's existing cached bounds. HUD status text is updated only when displayed values change; context actions refresh on wave-phase changes, and focus links are written only when the reachable control layout changes.
- Wave spawning advances a cursor through a sorted schedule instead of shifting the array. Pending-count, serialization, restoration and damage-total APIs account for the cursor.
- Immutable projectile templates are reused until chassis, donors, merge level or damage changes. Existing shots retain their original template after an upgrade.
- Enemy, resource and projectile passes reuse snapshot/survivor buffers. Snapshots are still necessary: deaths, harvests and splits mutate the live collections during combat.
- Short-lived bullet/spark sprites, lightning/beam lines and death animations use bounded detached-node pools (256 per kind), with reset-on-acquire and explicit teardown. Gameplay-owned pellets/hazards retain their separate lifecycles; complex explosion/shell effects still use their existing animations and tweens.
- Catch-up work is limited to eight simulation ticks per frame. Outstanding time is retained as debt rather than dropping ticks. Extreme fast-forward can therefore advance slower than the requested speed when the CPU is saturated.
- Optional `main.profiling_enabled` records cumulative microseconds and up to 4096 samples per stage (`spawning`, `projectiles`, `enemies`, `targeting`, `hud`). Index query/candidate counters and visual create/reuse counters are available for benchmarks.

## Benchmarks and regression checks

Run from the repository root in PowerShell. Always isolate APPDATA so test runs do not touch real saves:

```powershell
$env:APPDATA = Join-Path (Get-Location) 'temp/performance-check'
$godotExe = 'C:/Users/needhama/Godot/Godot_v4.7.2-stable_win64_console.exe'
& $godotExe --headless --path godot --script res://tests/test_spatial_queries.gd
& $godotExe --headless --path godot --script res://tests/test_optimization_caches.gd
& $godotExe --headless --path godot --script res://tests/test_simulation_determinism.gd
& $godotExe --headless --path godot --script res://tests/benchmark_combat.gd
```

The spatial benchmark uses 2000 entities and 500 seeded queries, checks exact membership/order against brute force, then times repeated queries including index rebuilds. It also verifies negative coordinates, cell boundaries, coincident targets and dense fallback. Its timing is a synthetic CPU workload, not a game FPS estimate.

The combat benchmark runs the same mixed-defense scenario with 60 additional enemies using brute-force and spatial queries, verifies tick-for-tick state equality, and prints stage totals, medians and p95 timings. Both modes include the other optimizations. Wall time also includes rendering/event-loop waits and setup/save work, so use simulation stage timings to investigate CPU costs. Run repeated trials without concurrent tests; the first mode may incur cold-cache costs. Omit `--headless` to exercise the renderer, and use Godot's profiler/visual profiler for GPU and frame-time analysis.

The determinism suite compares ordinary, hitch-frame, high-speed and extreme-backlog runs. It additionally compares spatial versus brute-force mixed combat and a crowded scenario with 60 additional enemies, including Fission Slime splits. It records projectiles, RNG state, enemy health/movement, defense cooldown/aim, core HP, biomass and outcomes on every tick.

Spatial filtering reduces work when relevant entities are local. It does not remove the dense worst case where every enemy lies in every defense's range. No threading, native-language rewrite or broad simulation-frequency reduction is required by these changes.

Spike landing positions use a separate cached 64 px route-segment grid. Scatter and explosion clusters project onto the closest traversable centerline; board rebuilds refresh this cache.
