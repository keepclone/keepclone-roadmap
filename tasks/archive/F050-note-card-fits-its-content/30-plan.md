# Plan — F050

# Analysis

The overflow has one cause: the label `Wrap` emits a chip per label with
nothing bounding the count, inside a tile of fixed height. Capping the
strip at three entries fixes it outright — two rows of chips is the most
the card can now produce, and that is inside the budget.

Everything else in the task is subtraction. The two icon buttons go, and
with them the bottom row, which is the tallest thing on the card and the
reason a one-line note looks like a ten-line one. Their cubit methods lose
their last callers in the same edit; `NoteService`'s equivalents stay,
because `EditorSession` drives both from the editor's app bar.

Nothing is added, which is what keeps the tile fixed through this task: the
worst-case card can only shrink, so `mainAxisExtent` comes down rather than
up and the overflow cannot come back before `F054` deletes it. The title
and body rules the user asked for — an unbounded wrapping title, ten body
lines — are `F054`'s precisely because they are the two things that would
have made the card taller than any fixed tile.

One thing was checked rather than assumed: **`Card` stretches to the tile
it is given**, so a shorter card does not look shorter until `F054` lands.
Nothing here can demonstrate a height difference on screen; the widget
tests assert the card's own size, not the tile's.

# Implementation Strategy

Card first, call site second, tests throughout. The card's build method
ends up as a `Column(mainAxisSize: MainAxisSize.min)` of three rows —
marker-and-title, preview, label strip — each bounded, none of them
`Expanded`. That structure is the deliverable as much as the visible
change is: `F054` reads it to work out what a card's height is a function
of.

The interim extent is measured, not guessed: build the worst-case card in
a widget test (three-line title, three-line preview, four labels, an
attention marker), read its height, and put that number in the delegate.

# Files to Modify

| File | Change |
| --- | --- |
| `notes_list/widgets/note_card.dart` | buttons out, `_LabelStrip`, rows bounded |
| `notes_list/notes_list_screen.dart` | drop the two callbacks; `mainAxisExtent` from the new worst case |
| `notes_list/notes_list_cubit.dart` | delete `togglePinned`, `toggleArchived` |
| `test/notes/note_card_test.dart` | new: labels, title, overflow |
| `test/notes/notes_list_screen_test.dart` | the pin assertion, inverted |

# Task Checklist

1. Strip both buttons and the bottom row; delete the two cubit methods.
2. Add `_LabelStrip` with the `and N more` rule.
3. Write the overflow regression test and **watch it fail** against the
   pre-change card.
4. Measure the worst-case card height; set `mainAxisExtent` from it.
5. Invert the pin-icon assertion in the list test.
6. Format, analyze clean, whole suite green.
7. `50-result.md`, carrying the measured height and the row structure
   forward to `F054`.

# Amended during execution

**"Everything subtracts" was wrong about the worst case.** The analysis
above assumed the tile could only come down, because the two buttons and the
bottom row went. They did — a plain card is now 80 pixels and a one-label
card 118 — but the *worst* case was never inside 220 to begin with: today's
card overflows there rather than fitting, so there was no old worst case to
subtract from.

Measured at 162 pixels, the narrowest column the list produces, with the
label strip capped at three entries: three chips each taking a row of their
own came to 256. What closed the gap was the chip itself. A card's chip is
not a control — nothing taps it — so Material's 48-pixel tap target and its
`labelLarge` text are both paid for nothing: `shrinkWrap` and `labelMedium`
take a chip from 40 pixels to 30, and the worst case from 256 to **218**.

It is a ceiling at any column width: the strip cannot exceed three rows, a
chip's label is one faded line however long the name is (`RawChip` sets
`maxLines: 1`), and every other row is a fixed line count.

**Review moved it to 226.** The count entry became a chip and the strip
gained the run spacing it was missing, which costs 8 pixels on the tallest
arrangement. `noteCardTileExtent = 226` — above the 220 it replaced, and
against the acceptance criterion that asked for a smaller number. That
criterion assumed a worst case that shrank; there was never one to shrink,
and the reviewer traded the pixels for a strip that reads as one row of
labels.

# Risks

- **The overflow test passes for the wrong reason.** `takeException()`
  cannot tell "nothing overflowed" from "the arrangement never wrapped".
  The red run is the only proof; run it before the fix.
- **Deleting the cubit methods breaks tests that call them.** They are the
  last callers by design, but the list test may drive pinning through the
  cubit. Repoint those at `NoteService` rather than reinstating the method.
- **The temptation to land the title rule here.** It is the user's
  requirement and it is one line of `Text` configuration, which is exactly
  why it will look like it belongs. It does not: an unbounded title inside
  a 220-pixel tile is the overflow this task exists to close, reintroduced
  by the fix for something else.
- **A `Flexible` slipped back in** would compile, look right, and make
  `F054`'s height model wrong in a way no test here would catch. Grep the
  final card for `Expanded`, `Flexible` and `Spacer` before finishing.
