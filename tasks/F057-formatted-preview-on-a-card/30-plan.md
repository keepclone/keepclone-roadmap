# Plan

# Analysis

## What the code does today

```
write                                        read
-----                                        ----
DocumentRepository.store                     NoteRepository._groupRows
  documentPlainTextPreview(document)           documents.preview -> String
    walks the tree, joins every               NoteListItem(preview: String)
    text-bearing node with ' '
    trims, cuts at 3000, appends '…'         NoteCard         -> Text(preview,
                                                                  maxLines: 10)
  documents.preview: TEXT                    NoteCardMetrics._previewHeight
                                               TextPainter over TextSpan(text:)
                                             TrashedNoteCard  -> Text(preview,
                                                                  maxLines: 3)
```

- `frontend/lib/notes/domain/document_text_preview.dart:18-38` — the
  projection. `maxLength` is a storage bound of 3000 characters, reasoned
  from ten wrapped lines at the widest column this app renders.
- `frontend/lib/notes/data/document_repository.dart:60-104` — the one write
  path. A document that will not parse logs and stores an empty preview
  rather than refusing the content.
- `frontend/lib/notes/data/note_repository.dart:778-806` — `_groupRows`,
  which hands the column through unchanged. `_withLabelsAndPreview` is a
  second query builder on purpose, so the editor's own `watchNote` does not
  re-run per keystroke.
- `frontend/lib/notes/presentation/notes_list/widgets/note_card.dart:307-312`
  — the unstyled `Text`, and `NoteCardGeometry` above it, which is the one
  place every number the card's height is made of lives.
- `frontend/lib/notes/presentation/notes_list/layout/note_card_metrics.dart`
  — the prediction. `_measure` already builds a `TextSpan`; `heightOf`
  memoizes on `(item, labels, marked)`.
- `frontend/lib/notes/presentation/notes_list/notes_list_screen.dart:757-790`
  — `_metricsFor`, `_heights`, `_heightOf`, and `_cardFor` at 839.
- `frontend/lib/notes/presentation/trash/widgets/trashed_note_card.dart:80-87`
  — the trash's `Expanded(Text(maxLines: 3))`.

## What a note can carry, after `F062` and `F008`

- Block types: `page`, `paragraph`, `heading` (the toolbar makes levels 1
  and 2), and anything a rich paste left behind, which the editor renders
  through `errorBlockComponentBuilderKey` as an ordinary line
  (`note_editor_style.dart:159-172`). A node with no delta draws nothing.
- Delta attributes the toolbar makes: `bold`, `italic`, `underline`
  (`text_markup.dart:23-33`). A paste can leave `href`, `strikethrough`,
  `code` and `highlight`; the card renders none of them, deliberately —
  `F064` removes the possibility, and a card is not somewhere a link is
  followed (`F063`).
- List markers are text in the line's own delta, so `• `, `- ` and `1. `
  arrive in the preview for free and need no rule.
- Checklist attributes, all inside the document: `checkboxes` on the root,
  and `checked`, `indent`, `order` on a line
  (`checklist_view.dart:43-58`). The document is kept sorted unticked
  before ticked, each run in the note's own order, so **document order is
  display order** and the projection sorts nothing.

## The editor's numbers, and what "relatively" means

| | editor | ratio over body | card (`bodyMedium` = 14) |
|---|---|---|---|
| body | `bodyLarge` = 16 | 1 | 14 |
| H1 (`level: 1`) | 28 | 1.75 | 24.5 |
| H2 (`level: 2`) | 24 | 1.5 | 21 |
| H3+ | 18 | 1.125 | 15.75 |
| box column | 26 | 1.625 | 22.75 |
| box gap | 4 | 0.25 | 3.5 |
| box glyph | 20 | 1.25 | 17.5 |

`_headingFontSizes` (`note_editor_style.dart:322`) is indexed by level, so
index 0 is unreachable and `noteHeadingTextStyle(1)` is 28 — which
`note_editor_style_test.dart:387-390` pins. The ratios above reproduce those
numbers exactly at a body size of 16, which is what keeps this a move rather
than a restyle.

# Implementation Strategy

Four values and one widget, in that order. Each is testable without the one
after it.

```
OD — what flows, and where it is worked out

  Document ──notePreviewOf()──▶ NotePreview ──encode──▶ documents.preview
   (write)                       lines, checkboxes,      TEXT
                                 tickedCount, truncated

  documents.preview ──▶ NotePreview.stored(...) ──▶ NoteListItem.preview
   (read, per query emission: one object, no decode)

  NotePreview ──plan(bounds, styles, width)──▶ NotePreviewPlan
   (decodes on first ask; the metric memoizes the plan per item)
                                                  │
                          ┌───────────────────────┴──────────────────┐
                          ▼                                          ▼
                  NoteCardMetrics.heightOf                    NotePreviewView
                  (sums the plan's row heights)               (draws the plan)
```

## 1. `NotePreview` — the value and its encoding

`frontend/lib/notes/domain/note_preview.dart`, new.

```dart
class PreviewRun   { String text; bool bold, italic, underline; }
class PreviewLine  { int? headingLevel; bool indented; List<PreviewRun> runs; }
class NotePreview  { List<PreviewLine> lines;      // unticked items, in checklist mode
                     bool showsCheckboxes;
                     int tickedCount;
                     bool truncated; }             // lines were dropped at the write
```

**It is stored as JSON in the column it already has**, and decodes on
demand. `NotePreview.stored(String)` keeps the column's text and decodes the
first time anything asks for `lines`; `NotePreview.of(...)` is what the
projection and the tests build, and encodes eagerly. Equality and `hashCode`
are the stored string's, which is what keeps `NoteListItem`'s equality a
string compare and the metric's memo key cheap.

**Why lazy.** `_groupRows` builds one `NoteListItem` per note on every
emission of a watched query, and `documents` is written on every editor
transaction — so a 500-note account would decode 500 previews per keystroke.
Decoding on demand puts that cost on the cards the metric has not already
memoized. The cache is a pure function of immutable state, which is the same
licence `LabelIndex._resolved` takes (`label_index.dart:30-34`).

`NotePreview.empty` is the value for a note nobody has opened, whose stored
form is `''`. **`''` is the only malformed-looking value the decoder
answers**; anything else that is not this format may throw, because the
project has no install worth migrating and the standing rule is to clear the
app data (`app_database.dart:57-65`).

## 2. `notePreviewOf(Document)` — the projection

`frontend/lib/notes/domain/document_preview.dart`, replacing
`document_text_preview.dart`.

One depth-first walk of the tree, and one rule per node: a node with a delta
is a line, whatever its type; a node without one contributes nothing. The
heading level comes from `HeadingBlockKeys.level`, the run styles from
`CharacterStyle.attribute` (so the attribute names have one owner), and
`indented` from `ChecklistView.indentKey`.

- **Text mode** (`checkboxes` absent on the root): every line, in order.
  Leading and trailing empty lines are dropped; an interior one is kept as
  an empty line.
- **Checklist mode**: only lines where `ChecklistView.isChecked` is false,
  in document order; empty ones take no line. `tickedCount` is how many were
  ticked.

**The bound is applied here**, because a card can never show more:

```
previewMaxLines        10   lines stored, in either mode
previewItemMaxLines     3   wrapped lines one checklist item may show
previewCharsPerLine   300   ≈ one wrapped line at the widest column, bodyMedium
                            (the 3000 the old projection used, over ten lines)

text mode      whole preview cut at previewMaxLines * previewCharsPerLine
checklist      each item cut at previewItemMaxLines * previewCharsPerLine
```

A cut appends `…` to the run it cut, and dropping lines sets `truncated`.
**All three constants live beside the projection, in the domain**, because
the write has to apply them and the domain cannot reach presentation.
`NoteCardGeometry.previewMaxLines` stops declaring its own `10` and reads
this one; the list's bounds are built from all three, and the trash's are
its own smaller numbers.

## 3. `noteTextStyles` — the one place the two sides read

`frontend/lib/notes/presentation/note_text_styles.dart`, new.

**The table is constants at a reference body size, plus one rescaling.**
The editor draws at `bodyLarge` and its numbers are `static const` that
other constants are built from — `NoteLineGutter.indentStep` is
`NoteCheckbox.width + NoteCheckbox.gap` — so a table that answered only as a
function of theme would turn a chain of compile-time constants into runtime
calls all the way through the gutter, which is code this task has no
business disturbing. So the table answers both ways:

```dart
const noteBodyReferenceSize = 16.0;      // what the editor draws body text at

const noteHeadingSizes = [32.0, 28.0, 24.0, 18.0, 18.0, 18.0];  // by level
const noteCheckboxColumn = 26.0;
const noteCheckboxGap = 4.0;
const noteCheckboxGlyph = 20.0;

double noteScaledToBody(double atReference, double bodyFontSize);
TextStyle noteHeadingStyleFor(int level, {required double bodyFontSize});
```

The editor reads the constants and stays exactly as it is: `NoteCheckbox`
and `NoteLineGutter` keep their `static const` members, now initialised from
this file, and `note_editor_style.dart` loses `_headingFontSizes` and
`_headingFontSize` for the shared list. The card reads the functions at
`bodyMedium`. **The editor's rendered numbers do not move, and nothing in
the editor stops being a constant.**

Name the list `noteHeadingSizes`, not `_headingFontSizes`: the done gate
greps for the old name to prove there is no second copy.

## 4. `NotePreviewPlan` — what is drawn, worked out once

`frontend/lib/notes/presentation/preview/note_preview_plan.dart`, new.

```dart
class NotePreviewBounds {
  int maxLines;        // text: wrapped lines; checklist: item rows
  int maxItemLines;    // wrapped lines one item may take
  bool showsExtras;    // the '…' row and the ticked count row
}
class PreviewRow  { InlineSpan span; bool box; bool indented; int maxLines;
                    double height; }
class NotePreviewPlan { List<PreviewRow> rows; double height; }
```

`NotePreviewPlan.measure(preview, {bounds, base, width, textScaler,
textDirection})` is the only place the budget is spent:

- **Text mode** produces **one row**: the whole preview as a single
  `TextSpan` with `'\n'` between lines, `maxLines: bounds.maxLines`, no box.
  One `TextPainter`, exactly as today, and `maxLines` spends the budget and
  draws the ellipsis for free.
- **Checklist mode** produces one row per stored item, each measured at
  `width - column - gap - (indented ? indentStep : 0)` with
  `maxLines: bounds.maxItemLines`, until `bounds.maxLines` rows are drawn.
  Then, when `bounds.showsExtras`: an ellipsis row if `truncated` or rows
  were dropped, and a count row if `tickedCount > 0`.
- The ellipsis row and the count row carry no box and no indent, and are
  measured at the full width like any other row.
- A row's height is `max(glyph, textHeight)` when it has a box and the text
  height otherwise — the same arithmetic `Row(crossAxisAlignment: start)`
  does. `glyph` here is the card's, `noteScaledToBody(noteCheckboxGlyph,
  bodyFontSize)`, and it is smaller than one body line at every text scale,
  so in practice the text wins; the `max` is there so that stays true by
  construction rather than by a measurement.

Bounds: the list is `(maxLines: 10, maxItemLines: 3, showsExtras: true)`,
the trash `(maxLines: 3, maxItemLines: 1, showsExtras: false)`. **The trash
draws no extra rows** because its tile is a fixed 220 pixels and a column
that wants more than the space it is given overflows where a `Text` merely
truncates.

The count row's words are `CheckedSectionHeader.labelFor(count)` with a
leading `+`, so the card and the editor say the same thing. That helper
moves out of `widgets/drawn_rows.dart` into
`frontend/lib/notes/presentation/checked_items_label.dart`, since two
screens now say it.

## 5. `NotePreviewView` — the widget, and the card

`frontend/lib/notes/presentation/preview/note_preview_view.dart`, new: a
`Column` of `Row`s built straight from a `NotePreviewPlan`. It measures
nothing. Each row is an optional indent spacer, an optional
`Icon(Icons.check_box_outline_blank)` at the card's glyph size in a box
column of the card's width and gap, and a
`Text.rich(row.span, maxLines: row.maxLines, overflow: ellipsis)` in an
`Expanded`. The box is a glyph and not a control: nothing on it responds to
a tap, and a tap anywhere on the card still opens the note.

**The box still says what it is.** Every drawn box is unticked by
construction, so it carries no state a sighted reader can see and another
cannot — but a checklist card that read out as a run of sentences would be a
different card for a screen reader than for an eye. It takes the same
`Semantics(checked: false, label: 'Checkbox')` `NoteCheckbox` puts on the
editor's box, and the count row's words are already text.

**`NoteCard` is handed its plan** rather than working one out:
`NoteCard({required NotePreviewPlan preview, ...})`, built by
`_NotesMasonryState._cardFor` from the metrics instance that already
measured the card. That is what makes the metric and the widget one
description of the preview rather than two — the remaining twice-described
rows (title, chips, gaps) are untouched.

`TrashedNoteCard` measures its own plan, in a `LayoutBuilder`: the trash's
tile is fixed and its heights are not predicted, which is exactly what
`trashed_note_card.dart:16-24` already says a fixed tile buys.

## 6. The four cost levers

| Lever | What it becomes |
|---|---|
| the preview measured in full | §2's write bound; the column, the memo key, the equality check and the shaping all shrink with it |
| the memo dropped on a column toggle | `_NotesMasonryState` keeps up to **two** metrics instances rather than one. A fresh instance that differs from a kept one only in `columnWidth` keeps it; one that differs in anything else drops both. Extracted as a small value so it can be tested without the screen. |
| a chip measured per card | `NoteCardMetrics` memoizes `_chipSize` by entry text, beside `_measured` |
| the memo-hit path allocates | `LabelIndex.activeOf` returns `const []` for an empty id list and memoizes the rest by the ids it was given; `NoteCardGeometry.labelStripEntries` returns `const []` for no labels; `_lengthPrefixed` answers `''` for an empty list. Most notes carry no labels, and that path becomes a map lookup and a record. |

**Take a number.** Before the first edit and again at the end, time
`_heights` over a 500-note account at both column counts, by hand, and put
both figures in `50-result.md`. Do not commit a timing test: it would be
the one test in this repository that fails for a reason unrelated to the
code.

## Shapes rejected on the way

- **One span tree with the boxes as `WidgetSpan`s.** One `TextPainter` per
  card and `maxLines` for the budget, at a fraction of the code. Refused by
  the user on 2026-08-25: a `WidgetSpan` cannot hang-indent, so a wrapped
  item's continuation returns to the left edge.
- **Rendering the card with the editor's own block components.** Ruled out
  on 2026-08-16: a block's height is known only after layout, which costs
  the list its predicted heights and its exact scroll extent.
- **Decoding the preview in `_groupRows`.** Simpler, and it pays a full
  decode of the account on every emission of a query that re-runs per
  keystroke.
- **A one-time re-derive of the stored previews.** Refused by the user:
  real migration machinery, and a `schemaVersion` bump the project has
  deliberately avoided, for zero installs.

# Files to Modify

| File | Why it changes |
|---|---|
| `frontend/lib/notes/domain/note_preview.dart` | **new.** The value, its JSON encoding, the lazy decode, and the bound's two constants |
| `frontend/lib/notes/domain/document_preview.dart` | **new**, replacing `document_text_preview.dart`. The one projection: a document to a `NotePreview`, in either mode, bounded |
| `frontend/lib/notes/domain/document_text_preview.dart` | **deleted** |
| `frontend/lib/notes/domain/note_list_item.dart` | `preview` becomes a `NotePreview`; the doc comment's deferral is spent |
| `frontend/lib/notes/domain/label_index.dart` | `activeOf` short-circuits an empty list and memoizes the rest |
| `frontend/lib/notes/data/document_repository.dart` | `_previewOf` returns a `NotePreview` and stores its encoded form |
| `frontend/lib/notes/data/documents_table.dart` | the column's doc comment: it holds an encoded preview, still local and derived |
| `frontend/lib/notes/data/note_repository.dart` | `_groupRows` wraps the column in `NotePreview.stored`, and answers `NotePreview.empty` for a note with no document row |
| `frontend/lib/notes/presentation/note_text_styles.dart` | **new.** The heading ratios and the box's three numbers, read by the editor and by the preview |
| `frontend/lib/notes/presentation/checked_items_label.dart` | **new.** `labelFor(count)`, moved out of the editor's `drawn_rows.dart` |
| `frontend/lib/notes/presentation/preview/note_preview_plan.dart` | **new.** Bounds, rows, and the one measure that spends the budget |
| `frontend/lib/notes/presentation/preview/note_preview_view.dart` | **new.** The widget that draws a plan and measures nothing |
| `.../note_editor/note_editor_style.dart` | `_headingFontSizes` and `_headingFontSize` go; the heading style and the strike thickness read the shared table |
| `.../note_editor/widgets/note_checkbox.dart` | `width`, `gap` and the glyph are initialised from the shared table and stay `static const` |
| `.../note_editor/widgets/note_line_gutter.dart` | `indentStep` is unchanged; it is still `width + gap` |
| `.../note_editor/widgets/drawn_rows.dart` | `labelFor` moves out; the call sites follow |
| `.../notes_list/widgets/note_card.dart` | takes a `NotePreviewPlan` and draws it through `NotePreviewView`; `NoteCardGeometry` gains the list's `NotePreviewBounds` and stops declaring its own `previewMaxLines` |
| `.../notes_list/layout/note_card_metrics.dart` | `planFor(item)` memoized beside `heightOf`; `_previewHeight` becomes the plan's height; `_chipSize` memoized |
| `.../notes_list/notes_list_screen.dart` | keeps two metrics instances; `_cardFor` hands the card its plan |
| `.../trash/widgets/trashed_note_card.dart` | measures its own plan in a `LayoutBuilder` and draws it |
| `frontend/test/notes/document_preview_test.dart` | **new**, replacing `document_text_preview_test.dart` |
| `frontend/test/notes/note_preview_test.dart` | **new.** The value's round trip and its bound |
| `frontend/test/notes/note_preview_view_test.dart` | **new.** What a card draws, at both card sizes |
| `frontend/test/notes/note_card_metrics_test.dart` | the matrix gains the styled and checklist cases |
| `frontend/test/notes/note_card_test.dart`, `notes_list_screen_test.dart`, `trash_screen_test.dart`, `notes_list_state_test.dart`, `note_service_test.dart` and every other builder of a `NoteListItem` | the field's type moved |
| `frontend/test/notes/note_editor_style_test.dart`, `note_checkbox_test.dart` | the numbers now come from the shared table and must still be the same numbers |
| `frontend/doc/architecture/notes-list.md` | what a card draws, the two budget rules, and that the preview is described once |
| `frontend/doc/architecture/editor.md` | the derivation, and what the write path now produces |
| `frontend/doc/architecture/persistence.md` | `documents.preview`'s form |
| `frontend/doc/architecture/trash.md` | what the trash card renders and why it draws no extra rows |
| `doc/adr/0031-the-notes-list-computes-its-own-layout.md` | a `## Revisions` entry: *What it costs* no longer holds for the preview, which the metric and the widget now share one description of. No rationale is overturned |
| `doc/adr/0007-checklists-are-a-view.md` | a `## Revisions` entry: the view has a second renderer, and `binds` gains the preview's paths. No rationale is overturned |

# Task Checklist

1. Establish the baseline: `fvm flutter analyze`, `fvm flutter test`,
   `cairn arch check`, `cairn adr check`, and the 500-note `_heights`
   timing.
2. Write `note_preview.dart` — the value, the encoding, the lazy decode,
   `empty`, and the bound's constants. Tests: the round trip, and that `''`
   decodes to nothing.
3. Write `document_preview.dart` — the projection, both modes, bounded.
   Delete `document_text_preview.dart` and its test; port what still
   applies. Tests: the claims under *What has to be proven*.
4. Change `NoteListItem.preview`'s type and re-run `fvm dart run
   build_runner build` — it is `@freezed`. Follow it through
   `DocumentRepository.store`, `NoteRepository._groupRows` and the tests
   that build items. The app should compile and the cards render plain
   again at this point.
5. Write `note_text_styles.dart`; move the editor's heading table and the
   box's three numbers onto it, as constants the editor's own `static
   const` members are initialised from. `note_editor_style_test.dart` and
   `note_checkbox_test.dart` must pass with their assertions unchanged.
6. Move `labelFor` into `checked_items_label.dart`.
7. Write `note_preview_plan.dart` and `note_preview_view.dart`. Test the
   plan as a value — which rows, which `maxLines`, which extras — before
   any card uses it.
8. Give `NoteCard` its plan; wire `_cardFor` and `NoteCardMetrics.planFor`.
   Extend the matrix with the styled and checklist cases and get it green
   at both widths and all three scales.
9. Follow with `TrashedNoteCard` and its `LayoutBuilder`, guarding the
   fixed tile against a column that wants more than it is given.
10. Take the three remaining cost levers: the two kept metrics instances,
    the chip memo, the memo-hit allocations.
11. Take the closing timing figure.
12. Documentation and the two ADR revisions, in the same pass.
13. Run the done gate.

## What has to be proven

Claims, not recipes. How each is isolated is the executor's.

**The projection**
- a heading line keeps its level, and a run keeps each of the three styles
- an interior blank line survives; a leading and a trailing one do not
- a node with no delta contributes no line, and one of an unknown type
  contributes its text as a body line
- a checklist preview holds the unticked lines only, in document order,
  each with its own indent, and the count of the ticked ones
- past ten lines nothing more is stored, and the preview says it was cut
- a line past its character budget is cut, and says so

**The value**
- every preview survives an encode and a decode
- the empty stored form is a preview with no lines
- two previews with the same stored form are equal, and asking for the
  lines does not change that

**What a card draws**
- a bold run is drawn bold, and an H1 run at the same ratio over body text
  the editor draws it at
- a paragraph break is a line break and not a space
- a checklist card draws one box per unticked item, indents a nested one,
  draws the ellipsis row only when items were dropped and the count row
  only when something is ticked
- a text card ellipses past ten wrapped lines; the trash shows three, and
  no extra rows
- nothing the card draws for the preview responds to a tap
- a checklist card reads out as a checklist: each drawn item is an unticked
  checkbox in its semantics, and the ticked count is text

**The prediction**
- the predicted height equals the laid-out height, with no tolerance, over
  the existing matrix plus a styled note, a note with an interior blank
  line, a checklist of one item, a checklist of more than ten, a checklist
  with a nested item, and a checklist with ticked items — at both widths
  and all three text scales

**The levers**
- a column count moved 1→2→1 re-measures nothing that was already measured
- a text-scale or theme change still drops everything
- the same label name on many cards is measured once
- a note with no labels resolves none and builds no strip

# Boundaries

- **`MasonryLayout`, `MasonryGridDelegate`, the packing, `insertionIndexAt`,
  `SettlingCard` and the drag are not touched.** This task changes what a
  card draws and how tall it is said to be, never where it goes
  (`ADR-0031`).
- **No tolerance enters `note_card_metrics_test.dart`.** A case that will
  not agree exactly is a defect in the plan or the widget, and the whole
  approach rests on that equality.
- **The editor's rendering does not move, and neither does its shape.**
  `noteEditorStyle`, the block map, `noteLineWrapper`, `marker_typing.dart`
  and every `ChecklistView` command stay as they are. The numbers may move
  file; `noteHeadingTextStyle(1) == 28`, `(2) == 24`, `(3) == 18` and
  `FontWeight.bold` must still hold at `bodyLarge = 16`
  (`note_editor_style_test.dart:387-390`), and `NoteCheckbox.width == 26`,
  `.gap == 4`, the 20-pixel glyph and `NoteLineGutter.indentStep` must all
  still be `static const`. Turning them into functions of a theme is the
  one way this task could reach into the editor's gutter, and it must
  not.
- **Do not touch `_withLabels`.** Folding the document join into it would
  make the editor's own `watchNote` re-run on every keystroke for a column
  it never reads (`note_repository.dart:637-650`).
- **Nothing about the preview reaches the wire.** Not on `NoteSnapshot`, no
  payload format change (`ADR-0026`), nothing the server could read
  (`ADR-0001`).
- **No new node type and no new attribute.** This renders what a note can
  already carry (`ADR-0007` r3, `ADR-0006`).
- **`schemaVersion` stays 1 and no migration is written.** The standing
  clear-the-app-data rule is the answer (`app_database.dart:57-65`).
- **Nothing on a card becomes a control.** `F050` took the controls off a
  card; the box is a glyph and the card's one tap opens the note. The
  attention and copy markers keep their single slot — a second tappable
  thing on a card is out of scope.
- **The trash keeps `mainAxisExtent: 220` and its three-line bound**, and
  keeps its `Expanded`. It does not get the masonry here.
- **`strutStyle` and `textHeightBehavior` are set on both sides or on
  neither.** They are the two properties that would move a rendered height
  without moving the measured one.
- **The metric's memo stays keyed on the content it measured**, never on
  `noteId` and `updatedAt`. Typing into a body writes the *document* row and
  deliberately leaves the note row alone, so a stamp-keyed memo holds a
  height taken before the text existed and the note overflows its tile
  (`frontend/doc/architecture/editor.md`, *`notes.updated_at` is not the
  note's content version*). Lever four makes that path cheaper; it does not
  get to make it wrong.
- **`documents.preview` keeps its column and its default.** No second
  column, and no nullable: a note with no document row still reads as the
  empty preview.

# Definition of done

Run from the repository root. The baseline for the greps is taken before
the first edit; each line is about this change and not about the tree.

```sh
cd frontend && fvm dart run build_runner build            # NoteListItem is @freezed
cd frontend && fvm dart format --set-exit-if-changed .   # nothing to change
cd frontend && fvm flutter analyze                       # No issues found!
cd frontend && fvm flutter test                          # all green, none skipped
cairn arch check                                         # no findings
cairn adr check                                          # no findings

# the old projection is gone, name and all
grep -rn "documentPlainTextPreview" frontend/             # nothing

# the heading sizes exist once, outside the editor's own file
grep -rn "_headingFontSizes" frontend/lib/                # nothing
grep -rn "noteHeadingSizes" \
    frontend/lib/notes/presentation/note_editor/note_editor_style.dart
                                                          # at least one line

# both cards draw a plan
grep -rn "NotePreviewPlan" \
    frontend/lib/notes/presentation/trash/widgets/trashed_note_card.dart \
    frontend/lib/notes/presentation/notes_list/widgets/note_card.dart
                                                          # at least one each

# the card is handed its plan rather than working one out
grep -rn "NotePreviewPlan.measure" \
    frontend/lib/notes/presentation/notes_list/widgets/note_card.dart
                                                          # nothing

# the box is a glyph, not a Checkbox
grep -rnE "\bCheckbox\(" frontend/lib/notes/presentation/preview/
                                                          # nothing
```

`frontend/tool/golden_path_check.py` and `fvm flutter test test_live/` are
not in this gate. The golden path types `GpTitle`, `GpBody` and `#gplabel`
and reads them off the list, so it is worth one run by hand on the emulator
to confirm a card still shows a note's body; the wire contract is untouched.

# Risks

| Risk | What would show it |
|---|---|
| **A row's rendered height and its measured height disagree.** The `Row(crossAxisAlignment: start)` arithmetic — `max(glyph, text)` — has to be exactly what Flutter does, and a `Text` inside an `Expanded` has to lay out at exactly the width the plan measured. | The matrix, at a checklist case. It is the whole reason the matrix exists, and the runtime symptom is cards drawn on top of each other. |
| **The trash's fixed tile overflows.** An `Expanded` holding a `Column` that wants more than its space throws where a `Text` merely truncates. | A `RenderFlex overflowed` in `trash_screen_test.dart` at text scale 2. Bounding the trash to three rows with no extras is the guard; clip if it is not enough. |
| **The lazy decode is asked for on the hot path anyway.** If anything outside the metric's memo reaches `preview.lines` per emission, the saving is gone. | The closing timing figure against the baseline. |
| **The checklist budget reads well and is wrong at an edge** — ten items where the tenth wraps to three lines and an eleventh existed, or a checklist whose items are all ticked. | Named matrix cases, and the ellipsis/count claims above. |
| **Moving the heading table restyles the editor by a rounding.** | `note_editor_style_test.dart`'s pinned numbers, and `note_editor_line_pitch_test.dart`. |
| **The task is large.** It touches the domain, two cards, the metric, the editor's style table and four optimisations. | If it stalls, the natural cut is after step 9: the preview and both cards, with the three remaining levers left as a task of their own. |
