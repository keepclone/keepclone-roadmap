# Log — F054

## 2026-08-16 — agent — started

Dependencies checked: `F053` and `F050` are both `done`. `NoteListItem`
carries `preview` out of the list query, and `NoteCard` is a bounded set of
rows with `MainAxisSize.min` and no vertical flex — the two preconditions
this task's height prediction needs.

Branch `feat/F054-masonry-notes-list` cut off local `main` (559aef8).
Status moved `ready → in-progress`.

Starting order follows `30-plan.md`: `MasonryLayout` first with its VM
tests, then the card's text rules, then `NoteCardMetrics` against the real
card, then the delegate, then `_NotesBody`.

Next: write `masonry_layout.dart` and its VM test.

## 2026-08-16 — agent — the model, and its tests

`MasonryLayout` is in, with 15 tests green, including the monotonicity
property over 400 generated heights and the overlapping-tall-card case that
`minIndexAt` exists for.

**The plan's "plain VM test, no widgets" is not available here.**
`package:test` is not a dev dependency of `frontend/` — every unit test in
this repo (`label_index_test.dart` and the rest) imports `flutter_test`,
which re-exports it. Followed the repo rather than the plan and added no
dependency for it. The file still has no widget in it, which is what the
separation was for.

## 2026-08-16 — agent — the prediction, and what it cost to make exact

`NoteCardMetrics` predicts a card's height exactly across the whole matrix:
12 arrangements × 2 column widths (162 and 380) × 3 text scales (1.0, 1.5,
2.0), 72 cases, all equal to the pixel. No tolerance was needed.

Three things had to be worked out rather than assumed:

- **A chip is two pixels wider and taller than Material's own arithmetic
  says.** `_RenderChip` sizes the content box, the density adjustment and
  the padding — and then `Ink` pads its child by the decoration's
  `dimensions`, which for a shape with a 1-pixel `BorderSide` is
  `EdgeInsets.all(1)`. The outline is layout, not paint. Predicted 144.5×28
  against a measured 146.5×30 until that was added.
- **Material's defaults cannot be predicted, so the card stops using them.**
  `Card.margin`, and the chip's `padding`, `labelPadding` and `side` are now
  set on the widgets from `NoteCardGeometry`, which is also what the metric
  reads. The look is unchanged at every scale tested; what changed is that
  a Flutter release can no longer move the card without moving the
  prediction with it.
- **`_kChipHeight` (32) is private and had to be mirrored.** It is the one
  Flutter constant the metric copies. The matrix test is what will notice if
  a release moves it.

Also settled while here: the marker row went to `CrossAxisAlignment.start`.
With a one-line title it was centred; with a title of six lines, centring
the marker against the whole block puts it nowhere useful.

Next: the grid delegate, then `_NotesBody`.

## 2026-08-16 — agent — the adapter, and one class that was not needed

The delegate went in as planned and `RenderSliverGrid` did not fight it: no
fallback, no `Stack`, laziness intact.

**`MasonryChildDelegate` was written and then deleted.** `20-prompt.md`
does not ask for it, but the exact-extent criterion seemed to: a
`SliverChildBuilderDelegate` returns null from `estimateMaxScrollOffset`,
and the element then extrapolates the total from the average of the
children on screen. It turns out `SliverGrid` overrides that fallback with
`gridDelegate.getLayout(constraints).computeMaxScrollOffset(...)` — so the
exact extent was already coming from the grid layout, and the subclass was
dead weight in the render path. The list is back to a plain
`GridView.builder`.

Found by writing the test first and watching it *not* fail: with the
override replaced by `null`, the extent was unchanged at every offset. That
is why there is now a second extent test that scrolls to the end and checks
the deepest card sits flush against the padding — it fails when
`computeMaxScrollOffset` is off by 50, which the constancy test alone does
not.

**A departure from `20-prompt.md`, deliberately.** The prompt lists the
recompute triggers as items, column count, width and text scale. The
attention markers belong on that list too: a marker takes 22 pixels off the
title's width, which is enough to wrap the title onto another line and make
the card taller than the layout says it is. `_NotesMasonry` therefore sits
below the `ValueListenableBuilder` — which stays where the prompt asked —
and takes the messages as an input.

Also cost time, and is now in `things-that-bit-us.md`: a widget test
measuring a card's natural height against `MaterialApp.home` measures the
600-pixel test window instead, and a card that wants 630 reports a
`RenderFlex` overflow of exactly 30. It reads as a wrong prediction and is
not one.

## 2026-08-16 — agent — a self-inflicted one, worth writing down

`fvm dart format .` was run twice from the repository root rather than from
`frontend/`, where there is no `.fvmrc` — so it resolved a different Dart
SDK and reformatted 139 files in the old style. Both times the fix was to
re-run it from `frontend/` with the pinned SDK, which restored every file;
no content was lost. `frontend/CLAUDE.md` already says to `cd frontend`
first, and this is what it costs not to.

## 2026-08-16 — agent — done

`fvm flutter analyze` clean, `fvm flutter test` green at 1027 tests.
ADR-0031 written and indexed, `frontend/doc/architecture/notes-list.md`
added and linked, three entries added to `things-that-bit-us.md`.

Status moved `in-progress → review`.

## 2026-08-16 — user — a card overflowing on the emulator

Screenshot from a device: the note `dfghghd` has a long body and its card
draws `BOTTOM OVERFLOWED BY 179 PIXELS`, with the cards below it overlapping
its text. Every test was green, so this is a hole in the tests as much as in
the code. Status back to `in-progress`.

## 2026-08-16 — agent — the memo was keyed on a stamp that does not stand for the content

**`NoteCardMetrics` keyed its memo on the note's id and `updatedAt`**, using
the timestamp as a proxy for "the title and the preview". It is not one.
`NoteService.recordTransaction` writes the *document* row and never touches
the note row — that separation is the editor's own and is why the list can
stay off the document blobs (`frontend/doc/architecture/editor.md`). So
typing a body changes `item.preview` while `note.updatedAt` stands still,
the key does not move, and the card keeps the height it had when the note
was empty.

That is exactly the screenshot: the user typed a title (which stamps the
note, so the card was measured at one line of preview), then typed the body
(which does not), and the layout went on believing the card was 80 pixels
tall while the widget drew ten lines into it.

**Why the tests missed it.** The memo test that existed —
`an edited note is measured again` — bumped `updatedAt` when it lengthened
the preview, so it exercised the case the key *does* handle. The prediction
matrix never goes near the memo: it measures each case once. And nothing
drove the real path, which is a document write landing under a list that is
already on screen.

**The fix.** The key is the content that was measured: a record of the
`NoteListItem` itself, the strip's entries and the marker. `NoteListItem` is
a freezed value, so it compares by content and the key costs a reference
rather than a copy of the preview. `updatedAt` is out of the picture.

**Three tests, each watched failing first.**

- `a note whose body grew is measured again, not remembered` — the same note
  byte for byte, `updatedAt` included, with a longer preview. Failed at
  `80.0`, which is the number from the screenshot.
- `a retitled note` and `a marked note`, the two other things the key has to
  separate, since the old test only covered one of them.
- `typing a body into a note grows its card`, through `NotesListScreen`
  against the real service — the path that broke. With the old key restored
  it reports `A RenderFlex overflowed by 180 pixels on the bottom`, against
  the 179 on the device.

The lesson is in `things-that-bit-us.md`, because it is not about this
layout: `notes.updated_at` looks like a content version and is not one, and
anything caching per note off it is stale for the commonest edit there is.

## 2026-08-16 — agent — done again

`fvm flutter analyze` clean, `fvm flutter test` green at 1030 tests.
Status moved `in-progress → review`.
