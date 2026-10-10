# B056 plan: bound a card's title

## Signal (not defaulted)

**What Keep shows for a very long title has not been seen by anyone in
this project.** Bounding the title reverses `F054`'s accepted criterion
and `ADR-0031`'s empirical claim `r1` ("a title that wraps freely").
`doc/adr/00-RULES.md` says an empirical claim is re-measured before it
is changed. The maintainer checks it on a handset before
`roady task ready`:

```yaml
on a phone with Google Keep:
  1: a note whose title is ~2,000 characters (paste a paragraph)
  2: a note whose title is exactly three or four lines on the card
  record in 10-description.md Context, as "Decided: ...":
    lines the card shows, how the cut ends (ellipsis, fade, plain cut),
    and whether the grid and the single-column view differ
```

The plan below is written for three lines and an ellipsis. Another
number or overflow changes only the constant, the overflow and the
claims' numbers; nothing else in the plan moves.

## Open to veto

| # | Default taken | Rejected alternative |
| --- | --- | --- |
| 1 | The title is bounded at **three lines** | Two lines: cuts titles people write today on a narrow two-column card. Five or more: a pasted title still takes a third of a phone screen |
| 2 | The cut ends in an **ellipsis**, as the preview's last line does (`TextOverflow.ellipsis`) | A fade: the comment this replaces rejected it, and it would be the only faded text on the card. A plain cut: gives no sign the title goes on |
| 3 | The bound is a count of lines, so it grows with the text scale like the preview's | A pixel height: a card at 200 % text would show one line and a half |
| 4 | The core still sends the whole title; the shell cuts it | The core cuts it: the core has no pixels, so it cannot know where three lines end (`application-api.md`, ADR-0031 point 1) |
| 5 | `ADR-0031` `r1` is reworded in place to the measured claim, with a `revised:` date; `F054` is archived and is not edited | A new ADR superseding 0031: the decision (core answers the card, shell lays it out) stands; only one example in one claim was wrong |
| 6 | `B055` and `B056` are independent: neither needs the other's change. Whichever lands second rebases (`depends_on: []`) | `depends_on: [B055]`: would hold this behind a change it does not use |
| 7 | Scores: `ai_confidence` 3 (the signal is open); `impact`, `confidence`, `ease`, `evidence_confidence`, `consistency` stay | — |

## Analysis

Symbols, not lines.

- `_TextRows.build` (`mobile/lib/notes/list/widgets/note_card.dart`)
  draws the title as `Text(title, style: titleMedium)` with no
  `maxLines` and no `overflow`. An empty title draws
  `NoteCardGeometry.untitled`.
- `NoteCardMetrics._titleHeight`
  (`mobile/lib/notes/list/layout/note_card_metrics.dart`) measures the
  same string with `_measure(..., maxLines: null)` at `contentWidth`.
  `_measure` already takes `maxLines`; it has no `ellipsis` parameter.
- The card is described twice (`NoteCardGeometry`'s doc; ADR-0031 point
  4; `notes-list.md` "A card's height is known before the card
  exists"). The title is one of the rows described twice, so the bound
  is one constant in `NoteCardGeometry` that both sides read.
- The preview already ends in `'…'` (`CardPreviewPlan`,
  `CardPreviewView`'s `TextOverflow.ellipsis`); the title follows it.
- `Text` with `maxLines` still gives the whole string to semantics, so a
  screen reader is not affected by the cut. The test proves this.
- The metrics matrix (`test/notes/list/note_card_metrics_test.dart`)
  has "a title of forty words", "a title of one unbreakable word" and
  "pictures under a title that wraps". The first case's own title says
  "this card has to grow to hold every last one of them", which stops
  being true.
- Three texts state the old rule: the `previewBounds` doc in
  `note_card.dart`, `ADR-0031` `r1`, and the `title:` row in
  `core/doc/architecture/application-api.md` ("laid out unbounded — a
  long title makes a tall card, so a cut one cannot be handed over").
  `TrashCardActions` takes `card.title` for its own words; untouched.

## Implementation strategy

1. Add one constant to `NoteCardGeometry` for the title's line bound
   (3), with a doc that says why it exists and that it is Keep's (or
   the default, until the maintainer's check is recorded).
2. `_TextRows`: the title `Text` takes that bound and
   `TextOverflow.ellipsis`.
3. `_titleHeight`: measure with the same bound, configured as the `Text`
   is (pass the ellipsis too if the painter needs it to agree). Its doc
   stops saying "unbounded".
4. Rewrite the title paragraph of the `previewBounds` doc: the title is
   bounded too, by lines, and ends in an ellipsis.
5. `ADR-0031` `r1`: "a title that wraps freely" becomes what was
   measured (a title that wraps to a few lines); add the date to
   `revised:`. `application-api.md` `title:` row: the shell lays it out
   to a line bound only it can find, so the core still sends it whole.
6. Tests for the claims below, then the frames.

## Files to modify

| File | Why |
| --- | --- |
| `mobile/lib/notes/list/widgets/note_card.dart` | The bound's constant; `_TextRows`'s title `Text`; the `previewBounds` doc |
| `mobile/lib/notes/list/layout/note_card_metrics.dart` | `_titleHeight` and its doc; `_measure` only if the ellipsis has to reach the painter |
| `mobile/test/notes/list/note_card_metrics_test.dart` | Matrix cases for a very long title; reword "a title of forty words" |
| `doc/adr/0031-a-card-from-the-core-a-layout-per-shell.md` | `r1`'s wording, `revised:` |
| `core/doc/architecture/application-api.md` | The `title:` row's reason |

A new test file beside the matrix (for example
`test/notes/list/note_card_title_test.dart`) is the executor's choice if
the semantics or one-line claims read badly inside the matrix.

## Task checklist

1. Check the assumptions below against the tree; check that the
   maintainer's Keep finding is in Context and use its numbers.
2. Write the tests for the claims; see the new ones fail.
3. The constant, the `Text`, `_titleHeight`.
4. The three doc texts (strategy steps 4 and 5).
5. Render the frames; write their path in `40-log.md`.
6. The done gate.

### Claims the tests must prove

- A card with a 2,000-character title, at both matrix widths and all
  three text scales, is predicted exactly as tall as it lays out.
- That card's title row is three lines tall: the card is exactly as
  tall as the same card with a title that fills three lines and no
  more.
- A card with a one-line and with a two-line title is as tall as the
  same title measured with no bound: the bound does not touch them.
- A title of one unbreakable word longer than three lines is cut at
  three lines too.
- The cut title's semantics carry the whole title.
- The existing matrix still holds (no case's prediction and layout
  disagree).

### Frames for the maintainer

A throwaway widget test renders the real list at a two-column phone
width, light theme: cards with titles of one, two and three lines, one
of 2,000 characters, and one long unbreakable word, each with a
one-line preview.

```yaml
out:   the task directory, artifacts-<sha>/  # sha: the commit drawn
       # from, short
files: one PNG, and the scratch test beside it, prefixed B056-
never: a golden file, a font or the scratch test under mobile/
```

## Boundaries

- **`B055`'s side of the card is not touched.** In `note_card.dart`
  `NoteCardGeometry.attachmentGridRows` and its comment; in
  `note_card_metrics.dart` `attachmentsFor` and its comment;
  `mobile/lib/notes/pictures/` and `pictures.md` entirely. Both tasks
  may add cases to the metrics test matrix; whichever lands second
  rebases.
- **The preview's bound does not change.** `previewBounds`'s values,
  `CardPreviewPlan` and `CardPreviewView` stay; only the title paragraph
  of the `previewBounds` doc is rewritten.
- **The order of the sums in `_heightOf` and `_textHeight` stays**
  (`notes-list.md`, "The prediction has to add the rows in the card's
  own order").
- **No fade, no `ShaderMask`, no "more" mark** (veto row 2).
- **No core change.** The core sends the whole title (veto row 4);
  only its doc's reason changes.
- **The editor's title field is not touched** (`B017` made it wrap).
- `frontend/` is a frozen reference (`F117`); not edited. `F054`'s task
  files are archived; not edited.

## Definition of done

Product checks:

```bash
cd mobile && fvm dart format .
cd mobile && fvm flutter analyze
cd mobile && fvm flutter test
```

Assumptions about the tree, to check before the first edit:

- The card's title is drawn in one place (`_TextRows`) and measured in
  one place (`_titleHeight`).
- No test pins the absolute height of a card with a title past three
  lines. If one does, it pinned the old rule and changes with this
  task.
- `B055`, if landed first, changed nothing in `_TextRows`,
  `_titleHeight` or `_measure`.
- `ADR-0031`'s `r1` is the only claim in `doc/adr/` that says the title
  is unbounded.

## Risks

- **Keep may show the whole title** (the signal). Then the task is
  re-scoped by the maintainer, not executed against its default.
- **`Text` and `TextPainter` may disagree on a cut line's height** if
  one gets the ellipsis and the other does not. The matrix's exact
  comparison is what shows it.
