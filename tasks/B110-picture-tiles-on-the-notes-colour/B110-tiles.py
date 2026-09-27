"""Renders B110's default for the veto: a card on each of the eleven
colours and on Default, in light and dark, with a waiting tile and a
broken tile, as today (the scheme's surfaceContainerHighest) and as
B110 draws them (NotePalette.controlSurfaceOf, the glyph onSurface).
The card's play mark is drawn as today in both, which is the
neighbouring finding the plan leaves out.

Colours are the ones mobile/lib/notes/colour/note_palette.dart and
AppTheme (amber seed, the SDK .fvmrc pins) resolve; the scheme values
are F143's printed ones. A drawing of the rule, not a device frame."""
from PIL import Image, ImageDraw, ImageFont

OUT = ("{keepclone}/roadmap/tasks/backlog"
       "B110-picture-tiles-on-the-notes-colour/B110-tiles.png")
ROBOTO = "/usr/share/fonts/truetype/roboto/unhinted/RobotoTTF/"
ICONS = ("~/fvm/versions/3.41.9/bin/cache/artifacts/"
         "material_fonts/MaterialIcons-Regular.otf")
title_font = ImageFont.truetype(ROBOTO + "Roboto-Regular.ttf", 15)
head_font = ImageFont.truetype(ROBOTO + "Roboto-Medium.ttf", 17)
small = ImageFont.truetype(ROBOTO + "Roboto-Regular.ttf", 12)
glyph_font = ImageFont.truetype(ICONS, 24)
play_font = ImageFont.truetype(ICONS, 12)
BROKEN = chr(0xEEFF)
PLAY = chr(0xE4CB)

SWATCHES = [
    ("Default", None, None),
    ("Coral", 0xFAAFA8, 0x77172E), ("Peach", 0xF39F76, 0x692B17),
    ("Sand", 0xFFF8B8, 0x7C4A03), ("Mint", 0xE2F6D3, 0x264D3B),
    ("Sage", 0xB4DDD3, 0x0C625D), ("Fog", 0xD4E4ED, 0x256377),
    ("Storm", 0xAECCDC, 0x284255), ("Dusk", 0xD3BFDB, 0x472E5B),
    ("Blossom", 0xF6E2DD, 0x6C394F), ("Clay", 0xE9E3D4, 0x4B443A),
    ("Chalk", 0xEFEFF1, 0x232427),
]
SCHEMES = {
    "light": dict(ground=0xFFF8F2, card=0xFFF8F2, on=0x1F1B13,
                  onv=0x4D4639, highest=0xEBE1D4, hairline=0xD0C5B4),
    "dark": dict(ground=0x17130B, card=0x17130B, on=0xEBE1D4,
                 onv=0xD0C5B4, highest=0x39342B, hairline=0x4D4639),
}
STEP = 0.07
CARD_W, TILE_H, CARD_H, GAP = 170, 70, 132, 14


def rgb(value):
    return ((value >> 16) & 255, (value >> 8) & 255, value & 255)


def blend(top, alpha, bottom):
    t, b = rgb(top), rgb(bottom)
    return tuple(round(t[i] * alpha + b[i] * (1 - alpha)) for i in range(3))


def card(draw, x, y, name, scheme, fill, b110):
    s = SCHEMES[scheme]
    note = rgb(fill) if fill is not None else rgb(s["card"])
    outline = rgb(s["hairline"]) if fill is None else None
    draw.rounded_rectangle([x, y, x + CARD_W, y + CARD_H], 12, fill=note,
                           outline=outline)
    coloured = fill is not None and b110
    tile = blend(s["on"], STEP, fill) if coloured else rgb(s["highest"])
    glyph = rgb(s["on"]) if coloured else rgb(s["onv"])
    half = (CARD_W - 2) // 2
    draw.rectangle([x + 1, y + 1, x + half, y + TILE_H], fill=tile)
    draw.rectangle([x + half + 3, y + 1, x + CARD_W - 1, y + TILE_H],
                   fill=tile)
    cx, cy = x + half + 3 + half // 2, y + TILE_H // 2
    draw.text((cx, cy), BROKEN, font=glyph_font, fill=glyph, anchor="mm")
    draw.text((x + 12, y + TILE_H + 12), name, font=title_font,
              fill=rgb(s["on"]))
    px, py = x + 22, y + TILE_H + 46
    draw.ellipse([px - 10, py - 10, px + 10, py + 10], fill=rgb(s["highest"]))
    draw.text((px, py), PLAY, font=play_font, fill=rgb(s["onv"]),
              anchor="mm")


def main():
    columns = [("light", False), ("light", True), ("dark", False),
               ("dark", True)]
    width = 4 * (CARD_W + GAP) + GAP
    top = 56
    height = top + len(SWATCHES) * (CARD_H + GAP) + GAP
    image = Image.new("RGB", (width, height), (255, 255, 255))
    draw = ImageDraw.Draw(image)
    for column, (scheme, b110) in enumerate(columns):
        x0 = GAP + column * (CARD_W + GAP)
        draw.rectangle([x0 - GAP // 2, 0, x0 + CARD_W + GAP // 2, height],
                       fill=rgb(SCHEMES[scheme]["ground"]))
        label = f"{scheme}, {'B110' if b110 else 'today'}"
        draw.text((x0, 14), label, font=head_font,
                  fill=rgb(SCHEMES[scheme]["on"]))
        draw.text((x0, 36), "tiles: waiting | broken",
                  font=small, fill=rgb(SCHEMES[scheme]["onv"]))
        for row, (name, light, dark) in enumerate(SWATCHES):
            fill = light if scheme == "light" else dark
            card(draw, x0, top + row * (CARD_H + GAP), name, scheme, fill,
                 b110)
    image.save(OUT)


main()
