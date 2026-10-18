# Paint a note's colour the same on every platform, from rules the core holds

# Abstract

How a note's colour is painted is decided in the Android shell: Keep's
eleven swatches, the readable shade an imported colour is moved to, the
step a control takes over the note, and the ink they are all measured
against, which Flutter derives from an amber seed. The web shell (F099)
and an iOS shell would have to write all of it again, and a second copy
paints differently the day one of them changes. For the developer: after
this task the core holds the rules and the fixed theme colours, hands a
shell the fills to paint, and no shell parses a hex.

# Context

Decided with the maintainer on 2026-10-18, while answering RFC025 (which
kept T112's colour a plain string, option e). Nothing here is designed
yet beyond what follows.

```yaml
what the app owns today, at 488d77c4:
  mobile/lib/app_theme.dart:
    seed:       Colors.amber through ColorScheme.fromSeed, light and
                dark (:21, :30-38); onSurface, onSurfaceVariant and the
                rest come out of Flutter's Material algorithm
    constants:  darkGround #17130B, darkHairline #4D4639,
                lightHairline #D0C5B4 (:23-27)
  mobile/lib/notes/colour/note_palette.dart:
    surfaceOf (:111): null is Default; a swatch takes its light or dark
                value (any case); another #RRGGBB keeps its hue and
                moves in lightness until onSurface on a control over it
                clears 4.5:1 (ADR-0033 r4, r9); anything else paints
                nothing
    controlSurfaceOf: the note's fill stepped 0.07 toward onSurface
                (_controlStep, :246); _darkStart 0.20 (:236)
    parse, hexOf: the one place a stored value is read and written
  mobile/test/notes/colour/note_palette_contrast_test.dart: every
    swatch held to 4.5:1 against onSurface, both brightnesses
  the core today: Card.colour and Note.colour are Option<String>,
    verbatim (messages.rs:1414, :2011); no promise about the text
```

## Settled with the maintainer, 2026-10-18

```yaml
the split:   the theming rules and values are the core's, because they
             are the same on every platform; the theming tooling
             (Flutter's ThemeData, CSS variables in a React shell) and
             the platform's inputs (which brightness shows) are the
             shell's. P001 lists "theming" as a shell's; its wording is
             revised to say this
fixed:       the theme colours the rules rest on are fixed values in the
             core, not derived from a seed; no port of Material's colour
             algorithm. The Flutter theme is built from those values
contract:    a shell is handed what to paint for a note (a fill, or none
             for Default and for an unreadable stored value); no shell
             parses a hex. The stored string stays verbatim (ADR-0033
             r5)
not moved:   spacing and typography stay in the shell: fonts, type
             scale, text scale and touch targets differ per platform,
             and ADR-0031 already rejects the core answering heights for
             that reason. A value moves only when a rule the core holds
             reads it, as the ink does here
```

## Keep

Keep's note palette is the same on Android and on the web; its app
chrome follows Android's system colours and does not on the web. That
difference is a platform input, not a different rule.

## Open questions

```yaml
the shape:   what a card and a note carry: one fill for the brightness
             the shell names, or both; and whether the control's fill
             travels too or the step stays a constant the shell applies
which values: the fixed set: at least the ground, the hairlines,
             onSurface and onSurfaceVariant in both brightnesses; taken
             from what fromSeed(amber) yields today, so nothing changes
             on screen
the picker:  the colour sheet (note_colour_sheet.dart) shows the
             swatches and writes a hex; whether it reads the palette
             from the core
T108:        makes the muted inks on a coloured note readable in the
             shell (v2.1). Whatever rule it adds is a colour rule this
             task moves
```

## Affected tasks

- `T112` (v2.1): keeps the colour an optional string; this task
  replaces how it is read and builds on the typed note.
- `T108` (v2.1): see the open question.
- `F099` (v2.2): the web shell paints from what this task hands it.

# Goal

Every shell paints a note's colour from what the core hands it, the
rules and the theme colours exist once, in the core, and P001 and
ADR-0033 say so.

# Acceptance Criteria

- The palette, the readable-shade rule, the control step and the fixed
  theme colours live in the core; `note_palette.dart` holds no hex
  parse and no colour rule, and `app_theme.dart` no seed.
- The core's API states what a shell is handed for a note's colour and
  guarantees it: a fill to paint, or none.
- The swatch contrast test runs in Rust under `cargo test`, every
  swatch at 4.5:1 against the ink in both brightnesses; the readable
  shade is tested there too.
- Android paints every swatch, an imported hex and an unreadable value
  as it did before this task, shown on a device.
- P001 says the theming rules and values are the core's and the theming
  tooling the shell's; ADR-0033 says where the reader lives.

# Evidence

- `mobile/lib/app_theme.dart:21-38`,
  `mobile/lib/notes/colour/note_palette.dart:111-118`, `:139`, `:156`,
  `:236-253` at 488d77c4
- `core/crates/keepclone-core/src/application/messages.rs:1414`,
  `:2011`
- P001 r3 (`doc/principles/P001-one-core-and-a-shell-per-platform.md:34`);
  ADR-0033 r4, r5, r9 and "Cost accepted"; ADR-0031's rejected
  alternative "The core answering heights"
- RFC025's answer (accepted e, 2026-10-18)
