# Say on the sync screen which notes hold a too-large picture

# Abstract

`mobile/`'s sync screen says nothing of a note holding a picture the
server refused as too large, though `ADR-0032` names it as one of the
three places that refusal is said.

# Context

`ADR-0032` (revision 2026-09-14) keeps a too-large picture off the
health axis and says it on the picture, in its viewer and on the sync
screen. `F116` draws the first two from `F125`'s `Delivery`; `F115`
drew the sync screen (summary, then held and quarantined rows) before
any wire named these notes. `F125` (landed, `e9f2ba1`) adds
`Status.notes_with_pictures_too_large`, note ids, empty while there
are none; the words stay the shell's (`U012`).

The old client listed a card per note after its held records
(`frontend/lib/sync/presentation/sync_screen.dart:360-369`,
`_TooLargeCard` at `:450-489`). Its title was the record's kind and id
head, `Note · 1a2b3c4d` (`_titleFor`, `:434-442`), deliberately never
the note's title; the sentence was "1 picture is too large for this
server. Delete it from its note." with a plural
(`record_attention_text.dart:170-178`); and "Open note" opened the
note through a callback the root handed in (`frontend/lib/app.dart:
259-281`). It opened the note rather than deleting from the card: the
tile shows which picture, and its viewer asks before deleting.

Settled in preparation (`30-plan.md`, open to veto):

- **The title needs no read.** It is `recordTitleFor(RecordKind.note,
  id)`, the old client's and this screen's own held-row title.
- **The count is a wire answer the ids do not carry**, and a shell read
  of it would open a note session per id, which the editor may share.
  `F139` carries that shape, in the regeneration it runs alone: each
  entry carries its note id and the count of refused pictures, and a
  trashed note is left out, since the trash is read-only. `F135`
  depends on it.
- **"Open note" is a new registry edge `sync → editor`** through
  `note_editor_screen.dart`, as `list → editor` is: a route. A root
  callback (the old client's and `F121`'s shape) would need an
  `app → editor` edge as well, and `F121` took it only because the kit
  needs `auth`'s secret crossing.
- **`F116` comes first.** Before it the editor draws no picture, so the
  button would open a note with nothing in it to delete.

# Goal

The sync screen lists each note holding a refused picture, says how
many, and opens the note so the picture can be found and deleted.

# Acceptance Criteria

- One card per entry in `Status.notesWithPicturesTooLarge`, after the
  held and quarantined rows, titled `Note · <id head>` and saying the
  count in the old client's sentence; its "Open note" pushes the editor
  on that note.
- A status that no longer names the note drops its card while the
  screen is open. "No record is held, …" shows only when held,
  quarantined and too-large are all empty. Health, badge and summary do
  not move (`ADR-0032`).
- The four widget tests in `30-plan.md` are green and were each seen
  red; `mobile/` is formatted, analyzer-clean and green; `cairn arch
  check` is clean with the new edge.

# Evidence

- `ADR-0032` r2026-09-14; `F125` "Decided here" and plan V7
- `frontend/lib/sync/presentation/sync_screen.dart:360-369`, `:434-442`,
  `:450-489`; `record_attention_text.dart:170-178`;
  `frontend/lib/app.dart:259-281`
- `mobile/lib/sync/sync_screen.dart:64-86`: summary and set-aside rows
  only; `mobile/doc/slices/sync/meta.yml`: `core` is its one edge
- `core/crates/keepclone-core/src/account/notes.rs` `notes()`: trashed
  and archived notes included, so the id list can name a trashed note
