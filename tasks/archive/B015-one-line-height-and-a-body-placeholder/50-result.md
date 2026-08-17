# Result — B015

## Commit

```text
fix(editor): give the note body one line pitch and a placeholder

A newline starts a paragraph node, and three AppFlowy defaults each made
one cost more than a wrap: the paragraph's own block padding, the editor
style's padding -- which is applied around every top-level block rather
than once around the document -- and a line box laid out at the font's
ascent and descent instead of at the configured line height. A note read
as double-spaced wherever the user pressed return, and none of the three
alone accounts for it.

The body also said nothing while it was empty, though the title has shown
its hint all along. It now offers `Note`, on the whole body and never on
a blank line inside a note that has text.

Closes B015.
```

## Summary

Every line in the note body now sits at one pitch, whatever produced it,
and an empty body offers `Note`. Both are configuration of
`appflowy_editor` 6.2.0 held in one file; no node type, attribute or
document rule is introduced, and nothing reaches the wire.

The task was prepared with two causes of the gap identified. There were
three. The third — `EditorStyle.padding` being applied per block rather
than around the document — was the largest at 16 of the 24px, and the
prompt's constraint not to touch it rested on that misreading. It is
withdrawn there, argued in `30-plan.md` § Correction made during
execution, and recorded for the next reader in
`frontend/doc/architecture/things-that-bit-us.md`. The task's Goal and
Acceptance Criteria are unchanged and all of them are met.

## Changes

`frontend/lib/notes/presentation/note_editor/note_editor_style.dart`

* `noteEditorStyle` sets `applyHeightToFirstAscent` and
  `applyHeightToLastDescent`, so every line box is exactly
  `fontSize × lineHeight` whatever the font measures and whatever the
  text scale does to it. Without this, dropping the paddings would make a
  newline *tighter* than a wrap.
* Its `padding` goes from `EdgeInsets.symmetric(vertical: 8)` to
  `EdgeInsets.zero`. `PageBlockComponent` wraps *each top-level node* in
  `Container(padding: editorState.editorStyle.padding)`
  (`page_block_component.dart:80` and `:128`), so the vertical figure was
  never an inset: it was paid above the first line, below the last, and
  twice between every pair of lines a return separated. The header and
  the footer sit outside that container and are unaffected — the gap
  under the body is `NoteLabelChips`' own `Padding(top: 8)` and did not
  change.
* New `noteBlockComponentBuilders(ThemeData)` returns
  `standardBlockComponentBuilderMap` with only the
  `ParagraphBlockKeys.type` entry replaced: no block padding,
  `placeholderText` `Note`, a `placeholderTextStyle` that is a colour
  delta onto the body's own style rather than the packaged hardcoded
  `Colors.grey`, and a `showPlaceholder` predicate. Every other entry is
  the package's own instance.
* `_bodyIsEmpty` is that predicate: the document root has exactly one
  child, it is this node, and its delta is empty. Not focus-dependent,
  and never true on a blank line inside a note that has text.
* Both functions take `ThemeData` rather than a `BuildContext`, so what
  they decide is checkable without pumping a tree.

`frontend/lib/notes/presentation/note_editor/note_editor_screen.dart`

* one added argument: `blockComponentBuilders:
  noteBlockComponentBuilders(Theme.of(context))`.

## Tests

`fvm flutter test` — 839 passing. `fvm flutter analyze` clean,
`fvm dart format .` applied.

`frontend/test/notes/note_editor_style_test.dart` (extended, VM,
`package:checks`)

* both height flags are on;
* the paragraph's padding is `EdgeInsets.zero`;
* heading, quote, bulleted list, numbered list, to-do list and divider
  each still report the padding the packaged builder gives them — the
  whole blast radius of the override in one assertion, and it compares
  against the packaged *builder*, since the divider entry overrides
  padding to `vertical: 8`;
* the placeholder text is `Note`, and its colour is
  `onSurfaceVariant` — not `Colors.grey`, not the body's colour — in both
  brightnesses;
* `showPlaceholder` over four documents: an empty note, a note with text,
  a blank line inside a note with text (false for both its paragraphs),
  and an empty paragraph under a divider.

`frontend/test/notes/note_editor_line_pitch_test.dart` (new, widget)

The acceptance criterion measured rather than inferred, with no harness —
the editor takes a document and a theme and nothing else. Every assertion
is an equality between two measured heights and the wrapped line count is
read off the layout, so no literal records which font the suite ran under.

* a sentence wrapped to *n* lines occupies exactly what *n* paragraphs
  occupy, measured from the first line's top to the last line's bottom so
  that anything standing between blocks is counted;
* an empty line is as tall as a line with text on it;
* nothing stands above the first line or between any two — the first
  block's top is the editor's own top edge, and each block's top is the
  previous one's bottom.

`frontend/test/notes/note_editor_screen_test.dart` (extended)

* `Note` is on screen on a note opened to be written *and* on one opened
  only to be read, since the hint belongs to the field rather than to the
  caret;
* the first character takes it away;
* it reaches neither `documentPlainTextPreview` nor the stored document —
  the assertion that proves it is presentation only.

One existing test moved its measurement: "they scroll with the note,
below its text" compared `NoteLabelChips`' outer edge against the last
line's bottom, and with no block padding those now coincide exactly. It
measures a chip instead, which is what the assertion was always about.

## Documentation

* `frontend/doc/architecture/editor-screen.md` — a subsection under "The
  note is one scrolling column" covering all three settings, why no two of
  them are enough, what the paragraph override does and does not reach,
  and the placeholder rule with its reason.
* `frontend/doc/architecture/things-that-bit-us.md` — `EditorStyle.padding`
  is per block, not around the document.

No ADR is affected. `tool/golden_path_check.py` needs no change: no schema
moved, and it does not read the body's hint.

## Follow-up

* **Headings, quotes and list items get their full line box too.**
  `applyHeightTo*` lives on the editor style and this version has no
  per-block override, so an H1's line box goes from the font's natural
  height to `fontSize × lineHeight`. Expected and accepted; if it turns
  out to be unwanted, the fix is a per-heading `textStyleBuilder` with an
  explicit `height`, not a retreat from this change.
* **`Type '/' for commands` is gone** from Linux and web, which is what
  replacing the packaged paragraph placeholder does. Slash commands still
  work; they are no longer advertised.
* **Not exercised by hand.** The block-selection highlight is 8px shorter
  per paragraph now, and the body sits flush against the title's field and
  the label strip's own padding. Worth a look on a device before this is
  called done — nothing in the suite can judge whether it reads right.
