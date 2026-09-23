"""Renders F121's dark-palette choice: the note colours in light, and in
two proposed dark grounds, side by side."""
from PIL import Image, ImageDraw, ImageFont

OUT = ("/tmp/claude-1000/{keepclone}-agent1/"
       "4869794d-a8ac-4f11-b0c4-022ebeafe7ba/scratchpad/f121-dark-palette.png")
FONT_DIR = "/usr/share/fonts/truetype/roboto/unhinted/RobotoTTF/"
title_font = ImageFont.truetype(FONT_DIR + "Roboto-Medium.ttf", 26)
card_title = ImageFont.truetype(FONT_DIR + "Roboto-Medium.ttf", 19)
card_body = ImageFont.truetype(FONT_DIR + "Roboto-Regular.ttf", 17)
small = ImageFont.truetype(FONT_DIR + "Roboto-Regular.ttf", 16)

# mobile/lib/notes/list/theme/note_palette.dart, unchanged by this task
SWATCHES = [
    ("Coral", "#FAAFA8", "#77172E"), ("Peach", "#F39F76", "#692B17"),
    ("Sand", "#FFF8B8", "#7C4A03"), ("Mint", "#E2F6D3", "#264D3B"),
    ("Sage", "#B4DDD3", "#0C625D"), ("Fog", "#D4E4ED", "#256377"),
    ("Storm", "#AECCDC", "#284255"), ("Dusk", "#D3BFDB", "#472E5B"),
    ("Blossom", "#F6E2DD", "#6C394F"), ("Clay", "#E9E3D4", "#4B443A"),
    ("Chalk", "#EFEFF1", "#232427"),
]

# Flutter's ColorScheme.fromSeed(Colors.amber), printed by the SDK mobile
# pins; Keep's own dark ground for the third panel.
PANELS = [
    dict(name="Light (today)", sub="amber seed, light",
         surface="#FFF8F2", on="#1F1B13", onv="#4D4639",
         low="#FCF2E5", high="#F1E7D9", hairline="#D0C5B4",
         primary="#775A0B", dark=False),
    dict(name="Dark A - amber seed (default)",
         sub="old client's dark: fromSeed(amber, dark)",
         surface="#17130B", on="#EBE1D4", onv="#D0C5B4",
         low="#1F1B13", high="#2E2921", hairline="#4D4639",
         primary="#E9C16C", dark=True),
    dict(name="Dark B - Keep's neutral grey",
         sub="surface #202124, text #E8EAED, hairline #5F6368",
         surface="#202124", on="#E8EAED", onv="#9AA0A6",
         low="#202124", high="#2D2E31", hairline="#5F6368",
         primary="#E9C16C", dark=True),
]

PANEL_W, GAP, PAD = 520, 24, 20
CARD_W = (PANEL_W - 3 * PAD) // 2
CARD_H = 92
ROWS = 7
HEADER_H = 150
PANEL_H = HEADER_H + ROWS * (CARD_H + 14) + 150
W = 3 * PANEL_W + 4 * GAP
H = PANEL_H + 2 * GAP + 40


def card(draw, x, y, fill, border, name, panel):
    draw.rounded_rectangle([x, y, x + CARD_W, y + CARD_H], 12, fill=fill,
                           outline=border, width=1 if border else 0)
    draw.text((x + 14, y + 12), name, font=card_title, fill=panel["on"])
    draw.text((x + 14, y + 40), "Buy milk, call Anna", font=card_body,
              fill=panel["on"])
    draw.text((x + 14, y + 64), "#groceries", font=card_body,
              fill=panel["onv"])


def panel(img, px, py, p):
    d = ImageDraw.Draw(img)
    d.rectangle([px, py, px + PANEL_W, py + PANEL_H], fill=p["surface"])
    d.text((px + PAD, py + 14), p["name"], font=title_font, fill=p["on"])
    d.text((px + PAD, py + 48), p["sub"], font=small, fill=p["onv"])
    # the list's search bar, a surfaceContainerHigh pill
    d.rounded_rectangle([px + PAD, py + 82, px + PANEL_W - PAD, py + 130],
                        24, fill=p["high"])
    d.text((px + PAD + 20, py + 95), "Search your notes", font=card_body,
           fill=p["onv"])
    cards = [("Default", p["low"], None),
             ("Default + hairline", p["low"], p["hairline"])]
    cards += [(n, dk if p["dark"] else lt, None) for n, lt, dk in SWATCHES]
    for i, (name, fill, border) in enumerate(cards):
        col, row = i % 2, i // 2
        x = px + PAD + col * (CARD_W + PAD)
        y = py + HEADER_H + row * (CARD_H + 14)
        card(d, x, y, fill, border, name, p)
    # a dialog, surfaceContainerHigh with a primary action
    dy = py + HEADER_H + ROWS * (CARD_H + 14) + 10
    d.rounded_rectangle([px + PAD, dy, px + PANEL_W - PAD, dy + 124], 24,
                        fill=p["high"])
    d.text((px + PAD + 20, dy + 16), "Theme", font=card_title, fill=p["on"])
    for i, label in enumerate(["System default", "Light", "Dark"]):
        cx = px + PAD + 32 + i * 150
        chosen = (label == "Dark") == p["dark"] and label != "System default"
        d.ellipse([cx - 9, dy + 66, cx + 9, dy + 84],
                  outline=p["primary"] if chosen else p["onv"], width=2)
        if chosen:
            d.ellipse([cx - 4, dy + 71, cx + 4, dy + 79], fill=p["primary"])
        d.text((cx + 16, dy + 64), label, font=card_body, fill=p["on"])


img = Image.new("RGB", (W, H), "#9E9E9E")
ImageDraw.Draw(img).text(
    (GAP, 10), "F121 - note colours in light and in two dark grounds "
    "(note darks are Keep's own, from note_palette.dart)",
    font=small, fill="#000000")
for i, p in enumerate(PANELS):
    panel(img, GAP + i * (PANEL_W + GAP), GAP + 30, p)
img.save(OUT)
print(OUT, img.size)
