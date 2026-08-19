# Note colour on the record and a palette UI

# Abstract

Keep's twelve colours have nowhere to land

# Context

Every Keep note carries a colour, and it is the field most visible to a user
comparing before and after a migration.

**Moved to v1 on 2026-08-15**, out of v3, because `F023`'s multi-select bar
carries a colour button beside pin and label and the user wants that bar
complete when it lands.

**The `U004` dependency was dropped in the same edit, and the colour is
stored as a hex value.** The import ADR decides what a lossless Keep import
means; it does not decide whether a note can have a colour. Storing hex
rather than a name from a closed set is what makes the dependency
unnecessary in both directions: a note carries a colour, any importer
translates whatever palette it came from into one, and `U004` records that
translation instead of negotiating a shared vocabulary first. Keep's twelve
become twelve hex values like any others.

## The two brightnesses, settled 2026-08-19

A stored hex is one colour and this app has two brightnesses, and that is
the design work taking hex moved into this task. It is now decided:

- **The stored value is always the light hex**, whatever brightness the
  palette was open in. It is the colour's identity, not its rendering.
- **The eleven this app ships render from a table** carrying Keep's own
  light *and* dark value for each, so a coloured note in dark mode looks
  like Keep's dark mode rather than like an approximation of it.
- **Any other hex is derived**, keeping its hue and saturation and taking a
  dark lightness. An importer that writes a colour outside the eleven gets a
  sensible dark rendering without the table knowing about it.
- **The palette is Keep's eleven plus Default**, at Keep's own light hex
  values, so an imported Keep note lands exactly on a swatch the sheet shows
  as selected.
- **The colour reaches the whole editor screen** — body, app bar and bottom
  strip — the way Keep does, rather than a coloured panel between two grey
  bars. `F048` and `F056` built a bar surface that says "the note runs on
  under here"; on a coloured note that step is derived off the note's colour
  instead of off `surface`, so the statement survives rather than being lost
  or contradicted.
- **`#RRGGBB` is the contract.** A reader that meets anything else shows the
  note uncoloured, does not throw and does not quarantine: colour is
  decoration and holding the note would cost the user their text. The value
  is stored and re-emitted verbatim, so a device that does understand it
  keeps it. Translating a foreign palette into hex is the importer's
  problem, and failing to is the importer's error to report — not this
  task's to design around.

Two things this has to fit that it did not before: a coloured card is
`F050`'s card, whose rows and paddings are what `F054` predicts a height
from — so colour must be a surface, not another row — and the palette sheet
`F003` left as a placeholder is reached from two places, the editor's bottom
bar and `F023`'s selection bar.

# Goal

Add colour to the note row and the note payload, render it on the card and
across the editor, and wire the palette sheet F003 left as a placeholder.
Background images stay out - they are a Keep feature the export does not
carry as an attachment.

# Acceptance Criteria

- Colour is on the note row and in the note payload, **as a hex value** —
  not a name from a closed set, so any importer can translate into it.
  Absent means Default; the payload change is additive and does not bump the
  format generation (`doc/adr/0026-payload-format-versioning.md`).
- It renders on the card and across the editor, and reads correctly in both
  brightnesses: the eleven this app ships take their dark value from the
  table, any other hex is derived.
- **Text stays readable on every swatch in both brightnesses** — the
  scheme's `onSurface` over each of the eleven, at 4.5:1, asserted the way
  `control_chrome_contrast_test.dart` asserts the editor's chrome.
- It renders on the card as a surface, not as another row: `F054` predicts
  a card's height from its rows, and a colour must not change that height —
  a coloured card and an uncoloured one with the same content measure the
  same.
- The whole editor screen wears the colour, and the bar surface `F048`
  and `F056` established stays a visible step off it rather than off
  `surface`.
- The palette sheet the bottom action bar left as a placeholder is wired:
  Default plus Keep's eleven, the current one checked, **a tap applies
  immediately and the sheet stays open**. The same sheet is what `F023`'s
  selection bar will open, so it takes the current colour and reports a
  choice rather than reaching for a note.
- A trashed note keeps its colour: `TrashedNoteCard` renders it too.
- A colour value that is not `#RRGGBB` renders as no colour, throws nothing,
  quarantines nothing, and survives a read-and-re-push unchanged.
- Background images stay out of scope.

# Evidence

- prototype.md:50
- F003
- User instruction, 2026-08-15: store hex rather than named colours, so
  importers translate into the field rather than agreeing on a vocabulary
- User decisions, 2026-08-19: the pair table for the eleven with a
  derivation for everything else; Keep's eleven plus Default as the palette;
  the colour reaches the whole editor screen; a non-hex value renders as no
  colour and is the importer's error to report; the trash card is coloured
  too; the sheet applies live and stays open; the local schema stays at
  version 1
