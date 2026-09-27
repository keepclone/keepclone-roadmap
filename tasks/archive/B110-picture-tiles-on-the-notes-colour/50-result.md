# B110 result

## Commit

On branch `fix/B110-picture-tiles-on-the-notes-colour`, base `dd978bfe`:

```text
571ed255 fix(notes): let a picture tile not drawn yet wear the surface it is handed
2390eb09 fix(notes): draw a waiting or broken picture on the note's rung
ac9fc79f doc(notes): say a picture not drawn yet stands on the note's rung

         Closes B110
```

## Summary

A picture tile that is waiting for its bytes or broken filled itself
with the scheme's `surfaceContainerHighest`, a grey block on a coloured
note in the editor and on the card. It now wears the note's control
surface, `NotePalette.controlSurfaceOf(fill)` — the one rung ADR-0033
leaves over a coloured note — and the broken glyph is `onSurface` on
it, the pair the contrast test holds at 4.5:1. Default is unchanged:
`surfaceContainerHighest` and `onSurfaceVariant`.

The surface is handed in (V2, port A): `AttachmentTile.surface`,
through `NoteCollage` and `AttachmentGrid` in the editor and through
`ReservedAttachmentBoxes` on the card, null for Default. The pictures
slice gains no edge to `colour/`. All five veto defaults were taken as
written (V1-V5).

Where to look: `attachment_tile.dart` (every path that draws
`_Placeholder` or `_Broken` — no source, frame not decoded, refused,
mismatch — carries the surface, and each has a test that goes red
without it) and `note_card.dart` build (the one new `controlSurfaceOf`
call).

## Changes

```yaml
mobile/lib/notes/pictures/attachment_tile.dart:
  surface parameter (doc: why handed, why the rung); _Loaded,
  _Placeholder and _Broken take it; the glyph is onSurface on a handed
  surface, onSurfaceVariant on null
mobile/lib/notes/pictures/attachment_grid.dart:  hands surface to every tile
mobile/lib/notes/editor/note_pictures.dart:      NoteCollage takes and passes it
mobile/lib/notes/editor/note_editor_screen.dart:
  _note receives the control it already resolves; _scaffold's doc names
  the tile beside the controls
mobile/lib/notes/list/widgets/note_card.dart:
  build resolves controlSurfaceOf(fill) when fill is not null;
  ReservedAttachmentBoxes takes surface and hands it to each tile
tests:
  attachment_tile_test:   7 new (handed: waiting on a refusal, waiting
                          while its bytes decode (frameBuilder), waiting
                          with nothing to reach, broken + onSurface;
                          none: grey waiting, grey pair when broken;
                          the box does not move)
  attachment_grid_test:   1 new (every tile waits on the grid's surface)
  note_editor_colour_test: 4 new (coloured light/dark: both tiles on
                          controlSurfaceOf, glyph onSurface; Default
                          light/dark: grey pair); the _Note fake answers
                          picture loads
  note_card_collage_test: 4 new (the same claims on the card); the pump
                          takes an optional picture source and a
                          brightness; the clipping test's expected
                          picture colour is now the coral card's rung
  note_palette_contrast_test: the swatch test's name and the file's doc
                          name the broken glyph as the pair's second
                          reader; no new loop
docs:
  mobile/doc/architecture/pictures.md: the table's waiting row and a
    section on what a tile not drawn yet wears, why, and how it learns it
  mobile/doc/architecture/editor.md: a row in "The note's colour" table;
    the one-rung paragraph names the tile
  mobile/doc/slices/colour/colour.md: line 3 names the tile beside the
    control (prose only; meta.yml unchanged)
```

## Tests

```yaml
baseline at dd978bfe:  format 0 changed; analyze clean; test +1678 all
                       passed; arch check no mobile finding
red at the base:       editor coloured light+dark and card coloured
                       light+dark red on the fill; the clipping test red
                       on its new expectation; tile and grid tests
                       compile-red (no surface parameter at the base);
                       Default guards green
decode path:           the frameBuilder wait (bytes held, not decoded)
                       has its own tile test; with that path's surface
                       dropped it alone goes red (+20 -1)
at the tip (ac9fc79f): fvm dart format . - 0 changed
                       fvm flutter analyze - No issues found
                       fvm flutter test - +1694, all passed (16 new)
                       cairn arch check - no mobile finding (the 10 core
                         notices of the baseline)
                       grep import.*colour/ lib/notes/pictures/ - nothing
                       grep controlSurfaceOf note_card.dart - >= 1 line
                       grep controlSurfaceOf pictures.md - >= 1 line
```

### Frames for the veto (V1, V3)

`{keepclone}/screenshots/B110-941f06ac`, rendered at the
first round's tip; the second round changed a test and a page, no
pixel. Every frame is from a **throwaway widget test** (not committed,
deleted after the run), not from a device: the real `NoteCard` under a
`PictureSource` and the real `NoteEditorScreen`, each over a fake core
that answers one picture as not yet stored (the waiting tile, right)
and one with bytes that are not the ones named (the broken tile, left),
themes `AppTheme.light` and `AppTheme.dark`, Roboto and Material Icons
loaded from the pinned SDK so text and the glyph are the real ones.

```text
card-waiting-and-broken-{coral,fog,default}-{light,dark}.png
editor-waiting-and-broken-{coral,fog,default}-{light,dark}.png
```

What they show that the veto should weigh: on a coloured note the
broken glyph (`onSurface`) is visibly darker in light and brighter in
dark than the pill and circle icons on the same fill (`IconButton`'s
default `onSurfaceVariant`) — the mismatch the plan's Risks predicted,
B198's subject.

**The reviewer's note for the maintainer:** the frames show two tiles
side by side, whose gap and glyph make them read as pictures to come.
They lack the case the doubt is really about: a single full-width
waiting picture, with no gap and no glyph, which may read as a lighter
band of the note. The next device batch should take that frame before
the fill is judged (V1).

### Owed to the next device batch

The two-emulator walk the plan names was not run: another agent held
the emulator for its own walk, and this task was told not to touch it.

```yaml
claim:  on a real phone, a coloured note's waiting and broken tiles wear
        the note's shade on the card and in the editor, light and dark;
        a Default note's are grey
build:  the cargo ndk row, then `fvm flutter build apk --release`
        (doc/toolbox.md, "The shell on the emulator")
setup:  a stack of the walker's own (backend/README.md), emulators A and
        C on one account, as B171's step
state:  on A a note with two pictures and a note with one, synced; on
        the stack, make one picture's blob answer as not yet stored and
        another's bytes not the ones named; C then opens the notes (a
        removal that reads as a deletion draws no tile at all, B171)
frames: on C, card and editor, Coral and Fog in light and dark, Default
        in both; and the single full-width waiting picture on a card
        (no gap, no glyph) before the fill is judged; adb screencap
        into screenshots/B110-<sha>/
```

## Documentation

Updated: `pictures.md` (tile table and a section), `editor.md` (colour
table row, rung paragraph), `slices/colour/colour.md` (line 3). Left
alone: ADR-0033 (the tile is inside its one-rung rule, no edit), the
`controlSurfaceOf` doc in `note_palette.dart` (Boundary: `NotePalette`
unchanged; it speaks of a control's icon, which still holds).

## Findings

- None outside those the plan already filed (B198 pill icon colour,
  B199 the card's play mark, B196 derived yellow in dark).

## Follow-up

- The device walk above, owed to the next device batch, with the
  single-picture frame.
