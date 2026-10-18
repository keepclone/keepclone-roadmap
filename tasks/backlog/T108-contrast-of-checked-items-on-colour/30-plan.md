# Plan — T108

Prepared under the v2.1 lead on 2026-10-18 against `b7895fdc` (B197
and B198 landed; B199 in review). Side: **mobile only**, inks in seven
editor widgets, their tests, the colour test's text claim and one doc
section. No fill moves; ADR-0033 is not edited.

## Open to veto

| # | Default taken | Why | The other choice |
|---|---|---|---|
| V1 | A ticked item's words owe 4.5:1, and on a coloured note a ticked row is **not dimmed**: words and box in `onSurface`, struck through, under the heading. Default keeps today's 0.65 dim | `mobile/CLAUDE.md` asks 4.5:1 of all text; `tickedOpacity`'s doc calls a ticked item content that stays readable. There is no room for a visible dim: `onSurface` on Fog in dark is 5.18:1 and on a moved imported colour about 5.0:1, so the strongest dim that holds 4.5:1 there is about 0.9. Cost: on a coloured note a ticked item is no longer greyed as Keep greys it; the strike and the section still say it is done | (a) A dim per fill, the faintest that still clears 4.5:1 on that fill: grey stays on Keep's light colours, nearly none in dark; a new rule in the colour slice. (b) Hold a ticked item to 3:1 as a de-emphasised line: breaks the written 4.5:1 rule, and even 0.65 misses 3:1 on a moved blue (2.98) |
| V2 | Every other muted reader on a coloured note draws `onSurface` too: the heading, `List item`, a kept copy's line, the box, handle, `X`, `+`, arrow, checklist menu, Clear title, the formatting strip's marks while off and its Close | One ink on a coloured note, as `B198` gave the pills and circles. `onSurfaceVariant` misses 4.5:1 as text in dark (Fog 3.93) and 3:1 as an icon on imported light colours (about 2.7) | `onSurface` only where a pair misses, keeping `onSurfaceVariant` on the icons over the eleven: two inks on one note, chosen per colour |
| V3 | The bare icons B198 noticed (checklist menu, Clear title, the formatting strip's marks and Close) and the kept copy's line are in T108 | Same pair, same note, same fix; T108's title is the faint icons on a coloured note, and leaving them is a known miss on imported colours | Leave them to a task of their own |
| V4 | Each widget learns the note is coloured from a `Color? surface` (the note's fill as the screen paints it, null on Default), handed down as `NoteChecklistBody.surface` and `DraggingRow.surface` already are; it picks `onSurface` on a fill, today's ink on null | `B198`'s shape (V4 there), and the field already reaches the checklist body | A scoped `Theme` or `IconTheme` over the body: `editor.md` rejects a scoped `Theme` in the editor, and it would reach every `onSurfaceVariant` in the subtree at once |
| V5 | A greyed control keeps the SDK's faded ink (the checklist menu on a note that refuses edits) | `B198`'s V2; WCAG 1.4.11 exempts inactive controls | Paint the greyed menu in `onSurface` too |
| V6 | The greyed parent copy (`ContextRowView`, 0.38) is unchanged | An inactive copy of a line drawn live above it, Material's strength for what cannot be acted on; WCAG exempts inactive components | Hold it to 4.5:1, which on a coloured note means drawing it like a live row |
| V7 | The formatting strip's on-state keeps `secondaryContainer` with `onSurface` | `F143`'s V5 settled it; only the off marks and Close change | Move the on-state's fill too |
| V8 | The card's checklist preview box (`card_preview_view.dart`, `onSurfaceVariant` on the card's fill; about 2.7:1 on a moved imported light colour) is not in T108: the executor files it with `--milestone none` | Another slice (`list`), whose card `B199` is changing now; the card has no ticked rows | Fold it in after `B199` lands |
| V9 | Frames from a throwaway widget test over the real `NoteEditorScreen` (as `B197`'s and `B198`'s), into `artifacts-<sha>/`; a frame beside Keep on a device is owed to the next device batch | No device is held; the look change in V1 is what the maintainer judges, and before/after frames show it | Device screencaps against Keep first |
| V10 | `depends_on: B197, B198` (both done); no dependency on `B199` | T108 builds on B197's fills and B198's ink; B199 only renames the colour test's swatch test and edits its file doc, so the second to land rebases | Wait for B199 |

No row is a signal: nothing a note stores changes, no fill moves (the
rung and the derivation stay ADR-0033's), the written 4.5:1 rule is
followed, and Default looks as it does today. V1 is the row with a
visible cost; the frames are for it.

## Analysis

```yaml
the readers, at b7895fdc (mobile/lib/notes/editor/):
  widgets/checklist_row.dart:
    ChecklistColumns.tickedOpacity 0.65   _Item wraps box and words
                                          in Opacity when ticked
    _Box          Icon check_box(_outline_blank), onSurfaceVariant
    _Clear        Icon close, onSurfaceVariant
    ContextRowView  Opacity 0.38, box onSurfaceVariant      (V6)
    AddListItemRow  quiet = onSurfaceVariant: the + and "List item"
  widgets/checked_section.dart:
    CheckedSectionHeader  quiet = onSurfaceVariant: arrow and label
  drag/dragging_row.dart:
    RowHandle     Icon drag_indicator, onSurfaceVariant
  widgets/copy_notice_line.dart:
    CopyNoticeLine  bodySmall in onSurfaceVariant
  widgets/checklist_menu.dart:
    ChecklistMenu  PopupMenuButton, icon more_vert, no colour (SDK)
  note_title_field.dart:
    Clear title   IconButton, no colour (SDK)
  widgets/markup_toolbar.dart:
    _Character    Icon color onSurface when on, SDK when off
    Close         IconButton, no colour (SDK)
how the fill reaches them:
  note_editor_screen.dart _scaffold: fill = surfaceOf(colour, colours)
    _note(fill, control) -> NoteChecklistBody(surface: fill)
                         -> NoteTitleField, ChecklistMenu,
                            CopyNoticeLine (no fill today)
    _strip(control)      -> MarkupToolbar (no fill today)
  note_checklist_body.dart: DraggingRow(surface: widget.surface);
    builds ChecklistRowView, AddListItemRow, CheckedSectionHeader,
    ContextRowView, RowHandle (in _handle) without it
the colour test (test/notes/colour/note_palette_contrast_test.dart):
  13 tests (B197): the swatch test holds onSurface on the control over
  the eleven; "text on a note of any imported colour" holds onSurface
  on the fill over the imported grid only, not over the eleven
  the colour slice may reach nothing: the test cannot import the
  editor (T110 is the check that would catch it)
tests that read these readers today:
  test/notes/editor/note_checklist_body_test.dart ~998
    "a ticked row is dimmed, its box with its words": pumps a Default
    note, checks opacity < 1
  test/notes/editor/note_editor_colour_test.dart
    B198's ink claims (_inkOf reads the glyph's RichText colour);
    a checklist _Note exists (checklist: true, two unticked rows)
on paper (scratch T108-ratios.py: tone = L*, inks as greys of that
luminance, fills from note_palette.dart and B197's moved examples):
                       onSurface  onSurfaceVariant  onSurface@0.65
  light  Default         16.36        8.82             5.21
         Peach            8.23        4.44             3.87
         Coral            9.65        5.20             4.17
         moved #0000FF    5.07        2.74             2.98
  dark   Default         14.34       10.88             6.60
         Fog              5.18        3.93             3.17
         Sage             5.55        4.21             3.28
         moved #FFFF00    5.19        3.94             3.17
  calibration: onSurface on Fog's control in dark comes out 4.53, the
  test's 4.545
```

## Implementation Strategy

1. Measure today's inks once, as a throwaway over the colour test's
   own grid (as `B197` did), and keep the table for `50-result.md`:
   each reader's ink as painted (with its dim) over the eleven and the
   imported grid, both brightnesses, against 4.5:1 for text and 3:1 for
   icons.
2. Hand the note's fill (`Color? surface`, V4) to each reader that
   lacks it: from `NoteChecklistBody` to `ChecklistRowView`,
   `AddListItemRow`, `CheckedSectionHeader` and `RowHandle`; from the
   screen to `NoteTitleField`, `ChecklistMenu`, `CopyNoticeLine` and
   `MarkupToolbar`.
3. In each, the muted ink is `onSurface` on a fill and today's ink on
   null. An `IconButton` takes it as an enabled-only foreground, as
   `B198` did, so a greyed one keeps the SDK's faded ink (V5). A ticked
   row's dim is 1 on a fill and `tickedOpacity` on null (V1).
4. The colour test's text claim runs over the eleven as well as the
   imported grid, and its name and file doc name the editor's quiet
   readers as readers of `onSurface` on the fill.
5. `editor.md`'s "The note's colour": rows for the quiet readers and
   the ticked row, and a sentence on why a coloured note has no room
   for a dim. Doc comments at `tickedOpacity` and the `surface` fields
   say the same in a line.

Rejected on the way: moving the fill (ADR-0033's rule; the fill is
sized for `onSurface`, and moving it for a muted ink is a second
derivation); a scoped `Theme` (V4); a per-fill dim (V1's other choice);
a shared ink helper in `NotePalette` (the ticked dim is the editor's
knowledge, and `B198`/`B199` pick the ink inline).

## Files to Modify

```yaml
mobile/lib/notes/editor/widgets/checklist_row.dart:   surface; _Box,
  _Clear, AddListItemRow ink; _Item's dim on a fill; docs
mobile/lib/notes/editor/widgets/checked_section.dart: surface; ink
mobile/lib/notes/editor/drag/dragging_row.dart:       RowHandle surface; ink
mobile/lib/notes/editor/note_checklist_body.dart:     hands surface on
mobile/lib/notes/editor/widgets/copy_notice_line.dart: surface; ink
mobile/lib/notes/editor/widgets/checklist_menu.dart:  surface; ink
mobile/lib/notes/editor/note_title_field.dart:        surface; Clear ink
mobile/lib/notes/editor/widgets/markup_toolbar.dart:  surface; off marks
  and Close ink
mobile/lib/notes/editor/note_editor_screen.dart:      hands the fill to
  the title, menu, copy line and strip
mobile/test/notes/editor/:  the claims below (note_editor_colour_test.dart
  beside B198's group, or a checklist file; the executor's call)
mobile/test/notes/colour/note_palette_contrast_test.dart: text claim
  over the eleven too; name and file doc
mobile/doc/architecture/editor.md: "The note's colour"
```

## Task Checklist

1. Check the assumptions below against the tree; a broken one is a
   line in `40-log.md`.
2. Run the measure (Strategy 1). If a reader's real ratio differs from
   the paper's in a way that changes a row above (for example, a pair
   the paper calls a miss clears everywhere), say so in `40-log.md` and
   carry on with the defaults: one ink on a coloured note does not
   depend on which pairs miss.
3. Draw the "before" frames (V9): a checklist with two unticked rows
   (caret in one, so its `X` shows), `List item`, the heading and two
   ticked rows, one nested under a greyed parent; the title with its
   Clear and the menu. Fog dark, Coral dark, Peach light, a moved
   `#0000FF` light, and Default light and dark; one more of the
   formatting strip open on Fog dark. `AppTheme.light`/`AppTheme.dark`,
   real Roboto and Material Icons from the pinned SDK.
4. Write the tests first; each claim is about the colour a reader is
   painted in, as drawn, not a style property:
   - on a coloured note, light and dark, every reader in the
     description's Context paints `onSurface`, and a ticked row's words
     and box are drawn undimmed (red on today's code); a row in the
     hand paints what the row it lifted paints;
   - on a Default note, light and dark, they keep today's inks and a
     ticked row keeps `tickedOpacity` (green before and after);
   - on a coloured note that refuses edits, the checklist menu keeps
     the SDK's faded ink (green before and after);
   - the colour test: `onSurface` on the fill clears 4.5:1 over the
     eleven and every imported colour, both brightnesses (green; red
     under a swatch that would not).
5. Strategy 2-3.
6. Strategy 4-5.
7. Draw the "after" frames, same set, into the same `artifacts-<sha>/`;
   name each in `50-result.md` with what it shows. The frame test is
   not committed.
8. File V8's card preview box with `--milestone none`.
9. Run the Definition of done.

## Boundaries

- **No fill moves.** `lib/notes/colour/` is not edited:
  `surfaceOf`, `controlSurfaceOf`, the eleven and B197's derivation stay
  as they are. ADR-0033 is not edited.
- **Default is untouched**: with `surface` null each widget draws
  today's ink, and a ticked row keeps `tickedOpacity` (0.65). The
  `note_checklist_body_test.dart` claim that a ticked row is dimmed
  stays, on Default.
- **Only inks and the ticked dim move.** Sizes, columns
  (`ChecklistColumns`), the strike, semantics labels, tooltips, gestures,
  the drag, the fold and every `onPressed`/`enabled` rule stay.
- **`ContextRowView` is untouched** (V6), and so is the section's
  `Divider`.
- **The formatting strip's on-state is untouched** (V7):
  `secondaryContainer` and `onSurface`; `_Block`'s labels already draw
  `onSurface`.
- **B198's and B199's widgets are not touched**: `_Pill`, `_Circle`,
  `NoteCard`, `_PlayIcon`, `AttachmentTile`. Nothing under
  `lib/notes/list/` changes (V8).
- **The colour test does not import the editor**: the colour slice may
  reach nothing. Its imported grid and B197's claims stay; the text
  claim gains the eleven and a name.
- **Placeholders are not in scope**: the title's and body's hint
  (`hintColor`) stay.
- `frontend/` and `core/` are not touched. No new dependency.

## Definition of done

Product checks, from `doc/toolbox.md` and `mobile/CLAUDE.md`:

```bash
cd mobile && fvm dart format .
cd mobile && fvm flutter analyze
cd mobile && fvm flutter test
cairn arch check
```

Assumptions about the tree, to check before the first edit:

- The readers listed in the Analysis are the only widgets that paint
  `onSurfaceVariant`, an SDK-default `IconButton` ink or a dim on the
  note's fill inside the editor screen, apart from `ContextRowView`,
  the hints and the sheets (which stand on the app's surface).
- `ChecklistRowView`, `AddListItemRow`, `CheckedSectionHeader` and
  `RowHandle` are built only in `note_checklist_body.dart` (and
  `RowHandle` there only in `_handle`); `NoteTitleField`,
  `ChecklistMenu`, `CopyNoticeLine` and `MarkupToolbar` only in
  `note_editor_screen.dart`, besides tests.
- Neither `AppTheme` nor any ancestor in the editor sets an
  `IconButtonTheme`, `IconTheme` or `PopupMenuTheme` colour.
- `PopupMenuButton` builds an `IconButton` whose colour argument is an
  enabled-only foreground in this SDK, so a greyed menu keeps the
  faded ink; if it does not, the greyed claim says so and the widget
  sets the enabled ink another way.
- The `note_checklist_body_test.dart` dim claim pumps a Default note.
- No other test reads the ink of these readers.

## Risks

- **A test reads a style and not the paint**, and passes while the
  glyph draws something else (an `Opacity` above it, an `IconTheme`).
  The claims are about the painted colour, dim included, for that
  reason.
- **The row in the hand draws another ink than the row it lifted**, if
  `surface` reaches the row but not the copy in the overlay. The
  lifted-row claim in step 4 shows it.
- **The paper is wrong about a pair.** The measure in step 2 shows it;
  the defaults do not depend on it.
- **The maintainer prefers Keep's grey on a coloured note** (V1). The
  before frames show today's grey, the after frames the undimmed row;
  V1's other choice (a) is the way back to a grey that still reads.
- **B199 lands first** and edits the colour test's file doc: rebase,
  neither reverts the other's sentence.

## Noticed

- The title's and body's placeholders draw `hintColor` (white at 60%
  in dark) on the note's colour: about 3.5:1 on Fog in dark on paper.
  A placeholder is not content; left as it is, and not filed.
