# Plan: draw the card's collage to the card's edges

Shell only (`mobile/`). Branch from the `main` that carries `F143`: it
moves `note_palette.dart` and rewrites an import in `note_card.dart` and
two card tests, and this task edits the same file.

## Analysis

```yaml
mobile/lib/notes/list/widgets/note_card.dart:
  NoteCard.build: >-
    Card > InkWell > Padding(NoteCardGeometry.padding, 12 all round) >
    Column[collage, SizedBox(attachmentGridGap 8), title, titleGap,
    preview, strip]. The collage is inside the padding.
  Card.clipBehavior: unset, so Clip.none — nothing clips to the corners
  Card.borderOnForeground: default true — the border (hairline, or the
    selection's 2 dp) is painted over the child
  NoteCardGeometry.attachmentGridGap: 8, used here and in the metric
mobile/lib/notes/list/layout/note_card_metrics.dart:
  contentWidth: column - margin(8) - padding(24); the text's width AND
    the width attachmentsFor packs the collage at
  _heightOf: margin + padding + titleGap + (collage + attachmentGridGap)
    + title + preview + strip
mobile/lib/notes/editor/note_pictures.dart:
  NoteCollage.gap: 12, the editor's collage-to-title gap; its doc names
    NoteCardGeometry.attachmentGridGap
tests:
  test/notes/list/note_card_metrics_test.dart: the exact-height matrix
    (one, two, three, four, six, seven pictures, a tall one, a
    zero-size one, memos) at 162 and 380 dp and three text scales
  test/notes/list/note_card_hairline_test.dart: side, elevation, shadow
used by: masonry_section.dart (list, the card in hand), trash_view.dart
```

Measured today at a 180 dp column (see `10-description.md`): collage
`16,16..164,127` in a card `0..180 x 0..199` (margin included), so 12 dp
in from the surface's top, left and right; title 8 dp below.

## Implementation Strategy

The card becomes `Card(clipBehavior: antiAlias) > InkWell > Column[
collage (when it has rows), Padding(NoteCardGeometry.padding) > Column[
title, titleGap, preview, strip ] ]`.

| # | Decision | Default | Why | Open to veto |
|---|---|---|---|---|
| D1 | The gap between collage and title | The text block keeps its whole 12 dp padding, so the title sits 12 dp below the collage; `attachmentGridGap` is retired | Keep's text sits at the card's padding below the picture, and the editor's `NoteCollage.gap` is 12: the card and the editor agree. One constant fewer, and no padding that depends on whether there is a collage. Rejected: keeping 8 by trimming the text's top padding when a collage is drawn, a conditional the metric would have to mirror | yes — a veto keeps 8 and the constant |
| D2 | The collage's width | The card's own width, `column - margin.horizontal`, packed and drawn at it | Full-bleed; the border is inside the shape and is paint, so it takes no width. The metric gains that width beside `contentWidth` (a name like `cardWidth`), which stays the text's | no |
| D3 | The corner clip | `Clip.antiAlias` on the card's `Card`, which clips the collage and the ink to the rounded shape | The shape already exists and the border is on the foreground, so the hairline and the selection lie over the picture as in Keep. Rejected: a `ClipRRect` round the collage alone, a second statement of the radius | yes, from the frames |
| D4 | Where the border sits over a picture | Where it is today: `borderOnForeground` (the default), inside the shape | Keep's hairline lies over its picture. Nothing to change; the frames show it | yes, from the frames |

What does not change: the margin, the corner radius, the hairline and
selection colours, the text rows and their 12 dp side and bottom padding,
the packing rule (`AttachmentBoxPlan`), the card in the hand, the card
without pictures.

## Files to Modify

| File | Why |
|---|---|
| `mobile/lib/notes/list/widgets/note_card.dart` | the collage out of the padding; the clip; `attachmentGridGap` gone (D1); the class docs that say where the collage sits |
| `mobile/lib/notes/list/layout/note_card_metrics.dart` | the collage packed at the card's width; `_heightOf` without the gap and with the text padding counted as it is now drawn; the docs |
| `mobile/lib/notes/editor/note_pictures.dart` | `NoteCollage.gap`'s doc names the retired constant (D1); doc only |
| `mobile/test/notes/list/note_card_metrics_test.dart` | cases the matrix does not yet hold, if any are needed for the claims below |
| a new or existing card test under `mobile/test/notes/list/` | the edge, clip and padding claims |
| `mobile/doc/architecture/notes-list.md` | "What is reserved, and what is left named": the collage is full-bleed on the card as in the editor, the corners clip it, the text keeps the padding below |
| `mobile/doc/architecture/pictures.md` | "The collage": "the editor draws every row, edge to edge" becomes true of both surfaces, the card's two rows included |

## Task Checklist

1. Baseline on the branch point: the mobile gate green; note the result.
2. Write the widget tests, each red on today's card where the
   behaviour changes:
   - a card with pictures: the collage's left, top and right edges are
     the card surface's (the `Card`'s rect less its margin) — red today
   - the pictures are clipped to the card's rounded corners — red today
   - the title keeps 12 dp from the card's left and right, and sits
     12 dp below the collage (D1) — red today on the gap
   - a card without pictures: the title 12 dp from the surface's top,
     left and right — green today and after (a guard, not red first)
3. Change `NoteCard`. The metrics matrix goes red here for every case
   with pictures; record that in the log as the red the metric claim
   was seen at.
4. Change `NoteCardMetrics`; the matrix and the new tests go green. The
   matrix covers one, three and six pictures at both widths and three
   scales; add a case only if a claim is not already held.
5. Render the frames (below) and write their path in `40-log.md`.
6. The two architecture pages, the editor doc line, the code docs.
7. The done gate.

### Frames for the maintainer

A throwaway widget test renders the real list, as `T073` did: a mix of
cards with and without pictures, coloured and uncoloured, pinned and
not, one selected card with pictures, at a two-column phone width, light
and dark. The pictures are real bytes, not placeholders: a placeholder
cannot show the clip or the hairline lying over a picture. Include a
one-picture card, a three-picture row and a two-row collage.

```yaml
out:   {keepclone}/screenshots/B108-<sha>/  # sha: the
       # commit the frames are drawn from, short
files: light.png, dark.png (more if a frame gets crowded), and the
       scratch test beside them, prefixed B108-
never: a golden file, a font or the scratch test under mobile/
```

A veto from a frame becomes a follow-up task, not a reopening.

## Boundaries

- **`mobile/` only.** `frontend/` is a read-only reference (its card
  insets the collage too; this is a change toward Keep, not toward it),
  and nothing under `core/`, `backend/` or `mobile/lib/core/` moves.
- **`AttachmentBoxPlan` and `attachment_box_plan.dart` are not
  edited.** Only the width it is handed changes. The packing rule
  (newest first, three to a row, nothing cropped) is `B055`'s to
  change, not this task's.
- **`AttachmentTile`, `DeliveryBadge` and the editor's `NoteCollage`
  layout are not touched**; the editor is already full-bleed (`F116`
  D12). The one editor edit is `NoteCollage.gap`'s doc comment.
- **The card's height stays a function of what it shows.** No
  `LayoutBuilder`, no measured width inside `NoteCard`: the collage is
  drawn from the plan the metric handed it, as today (ADR-0031).
- **The prediction stays exact.** No tolerance enters
  `note_card_metrics_test.dart`.
- **T073's card is unchanged elsewhere**: `_side`, the elevation, the
  shadow colour and `inHandElevation` stay; `note_card_hairline_test.dart`
  passes untouched.
- **The margin, corner radius, `padding` and every text-row constant keep
  their values.** Only `attachmentGridGap` goes (D1).
- **The long-press `GestureDetector` stays outside the `Card`**: the
  one-recognizer trap (`notes-list.md`) binds this file.

## Definition of done

The acceptance criteria in `10-description.md`, and:

```sh
cd mobile && fvm dart format --output=none --set-exit-if-changed .  # exit 0
cd mobile && fvm flutter analyze                     # No issues found
cd mobile && fvm flutter test                        # all green
cd mobile && fvm flutter test test/notes/list/note_card_metrics_test.dart
grep -rn "attachmentGridGap" mobile/lib mobile/test mobile/doc  # nothing (D1)
grep -n "clipBehavior" mobile/lib/notes/list/widgets/note_card.dart  # one line
git diff --stat main -- frontend core backend mobile/lib/core   # nothing
ls {keepclone}/screenshots/B108-*/    # light and dark PNGs
```

The red runs of step 2 and step 3 are quoted in `40-log.md` with their
failure lines.

## Risks

- **An antialiased clip can leave a faint fringe of the picture's colour
  outside the hairline at the corners.** The frames at 2x show it or
  not; if they do, the maintainer decides from the picture (D3).
- **The clip also clips the ink ripple and anything a descendant paints
  outside the card**; nothing does today. The card in the hand's shadow
  is the `Material`'s own and is not clipped by its own clip.
- **A card with pictures changes height** (+10 dp for one 4:3 photo at a
  180 dp column, -2 dp for a row of three). That is the point, and the
  matrix is what proves the list still packs it; a height regression
  elsewhere shows there too.
- **`B055` and this task both move collage heights** and touch the same
  test file; whichever lands second rebases onto the other's matrix.
