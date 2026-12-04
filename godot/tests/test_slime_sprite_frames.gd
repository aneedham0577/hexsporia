extends SceneTree

func _initialize() -> void:
	var failures := 0
	for family in ["acid", "magma", "void", "crystal", "spore"]:
		var name: String = "slime_" + family
		var frames: SpriteFrames = load("res://assets/animations/" + name + ".tres")
		for animation in frames.get_animation_names():
			var source: String = name + ("_spawn" if animation == "spawn" else "")
			var meta: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://assets/sprites/" + source + "/meta.json"))
			if frames.get_frame_count(animation) != int(meta.frames):
				push_error(source + ": incorrect frame count")
				failures += 1
			for i in frames.get_frame_count(animation):
				var texture: AtlasTexture = frames.get_frame_texture(animation, i)
				var expected := Vector2(meta.frame_width, meta.frame_height)
				if texture.region.size != expected or not Rect2(Vector2.ZERO, texture.atlas.get_size()).encloses(texture.region):
					push_error(source + ": invalid atlas region at frame " + str(i))
					failures += 1
	print("Slime sprite frame checks: ", failures, " failures")
	quit(1 if failures else 0)
