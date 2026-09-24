"""Renders F143's editor-colour default: the editor on Default and three
note colours, in light and in dark, beside the rejected "bars a tone"
alternative and the Colour sheet open over a coloured note."""
from PIL import Image, ImageDraw, ImageFont

OUT = ("/tmp/claude-1000/{keepclone}-agent1/"
       "4869794d-a8ac-4f11-b0c4-022ebeafe7ba/scratchpad/f143-editor-colours.png")
FONT_DIR = "/usr/share/fonts/truetype/roboto/unhinted/RobotoTTF/"
head = ImageFont.truetype(FONT_DIR + "Roboto-Medium.ttf", 22)
title_font = ImageFont.truetype(FONT_DIR + "Roboto-Regular.ttf", 22)
body_font = ImageFont.truetype(FONT_DIR + "Roboto-Regular.ttf", 16)
small = ImageFont.truetype(FONT_DIR + "Roboto-Regular.ttf", 14)
caption_font = ImageFont.truetype(FONT_DIR + "Roboto-Medium.ttf", 15)

# mobile/lib/notes/list/theme/note_palette.dart, unchanged by this task
SWATCHES = [
    ("Coral", "#FAAFA8", "#77172E"), ("Peach", "#F39F76", "#692B17"),
    ("Sand", "#FFF8B8", "#7C4A03"), ("Mint", "#E2F6D3", "#264D3B"),
    ("Sage", "#B4DDD3", "#0C625D"), ("Fog", "#D4E4ED", "#256377"),
    ("Storm", "#AECCDC", "#284255"), ("Dusk", "#D3BFDB", "#472E5B"),
    ("Blossom", "#F6E2DD", "#6C394F"), ("Clay", "#E9E3D4", "#4B443A"),
    ("Chalk", "#EFEFF1", "#232427"),
]
BY_NAME = {n: (lt, dk) for n, lt, dk in SWATCHES}

# AppTheme.light / AppTheme.dark, printed by the SDK mobile pins
SCHEMES = {
    False: dict(surface="#FFF8F2", on="#1F1B13", onv="#4D4639",
                low="#FCF2E5", highest="#EBE1D4", outline="#7F7667",
                outline_variant="#D0C5B4", label="Light"),
    True: dict(surface="#17130B", on="#EBE1D4", onv="#D0C5B4",
               low="#1F1B13", highest="#39342B", outline="#998F80",
               outline_variant="#4D4639", label="Dark"),
}
CONTROL_STEP = 0.07  # NotePalette._controlStep


def rgb(h):
    return tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))


def to_hex(c):
    return "#%02X%02X%02X" % c


def blend(top, alpha, under):
    t, u = rgb(top), rgb(under)
    return to_hex(tuple(round(t[i] * alpha + u[i] * (1 - alpha))
                        for i in range(3)))


def luminance(h):
    def channel(v):
        v /= 255
        return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
    r, g, b = (channel(v) for v in rgb(h))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(a, b):
    la, lb = sorted((luminance(a), luminance(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


PHONE_W, PHONE_H = 300, 560
BAR_H, STRIP_H = 64, 64


def fill_of(colour, dark, scheme):
    if colour is None:
        return scheme["surface"]
    lt, dk = BY_NAME[colour]
    return dk if dark else lt


def control_of(colour, fill, scheme):
    """What a pill or a circle wears: the scheme's step on Default,
    controlSurfaceOf on a coloured note."""
    if colour is None:
        return scheme["highest"]
    return blend(scheme["on"], CONTROL_STEP, fill)


def glyph(d, cx, cy, kind, colour):
    if kind == "pin":
        d.ellipse([cx - 5, cy - 9, cx + 5, cy + 1], outline=colour, width=2)
        d.line([cx, cy + 1, cx, cy + 9], fill=colour, width=2)
    elif kind == "archive":
        d.rectangle([cx - 8, cy - 7, cx + 8, cy + 7], outline=colour, width=2)
        d.line([cx - 8, cy - 2, cx + 8, cy - 2], fill=colour, width=2)
    elif kind == "add":
        d.rectangle([cx - 8, cy - 8, cx + 8, cy + 8], outline=colour, width=2)
        d.line([cx - 4, cy, cx + 4, cy], fill=colour, width=2)
        d.line([cx, cy - 4, cx, cy + 4], fill=colour, width=2)
    elif kind == "palette":
        d.ellipse([cx - 9, cy - 9, cx + 9, cy + 9], outline=colour, width=2)
        for dx, dy in ((-4, -3), (2, -5), (5, 1)):
            d.ellipse([cx + dx - 1, cy + dy - 1, cx + dx + 2, cy + dy + 2],
                      fill=colour)
    elif kind == "format":
        d.text((cx - 7, cy - 11), "A", font=body_font, fill=colour)
        d.line([cx - 8, cy + 9, cx + 8, cy + 9], fill=colour, width=2)
    elif kind == "more":
        for dy in (-6, 0, 6):
            d.ellipse([cx - 2, cy + dy - 2, cx + 2, cy + dy + 2], fill=colour)


def editor(img, x, y, colour, dark, checklist=False, tone_bars=False):
    """Returns (fill, control) so the caption can state the contrast."""
    s = SCHEMES[dark]
    d = ImageDraw.Draw(img)
    fill = fill_of(colour, dark, s)
    control = control_of(colour, fill, s)
    bar = fill
    if tone_bars and colour is not None:
        bar = control
        control = blend(s["on"], CONTROL_STEP, bar)
    d.rectangle([x, y, x + PHONE_W, y + PHONE_H], fill=fill)
    d.rectangle([x, y, x + PHONE_W, y + BAR_H], fill=bar)
    d.rectangle([x, y + PHONE_H - STRIP_H, x + PHONE_W, y + PHONE_H],
                fill=bar)
    # app bar: back arrow, then the two pills
    d.line([x + 18, y + 32, x + 34, y + 32], fill=s["on"], width=2)
    d.line([x + 18, y + 32, x + 25, y + 25], fill=s["on"], width=2)
    d.line([x + 18, y + 32, x + 25, y + 39], fill=s["on"], width=2)
    for i, kind in enumerate(("pin", "archive")):
        px = x + PHONE_W - 112 + i * 52
        d.rounded_rectangle([px, y + 12, px + 40, y + 52], 12, fill=control)
        glyph(d, px + 20, y + 32, kind, s["on"])
    # the note
    ty = y + BAR_H + 20
    d.text((x + 16, ty), "Groceries", font=title_font, fill=s["on"])
    ly = ty + 44
    if checklist:
        # Milk, a gap Bread was lifted out of, Coffee beans, Apples; Bread
        # drawn last, in the hand over the gap's lower edge: F132's lift,
        # opaque on the note's own fill, no shadow.
        def row(ry, text):
            d.text((x + 12, ry), "::", font=body_font, fill=s["onv"])
            d.rectangle([x + 32, ry + 2, x + 48, ry + 18],
                        outline=s["onv"], width=2)
            d.text((x + 58, ry), text, font=body_font, fill=s["on"])
        for i, text in ((0, "Milk"), (2, "Coffee beans"), (3, "Apples")):
            row(ly + i * 36, text)
        lifted = ly + 36 + 20
        d.rectangle([x + 10, lifted - 7, x + PHONE_W - 2, lifted + 27],
                    fill=fill)
        row(lifted, "Bread  (in the hand)")
        ly += 4 * 36 + 20
    else:
        for line in ["Milk, bread, coffee beans", "Apples for the week",
                     "Ask Anna about Sunday"]:
            d.text((x + 16, ly), line, font=body_font, fill=s["on"])
            ly += 26
        ly += 14
    # chips: no fill of their own, outlined
    cx = x + 16
    for label in ("groceries", "home"):
        w = int(d.textlength(label, font=small)) + 24
        d.rounded_rectangle([cx, ly, cx + w, ly + 30], 8,
                            outline=s["outline_variant"], width=1)
        d.text((cx + 12, ly + 6), label, font=small, fill=s["on"])
        cx += w + 8
    # the strip
    sy = y + PHONE_H - STRIP_H + 12
    kinds = ("add", "palette", "format")
    for i, kind in enumerate(kinds):
        px = x + 12 + i * 48
        d.ellipse([px, sy, px + 40, sy + 40], fill=control)
        glyph(d, px + 20, sy + 20, kind, s["on"])
    px = x + PHONE_W - 52
    d.ellipse([px, sy, px + 40, sy + 40], fill=control)
    glyph(d, px + 20, sy + 20, "more", s["on"])
    return fill, control


def colour_sheet(img, x, y, dark, ticked):
    """showNoteColourSheet over the editor: modal barrier, then the sheet
    on the app's own surfaceContainerLow, not on the note's colour."""
    s = SCHEMES[dark]
    overlay = Image.new("RGBA", (PHONE_W + 1, PHONE_H + 1), (0, 0, 0, 138))
    img.paste(overlay, (x, y), overlay)
    d = ImageDraw.Draw(img)
    top = y + PHONE_H - 250
    d.rounded_rectangle([x, top, x + PHONE_W, top + 60], 28, fill=s["low"])
    d.rectangle([x, top + 30, x + PHONE_W, y + PHONE_H], fill=s["low"])
    d.rounded_rectangle([x + PHONE_W // 2 - 16, top + 10,
                         x + PHONE_W // 2 + 16, top + 14], 2, fill=s["onv"])
    d.text((x + 16, top + 26), "Colour", font=caption_font, fill=s["on"])
    tiles = [("Default", None)] + [(n, dk if dark else lt)
                                   for n, lt, dk in SWATCHES]
    for i, (name, value) in enumerate(tiles):
        col, row = i % 5, i // 5
        tx = x + 16 + col * 56
        ty = top + 60 + row * 58
        chosen = name == ticked
        d.ellipse([tx, ty, tx + 44, ty + 44], fill=value,
                  outline=s["on"] if chosen else s["outline"],
                  width=2 if chosen else 1)
        if chosen:
            d.line([tx + 13, ty + 23, tx + 19, ty + 29], fill=s["on"],
                   width=3)
            d.line([tx + 19, ty + 29, tx + 31, ty + 15], fill=s["on"],
                   width=3)
        elif value is None:
            d.line([tx + 12, ty + 32, tx + 32, ty + 12], fill=s["on"],
                   width=2)


COLUMNS = [
    ("Default", None, {}, "ground, no hairline"),
    ("Coral", "Coral", {}, "bars flat"),
    ("Sand, row lifted", "Sand", dict(checklist=True),
     "F132 lift, note fill"),
    ("Fog", "Fog", {}, "the binding contrast"),
    ("Fog, bars a tone", "Fog", dict(tone_bars=True),
     "REJECTED, ADR-0033"),
    ("Coral, sheet open", "Coral", dict(sheet=True),
     "sheet: app surface"),
]
GAP, TOP, CAPTION_H, ROW_LABEL = 24, 60, 64, 40
W = len(COLUMNS) * (PHONE_W + GAP) + GAP
H = TOP + 2 * (ROW_LABEL + PHONE_H + CAPTION_H) + GAP

img = Image.new("RGB", (W, H), "#9E9E9E")
d = ImageDraw.Draw(img)
d.text((GAP, 14), "F143 - the editor on the note's colour. Default: "
       "Scaffold on surfaceOf(colour); app bar and strip paint nothing; "
       "pills and circles on controlSurfaceOf (0.07); sheets stay the "
       "app's.", font=caption_font, fill="#000000")
for r, dark in enumerate((False, True)):
    s = SCHEMES[dark]
    ry = TOP + r * (ROW_LABEL + PHONE_H + CAPTION_H)
    d.text((GAP, ry + 8), s["label"], font=head, fill="#000000")
    for c, (name, colour, opts, note) in enumerate(COLUMNS):
        x = GAP + c * (PHONE_W + GAP)
        y = ry + ROW_LABEL
        sheet = opts.pop("sheet", False) if "sheet" in opts else False
        fill, control = editor(img, x, y, colour, dark, **opts)
        if sheet:
            opts["sheet"] = True
            colour_sheet(img, x, y, dark, colour)
        ratio = contrast(s["on"], control)
        d.text((x, y + PHONE_H + 8), name, font=caption_font,
               fill="#000000")
        d.text((x, y + PHONE_H + 28),
               "%s  icon %.2f:1" % (note, ratio),
               font=small, fill="#000000")
img.save(OUT)
print(OUT, img.size)
for dark in (False, True):
    s = SCHEMES[dark]
    worst = min((contrast(s["on"], control_of(n, fill_of(n, dark, s), s)), n)
                for n, _, _ in SWATCHES)
    print(s["label"], "worst icon-on-control", "%.3f" % worst[0], worst[1])
