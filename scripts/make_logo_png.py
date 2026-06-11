"""Render logo-courthouse as a transparent-background PNG using Pillow."""
from PIL import Image, ImageDraw

SIZE = 512  # output size
S = SIZE / 64  # scale factor from 64-unit SVG viewBox

def px(v):
    return int(round(v * S))

# Transparent canvas (RGBA)
img = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))

# --- Rounded-square tile with vertical gradient (#1e3a8a -> #0c4a6e) ---
def lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))

top = (0x1e, 0x3a, 0x8a)
bot = (0x0c, 0x4a, 0x6e)

tile_x0, tile_y0 = px(4), px(4)
tile_x1, tile_y1 = px(60), px(60)
tile_w = tile_x1 - tile_x0
tile_h = tile_y1 - tile_y0
radius = px(14)

# Build vertical gradient strip
grad = Image.new("RGB", (1, tile_h))
for y in range(tile_h):
    grad.putpixel((0, y), lerp(top, bot, y / max(1, tile_h - 1)))
grad = grad.resize((tile_w, tile_h))

# Rounded-rect alpha mask
mask = Image.new("L", (tile_w, tile_h), 0)
mdraw = ImageDraw.Draw(mask)
mdraw.rounded_rectangle((0, 0, tile_w - 1, tile_h - 1), radius=radius, fill=255)

tile = Image.new("RGBA", (tile_w, tile_h), (0, 0, 0, 0))
tile.paste(grad, (0, 0), mask)
img.paste(tile, (tile_x0, tile_y0), tile)

draw = ImageDraw.Draw(img)
WHITE = (255, 255, 255, 255)
WHITE_95 = (255, 255, 255, int(255 * 0.95))
WHITE_75 = (255, 255, 255, int(255 * 0.75))
ACCENT = (0x22, 0xd3, 0xee, 255)

# --- Roof triangle: (14,24)-(32,13)-(50,24) ---
draw.polygon([(px(14), px(24)), (px(32), px(13)), (px(50), px(24))], fill=WHITE)

# --- Roof base: rect 13,24 w=38 h=3, rx=1.5 ---
draw.rounded_rectangle((px(13), px(24), px(13 + 38), px(24 + 3)), radius=px(1.5), fill=WHITE)

# --- Pillars: 4 cols at x=17,25,35,43, y=29, w=4 h=18 ---
for x in (17, 25, 35, 43):
    draw.rectangle((px(x), px(29), px(x + 4), px(29 + 18)), fill=WHITE_95)

# --- Steps ---
draw.rounded_rectangle((px(13), px(48), px(13 + 38), px(48 + 3)), radius=px(1.5), fill=WHITE)
draw.rounded_rectangle((px(11), px(51.5), px(11 + 42), px(51.5 + 3)), radius=px(1.5), fill=WHITE_75)

# --- Accent dot at (32,19) r=1.8 ---
cx, cy, r = px(32), px(19), px(1.8)
draw.ellipse((cx - r, cy - r, cx + r, cy + r), fill=ACCENT)

out = "/tmp/logo-courthouse.png"
img.save(out, "PNG", optimize=True)
print("Saved:", out, img.size)
