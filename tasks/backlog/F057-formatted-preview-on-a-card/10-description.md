# Render a note's own formatting on its card

# Abstract

A card shows its note's text with the note's own formatting stripped out of
it

# Context

A note can be written with headings and with bold, italic and underlined
runs (`text_markup.dart`), and the notes list renders none of it. The card
draws `item.preview` as one unstyled `Text`
(`note_card.dart:201-206`), because that is what the column holds:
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
  not cost the prediction its exactness — the card and the metric measure
  and draw *the same span*, which is one description of the text instead of
  today's two.
- The heights stay computable before any card is built, so
  `ADR-0031` stands: `MasonryLayout`, the delegate, the packing and the
  memo are untouched by this change.
- The preview stays derived at one write path, so `F053`'s property holds
  too.

What would have forced a rewrite is rendering the card with the *editor's
own widgets*: a block component's height is known only after layout, which
would cost the list its predicted heights, its exact scroll extent and the
geometry `F026` is built on. The user ruled that reading out on 2026-08-16.

# Goal

A card renders its note's formatting the way the editor renders it — the
same relative styling at the card's own size — while the list keeps
computing every card's height before building it.

# Acceptance Criteria

- **A card renders what the editor renders, relatively.** Bold, italic,
  underline, H1 and H2 stand in the same relation to body text on a card as
  they do in the editor, and a paragraph break is a line break rather than
  a space. The card's own text size is the card's
  (`bodyMedium`), not the editor's (`bodyLarge`); "the same" is the
  styling, never the absolute size.
- **The editor and the card take those styles from one place**, so parity
  is a shared value rather than two sets of numbers that drift. Today the
  editor's are in `note_editor_style.dart` and the card's are read from the
  text theme at the point of use.
- **The bounds do not move.** The notes list shows at most ten wrapped
  lines of body and ellipses the last one when there is more; the trash
  shows three; the title stays unbounded on the list and never fades out.
- **The prediction stays exact.** `note_card_metrics_test.dart`'s matrix
  gains styled cases and still asserts the predicted height equals the
  laid-out height with no tolerance. This is the criterion the whole
  approach rests on.
- **Nothing in the list or the trash path parses a document.** The preview
  is still derived where the document is written
  (`DocumentRepository.store`) and read as a column.
- **The preview stays local, derived data**: not on `NoteSnapshot`, not on
  the wire, and no payload format changes
  (`doc/adr/0026-payload-format-versioning.md`).
- **One projection owns the rule**, the way `documentPlainTextPreview` does
  now, and the card and the metric consume the same value.
- **Both cards follow.** The notes list and the trash share the read model
  as of `T020`, so this changes one type and two cards.
- **Stored previews are regenerated**, since every existing row holds the
  old form. The task says how: a one-time re-derive, or the standing
  clear-the-app-data rule in `app_database.dart:57-65` — whichever
  preparation decides, `50-result.md` states it.
- Covered by tests at all three levels: the derivation (VM), what a card
  draws (widget), and the height matrix (widget).

## Not in scope

- **The editor.** Nothing about how a note is written or stored changes.
- **The layout.** `MasonryLayout`, the delegate and the packing are
  untouched; this task changes what a card draws and how it is measured,
  not where it goes.
- **New markup.** No node type and no attribute is added. This renders what
  a note can already carry.
- **The trash's fixed-extent grid.** It keeps `mainAxisExtent: 220` and its
  three-line bound; whether it ever gets the masonry is still a separate
  question.

# Evidence

- User instruction, 2026-08-16: the card should render as the editor does,
  truncated to ten lines; confirmed on the same day to mean the same
  *relative* styling at the card's own size
- `frontend/lib/notes/domain/document_text_preview.dart:18-38` — the
  projection that drops the styling and joins blocks with a space
- `frontend/lib/notes/presentation/notes_list/widgets/note_card.dart:201-206`
  — the unstyled `Text` the card draws
- `frontend/lib/notes/presentation/notes_list/layout/note_card_metrics.dart:197-214`
  — `_measure`, which builds a `TextSpan` already and is the seam a styled
  tree goes through
- `frontend/lib/notes/domain/text_markup.dart:10-35` — the markup a note can
  carry from the toolbar
- `frontend/lib/notes/presentation/note_editor/note_editor_style.dart` —
  where the editor's own styling is decided
- `doc/adr/0031-the-notes-list-computes-its-own-layout.md` — the contract
  this must not break
- `T020`'s `10-description.md`, "What widening it does not settle" — where
  this task was named

# Open questions

Preparation answers these. Each can move the shape of the result, which is
why this task's `ai_confidence` is capped at 3.

**1. One span tree, or a block plan?**

*A span tree* keeps everything inside one paragraph: styled runs, blocks
separated by `\n`, list markers folded into the text. One `TextPainter` per
card, and the ten-line bound stays free because `maxLines` does it. Block
chrome is approximated — a wrapped bullet does not hang-indent.

*A block plan* is an ordered list of blocks the metric measures one by one
against a line budget and the card renders as a column. It buys real
indentation, quote bars, dividers and later image thumbnails, and it costs a
hand-rolled cross-block line budget and a larger prediction matrix.

The toolbar can only make headings and the three character styles, so a span
tree covers everything a user can produce deliberately today.

**2. What happens to the blocks the toolbar cannot make?**

`standardBlockComponentBuilderMap` is spread whole into the editor
(`note_editor_style.dart:83`), so AppFlowy's markdown shortcuts already turn
`- `, `1. `, `[] `, `> ` and `---` into real bulleted, numbered, todo, quote
and divider nodes. A note can contain them today. Decide what a card does
with each — a glyph, a rendered block, or nothing.

**3. Checkboxes, and their relation to `F008`.**

`F008` makes checkboxes a view over the document, and Keep's own cards draw
them. If this task runs after it, checkbox rendering is settled once instead
of twice — which is why the milestone orders it that way, rather than
declaring a dependency that would block this task if `F008` slips.

**4. What is stored, and how it is bounded.**

The column holds an encoding of the preview rather than its text.
Preparation decides that encoding, and whether the write-time bound
(`documentPlainTextPreview`'s `maxLength`, today 3000 characters for the
widest column this app renders) becomes a per-block bound.

# What preparation should settle about cost

The layout was audited on 2026-08-16 and found sound, with these levers
unused. None is a defect today; they are recorded here so the measurements
are not re-derived, and because the first is cheapest to get right while
this code is already open.

- **The preview is measured in full when only ten lines can show.**
  `_previewHeight` shapes up to 3000 characters where roughly 200 fill ten
  lines on a two-column phone. The bound must live in `NoteCardGeometry`
  and be applied identically by the widget, or the two descriptions of a
  card disagree again. A block-structured preview can carry the bound from
  the write, which shrinks the column, the query, the equality check, the
  memo key and the shaping at once.
- **The column-count toggle drops the memo.** `_metricsFor` replaces the
  instance when the width moves, so 1→2→1 measures the account twice.
- **A chip's label is measured per card, not per distinct name.**
  `_chipSize` runs a `TextPainter` per strip entry; an account with eight
  labels measures the same eight strings hundreds of times on a cold
  measure.
- **The memo-hit path allocates per card** — the entries list, the key
  string, and `LabelIndex.activeOf`'s set, list and sort.

Two more were considered and are deliberately left alone: the packing is
rebuilt whole on any change, which is negligible beside the measuring; and
all measuring is synchronous, which is what buys the exactness `ADR-0031`
decided on.

**Measure before optimising.** The list above is reasoning about where the
time goes, not evidence. Preparation should get a number for a 500-note
account first.
