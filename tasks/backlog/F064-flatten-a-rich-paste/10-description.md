# Flatten a rich paste to the markup a note has

# Abstract

A paste may carry formatting, never a block type

# Context

`F062` cuts what a note can hold back to paragraph and heading, with bold,
italic and underline on the text and list markers as characters in it.
After it, **nothing a user can type makes anything else. Pasting still
can.**

Two routes reach the clipboard, both landing in `htmlToDocument`, and
`F062` narrows neither:

| route | where |
|---|---|
| `ctrl+V` | `pasteCommand` → `pasteHtml` (`paste_command.dart:86-105`) |
| the context menu's *Paste* - a desktop right-click, and the mobile floating toolbar | `handlePaste` → `pasteHTML` (`copy_paste_handler.dart:98-120`) |

`html_document_decoder.dart` turns `<ul>` into `bulleted_list` nodes,
`<ol>` into `numbered_list`, `<blockquote>` into `quote`, `<table>` into
`table` and `table_cell`, `<img>` into `image`, and `<h1>`-`<h6>` into
headings at all six levels. On the text it keeps bold, italic, underline,
`<del>`, `<code>`, `<a href>` and the `<span>`/`<mark>` colour.

After `F062` none of those block types has a builder. The error builder
that task adds keeps the words on screen - an unknown node renders as an
ordinary line - so nothing is lost, and that is the whole of what it does.
The note is still carrying types nothing else in the app creates, no other
code path expects, and the card, the preview, the checklist and a future
backup all have to go on tolerating.

**The formatting is the half worth keeping.** Google Keep does not paste a
bulleted list as a bulleted list, and it does not throw the bold away
either. So the answer is not "paste plain text", which is the shape that
was weighed during `F062`'s preparation and rejected for exactly that
reason. It is a mapping: everything the note cannot hold is flattened to a
line, and what it can hold comes with it.

# Goal

A paste lands as the markup a note has and nothing else - paragraphs and
H1/H2 lines carrying bold, italic and underline - whichever route it came
in by.

# Acceptance Criteria

- **No paste produces a block type other than paragraph and heading**, by
  either route. A pasted list, quote, table or image leaves the note
  holding only lines.
- **H1 and H2 come through as H1 and H2**; `<h3>`-`<h6>` land as body,
  because the toolbar offers no H3 and `F062` removed the shortcut for it.
- **Bold, italic and underline survive**, per run, so a paste of
  `one **two** three` reads with `two` still bold.
- **What no button makes, a paste does not make either**: strikethrough,
  `<code>` and the colour/highlight span are dropped rather than carried,
  on `F062`'s rule that markup a user cannot remove must not exist.
- **A list item becomes a line and keeps its formatting.** So does a
  blockquote, and so does a table cell if one survives at all - see the
  open questions.
- **A pasted plain-text URL or phone number still gets its `href`.**
  `F062` guarantees it and this task must not take it away.
- **Both routes are covered by their own test.** Narrowing `pasteCommand`
  alone leaves the context menu - and therefore the phone - unnarrowed,
  which is the defect most likely to ship here.
- **Nothing about this reaches the wire.** A note is still a snapshot the
  server never parses (`ADR-0001`, `ADR-0011`).

# Evidence

- `appflowy_editor-6.2.0/.../paste_command.dart:86-105` - `pasteHtml`,
  the `ctrl+V` route
- `appflowy_editor-6.2.0/.../copy_paste_handler.dart:98-120` - `pasteHTML`,
  the context-menu route, independent of the command list an app configures
- `appflowy_editor-6.2.0/.../html_document_decoder.dart:111-141, 282-310` -
  the tags it maps, and the six block types and seven delta attributes it
  produces
- `appflowy_editor-6.2.0/.../block_component_service.dart:130-160` - a node
  with no builder falls through to the error builder, and to a blank 30px
  box without one
- `F062`'s `10-description.md`, *Affected elsewhere* - where this hole was
  found and deliberately left
- User instruction, 2026-08-25: flatten everything to plain text, but carry
  italic, bold, underline and H1/H2/body across; lists flatten too and keep
  their text formatting

# Open questions

1. **Does a flattened list item carry a marker?** After `F062` a marker is
   text, so `<li>milk</li>` could land as `• milk` or as `milk`. "Lists are
   also flattened" is satisfied either way, and what Keep does with a
   pasted list has not been observed.
2. **What becomes of a table and an image?** A table's cells could join as
   lines, one per row or one per cell, or the table could be dropped
   whole; an image has no text to flatten to at all. Neither is in the
   note's model, and neither has been observed against Keep.
3. **Does a pasted `<a href>` keep its href?** `F062` guarantees that a URL
   arriving as plain text linkifies, and says nothing about an anchor
   inside pasted HTML. The two answers should agree.
4. **What does pasting into the middle of a line do?** Both routes have a
   single-node path that merges into the line and a multi-node path that
   splits it, and a pasted H1 landing inside a sentence has no obvious
   answer.
5. **Whether a `<del>` or a `<code>` run keeps its words.** Dropping the
   attribute is not the same as dropping the text, and the criterion above
   deliberately says "dropped rather than carried" about the attribute.

# Affected elsewhere

- **`F062` leaves this hole knowingly**, and its error builder is what
  makes it survivable rather than a way to lose a line. This task is what
  closes it, and `F062`'s "only paragraph and heading" is only fully true
  once it lands.
- **`F017` and `U004`** map Keep's own list items on import. Question 1 is
  the same decision at a different door and the two answers should not
  diverge.
- **`F057`** asks what a card draws per block type; a paste that can no
  longer make one removes the last way such a node could appear.
- **`F063`** answers a tap on a link. Question 3 is adjacent to it.
- **`F045`** backs a note up and restores it: a note that can hold only
  paragraph and heading is a smaller thing to round-trip, and this task is
  what makes that true of a pasted note too.
