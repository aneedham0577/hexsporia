"""
Procedural Pixel Art Generator for HexDefense
Generates 32x32 transparent PNG sprites for:
- Enemies (Slimes): Acid, Magma, Void
- Defenses (Towers): UV Sanitizer Turret, Salt Artillery Mortar, Cryo Stasis Pylon
- Core: Nutrient Biomass Nucleus
"""

import math
from pathlib import Path
import pygame

def init_pygame():
    pygame.init()

def create_acid_slime() -> pygame.Surface:
    """Fast, organic green blob with translucent fringe and inner nuclei."""
    surf = pygame.Surface((32, 32), pygame.SRCALPHA)
    cx, cy = 16, 16
    for y in range(32):
        for x in range(32):
            dx = x - cx
            dy = y - cy
            # Deformed blob equation with organic wobble
            angle = math.atan2(dy, dx)
            r = math.sqrt(dx * dx + dy * dy)
            blob_r = 11.5 + 1.8 * math.sin(4 * angle) + 1.2 * math.cos(3 * angle)

            if r <= blob_r:
                if r <= 4:
                    # Bright bioluminescent center
                    surf.set_at((x, y), (180, 255, 120, 255))
                elif r <= 7:
                    # Acid slime body
                    surf.set_at((x, y), (90, 220, 50, 240))
                elif r <= blob_r - 1.5:
                    # Darker outer flesh
                    surf.set_at((x, y), (40, 160, 30, 220))
                else:
                    # Translucent edge
                    surf.set_at((x, y), (20, 100, 20, 160))

    # Add two small glistening eyes/droplets
    surf.set_at((13, 13), (230, 255, 200, 255))
    surf.set_at((19, 13), (230, 255, 200, 255))
    surf.set_at((14, 14), (20, 60, 20, 255))
    surf.set_at((20, 14), (20, 60, 20, 255))
    return surf

def create_magma_slime() -> pygame.Surface:
    """Heavy armored lava slug with molten cracks and rocky crust."""
    surf = pygame.Surface((32, 32), pygame.SRCALPHA)
    cx, cy = 16, 17
    for y in range(32):
        for x in range(32):
            dx = x - cx
            dy = (y - cy) * 1.15  # slightly squashed slug shape
            angle = math.atan2(dy, dx)
            r = math.sqrt(dx * dx + dy * dy)
            blob_r = 12.0 + 1.5 * math.cos(5 * angle)

            if r <= blob_r:
                if r <= 4.5:
                    # White-hot molten core
                    surf.set_at((x, y), (255, 245, 150, 255))
                elif r <= 7.5:
                    # Glowing lava
                    surf.set_at((x, y), (255, 110, 20, 245))
                elif r <= blob_r - 2.0:
                    # Volcanic crust
                    # Crackle pattern based on coordinates
                    if (x * 3 + y * 5) % 7 == 0:
                        surf.set_at((x, y), (255, 160, 30, 255))  # fissure
                    else:
                        surf.set_at((x, y), (90, 35, 25, 240))    # rock
                else:
                    # Outer charred cooling rim
                    surf.set_at((x, y), (45, 20, 20, 200))

    # Molten vents / eyes
    surf.set_at((12, 14), (255, 255, 200, 255))
    surf.set_at((20, 14), (255, 255, 200, 255))
    return surf

def create_void_slime() -> pygame.Surface:
    """Ethereal cosmic spore slime with violet aura and dark antimatter core."""
    surf = pygame.Surface((32, 32), pygame.SRCALPHA)
    cx, cy = 16, 16
    for y in range(32):
        for x in range(32):
            dx = x - cx
            dy = y - cy
            angle = math.atan2(dy, dx)
            r = math.sqrt(dx * dx + dy * dy)
            # 6-fold spore geometry
            blob_r = 11.0 + 2.5 * math.sin(6 * angle)

            if r <= blob_r:
                if r <= 3.5:
                    # Pitch black / deep void singularity
                    surf.set_at((x, y), (25, 10, 40, 255))
                elif r <= 7.0:
                    # Bright neon cosmic magenta
                    surf.set_at((x, y), (200, 70, 240, 240))
                elif r <= blob_r - 1.5:
                    # Deep violet body
                    surf.set_at((x, y), (110, 30, 180, 220))
                else:
                    # Outer ethereal glow
                    surf.set_at((x, y), (160, 60, 220, 150))

    # Void spore speckles
    surf.set_at((16, 11), (255, 180, 255, 255))
    surf.set_at((12, 18), (240, 150, 255, 240))
    surf.set_at((20, 18), (240, 150, 255, 240))
    return surf

def create_uv_turret() -> pygame.Surface:
    """UV Sanitizer Turret: hexagonal base, swivel mount, glowing cyan UV crystal emitter."""
    surf = pygame.Surface((32, 32), pygame.SRCALPHA)

    # 1. Base pedestal (metallic dark slate)
    pygame.draw.circle(surf, (50, 60, 75, 255), (16, 21), 10)
    pygame.draw.circle(surf, (80, 95, 115, 255), (16, 20), 8)
    pygame.draw.circle(surf, (30, 40, 50, 255), (16, 20), 8, 1)

    # 2. Turret housing & mount
    pygame.draw.rect(surf, (110, 125, 145, 255), (11, 12, 10, 9), border_radius=2)
    pygame.draw.rect(surf, (40, 50, 65, 255), (11, 12, 10, 9), 1, border_radius=2)

    # 3. Dual UV focusing lenses / emitter barrels
    pygame.draw.rect(surf, (70, 85, 105, 255), (12, 6, 3, 7))
    pygame.draw.rect(surf, (70, 85, 105, 255), (17, 6, 3, 7))

    # 4. Glowing UV cyan crystals on tips
    surf.set_at((13, 5), (120, 240, 255, 255))
    surf.set_at((13, 6), (50, 210, 255, 255))
    surf.set_at((18, 5), (120, 240, 255, 255))
    surf.set_at((18, 6), (50, 210, 255, 255))

    # Center power cell
    pygame.draw.circle(surf, (0, 230, 255, 255), (16, 16), 2)
    return surf

def create_salt_artillery() -> pygame.Surface:
    """Chemical Salt Artillery: fortified industrial base, wide bore mortar barrel."""
    surf = pygame.Surface((32, 32), pygame.SRCALPHA)

    # Fortified octagonal plate
    pygame.draw.rect(surf, (70, 60, 50, 255), (6, 17, 20, 11), border_radius=3)
    pygame.draw.rect(surf, (110, 95, 75, 255), (8, 18, 16, 8), border_radius=2)

    # Warning hazard hash marks
    surf.set_at((9, 24), (220, 180, 30, 255))
    surf.set_at((13, 24), (220, 180, 30, 255))
    surf.set_at((17, 24), (220, 180, 30, 255))
    surf.set_at((21, 24), (220, 180, 30, 255))

    # Heavy mortar barrel angled up
    pygame.draw.rect(surf, (85, 80, 80, 255), (11, 7, 10, 12), border_radius=1)
    pygame.draw.rect(surf, (40, 35, 35, 255), (11, 7, 10, 12), 1, border_radius=1)

    # Cannon muzzle / bore opening
    pygame.draw.ellipse(surf, (25, 20, 20, 255), (12, 5, 8, 4))
    pygame.draw.ellipse(surf, (240, 170, 40, 255), (13, 6, 6, 2))  # Ember glow inside
    return surf

def create_cryo_pylon() -> pygame.Surface:
    """Cryo Bio-Stasis Pylon: high-tech obelisk emitter with floating ice crystals."""
    surf = pygame.Surface((32, 32), pygame.SRCALPHA)

    # Ring base
    pygame.draw.ellipse(surf, (50, 65, 85, 255), (7, 21, 18, 8))
    pygame.draw.ellipse(surf, (80, 120, 160, 255), (9, 22, 14, 5))

    # Stepped spire structure
    pygame.draw.polygon(surf, (90, 140, 190, 255), [(16, 5), (12, 23), (20, 23)])
    pygame.draw.polygon(surf, (150, 210, 255, 255), [(16, 5), (14, 23), (18, 23)])
    pygame.draw.polygon(surf, (40, 60, 90, 255), [(16, 5), (12, 23), (20, 23)], 1)

    # Floating sub-zero resonator crystal
    pygame.draw.polygon(surf, (220, 245, 255, 255), [(16, 2), (19, 6), (16, 10), (13, 6)])
    pygame.draw.polygon(surf, (80, 190, 255, 255), [(16, 2), (19, 6), (16, 10), (13, 6)], 1)

    # Cryo frost nodes
    surf.set_at((8, 14), (160, 230, 255, 220))
    surf.set_at((23, 14), (160, 230, 255, 220))
    surf.set_at((10, 9), (200, 240, 255, 180))
    surf.set_at((21, 9), (200, 240, 255, 180))
    return surf

def create_core_nucleus() -> pygame.Surface:
    """Nutrient Biomass Nucleus: pulsing organic incubator with protective energy shield."""
    surf = pygame.Surface((32, 32), pygame.SRCALPHA)
    cx, cy = 16, 16

    # 1. Outer containment energy ring
    for angle_deg in range(0, 360, 15):
        rad = math.radians(angle_deg)
        px = int(cx + 13.5 * math.cos(rad))
        py = int(cy + 13.5 * math.sin(rad))
        if 0 <= px < 32 and 0 <= py < 32:
            surf.set_at((px, py), (90, 180, 255, 190))

    # 2. Organic core orb
    for y in range(32):
        for x in range(32):
            r = math.hypot(x - cx, y - cy)
            if r <= 10.5:
                if r <= 3.5:
                    surf.set_at((x, y), (255, 255, 240, 255))  # Bright pure nucleus
                elif r <= 7.0:
                    surf.set_at((x, y), (255, 180, 40, 245))   # Nutrient amber
                elif r <= 10.0:
                    surf.set_at((x, y), (180, 60, 50, 230))    # Protective membrane
                else:
                    surf.set_at((x, y), (80, 20, 40, 170))

    # Organelle accents
    surf.set_at((13, 13), (255, 255, 200, 255))
    surf.set_at((19, 14), (255, 230, 120, 255))
    surf.set_at((15, 19), (255, 220, 100, 255))
    return surf

def generate_all(output_dir: Path | str = "sprites"):
    """Generates and writes all sprites to the specified directory."""
    init_pygame()
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)

    generators = {
        "slime_acid.png": create_acid_slime,
        "slime_magma.png": create_magma_slime,
        "slime_void.png": create_void_slime,
        "tower_turret.png": create_uv_turret,
        "tower_artillery.png": create_salt_artillery,
        "tower_pylon.png": create_cryo_pylon,
        "core_nucleus.png": create_core_nucleus,
    }

    print(f"Generating {len(generators)} sprites into {out.resolve()}...")
    for filename, fn in generators.items():
        surf = fn()
        dest = out / filename
        pygame.image.save(surf, str(dest))
        print(f"  -> Saved {filename} ({surf.get_width()}x{surf.get_height()})")

    print("Sprite generation complete!")

if __name__ == "__main__":
    generate_all()

