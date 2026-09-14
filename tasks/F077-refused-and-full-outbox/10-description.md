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

Today's client answers all three wrongly (checked against the code after
`F084`, `F085` and `F086`):
- It holds a record refused as `account_full` as refused for good, with
  "report" as the remedy. Freeing space does not release it.
- It reads a 507 as the server failing: the upload pass ends silently and
  the picture is sent again on every pass.
- It logs `blob_too_large` as severe and sends the picture again on every
  pass, up to 10 MiB each time.
- It never reads `GET /account/storage`.

`F081` must not set a limit before this lands.

The task was re-shaped by the 2026-09-13 design session
(`doc/design-notes/2026-09-13-attachments-simplified.md`). After `F084`
(explicit deletes) and `F085` (a note never waits for its bytes), what is
left is small. The session settled the model and the 2026-09-14
preparation settled the rest with the maintainer:

```yaml
full_account:
  what: >-
    One state of the account, not of each row. While it stands, nothing that
    adds bytes is sent: no push (a push adds a version) and no upload.
    Everything that frees space still goes out, and the server never
    refuses it: deleting a picture, deleting a note forever, emptying the
    trash, purging superseded versions. Pulls and downloads keep going.
    A rate limit (429) is unchanged: pause, resume, blame nothing.
  seen_on: >-
    the sync icon and the sync screen, as an error naming the remedy "free
    space"; a quiet grey "not synced" mark on a note with an edit waiting;
    the accessible name of an attachment that has not gone up. No banner,
    and no note shouts.
  entering: >-
    either refusal. Storage is read right after it, and that figure is what
    "room" is compared against.
  room_again: >-
    a later read of GET /account/storage finds total_bytes lower than that
    figure, or limit_bytes higher, or no limit at all. What waited is then
    sent without the user asking. "Sync now" always tries once.
  when_storage_is_read: >-
    while full: right after the refusal, right after this device frees
    something, on "Sync now", when the sync screen opens, and otherwise once
    a minute. While not full: when the sync screen opens and on "Sync now".
storage_bar: >-
  the sync screen shows "412 MB of 1 GB used" over a thin bar, in the error
  colour when full; "412 MB used" and no bar when nothing bounds the account
too_large: >-
  on the attachment's tile, as a red "!" badge on the attaching device,
  never retried on its own, and the note it is on syncs regardless (F085).
  "Sync now" clears the refusal and tries once, so a picture that fits
  after an admin raised the per-blob limit goes up: one refused upload per
  tap, never a loop. The viewer says why, and its existing Delete, which
  asks first (F084), is how it is removed. The sync screen names each note
  holding such a picture and opens it.
remedies: >-
  the sync status gains "free space". Removing a too-large attachment is
  not a sync-status remedy: it lives on the tile, in the viewer and on the
  sync screen's line, and the sync icon does not change for it.
wording: >-
  "Your account is out of storage." / "Changes wait on this device until
  there is room. Free space: delete notes or pictures you no longer need,
  and empty the trash." / card: "Not synced: your account is out of
  storage." / attachment name while full: "Not uploaded yet, waiting for
  space"; viewer: "Waiting for space on your account." / viewer, too
  large: "Too large for this server. Delete it from the note." / sync
  screen: "1 picture is too large for this server. Delete it from its
  note."
marks: >-
  chosen from the rendered sheet (2026-09-14): the card's marker slot in
  grey, the held marker winning; the F085 upload badge unchanged while full;
  a red "!" badge in the same corner for too large; text and a bar.
adr: >-
  ADR-0028 §3 already says this: a full account is a state, not a failure
  classification. This task makes the code match it. ADR-0032 gains a
  revision for the new remedy and what a full account looks like.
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
  upload, puts the account into the full state. The refused rows stay
  queued and are not held. No further push or upload goes out until a read
  of `GET /account/storage` finds room as defined above. Then what waited
  goes out without the user doing anything, and "Sync now" tries once in
  any case.
- While the account is full, blob deletes, record purges and snapshot
  purges still reach the server, and pulls and downloads carry on.
- Storage is read at the moments listed above and at no others.
- The sync icon and the sync screen show the full state as an error naming
  "free space" as the remedy, and no banner is raised. A note with an
  undelivered edit wears the grey "not synced" mark, unless a held marker
  claims its slot. An attachment that has not gone up keeps its upload
  badge, and its accessible name says it is waiting for space.
- The sync screen shows the account's storage as used of limit with a bar,
  or used alone when there is no limit.
- An attachment refused as `blob_too_large` wears the red badge on its
  tile, and the viewer says why beside its Delete. It is not uploaded
  again on its own, not even after a restart, and its note still syncs.
  "Sync now" uploads it once more; refused again, it wears the badge
  again. The sync screen lists each note holding one and opens it.
- A 429 still pauses and resumes without naming a record, as ADR-0035 §5
  decided.
- `fvm flutter analyze` is clean, `fvm flutter test` passes, and the live
  wire check passes against an unbounded stack and a bounded one. The sync
  status docs and `frontend/doc/architecture/attachments.md` describe the
  full state and both remedies.

# Evidence

- `doc/adr/0035-an-accounts-storage-is-bounded.md` - §3, the two refusals
  and the fields; §4, what is never refused
- `doc/adr/0028-outbox-gate.md` - §3, a full account is not a failure
  classification
- `doc/architecture/wire-contract.md` - "A full account refuses what adds,
  never what frees"
- `frontend/lib/sync/domain/sync_engine.dart` - `_holdRejected`, which
  holds `account_full` as permanent
- `frontend/lib/sync/domain/blob_service.dart` - `_answerRefusedUpload` and
  `_isRefusal`, which end the pass on a 507 and keep re-sending
  `blob_too_large`
- `frontend/lib/sync/domain/sync_status.dart` - `SyncRemedy`
- `doc/design-notes/2026-09-13-attachments-simplified.md` - why this task
  became small
- The rendered sheet of the marks (2026-09-14, this preparation)
- `F084`, `F085` - what it now builds on; `F081` - waits for it
