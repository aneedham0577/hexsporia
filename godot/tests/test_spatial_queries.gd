extends SceneTree
const SpatialIndex = preload("res://assets/scripts/spatial_index.gd")
var failures := 0
func check(ok: bool, message: String) -> void:
	if not ok:
		failures += 1
		push_error(message)
func _initialize() -> void:
	var index = SpatialIndex.new()
	var entities: Array = []
	var rng := RandomNumberGenerator.new()
	rng.seed = 7441
	for i in range(2000):
		var entity := Node2D.new()
		entity.position = Vector2(rng.randf_range(-4000, 4000), rng.randf_range(-4000, 4000))
		root.add_child(entity)
		entities.append(entity)
	index.rebuild(entities)
	var queries: Array = []
	for i in range(500):
		var center := Vector2(rng.randf_range(-4000, 4000), rng.randf_range(-4000, 4000))
		var radius := rng.randf_range(0, 500)
		queries.append([center, radius])
		var actual: Array = []
		for entity in index.query_radius(center, radius):
			if entity.global_position.distance_squared_to(center) <= radius * radius:
				actual.append(entity)
		var expected: Array = []
		for entity in entities:
			if entity.global_position.distance_squared_to(center) <= radius * radius:
				expected.append(entity)
		check(actual == expected, "Spatial radius queries must preserve exact matches and source order")
	var indexed_checks: int = index.candidate_count
	var start := Time.get_ticks_usec()
	for repeat_index in range(10):
		index.rebuild(entities)
		for query in queries:
			for entity in index.query_radius(query[0], query[1]):
				entity.global_position.distance_squared_to(query[0])
	var indexed_us := Time.get_ticks_usec() - start
	index.brute_force = true
	start = Time.get_ticks_usec()
	for repeat_index in range(10):
		for query in queries:
			for entity in index.query_radius(query[0], query[1]):
				entity.global_position.distance_squared_to(query[0])
	var brute_us := Time.get_ticks_usec() - start
	print("Sparse broad phase: candidates=", indexed_checks, " / ", entities.size() * queries.size(), "; indexed_us=", indexed_us, "; brute_us=", brute_us)
	# Negative cells, exact cell boundaries and coincident targets.
	entities[0].position = Vector2(-128, 128)
	entities[1].position = entities[0].position
	index.brute_force = false
	index.rebuild(entities)
	var boundary: Array = index.query_radius(Vector2(-128, 128), 0)
	check(boundary.has(entities[0]) and boundary.has(entities[1]) and boundary.find(entities[0]) < boundary.find(entities[1]), "Cell boundaries and coincident targets must preserve order")
	for entity in entities:
		entity.position = Vector2.ZERO
	index.rebuild(entities)
	check(index.query_radius(Vector2.ZERO, 300) == entities, "Dense cells must fall back without changing target order")
	for entity in entities:
		entity.free()
	print("Spatial checks: ", failures, " failures")
	quit(1 if failures else 0)
