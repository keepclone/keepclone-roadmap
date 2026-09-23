# Mark the open notes a refused transfer pass moved

# Abstract

A transfer pass that errors after an upload or a `413` has committed
loses what it moved: no open note is marked, nothing is raised, and a
picture's delivery reads stale until the next pass that completes.

# Context

```yaml
keepclone-sync/src/transfer.rs:131-143   upload_owed, download_missing: `?`
keepclone-sync/src/transfer.rs:222-257   blobs::confirm commits per upload,
                                         a later `?` drops `moved` whole
keepclone-core/src/account/attachments.rs:184-188  engine.transfer_pass()?
                                         returns before mark_open_notes_naming
keepclone-core/src/application/sync.rs:254-266     Err -> Refused, and no
                                         views, notes or status raised
```

So a later upload answered with an unmapped status, or a download that
errors, leaves the stored rows `Delivered` or `TooLarge` while an open
editor and the cards still draw `Owed` (`F125`'s states). Only delivery
goes stale; no text, and a completed pass repairs it. `B089` (ready)
fixes the same shape for sync passes and keeps `transfer_pass`' marks
out of its scope. Found preparing `B089`.

Open: the engine hands the partial `TransferOutcome` out beside its
error, or the core marks from the blob rows. No message change either way.

# Goal

Open notes and cards show every delivery a refused transfer committed;
the refusal is still the reply.

# Acceptance Criteria

- One upload stored, a second answered `418` (or a `413`, then an
  error): `Refused`, and `NoteChanged { Remote }` for the open note
  naming the first picture, between the views and the status.
- A refused transfer that moved nothing raises no `NoteChanged`.
- No message or binding change; the `cd core` gates are clean.

# Evidence

`tests/application_sync.rs:639-704` pin the Ok path for both marks.
