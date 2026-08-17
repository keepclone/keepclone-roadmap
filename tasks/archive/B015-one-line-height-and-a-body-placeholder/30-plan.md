# Plan — B015

## Correction made during execution

`10-description.md` § Findings named two causes of the gap. There are
three, and the third is the largest: **`EditorStyle.padding` is applied
around every top-level block, not once around the document.**
`PageBlockComponent` wraps each node in
`Container(padding: editorState.editorStyle.padding)` in both of its
branches (`page_block_component.dart:80` and `:128`), so the note's
`vertical: 8` was paid above the first line, below the last, and twice
between every pair of lines a return separated.

Measured in the widget test, with only the two planned changes applied:
three single-line paragraphs sat at tops 8, 45, 82 while each block was
21px tall — 16px of gap per newline that no block padding accounts for,
against 0 for a wrap. The plan's "the two are not interchangeable and both
are needed" was right and still insufficient.

So `20-prompt.md`'s constraint "Do not touch `EditorStyle.padding`
(`vertical: 8`). That is the document's inset, not per-line spacing." rests
on a false premise and is not followed. `padding` becomes `EdgeInsets.zero`,
which is what the acceptance criterion "no extra space at the top or bottom
of the document" asks for anyway. Nothing else about the task's Goal or
Acceptance Criteria changes. The horizontal 0 is unaffected, and so is its
existing test.

Three smaller deviations, all in the tests:

* the blast-radius assertion compares each block against
  `standardBlockComponentBuilderMap[type].configuration.padding`, not
  against `standardBlockComponentConfiguration.padding` — the packaged
  divider entry overrides padding to `vertical: 8`, so the planned
  comparison would have failed on the one block that has an override;
* the pitch test reads how many lines the sentence wrapped into off the
  layout instead of assuming two, since that depends on the test font;
* `note_editor_screen_test.dart`'s "they scroll with the note, below its
  text" measured `NoteLabelChips`' outer edge, which now coincides exactly
  with the last line's bottom. It measures a chip instead; the gap under
  the body is the strip's own `Padding(top: 8)` and is unchanged.

## Analysis

Two changes, one file, one call site. Both are configuration of
`appflowy_editor` 6.2.0; neither adds a node type, an attribute or a
document rule.

**Where the gap comes from.** `10-description.md` § Findings has the
evidence. In short: every text block sits in a
`Container(padding: configuration.padding(node))`, whose packaged default is
`EdgeInsets.symmetric(vertical: 4.0)`, so a newline costs 8px that a wrap
does not. The theme is not involved — `AppFlowyRichText.getTextSpan`
overwrites each span's `height` with `TextStyleConfiguration.lineHeight`
(1.5), discarding `bodyLarge`'s own.

**Why zeroing the padding is not enough.**
`applyHeightToFirstAscent`/`applyHeightToLastDescent` default to `false`, so
a one-line paragraph is laid out at the font's natural ascent+descent
(~18.8px at 16px Roboto) rather than at `16 × 1.5 = 24`. With zero padding a
newline would come out *tighter* than a wrap. Setting both `true` makes
every line box exactly `fontSize × lineHeight`, which is font-independent
and makes the two pitches identical by construction rather than by
coincidence.

Rejected alternative: keep `applyHeightTo*` false and set the paragraph
padding to half the trimmed leading. It happens to work for one font at one
size and breaks silently under a font change or a raised text scale.

**Where the placeholder comes from.**
`BlockComponentConfiguration.placeholderText` / `placeholderTextStyle` plus
`ParagraphBlockComponentBuilder.showPlaceholder`. The default `showPlaceholder`
(placeholder on whichever node holds a collapsed selection) is the wrong
rule, so the callback is supplied. The placeholder is a sibling `RichText`
in a `Stack`, blanked when the node's delta is non-empty — it cannot reach
`Document.toJson()`, `content_json`, a snapshot, or
`documentPlainTextPreview`, which reads deltas only.

**Blast radius (F004 and the built-ins).** `applyHeightTo*` lives on
`EditorStyle.textStyleConfiguration` and is read for every text block; this
version has no per-block override. Headings, quotes and list items therefore
get their full line box as well — accepted, and arguably right. What must not
change is their **block padding**, and that is checked directly: the builder
map is `standardBlockComponentBuilderMap` with exactly one key replaced, and
a test asserts every other builder's `configuration.padding(node)` still
equals `standardBlockComponentConfiguration.padding(node)`. F004's toolbar
only ever writes `heading`/`paragraph` node types, and lists and quotes are
reachable through AppFlowy's markdown shortcuts, so all six block types are
covered by that one assertion.

## Implementation strategy

1. `noteEditorStyle(ThemeData)` gains
   `applyHeightToFirstAscent: true, applyHeightToLastDescent: true` on its
   `TextStyleConfiguration`. Extend the file's doc comment with a third
   default-that-is-wrong-here entry, in the voice of the two already there.
2. New `noteBlockComponentBuilders(ThemeData theme)` in the same file:
   spread `standardBlockComponentBuilderMap`, replace only
   `ParagraphBlockKeys.type` with a `ParagraphBlockComponentBuilder` built
   from `standardBlockComponentConfiguration.copyWith(...)` carrying
   `padding: (_) => EdgeInsets.zero`, `placeholderText: (_) => 'Note'`,
   `placeholderTextStyle: (_, {textSpan}) =>
   TextStyle(color: theme.colorScheme.onSurfaceVariant)`, and a
   `showPlaceholder` predicate.
3. The predicate is a small private function, kept separate so it can be
   read and tested on its own: the document root has exactly one child, that
   child is this node, and its delta is empty.
4. `note_editor_screen.dart:195` passes
   `blockComponentBuilders: noteBlockComponentBuilders(Theme.of(context))`
   alongside the existing `editorStyle:`.
5. Documentation: one subsection in
   `frontend/doc/architecture/editor-screen.md`.

## Files to modify

* `frontend/lib/notes/presentation/note_editor/note_editor_style.dart`
* `frontend/lib/notes/presentation/note_editor/note_editor_screen.dart`
  (one added argument)
* `frontend/test/notes/note_editor_style_test.dart` (extend)
* `frontend/test/notes/note_editor_line_pitch_test.dart` (new)
* `frontend/test/notes/note_editor_screen_test.dart` (extend, and one
  existing measurement moved — see the correction above)
* `frontend/doc/architecture/editor-screen.md`
* `frontend/doc/architecture/things-that-bit-us.md` (the per-block
  `EditorStyle.padding`)

Nothing else. No schema change, so `tool/golden_path_check.py` is untouched.

## Tests

**VM tests, `frontend/test/notes/note_editor_style_test.dart`,
`package:checks`.** These are why `noteEditorStyle` takes `ThemeData`; the
new builders function keeps that property, so all of these run without a
tree.

* `a line box is the full line height, wherever the line came from` —
  `applyHeightToFirstAscent` and `applyHeightToLastDescent` are both true.
* `an ordinary paragraph adds no space of its own` —
  the paragraph builder's `configuration.padding(paragraphNode())` equals
  `EdgeInsets.zero`.
* `headings, lists and quotes keep the spacing their block type needs` —
  for `heading`, `quote`, `bulleted_list`, `numbered_list`, `todo_list` and
  `divider`, `configuration.padding(node)` equals
  `standardBlockComponentConfiguration.padding(node)`. One assertion, the
  whole blast radius.
* `an empty body offers Note` — `placeholderText(paragraphNode())` is
  `'Note'`.
* `the placeholder reads as a hint, not as content` —
  `placeholderTextStyle(node).color` is `theme.colorScheme.onSurfaceVariant`,
  and is not the body text colour; asserted in both brightnesses, since the
  packaged default is a hardcoded grey.
* `showPlaceholder`, over `EditorState(document: ...)` built in the test:
  * `an empty note shows the placeholder` — `Document.blank(withInitialText: true)`, true.
  * `a note with text does not` — false.
  * `a blank line inside a note with text does not` — two paragraphs, the
    second empty; false for both.

**Widget test, `frontend/test/notes/note_editor_line_pitch_test.dart`.**
Plain `testWidgets` over `MaterialApp(theme: AppTheme.light())` +
`AppFlowyEditor`, the pattern `markup_toolbar_test.dart` already uses — no
app services are involved, so the harness would only add teardown that has
nothing to tear down.

* `a newline and a wrap put the same distance between two lines` — pump a
  two-paragraph document and a one-paragraph document whose text wraps to
  two lines inside a fixed width; `tester.getRect(find.byKey(node.key))` on
  the blocks, and check the two-paragraph total height equals the wrapped
  block's height. This is the acceptance criterion measured directly rather
  than inferred from the configuration.

**Widget test, `frontend/test/notes/note_editor_screen_test.dart`**, with
`testWithHarness` and the file's existing `openEditor` helper.

* `a new note offers Note until something is typed, and never stores it` —
  open a note with an empty document, `find.text('Note')` is present without
  tapping into the body; enter a character, it is gone; and the session's
  `documentPlainTextPreview` never contains `Note`. The last assertion is
  the one that proves the placeholder is presentation only.

## Task checklist

1. Read `10-description.md` § Findings.
2. Add the height behaviour to `noteEditorStyle` and its doc comment.
3. Add `noteBlockComponentBuilders` and the empty-body predicate.
4. Wire it into `note_editor_screen.dart`.
5. Extend the VM style tests; add the pitch test; add the screen test.
6. `fvm dart format .`, `fvm flutter analyze`, `fvm flutter test`.
7. Update `frontend/doc/architecture/editor-screen.md`.
8. Write `50-result.md` with a commit proposal
   (`fix(editor): give the note body one line pitch and a placeholder`).

## Risks

* **The pitch test is a layout measurement** and can be brittle across
  fonts. Assert an equality between two measured heights, never a literal
  pixel count, so the test stays true whatever the test font is.
* **Headings grow.** `applyHeightTo*` is global, so an H1 line box goes from
  the font's natural height to `32 × 1.5`. Expected, not a regression, and
  called out here so a reviewer is not surprised. If it turns out to be
  unwanted, the fix is a per-heading `textStyleBuilder` with an explicit
  `height`, not a retreat from this change.
* **The desktop slash hint disappears.** `Type '/' for commands` is the
  packaged paragraph placeholder on desktop and web and is what a Linux or
  web user sees on a focused empty paragraph today. Replacing it is
  intended; slash commands still work, they are simply no longer advertised.
* **Zero padding shrinks the paragraph's block selection area** by 8px.
  Cosmetic, on the block-selection highlight only; check it looks right if
  the editor is exercised by hand.
