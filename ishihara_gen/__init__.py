# """
# Local Ishihara plate generator module.
# This is a fallback implementation when the external generator is not available.
# """

# from dataclasses import dataclass
# from typing import Optional
# from PIL import Image, ImageDraw, ImageFont
# import random


# @dataclass
# class PlateSpec:
#     """Specification for generating an Ishihara plate."""
#     width: int = 512
#     height: int = 512
#     type_idx: int = 1  # 1=protan, 2=deutan, 3=tritan
#     numeral: int = 12
#     rng_seed: Optional[int] = None


# def generate_plate(spec: PlateSpec) -> tuple[Image.Image, dict]:
#     """
#     Generate an Ishihara plate based on the specification.
    
#     Args:
#         spec: PlateSpec object containing generation parameters
        
#     Returns:
#         tuple: (generated_image, metadata_dict)
#     """
#     # Set up random number generator
#     rng = random.Random(spec.rng_seed)
    
#     # Create a simple plate with the numeral
#     img = Image.new('RGB', (spec.width, spec.height), (250, 250, 250))
#     draw = ImageDraw.Draw(img)
    
#     # Draw the numeral in the center
#     try:
#         font_size = min(spec.width, spec.height) // 4
#         font = ImageFont.truetype("arial.ttf", font_size)
#     except:
#         font = ImageFont.load_default()
    
#     text = str(spec.numeral)
#     bbox = draw.textbbox((0, 0), text, font=font)
#     text_width = bbox[2] - bbox[0]
#     text_height = bbox[3] - bbox[1]
    
#     x = (spec.width - text_width) // 2
#     y = (spec.height - text_height) // 2
    
#     # Draw text in a contrasting color
#     draw.text((x, y), text, fill=(0, 0, 0), font=font)
    
#     # Add some random dots around the text for the Ishihara effect
#     for _ in range(100):
#         x_dot = rng.randint(0, spec.width)
#         y_dot = rng.randint(0, spec.height)
#         radius = rng.randint(3, 8)
#         color = (rng.randint(100, 200), rng.randint(100, 200), rng.randint(100, 200))
#         draw.ellipse([x_dot-radius, y_dot-radius, x_dot+radius, y_dot+radius], fill=color)
    
#     metadata = {
#         'source': 'local_fallback',
#         'width': spec.width,
#         'height': spec.height,
#         'type_idx': spec.type_idx,
#         'numeral': spec.numeral,
#         'seed': spec.rng_seed
#     }
    
#     return img, metadata

# """
# Improved Local Ishihara plate generator
# """

# from dataclasses import dataclass
# from typing import Optional
# from PIL import Image, ImageDraw, ImageFont
# import numpy as np
# import random, math


# @dataclass
# class PlateSpec:
#     width: int = 512
#     height: int = 512
#     type_idx: int = 0  # 0=normal, 1=protan, 2=deutan, 3=tritan
#     numeral: int = 12
#     rng_seed: Optional[int] = None
#     dot_count: int = 10000  # more dots for realism


# def generate_plate(spec: PlateSpec) -> tuple[Image.Image, dict]:
#     rng = random.Random(spec.rng_seed)

#     # Base image + numeral mask
#     img = Image.new("RGB", (spec.width, spec.height), (255, 255, 255))
#     mask = Image.new("L", (spec.width, spec.height), 0)
#     draw_mask = ImageDraw.Draw(mask)

#     # Numeral mask
#     try:
#         font_size = min(spec.width, spec.height) // 3
#         font = ImageFont.truetype("arial.ttf", font_size)
#     except Exception:
#         font = ImageFont.load_default()

#     text = str(spec.numeral)
#     bbox = draw_mask.textbbox((0, 0), text, font=font)
#     tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
#     draw_mask.text(((spec.width - tw)//2, (spec.height - th)//2), text, 255, font=font)

#     mask_np = np.array(mask)

#     # Color palettes (with more variation)
#     if spec.type_idx == 1:  # protan
#         fg_base, bg_base = (220, 80, 80), (80, 160, 80)
#     elif spec.type_idx == 2:  # deutan
#         fg_base, bg_base = (240, 120, 80), (80, 130, 160)
#     elif spec.type_idx == 3:  # tritan
#         fg_base, bg_base = (250, 220, 100), (80, 120, 200)
#     else:  # normal
#         fg_base, bg_base = (220, 60, 60), (60, 180, 100)

#     def jitter_color(base):
#         return tuple(
#             max(0, min(255, base[i] + rng.randint(-30, 30)))
#             for i in range(3)
#         )

#     draw = ImageDraw.Draw(img)
#     cx, cy = spec.width // 2, spec.height // 2
#     radius_plate = min(spec.width, spec.height) // 2 - 5

#     for _ in range(spec.dot_count):
#         # place dot inside circle
#         while True:
#             x = rng.randint(0, spec.width - 1)
#             y = rng.randint(0, spec.height - 1)
#             if math.dist((x, y), (cx, cy)) <= radius_plate:
#                 break

#         r = rng.randint(2, 6)  # smaller radius looks more natural
#         if mask_np[y, x] > 128:
#             color = jitter_color(fg_base)
#         else:
#             color = jitter_color(bg_base)

#         draw.ellipse([x - r, y - r, x + r, y + r], fill=color)

#     # Outline circle (optional, makes it look finished)
#     outline = ImageDraw.Draw(img)
#     outline.ellipse(
#         [cx - radius_plate, cy - radius_plate, cx + radius_plate, cy + radius_plate],
#         outline=(100, 100, 100), width=2
#     )

#     metadata = {
#         'source': 'local_fallback',
#         'width': spec.width,
#         'height': spec.height,
#         'type_idx': spec.type_idx,
#         'numeral': spec.numeral,
#         'seed': spec.rng_seed,
#         'dot_count': spec.dot_count,
#     }

#     return img, metadata


"""
Improved Local Ishihara Plate Generator
Matches reference colors for type 1 (Protan), type 2 (Deutan), type 3 (Tritan)
"""

from dataclasses import dataclass
from typing import Optional
from PIL import Image, ImageDraw, ImageFont
import numpy as np
import random, math


@dataclass
class PlateSpec:
    width: int = 512
    height: int = 512
    type_idx: int = 0  # 0=normal, 1=protan, 2=deutan, 3=tritan
    numeral: int = 12
    rng_seed: Optional[int] = None
    dot_count: int = 4000  # optimized for speed


def generate_plate(spec: PlateSpec) -> tuple[Image.Image, dict]:
    rng = random.Random(spec.rng_seed)

    # Base image + numeral mask
    img = Image.new("RGB", (spec.width, spec.height), (255, 255, 255))
    mask = Image.new("L", (spec.width, spec.height), 0)
    draw_mask = ImageDraw.Draw(mask)

    # Numeral mask
    try:
        font_size = min(spec.width, spec.height) // 3
        font = ImageFont.truetype("arial.ttf", font_size)
    except Exception:
        font = ImageFont.load_default()

    text = str(spec.numeral)
    bbox = draw_mask.textbbox((0, 0), text, font=font)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    draw_mask.text(((spec.width - tw)//2, (spec.height - th)//2), text, 255, font=font)

    mask_np = np.array(mask)

    # === Reference-based color palettes ===
    if spec.type_idx == 1:  # Protan (orange numeral, green background)
        fg_base, bg_base = (230, 130, 90), (170, 190, 150)
    elif spec.type_idx == 2:  # Deutan (green numeral, red/orange background)
        fg_base, bg_base = (150, 180, 120), (230, 110, 90)
    elif spec.type_idx == 3:  # Tritan (blue numeral, yellow background)
        fg_base, bg_base = (90, 130, 230), (240, 220, 120)
    else:  # Normal baseline
        fg_base, bg_base = (220, 60, 60), (60, 180, 100)

    def jitter_color(base):
        # Optimized color jittering
        return tuple(
            max(0, min(255, base[i] + rng.randint(-20, 20)))
            for i in range(3)
        )

    draw = ImageDraw.Draw(img)
    cx, cy = spec.width // 2, spec.height // 2
    radius_plate = min(spec.width, spec.height) // 2 - 5

    # Optimized dot generation for speed
    dots = []
    for _ in range(spec.dot_count):
        # place dot inside circle
        while True:
            x = rng.randint(0, spec.width - 1)
            y = rng.randint(0, spec.height - 1)
            if math.dist((x, y), (cx, cy)) <= radius_plate:
                break

        r = rng.randint(3, 8)  # slightly larger for better visibility
        if mask_np[y, x] > 128:
            color = jitter_color(fg_base)
        else:
            color = jitter_color(bg_base)
        
        dots.append((x, y, r, color))
    
    # Batch draw all dots for better performance
    for x, y, r, color in dots:
        draw.ellipse([x - r, y - r, x + r, y + r], fill=color)

    # Optional outline for plate border
    outline = ImageDraw.Draw(img)
    outline.ellipse(
        [cx - radius_plate, cy - radius_plate, cx + radius_plate, cy + radius_plate],
        outline=(100, 100, 100), width=2
    )

    metadata = {
        'source': 'local_fallback',
        'width': spec.width,
        'height': spec.height,
        'type_idx': spec.type_idx,
        'numeral': spec.numeral,
        'seed': spec.rng_seed,
        'dot_count': spec.dot_count,
    }

    return img, metadata


# ============================
# Example usage
# ============================
if __name__ == "__main__":
    for t in [1, 2, 3]:
        spec = PlateSpec(type_idx=t, numeral=9, rng_seed=42)
        plate, meta = generate_plate(spec)
        plate.save(f"plate_type{t}.png")
        print(f"Generated Ishihara plate: type={t}, saved as plate_type{t}.png")
