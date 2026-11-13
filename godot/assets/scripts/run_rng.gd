class_name RunRng
extends RefCounted

## Stable per-stream seeds derived from a run seed and named salt.


static func hash_seed(run_seed: int, salt: String, extra: int = 0) -> int:
	var combined := "%d|%s|%d" % [run_seed, salt, extra]
	var h: int = hash(combined)
	# Mix into unsigned space so negative hashes still seed RNG consistently.
	return int(h & 0x7FFFFFFF)
