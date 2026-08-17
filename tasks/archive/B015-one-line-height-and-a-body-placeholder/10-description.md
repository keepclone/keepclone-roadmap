# One line height in the note body, and a placeholder when it is empty

# Abstract

A newline in the body opens a gap wider than a line, and an empty body says
nothing

# Context

Two things about the body's text, both in what the editor is styled with.

**The spacing.** Typing multi-line text into the body leaves far more room
between lines separated by a newline than between lines that wrapped. Every
newline starts a new paragraph node in AppFlowy, and a paragraph carries
block padding on top of the text's own line height, so the document reads as
double-spaced wherever the user pressed return. A note is not a document:
Keep renders every line at the same pitch, and so should this.

`noteEditorStyle` (`note_editor_style.dart:22-33`) already overrides
AppFlowy's desktop defaults for exactly this class of reason — the file
names padding and text colour as two defaults that are wrong for a note —
so it is where the third belongs.

**The placeholder.** The title field shows `Title` when it is empty
(`note_editor_screen.dart:433`). The body shows nothing at all, so a new
note is a screen with one hint on it and an expanse of blank underneath. It
should show `Note`, which is what Keep does.

**The placeholder belongs to the body, not to a line** — confirmed by the
user on 2026-08-15. Keep's body is one
text field and `Note` is that field's hint: it is on screen whenever the
body is empty, focused or not, and it never appears on a blank line inside
a note that has text. This editor is a block editor, so the same rule has
to be stated deliberately — the placeholder shows on the note's single
empty paragraph when the whole body is empty, and on nothing else. Showing
it on every empty paragraph would put `Note` in the middle of a note the
user is writing, which Keep never does and which reads as content.

That rule also settles a side effect worth knowing: `appflowy_editor`'s
packaged paragraph placeholder is `Type '/' for commands` on desktop and
web, shown on whichever empty paragraph has the caret. This app runs
`EditorStyle.desktop()`, so that hint is what a Linux or web user sees
today. Replacing it removes it.

# Goal

Every line in the body sits at the same pitch, whatever produced it, and an
empty body shows the placeholder `Note`.

# Acceptance Criteria

- The vertical distance between two lines separated by a newline equals the
  distance between two lines produced by wrapping.
- That holds for the whole body, including the first and last line — no
  extra space at the top or bottom of the document.
- An empty body shows `Note` as a placeholder, styled as a hint rather than
  as content, and it disappears on the first character.
- It shows whenever the body is empty, whether or not the body has the
  caret, and never on a blank line inside a note that has text.
- The placeholder is not part of the note: it never reaches the document,
  the preview on a card, or a snapshot.
- Whatever the title placeholder and the body placeholder are, they are
  consistent with each other in weight and colour.
- Headings, lists and quotes keep whatever spacing their block type needs —
  this is about the ordinary paragraph, not about flattening every block.
- The style is checked directly, the way `noteEditorStyle` is meant to be:
  it takes `ThemeData` rather than a `BuildContext` so it can be asserted on
  without pumping a tree (`note_editor_style.dart:20-21`).

# Evidence

- User report, 2026-08-15: "writing multi line text in the body has very
  high line-spacing on \n. All line-spacing should always be the same" and
  "the body should have a placeholder 'Note' in case it is empty"
- `frontend/lib/notes/presentation/note_editor/note_editor_style.dart:22-33`
  — the two defaults already overridden, and the `TextStyleConfiguration`
  the line height would join
- `frontend/lib/notes/presentation/note_editor/note_editor_screen.dart:427-436`
  — the title's `hintText`, which the body has no equivalent of

# Findings

Read out of `appflowy_editor` 6.2.0 (the pinned version, `pubspec.lock`).

**The gap is block padding, and it is not the theme.** Every text block is
wrapped in a `Container(padding: configuration.padding(node))`
(`paragraph_block_component.dart:189-194`), and the packaged default is
`EdgeInsets.symmetric(vertical: 4.0)`
(`block_component_configuration.dart:93-95`). Two paragraphs therefore sit
8px apart on top of their text, while two wrapped lines sit at the text's
own pitch.

The theme contributes nothing: `AppFlowyRichText.getTextSpan` rewrites the
height of every span as `textStyleConfiguration.text.copyWith(height:
textStyleConfiguration.lineHeight)` (`appflowy_rich_text.dart:551-559`), so
`bodyLarge`'s own `height` is discarded. `TextStyleConfiguration.lineHeight`
defaults to `1.5`, which happens to equal Material 3's `bodyLarge` height,
which is why the wrapped pitch already looks right.

**Removing the padding alone would overshoot.**
`TextStyleConfiguration.applyHeightToFirstAscent` and
`applyHeightToLastDescent` both default to `false`
(`text_style_configuration.dart:26-28`), and both are fed into every block's
`TextHeightBehavior`. A one-line paragraph is therefore laid out at the
font's natural ascent+descent rather than at `fontSize × lineHeight`: with
zero padding, a newline would become *tighter* than a wrap. Setting both to
`true` makes every line box exactly `fontSize × lineHeight`, independent of
font metrics, which is what makes the two pitches equal rather than merely
close.

So the concrete symbols are: `BlockComponentConfiguration.padding` on the
paragraph builder, and `TextStyleConfiguration.applyHeightToFirstAscent` /
`applyHeightToLastDescent` on `noteEditorStyle`'s
`textStyleConfiguration`. The two are not interchangeable and both are
needed.

**The placeholder is a first-class API.**
`BlockComponentConfiguration.placeholderText` and `placeholderTextStyle`
supply the text and its style; `ParagraphBlockComponentBuilder` takes a
`showPlaceholder` callback (`bool Function(EditorState, Node)`) that decides
when it is on. Its default — placeholder only on the node holding a
collapsed selection — is not what is wanted here, so the callback has to be
given.

It is presentation only. The placeholder is a separate `RichText` behind the
document's text in a `Stack` (`appflowy_rich_text.dart:141-147`), built from
`widget.placeholderText` and blanked outright when the node's delta is
non-empty (`appflowy_rich_text.dart:383-409`). Nothing writes it into a
`Node`, so it cannot reach `Document.toJson()`, the stored `content_json`,
a snapshot, or `documentPlainTextPreview`, which reads deltas only.

**The packaged default placeholder style is `Colors.grey`, hardcoded**
(`block_component_configuration.dart:114-118`) — the same class of defect
`note_editor_style.dart` already documents for the text colour.
