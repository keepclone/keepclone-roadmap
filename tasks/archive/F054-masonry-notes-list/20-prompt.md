# Execution prompt — F054

Replace the notes list's fixed tile height with a masonry the list computes
itself: predict each card's height, pack the cards into the shortest
column, and hand the geometry to a `SliverGrid` through a custom
`SliverGridLayout`.

Read `10-description.md` first. The approach was chosen against four
alternatives and the library search is written down there — do not reopen
either, and do not add a dependency.

## Before you start

`F053` and `F050` must both be done: the card's content arrives with the
query, and the card is a bounded set of rows with no `Expanded` in it.
`F050`'s `50-result.md` carries the measured worst-case card height — use
it as the sanity check on your metric, not as a constant.

## Scope

New, under `frontend/lib/notes/presentation/notes_list/layout/`:

- `masonry_layout.dart` — the value object
- `note_card_metrics.dart` — the height of one card
- `masonry_grid_delegate.dart` — the `SliverGridDelegate` and its
  `SliverGridLayout`

Changed:

- `frontend/lib/notes/presentation/notes_list/notes_list_screen.dart`
- `frontend/lib/notes/presentation/notes_list/widgets/note_card.dart` — the
  title and body rules below, plus any constant the metric needs shared

New tests: `frontend/test/notes/masonry_layout_test.dart` (VM),
`frontend/test/notes/note_card_metrics_test.dart` (`flutter_test`),
plus cases in `frontend/test/notes/notes_list_screen_test.dart`.

Do not touch the cubit, the repository, the service, the editor or the
trash.

## What to build

1. **`MasonryLayout`** — pure Dart, no Flutter import beyond `Rect`/`Size`.
   Constructed from the ordered card heights, the column count, the cross
   spacing, the main spacing and the available width. It packs each card
   into the column that is currently shortest and precomputes the table
   once, then answers:

   - `Rect rectOf(int index)`
   - `double get extent` — the packed height, exactly
   - `int minIndexAt(double scrollOffset)` — the smallest index whose
     **trailing** edge is past the offset, not the first index whose
     leading edge is
   - `int maxIndexAt(double scrollOffset)`

   Ties between equal columns go to the leftmost, so the packing is
   deterministic and the tests can assert positions rather than invariants.

2. **The card's text rules, which only become renderable here.** The title
   loses `maxLines` and its ellipsis entirely: it wraps for as long as it
   takes. The body goes to `maxLines: 10` with `TextOverflow.ellipsis`.
   Both prefer word boundaries and break a word only when a single word is
   wider than the column — Flutter's line breaker does that already, so try
   it plainly and only reach for a zero-width-space workaround if the test
   with a 40-character unbroken word actually fails.

3. **`NoteCardMetrics`** — one function from a `NoteListItem`, a column
   width, a `TextScaler` and the text styles to a height. It measures the
   title with a `TextPainter` at `maxLines: null` and the preview at
   `maxLines: 10`, and adds the fixed rows: the card's padding, the gaps,
   the label strip's one or two rows. It must mirror `NoteCard`'s structure
   row for row — if you find yourself guessing, lift the constant out of
   the card and share it. Memoize per `(noteId, updatedAt, width,
   textScale)`; an edit to one note must not re-measure the account.

4. **The delegate.** `SliverGridDelegate.getLayout` returns a
   `SliverGridLayout` backed by a `MasonryLayout`;
   `getGeometryForChildIndex` returns its rect as a `SliverGridGeometry`,
   `computeMaxScrollOffset` returns its extent, and the two index methods
   forward. `shouldRelayout` compares the layout, not the widget.

5. **`_NotesBody` recomputes, and not in `build`.** It becomes stateful:
   the layout is rebuilt when the items, the column count, the width
   (`LayoutBuilder`) or the text scale (`MediaQuery.textScalerOf`) change,
   and reused otherwise. `frontend/CLAUDE.md` forbids expensive work in
   `build`, and N `TextPainter` layouts on every sync-status publish is
   exactly that. Keep the `ValueListenableBuilder<SyncStatus>` and
   `attentionMessagesFor(status)` where they are.

6. **Delete `mainAxisExtent`** and the comment `F050` left on it.

## Tests

`package:checks` throughout.

VM (`package:test`), over `MasonryLayout` alone:

- `a card lands in the shortest column`
- `the packed height is the tallest column`
- `scroll offsets never decrease as the index grows` — the property
  `RenderSliverGrid` depends on; assert it over a generated set of heights
- `a tall early card is still visible after a later short one` — the
  `minIndexAt` case that a naive binary search gets wrong
- `one column degenerates to a list`

`flutter_test`, over `NoteCardMetrics`:

- `the predicted height matches the laid-out card` — the matrix: empty
  preview, one line, ten lines, more than ten lines, a one-line title, a
  title of forty words, no labels, three labels, `and N more`, with and
  without the attention marker, at text scale 1.0 and 2.0. Build the real
  `NoteCard` at a fixed width, read `tester.getSize`, compare with the
  prediction. **This test is the approach.** If it cannot be made to pass
  exactly, say so in `40-log.md` before loosening it to a tolerance.

Widget, in `notes_list_screen_test.dart`:

- `a short note gets a shorter card than a long one`
- `a very long title is shown in full` — no ellipsis anywhere in the
  title's rendered text, and the card grows instead
- `a title of one very long word breaks across lines`
- `a body longer than ten lines stops at ten and ellipses`
- `only the cards near the viewport are built` — several hundred notes, a
  bounded `find.byType(NoteCard)` count
- `raising the text scale reflows the list`

## Definition of done

```bash
cd frontend && fvm dart format .
cd frontend && fvm flutter analyze     # zero issues
cd frontend && fvm flutter test
```

Documentation, in the same pass:

- **`doc/adr/0031-the-notes-list-computes-its-own-layout.md`** — Client,
  Accepted, built. What it decides: the list predicts heights and packs
  them itself rather than taking a layout dependency or writing a render
  object; the card's height is a declared function of its content; the
  prediction is a tested contract. Carry the refusal of
  `flutter_staggered_grid_view` and the library table across from
  `10-description.md`, since that is long-term knowledge and this task
  directory is not. Add the row to `doc/adr/README.md`.
- **`frontend/doc/architecture/notes-list.md`** — new page: the four
  pieces, the monotonicity property, what `F026` will ask the model for,
  and what to do if the adapter ever breaks. Link it from
  `frontend/doc/architecture.md`'s table.
- Anything in `frontend/doc/architecture/things-that-bit-us.md` that the
  build actually bit you with.

Write `40-log.md` as you go and `50-result.md` at the end, with a
Conventional Commit proposal (`feat(notes): ...`). Do not commit and do not
push.

## If the adapter fights you

The fallback is not a dependency and not a render object: it is the same
`MasonryLayout` over a `Stack` of `Positioned` children in a
`SingleChildScrollView`, which loses laziness and keeps everything else.
Take it only after saying in `40-log.md` what `RenderSliverGrid` actually
did, and raise a follow-up rather than leaving the criterion silently
unmet.
