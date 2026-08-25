# Flatten a rich paste to the markup a note has

# Abstract

A paste may carry formatting, never a block type

# Context

`F062` cuts what a note can hold back to paragraph and heading, with bold,
italic and underline on the text and list markers as characters in it.
After it, nothing a user can type makes anything else. This task was
written on the belief that pasting still can.

**It cannot, at `appflowy_editor` 6.2.0 — and the reason is a dependency's
implementation detail rather than anything this app decided.** Two findings,
2026-08-25, both read off the package source:

**1. The HTML clipboard is dead.** Every paste in the package reads through
one function, and it never returns HTML:

```dart
// appflowy_editor-6.2.0/lib/src/infra/clipboard.dart:36-46
static Future<AppFlowyClipboardData> getData() async {
  if (_mockData != null) return _mockData!;
  final data = await Clipboard.getData(Clipboard.kTextPlain);
  return AppFlowyClipboardData(text: data?.text, html: null);
}
```

`pasteCommand`, `pasteTextWithoutFormattingCommand` and `handlePaste` all
call it, so `pasteHtml`, `pasteHTML` and `htmlToDocument` are reachable
only from a test that calls `AppFlowyClipboard.mockSetData`. In the app,
`ctrl+V` always falls through to `pastePlainText`, which emits one
`paragraphNode` per line and nothing else. 6.2.0 is the latest release —
`dart pub outdated` does not list the package.

**2. The context-menu route is not wired in this app.**
`_showContextMenu` returns immediately when `contextMenuBuilder` is null
(`desktop_selection_service.dart:495`), and `MobileFloatingToolbar` is
opt-in. `note_editor_screen.dart` passes neither, so there is no desktop
right-click menu and no mobile floating toolbar. That route is also the
worse of the two: its plain-text path runs `markdownToDocument`, which
makes quotes, lists and code blocks out of markdown-looking text.

So `F062`'s "only paragraph and heading" is already true in practice. What
is missing is that **nothing in this app enforces it or watches the
detail it rests on**. The hole reopens on a package upgrade — the decoder,
`pasteHtml` and AppFlowy's own tests for it are all still shipped, and
their own app pastes rich content — and it stays open for documents that
predate `F062` or arrive by sync from an older client, which is what the
error builder covers.

**The formatting is the half worth keeping**, whenever this is built.
Google Keep does not paste a bulleted list as a bulleted list, and it does
not throw the bold away either. So the answer is not "paste plain text",
which is the shape weighed during `F062`'s preparation and rejected for
exactly that reason. It is a mapping: everything the note cannot hold is
flattened to a line, and what it can hold comes with it.

# Goal

A paste lands as the markup a note has and nothing else — paragraphs and
H1/H2 lines carrying bold, italic and underline — enforced by this app
rather than by what a dependency happens not to deliver.

# Acceptance Criteria

- **No paste produces a block type other than paragraph and heading.** A
  pasted list, quote, table or image leaves the note holding only lines.
- **H1 and H2 come through as H1 and H2**; `<h3>`-`<h6>` land as body,
  because the toolbar offers no H3 and `F062` removed the shortcut for it.
- **Bold, italic and underline survive**, per run, so a paste of
  `one **two** three` reads with `two` still bold.
- **What no button makes, a paste does not make either**: strikethrough,
  `<code>` and the colour/highlight span are dropped rather than carried,
  on `F062`'s rule that markup a user cannot remove must not exist.
- **A list item becomes a line and keeps its formatting.** So does a
  blockquote, and so does a table cell if one survives at all — see the
  open questions.
- **A pasted plain-text URL or phone number still gets its `href`.**
  `F062` guarantees it and this task must not take it away.
- **The guarantee is testable today, through the mocked clipboard.**
  `AppFlowyClipboard.mockSetData` is `@visibleForTesting` and is the door
  AppFlowy's own tests use to reach the HTML branch; a test that drives it
  is what makes this a decision rather than an accident.
- **Nothing about this reaches the wire.** A note is still a snapshot the
  server never parses (`ADR-0001`, `ADR-0011`).

# Evidence

- `appflowy_editor-6.2.0/lib/src/infra/clipboard.dart:36-46` — `getData`
  reads `kTextPlain` and hardcodes `html: null`; `mockSetData` is the only
  way html is ever non-null
- `.../shortcuts/command/paste_command.dart:50-74` — `_pasteCommandHandler`
  tries html first and falls through to `pastePlainText`, which emits
  `paragraphNode` per line (`:110-177`)
- `.../internal_key_event_handlers/copy_paste_handler.dart:98-120, 297-309`
  — `pasteHTML` and `handlePaste`; `handlePastePlainText` reaches
  `markdownToDocument` on more than one line (`:44-96`)
- `.../service/selection/desktop_selection_service.dart:492-498` — no
  context menu at all when `contextMenuBuilder` is null
- `frontend/lib/notes/presentation/note_editor/note_editor_screen.dart:311`
  — the editor is built with neither `contextMenuBuilder` nor a mobile
  floating toolbar
- `.../plugins/html/html_document_decoder.dart:105-145, 275-320` — the tags
  it maps, and the block types and delta attributes it produces, for when
  the branch becomes live again
- `.../service/block_component_service.dart:130-160` — a node with no
  builder falls through to the error builder, and to a blank 30px box
  without one
- `F062`'s `10-description.md`, *Affected elsewhere* — where this hole was
  found and deliberately left
- User instruction, 2026-08-25: flatten everything to plain text, but carry
  italic, bold, underline and H1/H2/body across; lists flatten too and keep
  their text formatting
- Maintainer decision, 2026-08-25: record the findings and move to `v5`

# Open questions

1. **Does a flattened list item carry a marker?** After `F062` a marker is
   text, so `<li>milk</li>` could land as `• milk` — reusing
   `domain/list_marker.dart`, which would make a pasted list
   indistinguishable from a typed one — or as `milk`. What Keep does with a
   pasted list has not been observed.
2. **What becomes of a table and an image?** The cheapest answer names no
   block type at all: walk the decoded tree depth-first, every node
   carrying a delta becomes a line, every node without one contributes only
   its children — so a table cell is a line and an image and a divider
   vanish. The alternatives are a row per line with a separator, or
   dropping a table whole. Neither has been observed against Keep.
3. **Does a pasted `<a href>` keep its href?** `F062` guarantees that a URL
   arriving as plain text linkifies, and `editor.md` says links are the
   exception and survive — which argues for keeping it. Against: a link
   whose text is not its URL is markup no button removes, and Keep has no
   anchors, only linkified URLs. A third answer keeps the href only where
   the anchor's text is its own href, which makes the two doors agree
   exactly.
4. **What does pasting into the middle of a line do?** Inheriting
   AppFlowy's placement unchanged is the proposed answer —
   `pasteSingleLineNode` merges a single node's delta at the offset, so a
   pasted H1 landing inside a sentence becomes text in that sentence, and
   `pasteMultiLineNodes` splits. This task would then change *what* is
   pasted and not *where*. Not put to the maintainer.
5. **Whether a `<del>` or a `<code>` run keeps its words.** Proposed: the
   attribute is dropped and the words are kept, on the same reasoning that
   put the error builder in — losing a line is the one outcome worse than
   wrong markup. Not put to the maintainer.

# Why this is in v5

Nothing a user can do today reaches the defect, so it blocks nobody using
this app for their own notes. What it buys is that the guarantee is
enforced and watched rather than resting on a dependency's implementation
detail. Preparing it means answering the five questions above against
Keep, and that is worth doing when the work is next in view rather than
now.

**The trigger to bring it forward is a package upgrade.** If
`AppFlowyClipboard.getData` ever returns a non-null `html`, every question
here becomes live at once and the error builder is the only thing between
a paste and a note full of block types nothing else in the app creates.

# Affected elsewhere

- **`F062` leaves this hole knowingly**, and its error builder is what
  makes it survivable rather than a way to lose a line. Its "only paragraph
  and heading" turns out to be true already, for a reason `F062` did not
  know.
- **`frontend/doc/architecture/editor.md` overstates the hole.** Its "A
  rich paste can still make a block nothing else can" is true of
  `htmlToDocument` and false of this app, because the clipboard never hands
  the decoder anything. Whoever executes this corrects that paragraph; so
  does anyone who touches the page sooner.
- **`F017` and `U004`** map Keep's own list items on import. Question 1 is
  the same decision at a different door and the two answers should not
  diverge.
- **`F057`** asks what a card draws per block type; a paste that can no
  longer make one removes the last way such a node could appear.
- **`F063`** answers a tap on a link. Question 3 is adjacent to it.
- **`F045`** backs a note up and restores it: a note that can hold only
  paragraph and heading is a smaller thing to round-trip, and this task is
  what makes that true of a pasted note too.
