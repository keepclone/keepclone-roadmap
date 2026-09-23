# Let a refused picture be tried again

# Abstract

`retry_refused_attachments` exists on the account facade and no
`Command` reaches it, so a 413 is permanent from every shell: nothing a
person does ever offers the picture again — not even after the server's
per-picture limit has been raised.

# Context

```yaml
core/crates/keepclone-core/src/account/attachments.rs:247-249
  pub fn retry_refused_attachments(&mut self) -> Result<(), AccountError>
  { Ok(self.engine.retry_refused_blobs()?) }
```

Searching the core, the bindings and `mobile/lib/core/` for that name
finds the definition and two crate tests (`keepclone-core/tests/
attachments.rs`, `keepclone-sync/tests/attachments.rs`) — no `Command`
variant, no dispatch arm, no shell caller. The mark it clears is what
keeps the blob out of the owed query (`keepclone-sync/src/blobs.rs`,
`pending`), so a picture refused once is left out of every pass
afterwards.

**A 413 is the server's per-picture limit, not the account's quota.**
Room is a 507 (`account_full`, ADR-0035), which ends on its own once a
storage read shows it. What changes a 413's answer is an administrator
raising the limit — which the device cannot see — so the retry is a
person's to ask for, once per ask, never a loop.

`F077` is what says the picture was too large; `F125` put the mark on
every surface (`Delivery::TooLarge`, `Status.notes_with_pictures_too_large`);
this is what undoes it.

## The old client shipped it (2026-09-23)

The Dart shell retried on the person's tap. "Sync now" set
`retryTooLargeOnce` and every picture the server had refused went up
once more on that pass — one refusal per tap, and whatever was refused
again waited as before
(`frontend/lib/sync/domain/sync_scheduler.dart:130-160`,
`attachment_transfers.dart:180`). That is the default this task takes,
which is why it sits in `v2` beside the other things the old client had.
Clearing the mark is not enough on this core: the command must reproject
and raise the changed-notes event, so the `TooLarge` mark `F125` puts on
the tile, the viewer and the sync screen redraws as `Owed` without a
reopen.

# Goal

A picture the server refused can be offered again, from the app.

# Acceptance Criteria

- `Command::RetryRefusedAttachments` reaches the facade's retry,
  dispatched like the rest and answered `Done`.
- A person triggers it: the mobile shell's *Sync now* sends it before the
  pass, as the old client did; the core never retries on its own
  (reasoning in the plan, open to veto).
- A retry that cleared a mark raises `ViewChanged` for each open view
  whose card moved and `NoteChanged { Remote }` for an open note naming a
  cleared picture, before it answers; the status then lists no note, and
  the next transfer pass is due at once.
- A retry that cleared nothing raises nothing and moves no schedule.
- A core test refuses a picture with a 413, raises the fake server's
  limit, retries, and the next transfer pass stores it; a second test
  keeps the limit, and the picture reads `TooLarge` again with its note
  back on the status.
- The core gate, the regeneration's collision check and the mobile gate
  are clean (`30-plan.md`).

# Evidence

- `F116`'s preparation — no `Command` calls `retry_refused_attachments`
- `core/crates/keepclone-core/src/account/attachments.rs:247-249`
- `core/crates/keepclone-sync/src/transfer.rs:200-206`,
  `blobs.rs:232-251` — the mark, the clear and the filter it feeds
- `ADR-0035`, `doc/architecture/wire-contract.md` — 507 is room, 413 is
  the bytes; "not sent again until the user asks for a sync"
- `F077`, `U012` — what is said about the refusal
- `frontend/lib/sync/domain/sync_scheduler.dart:130-160` — the old
  client's retry on "Sync now"
- `F125` — the delivery state and the events a retry has to raise
