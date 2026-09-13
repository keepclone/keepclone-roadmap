# Say that the account is full, and which attachment is too large

# Abstract

A full account pauses what adds and says how to free space; a refused
attachment says so on its tile

# Context

`F035` built the ceiling (ADR-0035), so the server now refuses:

```text
POST /sync/push          200; the refused record in `rejected` with reason
                         account_full, every record that fits stored
PUT  /attachment/blobs/… 507 {"error": "account_full"}, or 413
                         blob_too_large past the per-blob cap
GET  /account/storage    total_bytes, and limit_bytes / limit_until when a
                         limit applies
```

Today's client answers both refusals wrongly:
- It holds a record refused as `account_full` as permanently rejected,
  with "report" as the remedy.
- It reads a 507 as the server failing, so the note waits silently under a
  hold that is never reported.
- It retries `blob_too_large` forever.

`F081` must not set a limit before this lands.

The task was re-shaped by the 2026-09-13 design session
(`doc/design-notes/2026-09-13-attachments-simplified.md`). Its first
preparation produced forks about hold reasons and the gate, and the
maintainer read them as a sign of accidental complexity. They were right:
the complexity came from a note waiting for its attachments. After
`F084` (explicit deletes) and `F085` (a note never waits for its bytes),
what is left here is small and is decided:

```yaml
full_account:
  what: >-
    One state of the account, not of each row. While it stands, nothing that
    adds bytes is sent: no push, no upload. Everything that frees space still
    works, and the server never refuses it: deleting a picture, deleting a
    note forever, emptying the trash, deleting history. A rate limit (429) is
    unchanged: pause, resume, blame nothing.
  seen_on: >-
    the sync icon and the sync screen, as an error naming the remedy ("free
    space: delete notes or pictures you no longer need, and empty the
    trash"); a quiet "not synced" mark on a note that has an edit waiting;
    "waiting, account full" on an attachment that has not gone up. No note
    shouts.
  room_again: >-
    read from GET /account/storage, which the storage bar reads anyway.
    When there is room again, what waited is sent without the user asking.
storage_bar: >-
  the sync screen shows used of limit (just used, when nothing bounds the
  account), and full as an error
too_large: >-
  on the attachment's tile, as an error with Remove (which asks first,
  F084). Never retried, and the note it is on syncs regardless (F085).
remedies: >-
  the sync status gains "free space" and "remove the attachment"; neither
  is "report"
adr: >-
  ADR-0028 §3 already says this - "quota" is gone from its temporary list,
  and a full account is a state rather than a classification of a failure.
  This task makes the code match it.
```

Grounded in how Google Photos and Immich behave when storage is full: one
account-level "backup paused, storage full", and each item shows whether it
went up. Keep itself does not count notes against Google storage, so it
offers no direct model.

# Goal

Tell the user plainly when their account is full and how to free space,
show which attachment the server will not take, and never retry either as
though it were a passing failure.

# Acceptance Criteria

- A push refusal carrying `account_full`, or a 507 `account_full` on an
  upload, puts the account into the full state. No further push or upload
  goes out until `GET /account/storage` reports room, and then what waited
  goes out without the user doing anything.
- In the full state, deleting a picture, deleting a note forever, emptying
  the trash and deleting history all still reach the server.
- The sync icon and the sync screen show the full state as an error naming
  "free space" as the remedy. A note with a waiting edit has a quiet
  "not synced" mark, and an attachment that has not gone up says it is
  waiting for space.
- The sync screen shows the account's storage as used of limit, or used
  alone when there is no limit.
- An attachment refused as `blob_too_large` shows the refusal on its tile
  with Remove, is not uploaded again, and does not stop its note from
  syncing.
- A 429 still pauses and resumes without naming a record, as ADR-0035 §5
  decided.
- `fvm flutter analyze` is clean and `fvm flutter test` passes. The sync
  status docs and `frontend/doc/architecture/attachments.md` describe the
  full state and both remedies.

# Open Questions

- How often storage is read while the account is full: right after this
  device frees something, on "Sync now", and otherwise at what interval.
- The wording. The session's draft: "Your account is out of storage.
  Changes wait on this device until there is room." / "Free space: delete
  notes or pictures you no longer need, and empty the trash."
- How the "not synced" mark and the "waiting" tile look, to be decided from
  a rendered picture.

# Evidence

- `doc/adr/0035-an-accounts-storage-is-bounded.md` - §3, the two refusals
  and the fields; §4, what is never refused
- `doc/adr/0028-outbox-gate.md` - §3, a full account is not a failure
  classification
- `doc/architecture/wire-contract.md` - "A full account refuses what adds,
  never what frees"
- `frontend/lib/sync/domain/sync_engine.dart` - `_holdRejected`, which
  holds `account_full` as permanent
- `frontend/lib/sync/domain/blob_service.dart` - `uploadPending` and
  `_isRefusal`, which read a 507 as the server failing
- `frontend/lib/sync/domain/sync_status.dart` - `SyncRemedy`
- `doc/design-notes/2026-09-13-attachments-simplified.md` - why this task
  became small
- `F084`, `F085` - what it now builds on; `F081` - waits for it
