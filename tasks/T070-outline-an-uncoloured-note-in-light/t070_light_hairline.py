"""Renders T070's choice: an uncoloured note in light, as it is today and
with a hairline, with and without the Card's shadow, beside coloured
notes for reference. Same Pillow approach as F121's f121_palette.py."""
from PIL import Image, ImageDraw, ImageFilter, ImageFont

OUT = ("/tmp/claude-1000/{keepclone}-agent1/"
       "4869794d-a8ac-4f11-b0c4-022ebeafe7ba/scratchpad/"
       "t070-light-hairline.png")
FONT_DIR = "/usr/share/fonts/truetype/roboto/unhinted/RobotoTTF/"
row_title = ImageFont.truetype(FONT_DIR + "Roboto-Medium.ttf", 24)
card_title = ImageFont.truetype(FONT_DIR + "Roboto-Medium.ttf", 26)
card_body = ImageFont.truetype(FONT_DIR + "Roboto-Regular.ttf", 23)
small = ImageFont.truetype(FONT_DIR + "Roboto-Regular.ttf", 20)

# ColorScheme.fromSeed(Colors.amber), light, printed by the SDK mobile
# pins: surface, surfaceContainerLow, onSurface, onSurfaceVariant.
GROUND, LOW, ON, ONV = "#FFF8F2", "#FCF2E5", "#1F1B13", "#4D4639"
OUTLINE_VARIANT = "#D0C5B4"   # the filing's candidate: the seed's own
SURFACE_DIM = "#E2D9CC"       # the lighter alternative, same scheme

# note_palette.dart's light values: the palest two and a strong one.
CARDS = [("Default", None), ("Blossom", "#F6E2DD"), ("Chalk", "#EFEFF1"),
         ("Coral", "#FAAFA8")]

# dp -> px at 2x; a Flutter BorderSide of width 1 is one dp.
DP = 2
CARD_W, CARD_H, GAP, PAD = 300, 150, 16 * DP // 2, 28
ROW_H = 64 + CARD_H + 36
ROWS = [
    ("A  today: no line, shadow on every card", None, "all"),
    ("B  #D0C5B4 (outlineVariant) joins the shadow", OUTLINE_VARIANT, "all"),
    ("C  #D0C5B4 replaces the shadow on Default only", OUTLINE_VARIANT,
     "coloured"),
    ("D  #D0C5B4, every card flat (Keep)", OUTLINE_VARIANT, "none"),
    ("E  #E2D9CC (surfaceDim), every card flat", SURFACE_DIM, "none"),
    ("F  #E2D9CC replaces the shadow on Default only", SURFACE_DIM,
     "coloured"),
]
W = 2 * PAD + 4 * CARD_W + 3 * GAP
H = 56 + len(ROWS) * ROW_H


def shadow(img, box):
    """Material elevation 1, approximated: a soft ambient and a key light
    one dp down."""
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    x0, y0, x1, y1 = box
    d.rounded_rectangle([x0, y0 + 1, x1, y1 + 1], 24, fill=(0, 0, 0, 30))
    d.rounded_rectangle([x0, y0 + DP, x1, y1 + DP], 24, fill=(0, 0, 0, 46))
    layer = layer.filter(ImageFilter.GaussianBlur(DP * 1.2))
    img.alpha_composite(layer)


def card(img, x, y, name, fill, line, shadowed):
    box = [x, y, x + CARD_W, y + CARD_H]
    if shadowed:
        shadow(img, box)
    d = ImageDraw.Draw(img)
    d.rounded_rectangle(box, 24, fill=fill or LOW,
                        outline=line if (line and fill is None) else None,
                        width=DP)
    d.text((x + 24, y + 22), name, font=card_title, fill=ON)
    d.text((x + 24, y + 64), "Buy milk, call Anna", font=card_body, fill=ON)
    d.text((x + 24, y + 102), "#groceries", font=card_body, fill=ONV)


img = Image.new("RGBA", (W, H), GROUND)
ImageDraw.Draw(img).text(
    (PAD, 16), "T070 - an uncoloured note on the light ground #FFF8F2 "
    "(card #FCF2E5); 2 px per dp, the line is 1 dp", font=small, fill=ONV)
for r, (label, line, shadows) in enumerate(ROWS):
    top = 56 + r * ROW_H
    d = ImageDraw.Draw(img)
    if r:
        d.line([PAD, top - 12, W - PAD, top - 12], fill="#E8DED0", width=1)
    d.text((PAD, top + 8), label, font=row_title, fill=ON)
    for i, (name, fill) in enumerate(CARDS):
        shadowed = shadows == "all" or (shadows == "coloured" and fill)
        card(img, PAD + i * (CARD_W + GAP), top + 56, name, fill, line,
             shadowed)
img.convert("RGB").save(OUT)
print(OUT, img.size)
