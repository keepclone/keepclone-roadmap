# B108 log

Branch `fix/B108-collage-to-the-card-edges`, cut from `2b14a55` (main,
carrying F143). Tip `8b372fb`, one commit.

## Baseline, on the branch point

```text
fvm dart format --output=none --set-exit-if-changed .   Formatted 206 files (0 changed); exit 0
fvm flutter analyze                                     No issues found!
fvm flutter test                                        +1386: All tests passed!
```

## Red before green

New `test/notes/list/note_card_collage_test.dart`, on today's card:

```text
a card with pictures draws the collage from edge to edge at its top
  Expected: <4.0>  Actual: <16.0>                        [E]
the collage is clipped to the card's rounded corners
  Expected: <Color(0.9216, 0.8824, 0.8314)>  (the tile's fill)
  Actual:   <Color(0.9804, 0.6863, 0.6588)>  (the coral card)   [E]
the title sits the card's padding below the collage and in from its sides
  Expected: <64.0>  Actual: <60.0>                       [E]
a card without pictures keeps its title at the card's padding   (guard, green)
```

The clip claim was also seen red on its own: with the collage moved out
of the padding and no clip yet, the corner pixel was the picture's fill
where the ground should be:

```text
the collage is clipped to the card's rounded corners
  Expected: <Color(alpha: 0.0 ...)>  Actual: <Color(alpha: 1.0, 0.9216, 0.8824, 0.8314)>  [E]
```

The metrics matrix at the widget change: `+183 -66: Some tests failed.`
The 66 are exactly the eleven cases that draw pictures, each at both
widths and three scales (e.g. `Expected: <211.0> Actual: <219.0>`); the
zero-size picture (drawn nowhere) and every card without pictures stayed
green.

## The metric: an ulp, and the sum order

With the width and the gap moved, the matrix went to `+248 -1`:

```text
at 380 pixels and text scale 2.0 ... three very wide ones, which make a row a hairline
  Expected: <136.26666666666668>  Actual: <136.26666666666665>
```

The prediction summed `fixed + grid + title + preview + strip`; the laid-out
card sums box inside box — the text column, the padding round it, then the
outer column (collage + padded), then the margin. With the collage no
longer inside the padding the two orders land one ulp apart on that case.
No tolerance: `_heightOf` now adds in the widget's order (`_textHeight`,
then `padding.vertical + text`, then `grid + padded`, then the margin),
and the matrix is green (`+249`). The reason is written on `_heightOf`
and in `notes-list.md`.

## Frames

`{keepclone}/screenshots/B108-8b372fb`: `light.png` and
`dark.png` (the real `NotesListScreen`, 360 dp at 2x, nine cards: pinned
and not, coloured and uncoloured, one/two/three/five pictures, one
selected card with pictures, real JPEG bytes decoded by the app's own
pipeline, Roboto from the Flutter SDK); `*-corners.png` magnify the top-left
corners (beach, —, sunset, trip (selected), —, night, —; the right-corner
crops miss their corner and show nothing). The scratch test and the crop
script are beside them.

What the corners show: **the fringe D3 named is there.** At 2x, a
one-pixel ring of the picture's colour sits outside the border along the
arc — blue outside the hairline on "Beach day", pink outside the 2 dp
selection on "Trip", in both brightnesses. It is visible at 16x
magnification; at 1:1 in the full frames it is not something I could pick
out. Cause, as far as I can tell: the clip and the border's outer edge are
the same curve, each antialiased, so the picture's partial coverage under
the stroke's partial coverage leaves `(1-c)·c` of the picture outside.
`Clip.antiAliasWithSaveLayer` was tried for comparison (not shipped;
`savelayer-comparison/`): the ring is a little paler, not gone. The
coloured cards without a border ("Night sky", "Forest") show a plain
antialiased edge against the ground, no fringe beyond it.

## Gate

```text
fvm dart format --output=none --set-exit-if-changed .   Formatted 207 files (0 changed); exit 0
fvm flutter analyze                                     No issues found! (ran in 6.9s)
fvm flutter test                                        +1390: All tests passed!
fvm flutter test test/notes/list/note_card_metrics_test.dart   +249: All tests passed!
grep -rn attachmentGridGap mobile/lib mobile/test mobile/doc   (nothing; exit 1)
grep -n clipBehavior mobile/lib/notes/list/widgets/note_card.dart
  322:          clipBehavior: Clip.antiAlias,
git diff --stat 2b14a55 -- frontend core backend mobile/lib/core   (nothing)
ls screenshots/B108-8b372fb/   light.png dark.png (+ corners, scratch test)
```

The gate's `git diff --stat main` was run against `2b14a55`, which is
`main` at the branch point.

## Review round 1

Rebased onto `092874a` (B105, B106, B081 landed) without conflict; the
commit is now `929c11a`, still one. No lib change in this round.

- **D2 was unpinned.** Mutating `attachmentsFor` back to
  `width: contentWidth` left `test/notes/list` green: the collage test
  measured `ReservedAttachmentBoxes`, whose `Row` fills the column
  whatever the tiles' widths, and the clip test sampled only the left.
  The edge test now takes three pictures and asserts the first
  `AttachmentTile` at the surface's top-left and the last one's right on
  the surface's right edge; the clip test samples the top-right corner
  and below it too. Under the mutation, once:
  ```text
  a card with pictures draws the collage from edge to edge at its top
    Expected: <176.0>  Actual: <152.0>                               [E]
  the collage is clipped to the card's rounded corners
    Expected: <Color(0.9216, 0.8824, 0.8314)>  Actual: <Color(0.9804, 0.6863, 0.6588)>  [E]
  +568 -2: Some tests failed.
  ```
  Mutation reverted.
- **The sum order is a trap now**, not only comments:
  `notes-list.md#the-prediction-has-to-add-the-rows-in-the-cards-own-order`,
  binding `note_card_metrics.dart` and `note_card.dart`; `cairn context`
  lists it on both.
- `pictures.md` "The collage" reflowed.

Gate after the round:

```text
fvm dart format . --set-exit-if-changed   Formatted 207 files (0 changed); exit 0
fvm flutter analyze                       No issues found! (ran in 6.8s)
fvm flutter test                          +1399: All tests passed!
fvm flutter test test/notes/list/note_card_metrics_test.dart   +249: All tests passed!
cairn context .../layout/note_card_metrics.dart   traps: "The prediction has to add the rows in the card's own order"
git diff --stat 092874a -- frontend core backend mobile/lib/core   (nothing)
```

Frames not re-rendered: no lib code changed in this round.
