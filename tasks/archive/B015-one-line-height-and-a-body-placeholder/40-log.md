# Execution log — B015

## 2026-08-15 — agent — started execution

Read `00-meta.yml`, `10-description.md`, `20-prompt.md`, `30-plan.md`, the
roadmap `instructions.md` and `schema.yml`, then verified every symbol the
Findings section names against the pinned `appflowy_editor` 6.2.0 in the pub
cache rather than trusting the citation:

* `BlockComponentConfiguration.padding` defaults to
  `EdgeInsets.symmetric(vertical: 4.0)`; the paragraph widget applies it as
  `Container(padding: padding)` around the rich text — confirmed.
* `TextStyleConfiguration.applyHeightToFirstAscent` /
  `applyHeightToLastDescent` default to `false`, `lineHeight` to `1.5` —
  confirmed, and both are fed into `RichText.textHeightBehavior` for the
  text *and* the placeholder.
* `standardBlockComponentBuilderMap`'s paragraph entry is a
  `ParagraphBlockComponentBuilder` whose configuration only overrides
  `placeholderText` (the desktop slash hint), so replacing that one key
  loses nothing else — confirmed.
* `ParagraphBlockComponentBuilder.showPlaceholder` is
  `bool Function(EditorState, Node)`, evaluated from a
  `selectionNotifier` listener; the placeholder is a sibling `RichText` in a
  `Stack`, blanked when the node's delta is non-empty — confirmed.

No dependencies (`depends_on: []`). Branch
`fix/B015-one-line-height-and-a-body-placeholder` created off
`keepclone-agent2`; status moved `ready → in-progress`.

Next: implement `noteEditorStyle`'s height behaviour and the new
`noteBlockComponentBuilders`.

## 2026-08-15 — agent — implemented, and found a third cause

Wrote the two planned changes first: `applyHeightToFirstAscent` /
`applyHeightToLastDescent` on `noteEditorStyle`, and
`noteBlockComponentBuilders` with the paragraph's padding zeroed, its
placeholder set to `Note` and a `showPlaceholder` predicate that answers
only for the single empty paragraph of a wholly empty body. Wired into
`AppFlowyEditor` at `note_editor_screen.dart`.

The VM style tests went green immediately. **The pitch widget test did
not**, and its numbers named a cause nobody had found: three single-line
paragraphs sat at tops 8, 45 and 82 with each block 21px tall, so 16px
stood between blocks that no block padding could account for, while a
paragraph wrapping to three lines measured exactly 63.

`page_block_component.dart:80` and `:128` explain it:
`PageBlockComponent` wraps **each top-level node** in
`Container(padding: editorState.editorStyle.padding)`, in both its
shrink-wrapped and its `ScrollablePositionedList` branch. So
`EditorStyle.padding` is not the document's inset — its vertical figure is
line spacing, paid above the first line, below the last, and twice between
every pair of lines a return separated. The header and the footer are
outside that `Container` and are unaffected.

`20-prompt.md` forbade touching it, on that false premise. The acceptance
criterion "no extra space at the top or bottom of the document" wants it
gone regardless, so `padding` is now `EdgeInsets.zero` and the constraint is
struck out in the prompt with a pointer to `30-plan.md` § Correction. Goal
and Acceptance Criteria are untouched. Re-measured: tops 0, 21, 42, and a
three-line wrap of 63 — one pitch, by construction.

Two follow-on adjustments, both recorded in the plan: the blast-radius
assertion compares against the packaged *builder's* padding rather than
`standardBlockComponentConfiguration`'s, because the divider entry
overrides it; and `note_editor_screen_test.dart`'s "below its text" now
measures a chip rather than `NoteLabelChips`' outer edge, which with no
block padding coincides exactly with the last line's bottom. The visible
gap under the body is that widget's own `Padding(top: 8)` and did not
change.

`fvm dart format .`, `fvm flutter analyze` clean, `fvm flutter test` 839
passing.

Next: `50-result.md`, then status → review.

## 2026-08-15 — agent — documentation

`frontend/doc/architecture/editor-screen.md` gains a subsection under "The
note is one scrolling column" covering all three settings and the
placeholder rule. `frontend/doc/architecture/things-that-bit-us.md` gains
the per-block `EditorStyle.padding` entry — that is the finding that cost
real effort here and the one the next reader will look for. No ADR is
affected: no node type, attribute or document rule is introduced, and the
server still never sees any of it.
