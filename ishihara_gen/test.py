# from PIL import Image, ImageDraw, ImageFont
# import random
# import numpy as np

# def generate_ishihara_plate(text="12", size=512, dot_count=4000, seed=42):
#     rng = random.Random(seed)
    
#     # Create blank image and mask
#     img = Image.new("RGB", (size, size), (255, 255, 255))
#     mask = Image.new("L", (size, size), 0)
#     draw_mask = ImageDraw.Draw(mask)
    
#     # Draw numeral mask (white on black)
#     try:
#         font = ImageFont.truetype("arial.ttf", size // 3)
#     except:
#         font = ImageFont.load_default()
#     w, h = draw_mask.textbbox((0, 0), text, font=font)[2:]
#     draw_mask.text(((size - w)//2, (size - h)//2), text, 255, font=font)
    
#     # Convert mask to numpy array for pixel lookup
#     mask_np = np.array(mask)
    
#     draw = ImageDraw.Draw(img)
#     for _ in range(dot_count):
#         r = rng.randint(4, 12)  # dot radius
#         x, y = rng.randint(0, size), rng.randint(0, size)
        
#         if mask_np[y % size, x % size] > 128:
#             # Inside numeral → "foreground" color
#             color = (rng.randint(200, 255), rng.randint(80, 120), rng.randint(80, 120))  # reddish
#         else:
#             # Background → "background" color
#             color = (rng.randint(80, 120), rng.randint(180, 240), rng.randint(80, 120))  # greenish
        
#         draw.ellipse([x-r, y-r, x+r, y+r], fill=color)
    
#     return img

# # Example usage
# plate = generate_ishihara_plate("5", size=512, dot_count=2500, seed=1234)
# plate.save("ishihara_5.png")
