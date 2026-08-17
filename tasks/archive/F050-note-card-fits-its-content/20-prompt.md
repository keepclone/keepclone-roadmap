# Execution prompt — F050

Cut the note card back to what it shows: at most three label entries, no
action buttons, and no overflow.

Read `10-description.md` first. The label rule, the missing pin marker and
the trash exclusion are settled there — do not re-open them.

## Before you start

`F053` must be done: the card takes a `NoteListItem` and no longer loads
its own document. If it is not, stop and say so rather than reinstating the
`FutureBuilder`.

`F054` replaces the grid's fixed extent with a computed height, and it is
also where the title stops ellipsing and the body grows to ten lines.
**Leave both alone here.** Neither is renderable inside a fixed tile, and an
interim rule that contradicts the real one is worse than the current
behaviour. What this task owes `F054` is a card whose height is a function
of its content — hence the "no `Expanded`" rule below.

## Scope

- `frontend/lib/notes/presentation/notes_list/widgets/note_card.dart`
- `frontend/lib/notes/presentation/notes_list/notes_list_screen.dart` — the
  call site and the interim extent
- `frontend/lib/notes/presentation/notes_list/notes_list_cubit.dart` —
  delete `togglePinned` and `toggleArchived`
- `frontend/test/notes/note_card_test.dart` (new)
- `frontend/test/notes/notes_list_screen_test.dart`

Do not touch `NoteService`, `NoteRepository`, the editor, or anything under
`presentation/trash/`.

## What to build

1. **Delete the two buttons** — the pin `IconButton` in the title row and
   the whole bottom `Align`/`IconButton` row. Drop `onTogglePinned` and
   `onToggleArchived` from `NoteCard`, from the call site, and then the two
   now-uncalled cubit methods. `NoteService.togglePinned` and
   `toggleArchived` stay: the editor drives both.

2. **`_LabelStrip`**, a small private widget: at most three entries, the
   third being `and N more` as text rather than a `Chip`, in the same
   `Wrap` so it flows with them.

3. **The card is a fixed set of rows.** Marker + title, preview, label
   strip — each with a bounded line count, none of them wrapped in
   `Expanded`, `Flexible` or `Spacer`, and the `Column` at
   `MainAxisSize.min`. A reviewer must be able to read the build method and
   name every row that can contribute height.

4. **Set `mainAxisExtent`** in `notes_list_screen.dart` to the worst case
   the new card can produce — measure it from the widget test rather than
   guessing; it is smaller than 220, because everything here subtracts —
   with a one-line comment saying `F054` removes it.

## Tests

`testWithHarness` and `package:checks`. New file
`frontend/test/notes/note_card_test.dart` for the card, existing file for
the list.

- `a card with more than three labels names the rest as a count` — two
  chips and the text `and 2 more` for five labels
- `a card with wrapping labels does not overflow` — **watch this fail
  against today's card before trusting it.** `tester.takeException()`
  returns null both when nothing overflowed and when the test never made
  the strip wrap, so a green run proves nothing until you have seen the red
  one.
- `notes_list_screen_test.dart:201` — same arrange, inverted assertion,
  renamed: pinning a note renders no pin icon on its card.

## Definition of done

```bash
cd frontend && fvm dart format .
cd frontend && fvm flutter analyze     # zero issues
cd frontend && fvm flutter test
```

Write `40-log.md` as you go and `50-result.md` at the end, with a
Conventional Commit proposal (`feat(notes): ...`), the measured worst-case
card height and the rows it came from (`F054` needs both), and a follow-up
naming the trash card's identical fixed extent. Do not commit and do not
push.
