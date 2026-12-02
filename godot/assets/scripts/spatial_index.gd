extends RefCounted
## Conservative broad phase. Results retain source-array order, including distance ties.
var cell_size: float = 128.0
var cells: Dictionary = {}
var ranks: Dictionary = {}
var query_count: int = 0
var candidate_count: int = 0
var brute_force: bool = false
var source: Array = []

func rebuild_static(entities: Array) -> void:
	if source != entities:
		rebuild(entities)

func rebuild(entities: Array) -> void:
	cells.clear()
	ranks.clear()
	source.assign(entities)
	if brute_force or source.size() <= 16:
		return
	for i in entities.size():
		var entity = entities[i]
		if not is_instance_valid(entity) or entity.is_queued_for_deletion():
			continue
		ranks[entity.get_instance_id()] = i
		var key := Vector2i(floori(entity.global_position.x / cell_size), floori(entity.global_position.y / cell_size))
		if not cells.has(key):
			cells[key] = []
		cells[key].append(entity)

func query_radius(center: Vector2, radius: float) -> Array:
	return query_rect(Rect2(center - Vector2.ONE * radius, Vector2.ONE * radius * 2.0))

func query_rect(rect: Rect2) -> Array:
	query_count += 1
	if brute_force or source.size() <= 16 or cells.is_empty():
		candidate_count += source.size()
		return source
	var result: Array = []
	var first := Vector2i(floori(rect.position.x / cell_size), floori(rect.position.y / cell_size))
	var last := Vector2i(floori(rect.end.x / cell_size), floori(rect.end.y / cell_size))
	# Avoid sorting large candidate sets or walking vast empty rectangles.
	if (last.x - first.x + 1) * (last.y - first.y + 1) > maxi(64, cells.size() * 2):
		candidate_count += source.size()
		return source
	for y in range(first.y, last.y + 1):
		for x in range(first.x, last.x + 1):
			if cells.has(Vector2i(x, y)):
				result.append_array(cells[Vector2i(x, y)])
	if result.size() > source.size() / 2.0:
		candidate_count += source.size()
		return source
	result.sort_custom(_source_order)
	candidate_count += result.size()
	return result

func _source_order(a: Node2D, b: Node2D) -> bool:
	return int(ranks[a.get_instance_id()]) < int(ranks[b.get_instance_id()])
