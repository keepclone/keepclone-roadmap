# Cut the note card back to what it shows

# Abstract

A card with wrapping labels overflows by 60px and carries two controls the
editor already has

# Context

This task was `Let a note card fit its content, and stop it overflowing`
until 2026-08-15, when the varying-height grid was split out of it into
`F054`. What is left here is the card itself: what it shows, and that
nothing it shows can overflow. The directory slug remembers the old title.

Two complaints, both in `note_card.dart`:

- **A card with enough labels to wrap onto a second row overflows its tile
  by 60 pixels** — the yellow-and-black stripe in debug, clipped content in
  release. The labels are a `Wrap` with no limit on how many chips it emits
  (`:107-119`).
- **The card carries actions that belong in the editor**: a pin
  `IconButton` beside the title (`:76-83`) and an archive `IconButton` on a
  row of its own at the bottom (`:120-129`). The bottom row is most of what
  makes the card tall, and both actions are already in the editor's app bar.

**The title and the body keep the rules they have today**, one ellipsing
line and three preview lines. What they should be — a title that wraps as
far as it needs with no fade-out, and a body of up to ten wrapped lines —
is `F054`'s, and deliberately: both are unrenderable inside a tile of fixed
height, and this task finishes with that tile still in place. Splitting them
off is what keeps this one from inventing an interim rule that contradicts
the real one for the length of a single task.

**A note this leaves behind:** removing both buttons takes pin and archive
off the list entirely, so they can only be reached by opening a note. That
is the request, and it matches Keep, which puts no pin control on a card
either.

**No pin marker replaces the button.** The card renders nothing about
pinned state — not a button, not an icon. The user's instruction is that
the list "should have a SECTION for pinned, but it should not render the
pin-icon per card", and `F052` supplies that section. Until it lands,
pinning is legible only through the ordering it already has; that gap is
the reason `F052` was pulled into v1 out of `F023`.

## The card also has to become predictable

`F054` lays the list out from heights it computes **before** any card is
built. That only works if a card's height is a function of what it shows,
so this task is where the card stops depending on the box it is given: no
`Expanded`, no `Spacer`, no content that can grow without a bound. Every
part of the card is one of a fixed set of rows, each of which either has a
known height or a known line count.

Nothing here computes a height — that is `F054`'s — but a card that cannot
state its own worst case is a card `F054` cannot lay out.

## The tile stays fixed, and the card only gets smaller

The grid is still `SliverGridDelegateWithFixedCrossAxisCount(mainAxisExtent:
220)` (`notes_list_screen.dart:228-233`) when this task finishes, and that
is fine: everything here subtracts. The archive row goes, the pin button
goes, the label strip gains a ceiling, and nothing gains a line. The number
can come down to whatever the new worst case needs, and `F054` deletes it.

## Not in scope: the trash

The trash grid uses the same `mainAxisExtent: 220`
(`trash_screen.dart:118-125`), so a trashed note gets the same box whatever
it holds. It does **not** share the overflow defect: `TrashedNoteCard` wraps
its preview in an `Expanded` (`trashed_note_card.dart:55-65`), so it fills
the tile rather than exceeding it, and it renders no label chips at all.
Its two icon buttons are also not the list's — restore and delete-forever
are the only way to act on a trashed note, and the editor does not offer
them.

The trash is therefore left alone: it has the cosmetic half of the problem
and none of the bug, and the fix for it is a different card. This is
recorded rather than silently skipped, and the executor notes it as a
follow-up in `50-result.md`.

# Goal

The card shows a title, a preview, at most three label entries and nothing
else — no action buttons, no overflow, and no part of it whose height
depends on the box it is given.

# Acceptance Criteria

- The pin and the archive icon buttons are gone from the card, along with
  the bottom row that held the archive one. `NoteCard` no longer takes
  `onTogglePinned` or `onToggleArchived`, and the call site drops them
  (`notes_list_screen.dart:255-256`).
- No pin icon is rendered on a card in any form. Archived needs no marker
  either — the query filters on `archived` (`note_repository.dart:30`), so
  an archived note only ever appears in the Archive view, where all of them
  are.
- The title and the preview are untouched: one ellipsing line and three
  preview lines, exactly as today. `F054` changes both.
- At most three label entries are rendered. With more than three, the first
  two are shown as chips and the third is a chip reading `and N more`, where
  `N` is the number not shown.
- No overflow in any combination of title length, preview length, label
  count and attention marker — including the case that overflows today,
  several labels wrapping onto a second row.
- No part of the card is sized by its parent: no `Expanded`, no `Spacer`,
  no `Flexible` that would make the height depend on the tile.
- `mainAxisExtent` in `notes_list_screen.dart` matches the new worst-case
  card, which is shorter than today's, and the code says `F054` removes it.
- `NotesListCubit.togglePinned` and `toggleArchived` are deleted with their
  last callers; `NoteService`'s stay, because the editor drives both through
  `EditorSession`.
- `notes_list_screen_test.dart:201` (`pinning a note shows its pinned icon
  in the list`) asserts the icon this task removes. It is repurposed, not
  deleted: same arrange, inverted assertion, renamed for the new behaviour.
  The positive coverage — that pinning is *visible* — lands in `F052`'s
  section tests.
- Covered by widget tests for the three-label rule and the no-overflow
  case.
- The trash screen and `TrashedNoteCard` are unchanged.

# Evidence

- User report, 2026-08-15, naming the 60-pixel bottom overflow with multiple
  wrapping labels
- `frontend/lib/notes/presentation/notes_list/widgets/note_card.dart:76-83`
  — the pin button; `:107-119` — the unbounded label `Wrap`; `:120-129` —
  the archive row
- `frontend/lib/notes/presentation/notes_list/notes_list_screen.dart:228-233`
  — `mainAxisExtent: 220`, the fixed tile height this leaves in place
- `frontend/lib/notes/domain/document_text_preview.dart:7` — the
  100-character cap that already exists
- `frontend/lib/notes/data/note_repository.dart:30-33` — the archived filter
  and pinned-first ordering
- `frontend/lib/notes/presentation/trash/widgets/trashed_note_card.dart:55`
  — the `Expanded` that keeps the trash card from overflowing

# Settled: the label rule

- **`and N more` is a `Chip` like the labels beside it.** Changed at review
  on 2026-08-15, on the user's call. It was prepared as plain text, on the
  argument that a chip names a label you could act on while "and 2 more"
  names none. That argument does not survive this card: *no* chip on it is a
  control — the whole strip is display — so a chip there offers nothing the
  labels do not, and a bare line of text among chips reads as a mistake
  rather than as the summary it is. It sits in the same `Wrap` and carries
  the same style, which is what makes the strip read as one row of labels.
- **The chips are gaps apart in both directions.** `Wrap` leaves
  `runSpacing` at zero unless told otherwise, so a strip that wrapped had
  its second row flush against the first. One value, `4`, for `spacing` and
  `runSpacing` alike. Also changed at review, and it costs 8 pixels of the
  worst-case card.
- **The rule lives in the card**, as a small private `_LabelStrip` widget in
  `note_card.dart`, not beside `LabelIndex`. `LabelIndex` owns exactly one
  rule about how labels are presented — their order — and says so
  (`label_index.dart:16-21`); a display budget of three is this card's
  layout constraint, and putting it in the domain would hand it to every
  caller of `activeOf`, including the drawer and the pickers.

# Two findings kept from the first preparation

This task was prepared to `ready` on 2026-08-15 and returned to the backlog
the same day when `flutter_staggered_grid_view` was refused; the layout
argument that followed now lives in `F054`. Two findings from the discarded
plan are kept here because rediscovering them costs more than reading them:

- **The overflow test is silent when it is wrong.** `tester.takeException()`
  returns null both when nothing overflowed and when the test never managed
  to make the label strip wrap. The regression test has to be watched
  failing against today's code before it is trusted.
- Card tests belong in a new `frontend/test/notes/note_card_test.dart`;
  there is none today.
