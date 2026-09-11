# Log

## Baseline, before the first edit

The plan's gate lines, run on the branch cut from `main` at `aef4dde`:

```text
fvm flutter analyze   -> No issues found!            (exit 0)
fvm flutter test      -> All tests passed! 2091      (exit 0)
cairn arch check      -> no findings
```

Every narrow line in the done gate also has its starting verdict: the four
`grep` lines answer nothing on a tree where none of the files they name
exists yet, and the two that must *stop* answering (`attachments.md`'s
"Nothing draws an attachment", `button_names_test.dart`'s viewer import)
answer 1 and 0 respectively — so each is a line whose verdict this change
has to move, not one that already passes.

## Two decisions the plan left to the executor, and what they cost

**The last tile takes the remainder of the row *including the gaps*, not of
`available`.** The plan's arithmetic hands the last tile `available - sum(w
before)`, which makes the tiles sum to `available` — but a `Row` accumulates
`w0, gap, w1, gap, w2` in that order, and an overflow is judged against that
accumulation rather than against the tile widths alone. So the packer walks
the row in the layout's own order and gives the last tile `rowWidth - spent`.
The same reasoning applies to stacking the rows: `sum(heights) + gap * (n-1)`
and the left-to-right accumulation a `Column` does group the same doubles
differently, and ADR-0031 asserts the prediction exactly. The whole matrix
passes with no tolerance, at both widths and all three text scales.

**`_stripHeight` had to stop being a count times a height.** It was `runs *
chipHeight + (runs - 1) * gap`, which is right only while every run has the
same height. The play icon is a fixed 24 pixels against a chip's ~33, and at
the narrow width a long label name pushes the icon onto a run of its own with
nothing but itself to set that run's height. It now walks the runs and
mirrors `RenderWrap`'s own grouping of the gaps — a finished run contributes
its height *and* the gap after it, the last only its height
(`rendering/wrap.dart`). That grouping is not cosmetic: the old form and the
interleaved form differ in the last bit.

## A correction to the plan, and one addition to it

**The label join had to be deduped too, which the plan only asked for the
attachments.** Two one-to-many left joins in one query multiply each other,
so a note with three labels and four pictures came back as twelve rows
carrying every label four times as well as every picture three times.
`_groupRows` collects labels into a set and attachments into a map keyed on
`position`. Written up as a trap on `persistence.md`.

**The viewer's waiting state is a flat fill and not a spinner**, decided
against `pumpAndSettle` rather than against the design. A
`CircularProgressIndicator` never lets a frame stop being scheduled, so every
test that reached the viewer failed with a bare "pumpAndSettle timed out" —
including the `button_names_test.dart` case the acceptance criteria ask for.
A flat fill costs nothing here: a blob is read from this device first, so the
spinner was mostly going to be a flash. Written up as a trap on `testing.md`,
with a second one beside it for the other half-hour this cost: image decoding
completes on the real event loop, so `await createTestImage()` written
straight into a `testWidgets` body hangs to the suite timeout and belongs
inside `tester.runAsync`.

## What the packer refuses, which nothing asked for

An `image/` entry carries both dimensions by `NoteAttachment.fromJson`'s rule
and is *not* required to make them positive. A zero divides the row by an
infinite aspect sum and hands `SizedBox` a `NaN`, which is a crash in a
layout rather than a wrong layout — from a record another device wrote. Such
an entry is drawn nowhere, the way the pictures a card had no room for are,
and it is not counted as something to play either. `note_attachment.dart` is
F078's and was not opened.
