# Execution prompt — B015

Give the note body one line pitch, and a `Note` placeholder when it is
empty. Frontend only; no backend, no ADR, no wire change.

Read `10-description.md` first — its **Findings** section names the exact
symbols and their file:line in `appflowy_editor` 6.2.0. Do not re-derive
them.

## What to do

All of it lands in
`frontend/lib/notes/presentation/note_editor/note_editor_style.dart`, which
is the file that already owns "AppFlowy's defaults that are wrong for a
note", plus one argument at the call site in `note_editor_screen.dart:195`.

1. **One pitch.** In `noteEditorStyle`, set
   `applyHeightToFirstAscent: true` and `applyHeightToLastDescent: true` on
   the `TextStyleConfiguration`. Leave `lineHeight` at the packaged `1.5`
   unless a measurement says otherwise.
2. **No block padding on an ordinary paragraph.** Add a second function in
   the same file — `noteBlockComponentBuilders(ThemeData theme)` — that
   returns `{...standardBlockComponentBuilderMap}` with exactly the
   `ParagraphBlockKeys.type` entry replaced by a
   `ParagraphBlockComponentBuilder` whose configuration sets
   `padding: (_) => EdgeInsets.zero`. Every other entry stays as the package
   shipped it. Pass the map to `AppFlowyEditor(blockComponentBuilders: ...)`.
3. **The placeholder.** On that same paragraph configuration set
   `placeholderText: (_) => 'Note'` and a `placeholderTextStyle` that
   returns `TextStyle(color: theme.colorScheme.onSurfaceVariant)` — a colour
   delta only, so weight and size stay the body's, which is the same
   relation the title's `hintText` has to its own style. Do not keep the
   packaged hardcoded `Colors.grey`.
4. **When it shows.** Give the builder a `showPlaceholder` callback that is
   true only when the whole body is empty: the document root has exactly one
   child, it is this node, and its delta is empty. Not focus-dependent, and
   never on a blank line inside a note that has text. The reason is in
   `10-description.md`; it is Keep's behaviour and it is settled.

## Constraints

* `noteEditorStyle` takes `ThemeData`, not a `BuildContext`, precisely so it
  can be asserted on without pumping a tree. The new function must keep that
  property.
* `applyHeightTo*` is read from `editorState.editorStyle` for **every** text
  block; there is no per-block override in this version. Headings, quotes
  and list items will get their full line box too. That is accepted. What
  must not change is their **block padding** — only the paragraph entry
  loses it.
* ~~Do not touch `EditorStyle.padding` (`vertical: 8`). That is the
  document's inset, not per-line spacing.~~ **Withdrawn during execution:
  it is not the document's inset.** `PageBlockComponent` applies it around
  every top-level block, so the vertical figure was 16px of the gap. See
  `30-plan.md` § Correction made during execution.
* Do not introduce a node type, an attribute, or a document rule. The
  placeholder must never reach a `Node`.
* 80-character lines. `fvm flutter analyze` clean, `fvm dart format .`, and
  `fvm flutter test` green before you call it done.

## Tests

Named in `30-plan.md`. Extend
`frontend/test/notes/note_editor_style_test.dart` (VM tests, `package:checks`)
and add one widget test file for the measurement; use `testWithHarness` for
anything that opens the editor screen.

## Documentation

Update `frontend/doc/architecture/editor-screen.md` with a short subsection
under "The note is one scrolling column" saying what the note's block
configuration overrides and why — the padding, the height behaviour, and the
placeholder rule. Keep it to a paragraph or two; the reasoning belongs there,
not in the task. Nothing in `doc/adr/` changes.
