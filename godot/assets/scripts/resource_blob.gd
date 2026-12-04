class_name ResourceBlob
extends Node2D

## ResourceBlob: Spawns on frontier spawner tiles during waves.
## Must be shot by defenses to harvest Biomass before the wave ends.
## Shrinks dynamically as it takes damage, granting currency on death (or per chunk).

signal harvested(blob: ResourceBlob, amount: int)
signal harvest_chunk(blob: ResourceBlob, amount: int)
signal expired(blob: ResourceBlob)

@export var coord: Vector2i
@export var max_health: int = 200
@export var health: int = 200
@export var biomass_yield: int = 100

var anim_sprite: AnimatedSprite2D
var hit_tween: Tween = null
var base_scale: float = 1.0
var _art_base_scale: Vector2 = Vector2.ONE
var harvested_amount: int = 0

func setup(p_coord: Vector2i, p_max_hp: int = 200, p_biomass_yield: int = 100, frames: SpriteFrames = null) -> void:
	coord = p_coord
	max_health = p_max_hp
	health = max_health
	biomass_yield = p_biomass_yield
	harvested_amount = 0
	position = HexMath.hex_to_pixel(coord)
	z_as_relative = false
	z_index = 22 # Above spawners/tiles, below projectiles

	if anim_sprite == null:
		anim_sprite = AnimatedSprite2D.new()
		add_child(anim_sprite)

	if frames:
		anim_sprite.sprite_frames = frames
		anim_sprite.animation = "default"
		_art_base_scale = HexMath.apply_art_scale(anim_sprite)
		anim_sprite.play()

	# Gentle ambient pulse
	_start_ambient_pulse()
	_update_visual_scale()

func _update_visual_scale() -> void:
	var ratio = clampf(float(health) / float(maxi(1, max_health)), 0.35, 1.0)
	base_scale = 0.6 + ratio * 0.55
	scale = Vector2(base_scale, base_scale)

var is_harvesting: bool = false
var pulse_tween: Tween = null

func _start_ambient_pulse() -> void:
	if pulse_tween and pulse_tween.is_valid():
		pulse_tween.kill()
	pulse_tween = create_tween().set_loops()
	pulse_tween.tween_property(self, "modulate", Color(1.3, 1.3, 1.0, 1.0), 0.7).set_trans(Tween.TRANS_SINE)
	pulse_tween.tween_property(self, "modulate", Color.WHITE, 0.7).set_trans(Tween.TRANS_SINE)

func take_damage(amount: int) -> void:
	if amount <= 0 or health <= 0 or is_harvesting or is_queued_for_deletion():
		return
	var actual_damage = mini(amount, health)
	health -= actual_damage

	# Incremental Biomass yield proportional to damage dealt
	var total_earned = int(floor(float(max_health - health) / float(maxi(1, max_health)) * float(biomass_yield)))
	var payout = total_earned - harvested_amount
	if payout > 0:
		harvested_amount += payout
		harvest_chunk.emit(self, payout)

	if health <= 0:
		is_harvesting = true
		health = 0
		var remaining_yield = biomass_yield - harvested_amount
		if remaining_yield > 0:
			harvested_amount += remaining_yield
			harvest_chunk.emit(self, remaining_yield)
		harvested.emit(self, biomass_yield)
		_play_harvest_shrink()
		return

	_update_visual_scale()

	# Impact flash & wobble
	if anim_sprite:
		if hit_tween and hit_tween.is_valid():
			hit_tween.kill()
		hit_tween = create_tween().set_parallel(true)
		anim_sprite.modulate = Color(2.5, 2.5, 1.2, 1.0)
		hit_tween.tween_property(anim_sprite, "modulate", Color.WHITE, 0.10)
		anim_sprite.scale = Vector2(_art_base_scale.x * 1.25, _art_base_scale.y * 0.80)
		hit_tween.tween_property(anim_sprite, "scale", _art_base_scale, 0.15).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)

func _play_harvest_shrink() -> void:
	if hit_tween and hit_tween.is_valid():
		hit_tween.kill()
	if pulse_tween and pulse_tween.is_valid():
		pulse_tween.kill()

	# Flash golden-green and smoothly shrink down with a pop
	var t = create_tween().set_parallel(true)
	modulate = Color(2.2, 2.4, 1.2, 1.0)
	t.tween_property(self, "scale", Vector2.ZERO, 0.28).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_IN)
	t.tween_property(self, "modulate:a", 0.0, 0.25)
	t.chain().tween_callback(queue_free)

func expire() -> void:
	if is_harvesting:
		return
	is_harvesting = true
	expired.emit(self)
	# Dissolve / shrink away when wave ends unharvested
	var t = create_tween().set_parallel(true)
	t.tween_property(self, "scale", Vector2.ZERO, 0.35).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_IN)
	t.tween_property(self, "modulate:a", 0.0, 0.35)
	t.chain().tween_callback(queue_free)

func serialize() -> Dictionary:
	return {
		"id": get_instance_id(),
		"coord_x": coord.x,
		"coord_y": coord.y,
		"health": health,
		"max_health": max_health,
		"bounty_value": biomass_yield,
		"harvested_amount": harvested_amount,
	}
