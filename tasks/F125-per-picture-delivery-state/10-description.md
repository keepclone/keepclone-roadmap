# Say which of a note's pictures the account holds

# Abstract

`CardAttachment` carries the hash, the type and the size and nothing
about delivery, and the `too_large` mark a 413 writes never leaves the
sync crate — so no tile can say "not uploaded yet" or "too large", and
a transfer pass that lands the bytes says nothing about which picture
arrived.

# Context

```yaml
core/crates/keepclone-core/src/application/messages.rs:910-917
  CardAttachment { hash, mime, is_image, width, height }
core/crates/keepclone-core/src/application/messages.rs:1008
  Status.attachments_not_on_device - one account-wide count
core/crates/keepclone-core/src/application/cards.rs:39,
core/crates/keepclone-core/src/application/editor.rs:703
  the two attachment_of conversions: pure over the document, and read
  no blob row
core/crates/keepclone-sync/src/blobs.rs:77,222-246
  the too_large column, its mark, and the owed query that filters it
  out: WHERE state = ?1 AND too_large = 0
core/crates/keepclone-sync/src/transfer.rs:58-64,235-275
  TransferOutcome counts what it moved and names nothing; a 413 marks
  the blob too large
core/crates/keepclone-core/src/application/sync.rs:238-262
  transfer: reproject(Origin::Remote) and restate(), nothing else
core/crates/keepclone-core/src/application.rs:263-310
  reproject raises ViewChanged; changed_notes, which raises
  NoteChanged, is not called from the transfer path
```

The core knows, per blob, whether the account holds it and whether the
server refused it. Both facts stop at the sync crate. A shell drawing a
note's pictures has one account-wide number and cannot say which tile
it is about. The state a person needs ("this one is still going up,
that one never will") is out of reach unless the shell re-derives what
the core already computed.

Keep marks nothing on a picture that has not synced yet: it shows the
picture at once and syncs it silently. The old client (`F077`) marked
the individual tile, and `ADR-0032`'s 2026-09-14 revision records where
a refused picture is said. This task is what makes saying it possible.
It also covers the ordinary case: a picture that has simply not
travelled yet.

## The arrival event is this task's other half (2026-09-22)

The state is only half an answer: a tile that draws "not here yet" has
to learn when that stops being true. `T049` is deprecated into this
task and its acceptance criteria are carried below. `F116` draws the
mark from this wire and drops the poll. `T048`, the missing `Command`
in front of `retry_refused_attachments`, stays a task of its own: it is
an action, not an answer.

## Decided here (2026-09-23): what a refused picture looks like (`U012`)

`ADR-0032` has already answered `U012`'s question. Its 2026-09-14
revision says that a picture too large "stays off this axis altogether …
its note synced, so it is said on the picture, in its viewer and on the
sync screen". Health, severity and the badge do not move. The old
client did exactly that:

```yaml
tile:        a red "!" badge, labelled "Too large to upload"
viewer:      "Too large for this server. Delete it from the note."
sync screen: one card per note - "1 picture is too large for this
             server. Delete it from its note." - with "Open note"
not uploaded yet: a cloud-upload badge, "Not uploaded yet"
```

That leaves one question open, which is how the sync screen learns
which notes to list. Decided: the status names them the way it already
names `notes_waiting_for_room`, as a list of note ids that is empty
while there are none. The words stay the shell's. The core supplies a
typed state and the ids, and no sentence, in line with
`application-api.md`'s rule that wording such as "Untitled note"
belongs to the shell. Drawing the sync-screen card is a mobile
follow-up and not part of this task.

# Goal

A shell can draw, per picture, whether this device still owes the
account its bytes and whether the account refused them. It is told
which pictures arrived, rather than watching a count.

# Acceptance Criteria

- Each attachment in a `Card` and in a `Note` carries its delivery:
  `Delivered` (this device owes the account nothing for it), `Owed`
  (sealed here, not yet stored, not refused) or `TooLarge` (refused
  with a 413).
- The state is read from the blob table on every answer, so a mark
  that is cleared (`Account::retry_refused_attachments`) reads `Owed`
  on the next answer, with no reopen and no restart.
- A transfer pass that changes a picture's delivery (an upload stored,
  or a 413) raises `ViewChanged` for the card and, when an editor has
  that note open, `NoteChanged { Remote }`.
- A transfer pass that downloads bytes raises one
  `CoreEvent::AttachmentsArrived { hashes }` that names exactly the
  hashes it landed. A pass that downloads nothing raises no such event.
- `Status` names the notes holding a picture refused as too large, and
  that list is empty when there are none. Health, severity, loudness
  and the badge do not move for it (`ADR-0032`).
- `Transfer`'s counts and `Status.attachments_not_on_device` still
  move as before.
- No shell wording is added to the core. The regenerated binding
  compiles, and `mobile/` stays analyzer-clean and green.
- `cd core && cargo test` is clean.

# Evidence

- `F116`'s preparation: no per-picture delivery state on the wire
- `core/crates/keepclone-sync/src/blobs.rs:77`, `:222-246`;
  `transfer.rs:235-275`
- `ADR-0032`, revision 2026-09-14: a too-large picture is said on the
  picture, in its viewer and on the sync screen, and stays off the axis
- `frontend/lib/notes/presentation/attachments/upload_badge.dart`,
  `frontend/lib/sync/presentation/sync_screen.dart:450-489`,
  `record_attention_text.dart:175-178`: what the old client said
- `U012`, answered here from `ADR-0032`; `F077`, the old client's
  behaviour
- `T049`, deprecated into this task on 2026-09-22
- `ADR-0038`: rule state is the core's
