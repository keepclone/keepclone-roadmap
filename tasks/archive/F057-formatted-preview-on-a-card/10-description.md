# Render a note's own formatting on its card

# Abstract

A card shows its note's text with the note's own formatting stripped out of
it

# Context

A note can be written with headings and with bold, italic and underlined
runs (`text_markup.dart`), and since `F008` it can be a checklist. The notes
list renders none of it. The card draws `item.preview` as one unstyled
`Text` (`note_card.dart:307-312`), because that is what the column holds:
`documentPlainTextPreview` walks the document and joins every text-bearing
node's plain text (`document_text_preview.dart:18-38`).

**Plain text was never a decision about what a card shows.** `F053` moved
the preview's derivation from the card's `build()` to the document write, so
that a card builds from one value and the list stops parsing a document per
card per rebuild. It stored a `String` because that was the smallest thing
that satisfied it. `F054` then built the masonry on top, and it needs a card
whose height is known before the card exists — which a `String` satisfies
too, and so the shape stuck. Neither task examined whether the *form* was
right, and `T020` recorded that in `NoteListItem`'s doc comment rather than
leave the next reader to assume it was settled.

The line structure goes with it, and is the more visible half: blocks are
joined with a space, so a note of three paragraphs renders as one run-on
line where Keep shows three.

**The foundation holds.** Audited against the code on 2026-08-16, before
this task was written:

- `TextPainter` measures an `InlineSpan`, not a `String`, and honours
  `maxLines` and an ellipsis over a styled tree. Styling the preview does
  not cost the prediction its exactness.
- The heights stay computable before any card is built, so
  `ADR-0031` stands: `MasonryLayout`, the delegate, the packing and the
  memo are untouched by this change.
- The preview stays derived at one write path, so `F053`'s property holds
  too.

What would have forced a rewrite is rendering the card with the *editor's
own widgets*: a block component's height is known only after layout, which
would cost the list its predicted heights, its exact scroll extent and the
geometry `F026` is built on. The user ruled that reading out on 2026-08-16.

**`F062` removed most of the question.** A note now carries paragraphs,
headings and nothing else a user can make: `• `, `- ` and `1. ` are
characters in the line's own delta, and a block type the editor no longer
builds renders as an ordinary line through an error builder. So a card has
one rule for every block — draw its text — and needs no policy per block
type.

# Goal

A card renders its note's formatting the way the editor renders it — the
same relative styling at the card's own size, and Keep's checklist card for
a note that has its checkboxes on — while the list keeps computing every
card's height before building it.

# Acceptance Criteria

- **A card renders what the editor renders, relatively.** Bold, italic,
  underline, H1 and H2 stand in the same relation to body text on a card as
  they do in the editor, and a paragraph break is a line break rather than
  a space. The card's own text size is the card's (`bodyMedium`), not the
  editor's (`bodyLarge`); "the same" is the styling, never the absolute
  size. An interior blank line is a blank line; a leading or trailing one
  is not.
- **A checklist note gets Keep's checklist card.** Every unticked item is a
  row with an empty box in front of it, nested where the line is nested; a
  ticked item is not drawn. The rows carry the note's own order, which is
  the document order `ChecklistView` keeps.
- **The editor and the card take those styles from one place**, so parity
  is a shared value rather than two sets of numbers that drift — the
  heading sizes, the box's column and its glyph. Today the editor's are in
  `note_editor_style.dart` and `note_checkbox.dart`, and the card's are
  read from the text theme at the point of use.
- **The bounds do not move, and the checklist card has its own.** A text
  note shows at most ten wrapped lines on the list and three in the trash,
  and ellipses the last one when there is more. A checklist shows at most
  ten items on the list, each wrapping to at most three lines and ellipsing
  beyond that; an eleventh row says items were dropped and a twelfth counts
  the ticked ones, both only when there are any. In the trash a checklist
  shows three items of one line each and neither extra row, because its
  tile is a fixed 220 pixels. The title stays unbounded on the list and
  never fades out.
- **The prediction stays exact.** `note_card_metrics_test.dart`'s matrix
  gains styled and checklist cases and still asserts the predicted height
  equals the laid-out height with no tolerance. This is the criterion the
  whole approach rests on.
- **The card and the metric share one description of the preview**, not two
  that agree: the metric works out which rows are drawn and how many lines
  each may take, and the card draws that. For the preview, `ADR-0031`'s
  "a card is described twice" stops being true.
- **Nothing in the list or the trash path parses a document.** The preview
  is still derived where the document is written
  (`DocumentRepository.store`) and read as a column.
- **The preview stays local, derived data**: not on `NoteSnapshot`, not on
  the wire, and no payload format changes
  (`doc/adr/0026-payload-format-versioning.md`).
- **One projection owns the rule**, the way `documentPlainTextPreview` does
  now.
- **Both cards follow.** The notes list and the trash share the read model
  as of `T020`, so this changes one type and two cards.
- **Nothing on a card becomes a control.** The box is a glyph; a tap
  anywhere on the card still opens the note (`F050`).
- **The four measured cost levers are taken**, and the result reports a
  before-and-after number for a 500-note account.
- Covered by tests at all three levels: the derivation (VM), what a card
  draws (widget), and the height matrix (widget).

## Not in scope

- **The editor.** Nothing about how a note is written or stored changes.
  The heading sizes may move to a shared table but must resolve to the
  numbers the editor renders today.
- **The layout.** `MasonryLayout`, the delegate and the packing are
  untouched; this task changes what a card draws and how it is measured,
  not where it goes.
- **New markup.** No node type and no attribute is added. This renders what
  a note can already carry.
- **The trash's fixed-extent grid.** It keeps `mainAxisExtent: 220` and its
  three-line bound; whether it ever gets the masonry is still a separate
  question.
- **A migration.** `schemaVersion` stays 1.

# Evidence

- User instruction, 2026-08-16: the card should render as the editor does,
  truncated to ten lines; confirmed on the same day to mean the same
  *relative* styling at the card's own size
- User decisions, 2026-08-25 — see *What is settled*
- `frontend/lib/notes/domain/document_text_preview.dart:18-38` — the
  projection that drops the styling and joins blocks with a space
- `frontend/lib/notes/presentation/notes_list/widgets/note_card.dart:307-312`
  — the unstyled `Text` the card draws
- `frontend/lib/notes/presentation/notes_list/layout/note_card_metrics.dart:197-214`
  — `_measure`, which builds a `TextSpan` already and is the seam a styled
  tree goes through
- `frontend/lib/notes/domain/text_markup.dart:10-35` — the markup a note can
  carry from the toolbar
- `frontend/lib/notes/presentation/note_editor/note_editor_style.dart` —
  where the editor's own styling is decided
- `frontend/lib/notes/presentation/note_editor/widgets/note_checkbox.dart`
  — the box's column, gap and glyph, and the indent step derived from them
- `doc/adr/0031-the-notes-list-computes-its-own-layout.md` — the contract
  this must not break
- `doc/adr/0007-checklists-are-a-view.md` — the view a card becomes a
  second renderer of
- `F062`'s `50-result.md`, "Affected elsewhere" — where this task's second
  open question was answered
- `T020`'s `10-description.md`, "What widening it does not settle" — where
  this task was named

# What is settled

Answered by the user on 2026-08-25, during preparation. Preparation does not
reopen them, and `30-plan.md` is built on them.

- **A card draws checkboxes**, and the preview is therefore a *block plan*
  rather than one span tree: a column of rows, each a box, an optional
  indent and a run of styled text. Hang-indent, a place for a thumbnail
  later and per-line styling are what it buys; a hand-rolled cross-row line
  budget and a larger prediction matrix are what it costs. A span tree with
  the boxes as `WidgetSpan`s was offered and refused: it cannot hang-indent
  a wrapped item.
- **A checklist card's budget is counted in items, not in wrapped lines.**
  Observed in Keep: an item that wraps still counts as one, wraps to at most
  three lines and ellipses beyond that; ten items are drawn, an eleventh row
  carries the ellipsis when there were more, and a twelfth counts the ticked
  ones. A text note keeps the wrapped-line budget it has today.
- **Ticked items collapse into that count** and are not drawn. Nothing on a
  card is tappable, so the editor's collapse toggle, its section header and
  its drawn-parent copy do not cross over — and the ticked lines' text never
  needs to reach the preview column at all.
- **An interior blank line is kept.** It renders as a blank line and spends
  one of the ten, which is what the editor shows. Leading and trailing
  blanks are still trimmed, and an empty *item* takes no row.
- **All four measured cost levers are taken here**, not filed: the
  write-time bound, the memo dropped on a column-count toggle, a chip label
  measured per card rather than per distinct name, and the allocations on
  the memo-hit path.
- **Stored previews are not migrated.** The standing clear-the-app-data rule
  in `app_database.dart:57-65` applies — `schemaVersion` is 1 and there is
  no install worth migrating, the same ground `F062` stood on. The decoder
  is allowed to throw on a value that is not of the new form; only the empty
  string, which is what a note nobody has opened reads as, is a value it
  must answer.

# What preparation settled about cost

The layout was audited on 2026-08-16 with these levers unused; all four are
in scope, and `30-plan.md` says what each becomes.

- **The preview is measured in full when only ten lines can show.** The
  bound moves to the write: at most ten lines are stored, because an
  eleventh can never be reached, and each is cut to what its own line budget
  can show. That shrinks the column, the query, the equality check, the memo
  key and the shaping at once.
- **The column-count toggle drops the memo.** `_metricsFor` replaces the
  instance when the width moves, so 1→2→1 measures the account twice.
- **A chip's label is measured per card, not per distinct name.**
  `_chipSize` runs a `TextPainter` per strip entry; an account with eight
  labels measures the same eight strings hundreds of times on a cold
  measure.
- **The memo-hit path allocates per card** — the entries list, the key
  string, and `LabelIndex.activeOf`'s set, list and sort.

Two more are deliberately left alone: the packing is rebuilt whole on any
change, which is negligible beside the measuring; and all measuring is
synchronous, which is what buys the exactness `ADR-0031` decided on.
