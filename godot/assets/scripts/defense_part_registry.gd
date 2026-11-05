class_name DefensePartRegistry
extends RefCounted

## Universal 3-Part Modular Visual Assembly System:
## 1. BASE: Ground hex mount
## 2. CHASSIS HEAD: Center swivel head of base archetype (Turret, Artillery, Pylon)
## 3. LEFT MODULE: Outrigger module representing Donor 1 (Merge Level 2+)
## 4. RIGHT MODULE: Outrigger module representing Donor 2 (Merge Level 3)
##
## This system scales cleanly to N archetypes without hand-coding N^3 combinations.
## Any combination of Base + Donor 1 + Donor 2 generates a distinct, non-overlapping composite!

enum Slot {
	BASE_MOUNT,
	CENTER_HEAD,
	MODULE_LEFT,
	MODULE_RIGHT
}

# Texture paths for Core Swivel Heads (Slot: CENTER_HEAD)
const HEAD_TEXTURES: Dictionary = {
	0: "res://assets/sprites/tower_turret_idle/sheet.png",
	1: "res://assets/sprites/tower_artillery_idle/sheet.png",
	2: "res://assets/sprites/tower_pylon_idle/sheet.png",
	3: "res://assets/sprites/tower_tesla/sheet.png",
	4: "res://assets/sprites/tower_flak/sheet.png",
}

# Texture paths for Left Modular Pods (Slot: MODULE_LEFT)
const MODULE_LEFT_TEXTURES: Dictionary = {
	0: "res://assets/sprites/part_module_armored_wing_l/sheet.png", # Turret: Ammo drum & feed chute
	1: "res://assets/sprites/part_module_rocket_pod_l/sheet.png",   # Artillery: Micro-rocket silo
	2: "res://assets/sprites/part_module_energy_wing_l/sheet.png",  # Pylon: Prismatic emerald crystal
	3: "res://assets/sprites/part_module_tesla_coil_l/sheet.png",  # Tesla: Toroidal induction spark coil
	4: "res://assets/sprites/part_module_flak_drum_l/sheet.png",    # Flak: Heavy rotary canister drum
}

# Texture paths for Right Modular Pods (Slot: MODULE_RIGHT)
const MODULE_RIGHT_TEXTURES: Dictionary = {
	0: "res://assets/sprites/part_module_armored_wing_r/sheet.png", # Turret: Angular ballistic mantlet shield
	1: "res://assets/sprites/part_module_rocket_pod_r/sheet.png",   # Artillery: Radar tracking dish
	2: "res://assets/sprites/part_module_energy_wing_r/sheet.png",  # Pylon: Dual capacitor cells
	3: "res://assets/sprites/part_module_tesla_rod_r/sheet.png",   # Tesla: Grounding discharge needle
	4: "res://assets/sprites/part_module_flak_shield_r/sheet.png",  # Flak: Recoil compensator brake shield
}

# Ground mount textures
const BASE_MOUNT_STANDARD: String = "res://assets/sprites/part_foundation_standard/sheet.png"
const BASE_MOUNT_REINFORCED: String = "res://assets/sprites/part_foundation_reinforced/sheet.png"

## Resolves the 3-part composite assembly for any defense attribute vector
static func resolve_composite(attr: DefenseAttributes) -> Dictionary:
	var result: Dictionary = {
		Slot.BASE_MOUNT: null,
		Slot.CENTER_HEAD: null,
		Slot.MODULE_LEFT: null,
		Slot.MODULE_RIGHT: null,
	}

	# 1. Base Ground Mount: Standard for Tier 1-2, Heavy Reinforced for Tier 3
	var mount_path = BASE_MOUNT_REINFORCED if attr.merge_level >= 3 else BASE_MOUNT_STANDARD
	result[Slot.BASE_MOUNT] = {
		"id": "mount_" + ("reinforced" if attr.merge_level >= 3 else "standard"),
		"path": mount_path,
		"z_index": 20,
		"hframes": 20
	}

	# 2. Center Swivel Head: Directly anchored by the Base Archetype
	var head_path = HEAD_TEXTURES.get(attr.base_archetype, HEAD_TEXTURES[0])
	result[Slot.CENTER_HEAD] = {
		"id": "head_" + str(attr.base_archetype),
		"path": head_path,
		"z_index": 23,
		"hframes": 20
	}

	# 3. Left Module: Displayed if Donor 1 is attached (Tier 2+)
	if attr.donor_1 != -1 and MODULE_LEFT_TEXTURES.has(attr.donor_1):
		result[Slot.MODULE_LEFT] = {
			"id": "mod_left_" + str(attr.donor_1),
			"path": MODULE_LEFT_TEXTURES[attr.donor_1],
			"z_index": 24,
			"hframes": 20
		}

	# 4. Right Module: Displayed if Donor 2 is attached (Tier 3)
	if attr.donor_2 != -1 and MODULE_RIGHT_TEXTURES.has(attr.donor_2):
		result[Slot.MODULE_RIGHT] = {
			"id": "mod_right_" + str(attr.donor_2),
			"path": MODULE_RIGHT_TEXTURES[attr.donor_2],
			"z_index": 24,
			"hframes": 20
		}

	return result
