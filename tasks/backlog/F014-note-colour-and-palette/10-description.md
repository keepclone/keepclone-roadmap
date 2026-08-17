# Note colour on the record and a palette UI

# Abstract

Keep's twelve colours have nowhere to land

# Context

Every Keep note carries a color, and it is the field most visible to a user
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

That leaves one question this task has to answer that a named set would
have answered for it: **a stored hex is one colour, and this app has two
brightnesses.** A swatch chosen in light mode has to render as something
sensible in dark mode, and `app_theme.dart` is where that is decided
(`frontend/CLAUDE.md`, "Theming"). Deriving the dark variant from the
stored hex, storing one value and tinting it, or storing the swatch's
identity alongside the hex are all open — this is the design work the task
gained by taking hex.

Two things this now has to fit that it did not before: a coloured card is
`F050`'s card, whose rows and paddings are what `F054` predicts a height
from — so colour must be a surface, not another row — and the palette sheet
`F003` left as a placeholder is reached from two places, the editor's bottom
bar and `F023`'s selection bar.

# Goal

Add colour to the note row and the note payload, render it on the card and
in the editor, and wire the palette sheet F003 left as a placeholder.
Background images stay out - they are a Keep feature the export does not
carry as an attachment.

# Acceptance Criteria

- Colour is on the note row and in the note payload, **as a hex value** —
  not a name from a closed set, so any importer can translate into it.
- It renders on the card and in the editor, and reads correctly in both
  brightnesses.
- It renders on the card as a surface, not as another row: `F054` predicts
  a card's height from its rows, and a colour must not change that height.
- The palette sheet the bottom action bar left as a placeholder is wired,
  and the same sheet is what `F023`'s selection bar opens.
- Background images stay out of scope.

# Evidence

- prototype.md:50
- F003
- User instruction, 2026-08-15: store hex rather than named colours, so
  importers translate into the field rather than agreeing on a vocabulary
