class_name DefensePartRegistry
extends RefCounted

## Shared defense accent palette; range previews and placed defenses use the same hues.
const TYPE_COLORS := [
	Color("00e5ff"), # Turret: cyan
	Color("f97316"), # Artillery: orange
	Color("00e676"), # Pylon: green
	Color("b388ff"), # Tesla: violet
	Color("f59e0b"), # Flak: amber
]

static func get_type_color(defense_type: int, alpha: float = 0.9) -> Color:
	var color: Color = TYPE_COLORS[defense_type] if defense_type in range(TYPE_COLORS.size()) else TYPE_COLORS[0]
	color.a = alpha
	return color

## Universal 4-Part Modular Visual Assembly System:
## 1. BASE: Ground hex mount
## 2. CHASSIS HEAD: Center swivel head of base archetype (Turret, Artillery, Pylon)
## 3. LEFT MODULE: Outrigger module representing Donor 1 (Tier 2+)
## 4. RIGHT MODULE: Outrigger module representing Donor 2 (Tier 3)
##
## This system scales cleanly to N archetypes without hand-coding N^3 combinations.
## Any combination of Base + Donor 1 + Donor 2 generates a distinct, non-overlapping composite!

enum Slot {
	BASE_MOUNT,
	CENTER_HEAD,
	MODULE_LEFT,
	MODULE_RIGHT
}

# Texture paths for Swivel heads by defense type and tier [type][tier]
# Tier 1: Standard, Tier 2: Reinforced, Tier 3: Heavy / Overcharged
const HEAD_TIER_TEXTURES: Dictionary = {
	0: { # Turret
		1: "res://assets/sprites/tower_turret_lvl1/sheet.png",
		2: "res://assets/sprites/tower_turret_lvl2/sheet.png",
		3: "res://assets/sprites/tower_turret_lvl3/sheet.png",
	},
	1: { # Artillery
		1: "res://assets/sprites/tower_artillery_lvl1/sheet.png",
		2: "res://assets/sprites/tower_artillery_lvl2/sheet.png",
		3: "res://assets/sprites/tower_artillery_lvl3/sheet.png",
	},
	2: { # Pylon
		1: "res://assets/sprites/tower_pylon_lvl1/sheet.png",
		2: "res://assets/sprites/tower_pylon_lvl2/sheet.png",
		3: "res://assets/sprites/tower_pylon_lvl3/sheet.png",
	},
	3: { # Tesla
		1: "res://assets/sprites/tower_tesla_lvl1/sheet.png",
		2: "res://assets/sprites/tower_tesla_lvl2/sheet.png",
		3: "res://assets/sprites/tower_tesla_lvl3/sheet.png",
	},
	4: { # Flak
		1: "res://assets/sprites/tower_flak_lvl1/sheet.png",
		2: "res://assets/sprites/tower_flak_lvl2/sheet.png",
		3: "res://assets/sprites/tower_flak_lvl3/sheet.png",
	},
}

# Left Modular Pods (Donor 1): 2 Levels (Level 1 for Tier 2 defense, Level 2 for Tier 3 defense)
const MODULE_LEFT_STAGE_TEXTURES: Dictionary = {
	0: { # Turret: Ammo Link
		1: "res://assets/sprites/part_module_turret_l_lvl1/sheet.png",
		2: "res://assets/sprites/part_module_turret_l_lvl2/sheet.png",
	},
	1: { # Artillery: External Rocket Mortar Pod
		1: "res://assets/sprites/part_module_artillery_l_lvl1/sheet.png",
		2: "res://assets/sprites/part_module_artillery_l_lvl2/sheet.png",
	},
	2: { # Pylon: Focusing Crystal Calipers
		1: "res://assets/sprites/part_module_pylon_l_lvl1/sheet.png",
		2: "res://assets/sprites/part_module_pylon_l_lvl2/sheet.png",
	},
	3: { # Tesla: Copper-wound Spark Tower
		1: "res://assets/sprites/part_module_tesla_l_lvl1/sheet.png",
		2: "res://assets/sprites/part_module_tesla_l_lvl2/sheet.png",
	},
	4: { # Flak: Rotary Shell Hopper
		1: "res://assets/sprites/part_module_flak_l_lvl1/sheet.png",
		2: "res://assets/sprites/part_module_flak_l_lvl2/sheet.png",
	},
}

# Right Modular Pods (Donor 2): 1 Level (Capstone Tier 3 attachment)
const MODULE_RIGHT_TEXTURES: Dictionary = {
	0: "res://assets/sprites/part_module_turret_r_lvl1/sheet.png",    # Turret: Ballistic Mantlet with Optic Pod
	1: "res://assets/sprites/part_module_artillery_r_lvl1/sheet.png", # Artillery: Parabolic Radar Dish & Mast
	2: "res://assets/sprites/part_module_pylon_r_lvl1/sheet.png",     # Pylon: Plasma Reactor Column & Conduits
	3: "res://assets/sprites/part_module_tesla_r_lvl1/sheet.png",     # Tesla: Articulated Grounding Surge Claw
	4: "res://assets/sprites/part_module_flak_r_lvl1/sheet.png",      # Flak: Multi-Tier Blast Baffle Shield
}

# Ground mount textures by Archetype and Level [archetype][level]
const BASE_TIER_TEXTURES: Dictionary = {
	0: { # Turret: Carbon-steel hex mount with ball-bearing raceway & cyan accents
		1: "res://assets/sprites/part_foundation_turret_lvl1/sheet.png",
		2: "res://assets/sprites/part_foundation_turret_lvl2/sheet.png",
		3: "res://assets/sprites/part_foundation_turret_lvl3/sheet.png",
	},
	1: { # Artillery: Heavy stone/charcoal foundation with hydraulic recoil spades
		1: "res://assets/sprites/part_foundation_artillery_lvl1/sheet.png",
		2: "res://assets/sprites/part_foundation_artillery_lvl2/sheet.png",
		3: "res://assets/sprites/part_foundation_artillery_lvl3/sheet.png",
	},
	2: { # Pylon: Dark obsidian resonance matrix with emerald circuit conduits
		1: "res://assets/sprites/part_foundation_pylon_lvl1/sheet.png",
		2: "res://assets/sprites/part_foundation_pylon_lvl2/sheet.png",
		3: "res://assets/sprites/part_foundation_pylon_lvl3/sheet.png",
	},
	3: { # Tesla: High-voltage grounding platform with Faraday grid & spark terminals
		1: "res://assets/sprites/part_foundation_tesla_lvl1/sheet.png",
		2: "res://assets/sprites/part_foundation_tesla_lvl2/sheet.png",
		3: "res://assets/sprites/part_foundation_tesla_lvl3/sheet.png",
	},
	4: { # Flak: Treadplate hex with spent brass casing grates & blast deflectors
		1: "res://assets/sprites/part_foundation_flak_lvl1/sheet.png",
		2: "res://assets/sprites/part_foundation_flak_lvl2/sheet.png",
		3: "res://assets/sprites/part_foundation_flak_lvl3/sheet.png",
	},
}

# Universal fallback ground mounts
const BASE_MOUNTS: Dictionary = {
	1: "res://assets/sprites/part_foundation_standard/sheet.png",
	2: "res://assets/sprites/part_foundation_mid/sheet.png",
	3: "res://assets/sprites/part_foundation_reinforced/sheet.png",
}

# Legacy fallbacks
const HEAD_TEXTURES: Dictionary = {
	0: "res://assets/sprites/ui_icon_tower_turret/sheet.png",
	1: "res://assets/sprites/ui_icon_tower_artillery/sheet.png",
	2: "res://assets/sprites/ui_icon_tower_pylon/sheet.png",
	3: "res://assets/sprites/ui_icon_tower_tesla/sheet.png",
	4: "res://assets/sprites/ui_icon_tower_flak/sheet.png",
}

## Resolves the 3-part composite assembly for any defense attribute vector
static func resolve_composite(attr: DefenseAttributes) -> Dictionary:
	var result: Dictionary = {
		Slot.BASE_MOUNT: null,
		Slot.CENTER_HEAD: null,
		Slot.MODULE_LEFT: null,
		Slot.MODULE_RIGHT: null,
	}

	var tier = clampi(attr.tier, 1, 3)

	# 1. Base Ground Mount: Evolving Tier 1 -> 2 -> 3 customized to the Base Archetype
	var base_dict: Dictionary = BASE_TIER_TEXTURES.get(attr.base_archetype, BASE_TIER_TEXTURES[0])
	var mount_path: String = base_dict.get(tier, BASE_MOUNTS.get(tier, BASE_MOUNTS[1]))
	result[Slot.BASE_MOUNT] = {
		"id": "mount_" + str(attr.base_archetype) + "_lvl" + str(tier),
		"path": mount_path,
		"z_index": 20,
		"hframes": 1, # Foundations stay locked — never idle-animate the tile.
	}

	# 2. Center Swivel Head: Directly anchored by the Base Archetype across Tiers 1 -> 2 -> 3
	var head_dict: Dictionary = HEAD_TIER_TEXTURES.get(attr.base_archetype, HEAD_TIER_TEXTURES[0])
	var head_path: String = head_dict.get(tier, head_dict[1])
	result[Slot.CENTER_HEAD] = {
		"id": "head_" + str(attr.base_archetype) + "_lvl" + str(tier),
		"path": head_path,
		"z_index": 23,
		"hframes": 20, # Soft centered pulse strip only.
	}

	# 3. Left Module (Donor 1): 2 Levels (L1 for Tier 2 defense, L2 for Tier 3 defense)
	if attr.donor_1 != -1 and MODULE_LEFT_STAGE_TEXTURES.has(attr.donor_1):
		var module_stage = 1 if tier <= 2 else 2
		var left_tex = MODULE_LEFT_STAGE_TEXTURES[attr.donor_1].get(module_stage, MODULE_LEFT_STAGE_TEXTURES[attr.donor_1][1])
		result[Slot.MODULE_LEFT] = {
			"id": "mod_left_" + str(attr.donor_1) + "_lvl" + str(module_stage),
			"path": left_tex,
			"z_index": 24,
			"hframes": 1,
		}

	# 4. Right Module (Donor 2): 1 Level (Displayed only at Tier 3 max merge)
	if attr.donor_2 != -1 and MODULE_RIGHT_TEXTURES.has(attr.donor_2):
		result[Slot.MODULE_RIGHT] = {
			"id": "mod_right_" + str(attr.donor_2) + "_lvl1",
			"path": MODULE_RIGHT_TEXTURES[attr.donor_2],
			"z_index": 24,
			"hframes": 1,
		}

	return result

static func build_composite_sprites(
	attrs: DefenseAttributes,
	base_parent: Node2D,
	head_parent: Node2D,
	randomize_frame: bool = false,
) -> Dictionary:
	var sprites: Dictionary = {}
	var resolved := resolve_composite(attrs)
	for slot_idx in [
		Slot.BASE_MOUNT,
		Slot.CENTER_HEAD,
		Slot.MODULE_LEFT,
		Slot.MODULE_RIGHT,
	]:
		var def = resolved.get(slot_idx)
		if def == null or not ResourceLoader.exists(def["path"]):
			continue
		var spr := Sprite2D.new()
		spr.name = "Part_" + def["id"]
		spr.texture = load(def["path"])
		spr.hframes = def["hframes"]
		spr.frame = (randi() % def["hframes"]) if (randomize_frame and def["hframes"] > 1) else 0
		HexMath.apply_art_scale(spr)
		spr.z_index = def["z_index"]
		spr.set_meta("part_id", def["id"])
		if slot_idx == Slot.BASE_MOUNT:
			base_parent.add_child(spr)
		else:
			head_parent.add_child(spr)
		sprites[slot_idx] = spr
	return sprites

static func step_idle_frames(nodes: Array, steps: int) -> void:
	if steps <= 0:
		return
	for node in nodes:
		if is_instance_valid(node) and node is Sprite2D and node.hframes > 1:
			node.frame = (node.frame + steps) % node.hframes
