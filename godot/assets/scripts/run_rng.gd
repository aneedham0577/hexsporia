class_name RunRng
extends RefCounted

## Stable per-stream seeds derived from a run seed and named salt.


static func hash_seed(run_seed: int, salt: String, extra: int = 0) -> int:
	var combined := "%d|%s|%d" % [run_seed, salt, extra]
	var h: int = hash(combined)
	# Mix into unsigned space so negative hashes still seed RNG consistently.
	return int(h & 0x7FFFFFFF)


static func is_valid_seed_text(text: String) -> bool:
	text = text.strip_edges()
	if text.is_empty() or text.length() > 20 or not text.is_valid_int():
		return false
	var negative := text.begins_with("-")
	var digits := text.trim_prefix("-").trim_prefix("+")
	while digits.length() > 1 and digits.begins_with("0"):
		digits = digits.substr(1)
	var limit := "9223372036854775808" if negative else "9223372036854775807"
	if digits.length() > limit.length() or digits.length() == limit.length() and digits > limit:
		return false
	var canonical := ("-" if negative and digits != "0" else "") + digits
	return str(text.to_int()) == canonical
