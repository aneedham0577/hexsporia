class_name TickManager
extends RefCounted

# Standard deterministic simulation tick rate
const TICKS_PER_SECOND: int = GameBalance.TICKS_PER_SECOND
const TICK_DURATION: float = GameBalance.TICK_DELTA # 0.05s = 50ms

var current_tick: int = 0
var accumulator: float = 0.0
var time_scale: float = 1.0

func reset() -> void:
	current_tick = 0
	accumulator = 0.0

# Process delta, returns number of ticks that occurred in this frame
func update(delta: float) -> int:
	accumulator += delta * time_scale
	var ticks_to_run: int = int(accumulator / TICK_DURATION)
	# Clamp to prevent spiral of death during heavy lags, scaling with time_scale
	var max_ticks = maxi(5, int(ceil(5.0 * time_scale)))
	ticks_to_run = mini(ticks_to_run, max_ticks)
	accumulator -= float(ticks_to_run) * TICK_DURATION
	current_tick += ticks_to_run
	return ticks_to_run

# Helper conversion utilities
static func seconds_to_ticks(seconds: float) -> int:
	return maxi(1, int(round(seconds * float(TICKS_PER_SECOND))))

static func ticks_to_seconds(ticks: int) -> float:
	return float(ticks) * TICK_DURATION
