# Mark the open notes a refused transfer pass moved

# Abstract

A transfer pass that errors after an upload or a `413` has committed
loses what it moved: no open note is marked, nothing is raised, and a
picture's delivery reads stale until the next pass that completes.

# Context

```yaml
keepclone-sync/src/transfer.rs:131-143   upload_owed, download_missing: `?`
keepclone-sync/src/transfer.rs:245-286   blobs::confirm and mark_too_large
                                         commit per upload; a later `?`
                                         drops `Moved` whole
keepclone-core/src/account/attachments.rs:184-188  engine.transfer_pass()?
                                         returns before mark_open_notes_naming
keepclone-core/src/application/sync.rs:254-266     Err -> Refused, and no
                                         views, notes or status raised
```

Which endings are an `Err` (at `eade356`): unreachable, 5xx, 429, 401
and 426 end the pass as `Ok` with `ended` set, and an unclassified
status on a blob call is `BlobExchange::Refused`, a no-op the pass goes
on past. What is left:

```yaml
wire:  an upload answered 507, then the storage read record_account_full
       makes answered with a status exchange() does not classify
       (UnexpectedStatus); the account's full state is committed too
local: any SQLite fault after a commit, in either phase; the only way
       a download is followed by an Err
```

So the stored rows read `Delivered` or `TooLarge`, and the status may
read the account full, while an open editor and the cards still draw
`Owed` (`F125`'s states). Only delivery and the status go stale; no
text, and a completed pass repairs it. `B089` fixed the same shape for
record passes (refresh whatever applied, then report the failure).
Found preparing `B089`.

# Goal

Open notes, cards and the status show every delivery a refused transfer
committed, and the pictures it landed are announced; the refusal is
still the reply.

# Acceptance Criteria

- Two open notes; the first one's picture stored, the second's upload
  answered 507 and the storage read after it answered unclassified:
  `Refused`, `NoteChanged { Remote }` for the first note only, between
  the views and the status; its editor reads `Delivered`.
- The same with the first picture refused by a `413`: the first note is
  announced and reads `TooLarge`.
- A refused transfer that moved nothing raises no `ViewChanged`,
  `NoteChanged` or `AttachmentsArrived`, and no refused transfer
  re-announces what the pass before it moved.
- A refused transfer raises `AttachmentsArrived` for exactly what it
  landed. No `Err` follows a download over the wire, so this holds by
  construction (one record, read by both arms), not by a test.
- A refused transfer enters no activity.
- No message or binding change; the `cd core` gates are clean.

# Evidence

`tests/application_sync.rs:639-704` pin the Ok path for both marks.
The `Err` endings above were read from `transfer.rs:110-143`,
`http.rs:81-134` (`exchange`, `blob_exchange`) and `push.rs:203`
(`read_storage`).
