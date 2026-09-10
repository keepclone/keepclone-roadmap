# Carry a note's attachments on its record, and draw them

# Abstract

A note has nowhere to say what it holds, and nothing to draw it with

# Context

`F069` can seal, keep and deliver a blob; nothing connects one to a note.
This adds the reference to the note record and draws it in the two places a
note is seen - the editor and the card.

**The reference is a list on the note payload**, beside `title` and
`document`:

```yaml
note payload:
  title:       "..."
  document:    "AppFlowy Document.toJson()"
  attachments: "[{ hash, mime, width, height, ... }, ...]"
  colour, labels, pinned, ...
```

The maintainer chose this over inline AppFlowy image nodes on 2026-09-10,
for three reasons worth keeping:

- **It is how Keep renders.** Attachments are a grid above the title, never
  interleaved with body text. Inline nodes would be more expressive than
  the thing this app is measured against.
- **AppFlowy stays untouched.** No custom node builder, and `holdsContent`
  and `NotePreview` go on meaning what they mean today.
- **`F071` depends on it.** "Which hashes does this note reference" is one
  field read rather than a document walk, on every note in the account.

A consequence to hold on to: **an empty note with an attachment is not
empty**. `holdsContent` today asks for a title or body text, and `F006`
discards a new note that has neither. A note whose only content is a
photograph must survive that.

Split out of `F015` on 2026-09-10; that task holds the full session record.

# Goal

Let a note say which blobs it holds, and show them - in the editor above
the title, and on the card above the preview - so that the work `F069`
does becomes something a user can see.

# Acceptance Criteria

- A note record carries its attachment references, and they survive a
  round trip through the wire and back into another device's copy.
- The editor draws a note's attachments above the title; the card draws
  them above its preview.
- A note whose only content is an attachment is not treated as empty:
  it is announced to the account, and closing its editor does not discard
  it.
- An attachment whose bytes the device does not yet hold draws as a
  placeholder that resolves when the download completes, rather than as an
  error or a gap.
- Removing an attachment from a note removes the reference and leaves the
  blob alone - reclaiming it is `F071`'s.
- A record written by a build that does not know this field is still read,
  per whatever ADR-0026 rung the open question below settles on.
- The masonry list still computes a card's height before building it
  (ADR-0031), with attachments included.
- `doc/architecture/records.md` describes the field, and
  `frontend/doc/architecture.md` describes what draws it.

# Open Questions

- **Whether this is a payload format generation.** ADR-0026 has readers
  degrade deliberately across four rungs. A note gaining an optional field
  may be additive - an older reader ignores it and loses only the images -
  or it may be a generation, because an older reader that round-trips a
  note would silently drop attachments a newer device attached. The second
  reading looks right and it is not settled.

# Evidence

- `doc/adr/0026-payload-format-versioning.md` - the reader ladder
- `doc/adr/0011-one-snapshot-per-note.md` - why the note is one payload
- `doc/adr/0031-the-notes-list-computes-its-own-layout.md` - the card
  height contract attachments have to fit
- `frontend/lib/notes/domain/note_content.dart` - `holdsContent`, which
  this changes
- `frontend/lib/notes/domain/note_preview.dart` and
  `frontend/lib/notes/data/documents_table.dart` - the derived preview a
  card draws from
- `F015` - the preparation session this was split out of
