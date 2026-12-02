class_name TickManager
extends RefCounted

# Standard deterministic simulation tick rate
const TICKS_PER_SECOND: int = GameBalance.TICKS_PER_SECOND
const TICK_DURATION: float = GameBalance.TICK_DELTA # 0.05s = 50ms

var current_tick: int = 0
var accumulator: float = 0.0
const MAX_TICKS_PER_FRAME: int = 256
var time_scale: float = 1.0:
	set(value):
		if is_finite(value):
			time_scale = clampf(value, 0.0, 1000.0)

var pending_ticks: int:
	get:
		return maxi(0, int(floor((accumulator + TICK_DURATION * 1.0e-9) / TICK_DURATION)))

func reset() -> void:
	current_tick = 0
	accumulator = 0.0

# Process delta, returns number of ticks that occurred in this frame
func update(delta: float) -> int:
	if not is_finite(delta) or delta < 0.0 or time_scale <= 0.0:
		return 0
	var scaled_delta := delta * time_scale
	if not is_finite(scaled_delta) or not is_finite(accumulator + scaled_delta):
		return 0
	accumulator += scaled_delta
	# Bound work per frame, retaining ALL outstanding simulation time as debt.
	var ticks_to_run := mini(pending_ticks, MAX_TICKS_PER_FRAME)
	accumulator = maxf(0.0, accumulator - float(ticks_to_run) * TICK_DURATION)
	current_tick += ticks_to_run
	return ticks_to_run

# Helper conversion utilities
static func seconds_to_ticks(seconds: float) -> int:
	return maxi(1, int(round(seconds * float(TICKS_PER_SECOND))))

static func ticks_to_seconds(ticks: int) -> float:
	return float(ticks) * TICK_DURATION
