class_name HexMath
extends RefCounted

const SQRT3 = 1.7320508075688772

# Standard Pointy-topped neighbor vectors in axial (q, r) coordinates:
# (1, 0) East, (0, 1) South-East, (-1, 1) South-West,
# (-1, 0) West, (0, -1) North-West, (1, -1) North-East
const DIRECTIONS: Array[Vector2i] = [
	Vector2i(1, 0),
	Vector2i(0, 1),
	Vector2i(-1, 1),
	Vector2i(-1, 0),
	Vector2i(0, -1),
	Vector2i(1, -1)
]

# Standard HexDefense base tile radius in pixels (32px tall hex)
const DEFAULT_HEX_RADIUS: float = 16.0

## Fallback authored frame size when a texture isn't available yet.
## Keep in sync with python/sprite_config.py FRAME_PX (export.py --size N updates both).
const SPRITE_FRAME_PX: float = 256.0
## CanvasItem filter for scaled art. Sync via python/export.py --filter (1=NEAREST, 2=LINEAR).
const ART_TEXTURE_FILTER: int = 2

## Center-to-center distance between adjacent hex tiles: sqrt(3) * radius (~27.7128px for radius=16.0)
const HEX_STEP_DISTANCE: float = SQRT3 * DEFAULT_HEX_RADIUS

## Fixed world size for a full-hex sprite (viewport units). Independent of texture resolution / DPI.
static func art_world_diameter() -> float:
	return DEFAULT_HEX_RADIUS * 2.0

## Scale a frame of `frame_px` texture pixels down to art_world_diameter().
static func sprite_world_scale_for_px(frame_px: float) -> float:
	return art_world_diameter() / maxf(1.0, frame_px)

static func sprite_world_scale() -> float:
	return sprite_world_scale_for_px(SPRITE_FRAME_PX)

static func art_scale_for_px(frame_px: float, mult_x: float = 1.0, mult_y: float = 1.0) -> Vector2:
	var s := sprite_world_scale_for_px(frame_px)
	return Vector2(s * mult_x, s * mult_y)

## Fallback when texture size is unknown — prefers configured SPRITE_FRAME_PX.
static func art_scale(mult_x: float = 1.0, mult_y: float = 1.0) -> Vector2:
	return art_scale_for_px(SPRITE_FRAME_PX, mult_x, mult_y)

static func texture_frame_px(tex: Texture2D, hframes: int = 1, vframes: int = 1) -> float:
	if tex == null:
		return SPRITE_FRAME_PX
	# AtlasTexture.get_size() is the region size; sheet textures use hframes/vframes.
	var sz := tex.get_size()
	var fw := sz.x / float(maxi(1, hframes))
	var fh := sz.y / float(maxi(1, vframes))
	return maxf(1.0, maxf(fw, fh))

static func canvas_item_frame_px(item: CanvasItem) -> float:
	if item is Sprite2D:
		var spr := item as Sprite2D
		if spr.texture:
			return texture_frame_px(spr.texture, spr.hframes, spr.vframes)
	elif item is AnimatedSprite2D:
		var anim_spr := item as AnimatedSprite2D
		if anim_spr.sprite_frames:
			var anim_name := anim_spr.animation
			if String(anim_name).is_empty():
				var names := anim_spr.sprite_frames.get_animation_names()
				if names.size() > 0:
					anim_name = names[0]
			if anim_spr.sprite_frames.has_animation(anim_name):
				var tex := anim_spr.sprite_frames.get_frame_texture(anim_name, 0)
				if tex:
					return texture_frame_px(tex)
	return SPRITE_FRAME_PX

## Apply configured art texture filter (nearest or linear from export --filter).
static func apply_art_texture_filter(item: CanvasItem) -> void:
	if item:
		item.texture_filter = ART_TEXTURE_FILTER as CanvasItem.TextureFilter

## Fit a Sprite2D / AnimatedSprite2D to hex diameter from its actual texture frame size.
## Returns the applied scale. Safe to call after texture / sprite_frames are assigned.
static func apply_art_scale(item: CanvasItem, mult_x: float = 1.0, mult_y: float = 1.0) -> Vector2:
	var v := art_scale_for_px(canvas_item_frame_px(item), mult_x, mult_y)
	if item is Node2D:
		(item as Node2D).scale = v
	apply_art_texture_filter(item)
	return v

## Inradius (perpendicular distance from center to each flat edge): sqrt(3)/2 * radius (~13.8564px)
const HEX_INRADIUS: float = (SQRT3 / 2.0) * DEFAULT_HEX_RADIUS

## Converts distance in tiles (where 1.0 tile = center-to-center step distance) to pixels
static func tiles_to_pixel_dist(tiles: float, radius: float = DEFAULT_HEX_RADIUS) -> float:
	return tiles * (SQRT3 * radius)

## Converts distance in pixels to tiles
static func pixel_to_tiles_dist(pixels: float, radius: float = DEFAULT_HEX_RADIUS) -> float:
	return pixels / (SQRT3 * radius)

## Computes the corner vertex radius for a hexagonal Line2D indicator
## so that its flat edges align flush with the tile boundaries at range_tiles distance.
## (Formula: flat_edge_dist / cos(30 deg) = 2.0 * range_tiles * radius)
static func range_to_indicator_radius(range_tiles: float, radius: float = DEFAULT_HEX_RADIUS) -> float:
	return 2.0 * range_tiles * radius

## Axial distance between two hex coordinates (cube coordinate Manhattan metric / 2)
static func hex_distance(a: Vector2i, b: Vector2i = Vector2i.ZERO) -> int:
	var dq = a.x - b.x
	var dr = a.y - b.y
	return int((abs(dq) + abs(dq + dr) + abs(dr)) / 2)

## Returns the 6 adjacent axial neighbor coordinates of a hex
static func get_neighbors(coord: Vector2i) -> Array[Vector2i]:
	var result: Array[Vector2i] = []
	for d in DIRECTIONS:
		result.append(coord + d)
	return result

## Converts axial (q, r) coordinate to 2D pixel position
static func hex_to_pixel(coord: Vector2i, radius: float = DEFAULT_HEX_RADIUS) -> Vector2:
	var q = coord.x
	var r = coord.y
	var x = radius * (SQRT3 * q + (SQRT3 / 2.0) * r)
	var y = radius * 1.5 * r
	return Vector2(x, y)

## Converts 2D pixel position to nearest axial (q, r) hex coordinate
static func pixel_to_hex(pos: Vector2, radius: float = DEFAULT_HEX_RADIUS) -> Vector2i:
	var x = pos.x / radius
	var y = pos.y / radius
	var q_frac = (SQRT3 / 3.0) * x - (1.0 / 3.0) * y
	var r_frac = (2.0 / 3.0) * y
	var s_frac = -q_frac - r_frac

	var rq = roundi(q_frac)
	var rr = roundi(r_frac)
	var rs = roundi(s_frac)

	var q_diff = abs(rq - q_frac)
	var r_diff = abs(rr - r_frac)
	var s_diff = abs(rs - s_frac)

	if q_diff > r_diff and q_diff > s_diff:
		rq = -rr - rs
	elif r_diff > s_diff:
		rr = -rq - rs

	return Vector2i(rq, rr)

## Directional rotation angle in degrees for path connectors between u and v
static func get_edge_angle(u: Vector2i, v: Vector2i) -> float:
	var du = v - u
	match du:
		Vector2i(1, 0): return 0.0        # East
		Vector2i(0, 1): return 60.0       # South-East
		Vector2i(-1, 1): return 120.0     # South-West
		Vector2i(-1, 0): return 180.0     # West
		Vector2i(0, -1): return 240.0     # North-West
		Vector2i(1, -1): return 300.0     # North-East
		_: return 0.0
