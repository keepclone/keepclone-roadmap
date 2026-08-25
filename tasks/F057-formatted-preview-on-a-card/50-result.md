# Result

## Commit

```
feat(notes): draw a note's own formatting on its card

A card showed one unstyled Text of the document's joined plain text, so
three paragraphs read as one run-on line, a heading read as a sentence,
and a checklist read as a list of words with no boxes. Plain text was
never a decision about what a card shows: F053 stored a String because
that was the smallest thing that satisfied deriving the preview once on
write, and F054 built the masonry on top of it.

The preview is now a value. notePreviewOf walks the document once and
answers a NotePreview -- lines, heading levels, indents and runs of bold,
italic and underline, or a checklist's unticked items and the count of
its ticked ones -- and documents.preview holds it encoded. The card and
the metric no longer describe the preview twice: NoteCardMetrics works
out a NotePreviewPlan and hands it to the card, which draws it and
measures nothing. The editor's heading sizes and the checkbox's three
numbers moved to one table both sides read, so parity is a shared value
rather than two sets of numbers.

The prediction stays exact: the matrix gained styled, blank-line and
checklist cases and still asserts the predicted height equals the
laid-out one with no tolerance.

Four measured cost levers were taken with it. Measuring a 500-note
account at one column went from 144 ms to 79 ms, and a column-count
toggle back to a width already measured from 80 ms to 2 ms.

Closes F057
```

## Summary

A card renders what the editor renders, at the card's own size. The change
runs from the write to the two cards:

```
OD -- what flows

  Document --notePreviewOf()--> NotePreview --encode--> documents.preview
   (write)                       lines, checkboxes,      TEXT
                                 tickedCount, truncated

  documents.preview --> NotePreview.stored(..) --> NoteListItem.preview
   (read, per query emission: one object, no decode)

  NotePreview --measure(bounds, base, width)--> NotePreviewPlan
                                                  |
                          +-----------------------+------------------+
                          v                                          v
                  NoteCardMetrics.heightOf                    NotePreviewView
                  (sums the plan's row heights)               (draws the plan)
```

Where a reviewer should look, in order:

1. `note_preview.dart` and `document_preview.dart` — the value, its
   encoding, its lazy decode, and the one projection with the write bound
   in it.
2. `note_preview_plan.dart` — the only place the budget is spent, and the
   `max(glyph, text)` a boxed row's height is.
3. `note_card_metrics.dart` — `planFor` beside `heightOf`, and
   `NoteCardMetricsCache`.
4. `note_card_metrics_test.dart` — the matrix, which is the whole approach.

## Changes

### The value and the projection

| File | What it now does |
|---|---|
| `frontend/lib/notes/domain/note_preview.dart` | **new.** `NotePreview`, `PreviewLine`, `PreviewRun`; the JSON encoding and the decode that happens on demand; `empty`; and the three bound constants the write and both cards read |
| `frontend/lib/notes/domain/document_preview.dart` | **new**, replacing `document_text_preview.dart`. One walk of the tree, one rule per node, two modes, bounded at the write |
| `frontend/lib/notes/domain/document_text_preview.dart` | **deleted** |
| `frontend/lib/notes/domain/note_list_item.dart` | `preview` is a `NotePreview`; the doc comment's deferral is spent |
| `frontend/lib/notes/data/document_repository.dart` | `_previewOf` answers a `NotePreview` and stores its encoded form |
| `frontend/lib/notes/data/note_repository.dart` | `_groupRows` wraps the column, and answers `NotePreview.empty` for a note with no document row |
| `frontend/lib/notes/data/documents_table.dart` | the column's doc comment: what the encoded form holds |

### The styles both sides read

| File | What it now does |
|---|---|
| `frontend/lib/notes/presentation/note_text_styles.dart` | **new.** The heading sizes and the box's column, gap and glyph, stated at the editor's body size, plus `noteScaledToBody` and `noteHeadingStyleFor` |
| `frontend/lib/notes/presentation/checked_items_label.dart` | **new.** `checkedItemsLabel(count)`, out of the editor's `drawn_rows.dart` |
| `.../note_editor/note_editor_style.dart` | `_headingFontSizes` and `_headingFontSize` are gone; the heading style and the strike thickness read the shared table |
| `.../note_editor/widgets/note_checkbox.dart` | `width`, `gap` and the glyph are the shared constants, still `static const` |
| `.../note_editor/widgets/drawn_rows.dart` | `labelFor` moved out; the drawn parent's box reads the shared glyph instead of its own `20` |

### What a card draws

| File | What it now does |
|---|---|
| `.../presentation/preview/note_preview_plan.dart` | **new.** `NotePreviewBounds`, `PreviewRow`, and the one `measure` that spends the budget |
| `.../presentation/preview/note_preview_view.dart` | **new.** A `Column` of rows built from a plan, measuring nothing |
| `.../notes_list/widgets/note_card.dart` | takes a `NotePreviewPlan`; `NoteCardGeometry.previewMaxLines` became `previewBounds`; `labelStripEntries` answers a constant for no labels |
| `.../notes_list/layout/note_card_metrics.dart` | `planFor` memoized beside `heightOf`; the preview's height is the plan's; `_chipSize` memoized; `stylesMatch` split out of `measuresLike`; **`NoteCardMetricsCache`** |
| `.../notes_list/notes_list_screen.dart` | keeps two metrics instances through the cache; `_cardFor` hands the card its plan |
| `.../trash/widgets/trashed_note_card.dart` | measures its own plan in a `LayoutBuilder` at its own smaller bounds, and clips it to the fixed tile |
| `.../conflict_review/conflict_review_screen.dart` | draws `preview.plainText` — still a comparison of what two versions say, not a rendering of either |
| `frontend/lib/notes/domain/label_index.dart` | `activeOf` answers `const []` for no ids and memoizes the rest by the ids it was given |

## Tests

```
cd frontend && fvm dart run build_runner build     ok
cd frontend && fvm dart format --set-exit-if-changed .
                                                   301 files, 0 changed
cd frontend && fvm flutter analyze                 No issues found!
cd frontend && fvm flutter test                    All tests passed! (+1803)
cairn arch check                                   no findings
cairn adr check                                    no findings
```

The gate's greps, each against the baseline in `40-log.md`:

```
grep -rn  "documentPlainTextPreview" frontend/                 nothing (was 4)
grep -rn  "_headingFontSizes" frontend/lib/                    nothing (was 2)
grep -rn  "noteHeadingSizes" .../note_editor_style.dart        1 line
grep -rn  "NotePreviewPlan" <both cards>                       both
grep -rn  "NotePreviewPlan.measure" .../note_card.dart         nothing
grep -rnE "\bCheckbox\(" .../presentation/preview/             nothing
```

1684 tests at the baseline, 1803 now.

### New, and what each proves

| File | What it holds |
|---|---|
| `test/notes/note_preview_test.dart` | the round trip, the empty stored form, that a value of another shape throws rather than guesses, and that reading the lines does not change equality |
| `test/notes/document_preview_test.dart` | the projection: headings, the three styles, merged runs, an interior blank line kept and the ends dropped, an unknown node drawn as a line, both bounds, and that a ticked item's words never reach the column |
| `test/notes/note_preview_view_test.dart` | what a card draws, at the list's bounds and the trash's: the line break, bold, italic, underline, the heading ratio, the boxes, the indent, the two extra rows, the semantics, and that nothing answers a tap |

### Extended

- **`note_card_metrics_test.dart`** — the matrix gains twelve cases: three
  paragraphs, an interior blank line, a heading over a styled paragraph, a
  wrapping heading over ten lines of body, a checklist of one, a wrapping
  item, a nested item, a checklist past ten, one with ticked items, one
  wholly ticked, one that is cut *and* ticked *and* marked *and* labelled,
  and a checklist of a heading and a styled item. **Still exact, at both
  widths and all three text scales, with no tolerance.** Plus the four
  lever claims: the toggle keeps its memo, a scale or theme change drops
  it, no more than two instances are held, a label name on a hundred cards
  is shaped once, and a note with no labels builds no strip.
- **`label_index_test.dart`** — a note with no labels gets the constant; a
  note with some resolves them once; two notes with different ids do not
  share an answer.
- **`trash_screen_test.dart`** — a trashed checklist draws its unticked
  items with boxes and neither extra row, and a trashed card holds its
  220-pixel tile at text scale 2. **Checked to fail without the clip**:
  removing it gives `A RenderFlex overflowed by 32 pixels on the bottom`.

### Not run

`frontend/tool/golden_path_check.py` and `fvm flutter test test_live/` are
not in this gate and were not run — no device or backend here. The wire is
untouched. The golden path types `GpTitle`, `GpBody` and `#gplabel` and
reads them off the list; it asserts on text a card shows, which this change
keeps showing, but it is worth one run on the emulator.

## The cost figures

`_heights` over a 500-note account, by hand, three runs each, debug build.
The harness is described in `40-log.md`; it is not committed.

| | before | after | |
|---|---|---|---|
| cold, one column (380) | 144 ms | 79 ms | −45% |
| warm, same instance | 6.4 ms | 2.1 ms | −67% |
| cold, two columns (190) | 100 ms | 57 ms | −43% |
| **back to one column** | **80 ms** | **2.0 ms** | **−98%** |
| warm again | 3.8 ms | 1.6 ms | −58% |

The last row is lever two on its own: the account is no longer re-measured
at a width it has already measured. The cold figures are levers one, three
and four together — a bounded preview to shape, a chip name shaped once
instead of once per card, and a memo-hit path that allocates nothing for a
note with no labels.

## Documentation

| Page | What changed |
|---|---|
| `frontend/doc/architecture/notes-list.md` | the two pieces under `presentation/preview/` in the table; the preview is no longer described twice; a section on what a card draws and the two budget rules; a section on what the measuring costs and the four levers |
| `frontend/doc/architecture/editor.md` | the derivation answers a value rather than a string, in both modes, bounded at the write and decoded on demand |
| `frontend/doc/architecture/persistence.md` | `documents.preview`'s form, its bound, and what the decoder answers for |
| `frontend/doc/architecture/trash.md` | the trash renders the same value, measures its own plan, draws neither extra row, and clips to its fixed tile |
| `frontend/doc/slices/notes/notes.md` | `presentation/preview/` in the slice's tree |
| `doc/adr/0031` | a `## Revisions` entry: *What it costs* no longer holds for the preview. Nothing overturned; the *Relations* line's "stored string" is now a stored value |
| `doc/adr/0007` | a `## Revisions` entry: the view has a second renderer, and `binds` gains the projection, the value and the preview widgets. Nothing overturned |

Deliberately left alone: `doc/architecture/` at the repo root, because
nothing here crosses the wire; `doc/encryption.md` and `doc/security.md`,
for the same reason; and `doc/toolbox.md`, because no command changed.

## Follow-up

- **A checklist card cannot say how many items it dropped.** The eleventh
  row is `…` rather than Keep's count, because the count of what the write
  bound dropped is exactly what the write bound does not store. Storing one
  integer would buy it; nobody has asked.
- **The trash still has a fixed 220-pixel tile**, so its preview is clipped
  rather than fitted at a raised font scale. The masonry would answer it,
  and whether the trash gets one is still its own question.
- **The rest of the card is still described twice** — title, chips, gaps.
  The preview showed the shape a fix takes; whether the other rows are worth
  the same treatment is a judgement about how often they drift, and they
  have not.
- **`NoteCardMetricsCache` holds two.** Three column counts would evict on
  every toggle; the app offers one and two.
