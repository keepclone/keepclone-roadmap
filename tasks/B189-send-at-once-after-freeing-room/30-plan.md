# B189 — plan

Prepared 2026-10-13 from `a3fd0a86`, under a lead, with the maintainer
away. The two open questions are closed by defaults, listed below. No
ADR changes; nothing is held for the maintainer.

## Open to veto

Defaults taken in preparation. A veto changes only the named step.

| # | default taken | the other ways | why this one |
| - | --- | --- | --- |
| V1 | A delete counts as a free when the server answered it 2xx: a record's `DELETE` answered 200 (any `purged_count`, 0 included), a blob's `DELETE` answered 204 | count only `purged_count > 0`; count every answer that settles the debt (404, 410, other refusals) | A 200 with 0 is a retry whose first answer was lost: that first try freed the room, and nothing has read since. A refusal deleted nothing in this call. A 204 for an address never stored costs one read and frees nothing; the server answers 204 alike, so the device cannot tell (`transfer.rs:707-711`) |
| V2 | A checkpoint stored on a full account (the fold) does not count | count it, as the old client counted "purged versions" | The fold runs only after a read that found no room. Counting it would read again on the next pass, find no room, fold the new edits, and read again: a read and a fold on every pass while the person types, instead of once a minute. Room the fold freed is still found by the next read on the floor |
| V3 | The answer forgets the stamp with F144's `read_storage_on_next_push()`, whatever the account's state | forget only while the cursor says full; a per-pass flag on `RecordPlan` | On an account that is not full the forget is inert: only a full account's push reads, and both ways into full (`FullRead`, the transfer's `StorageRead`) stamp at once — F144 proved this and the method's doc says it. A per-pass flag would lose the free when the pass ends before its push, and adds plumbing (F144's V4 rejected it for the same reason) |
| V4 | Once per pass, not per delete: the forget is idempotent, so the push reads once however many deletes went | a read after each delete; a read straight after the deletes, before the pull | The push is the one place a read is used. A read before the pull is a new network step, and the push would read again anyway |
| V5 | The engine does it; the messages, the binding, the facade and the shell do not change | a command the shell sends after `EmptyTrash` or a picture's removal (e.g. `SyncNow`) | The rule "a free makes the read due" is the core's (P001, ADR-0038 r4). A shell-sent command would miss the trash's seven-day sweep and a delete owed since an earlier offline pass |
| V6 | The new keepclone-sync tests go in a new file under `core/crates/keepclone-sync/tests/` (the picture's claim may sit in `attachments.rs`, where `attach`/`unname` live); the application-level claim goes in F144's `application_full.rs` | add them to `server_states.rs` or `deletes.rs` | `server_states.rs` stays unedited (the floor's test, AC 6). The executor picks the file name |
| V7 | No emulator walk. The live suite runs on a stack of this branch's own, as `doc/toolbox.md` asks after an engine change | F144's walk (limit set by psql, empty the trash, watch the headline clear inside the minute) | Nothing the shell shows or sends changes. The one thing the fake server assumes — that the account's figure drops once a delete commits — is read in the backend: `AccountStorageService.storageOf` sums the live rows and blobs on each read |

No SIGNAL: every question had a default grounded in the code or an ADR.

## Analysis

```yaml
the gate (keepclone-sync/src/push.rs):
  push() 50-69     Full and last_storage_read younger than
                   READ_WHILE_FULL_EVERY_MILLIS -> push_done: nothing
                   read, nothing sent. None or a minute old ->
                   storage_request() (stamps the time), parked as
                   Out::RoomRead
  room_answered()  storage_answered() judges the figure against the
                   baseline (has_room_since: less stored, or a higher
                   limit); room -> Ok and everything goes in this push;
                   none -> fold queued into checkpoints, send those
  read_storage_on_next_push() 370   F144: last_storage_read = None.
                   Called today only from the facade for SyncNow
                   (keepclone-core account.rs:357, application/record.rs:130)
  storage_request() 377             the one place the time is stamped:
                   the push's RoomRead, the refusal's FullRead, the
                   transfer's 507 StorageRead
the frees (steps 2 and 3 of a sync, before the pull and the push):
  transfer.rs blob_delete_answered 713-737
                   blob_answer: Ended / BodyLost end the pass, the debt
                   stays; every other answer (Answered = 2xx,
                   NotYetStored, Deleted, Refused, ...) settles it
  pass.rs record_delete_answered 711-738
                   Ended ends the pass; Answered (200, any purged_count)
                   and any refusal but record_changed forget the record
                   and owe its pictures' deletes; record_changed owes a
                   fetch
  neither touches last_storage_read or the cursor's account state
what owes those deletes:
  EmptyTrash, Delete forever, EmptyDueTrash (the seven-day sweep),
  a merged account record          -> delete_record -> a record delete
  write_note_removing_blob, a note's delete taken
                                   -> a blob delete (ADR-0014 §5)
  the exit flush sends no delete; the next sync does
the schedule: a full account changes nothing about when passes run
  (keepclone-core application/sync.rs), so the next due pass, within
  the pass interval, carries the deletes
the server: GET /account/storage is summed live from the snapshot and
  blob tables on each read (backend account/AccountStorageService.kt);
  the fake server (tests/support/fake_server.rs storage(), purge(),
  delete_blob()) does the same
```

## Implementation strategy

```text
SD  a sync on a full account, read 10 s ago, the person emptied the trash

 engine (keepclone-sync)                         server
 ─────────────────────────────────────────────────────────────────────
 step 2 blob deletes: none owed
 step 3 DELETE /sync/records/{id}?applied_seq ─▶ purge
        ◀── 200 ──────────────────────────────── 
        record forgotten; last_storage_read = None   (new)
        (its pictures' DELETEs, each 204: the same forget)
 step 4 pull … step 9 gate
 step 10 push(): Full, read due (None) ─────────▶ GET /account/storage
        ◀── figure: less stored than the baseline ─
        room_answered: Ok; send everything ─────▶ POST /sync/push
        ◀── stored ───────────────────────────────
 headline: no longer "out of storage"; nothing waiting
```

```text
SC  last_storage_read (engine memory), what moves it

   [None] ──storage_request()──▶ [Some(t)]
     ▲                              │
     │ SyncNow (F144)               │ push(), Full: now - t ≥ 60 s reads
     │ a delete answered 2xx (new)  │               now - t < 60 s reads nothing
     └──────────────────────────────┘
   None while not Full is inert: push() reads only while Full, and
   both ways into Full stamp at once.
```

**The approach.** Each of the two delete answer steps calls
`read_storage_on_next_push()` when the server answered 2xx: the
`BlobExchange::Answered` arm in `blob_delete_answered`, and the
`Exchange::Answered` arm in `record_delete_answered`. The answer
decides, not the local row: a 200 for a record no longer deleted here
still freed room on the server. Nothing else moves. The read is the
existing parked `RoomRead`, judged by the existing `storage_answered`;
room sends everything in the same push, as F144's tap does.

**The same pass, or the next.** The deletes run before the pull, so
the forget reaches this pass's push. A pass that ends before its push
(offline in the pull, a 5xx) keeps the forget in engine memory, and the
next sync's push reads. A process that dies starts with `None` anyway.

Rejected on the way:

- **A read step of its own after the deletes.** A new network step and
  a second read in the pass, since the push would read too.
- **Gating the forget on the cursor's state.** It reads the cursor once
  more per answer to guard a case F144 already showed inert (V3).
- **Counting the fold's stored checkpoints** (V2): a read and a fold on
  every pass while the person types on a full account.
- **The shell sending `SyncNow` after the person's act** (V5).

## Files to modify

```yaml
core/crates/keepclone-sync/src/transfer.rs:
  blob_delete_answered: on a 2xx, read_storage_on_next_push(); its doc
  says why (the room a delete frees is used by this pass's push)
core/crates/keepclone-sync/src/pass.rs:
  record_delete_answered: on Exchange::Answered, the same; its doc
  likewise. The module doc's "The blob deletes go first" paragraph
  gains that the push then reads a full account's storage
core/crates/keepclone-sync/src/push.rs:
  READ_WHILE_FULL_EVERY_MILLIS's doc and read_storage_on_next_push's
  doc: what makes the read due at once is a person's Sync now and a
  delete this device made that the server took; no code change
core/crates/keepclone-sync/tests/<new file>.rs (and/or attachments.rs):
  the engine's claims, with the fake server (V6)
core/crates/keepclone-core/tests/application_full.rs:
  the person's story through the command boundary; its module doc
  names the free beside SyncNow
core/doc/architecture/sync.md:
  "When a full account's storage is read": the free beside the tap;
  steps 2 and 3 of the SD say a taken delete makes the read due
doc/architecture/sync-loop.md:
  "A full account": "at most once a minute, or at once when the person
  asks" gains "or frees room on this device"
```

## Task checklist

1. Baseline: the core gate's output on the branch before the first edit
   (Definition of done, the three cargo lines).
2. Tests first, red. Each names one claim; the executor picks the
   setup and the mutation that shows it can fail:
   - **a record delete frees room on the same pass**: full, last read
     10 s ago, a note deleted here whose purge brings the account under
     its baseline; one pass sends the delete, reads the storage once,
     leaves the full state and stores what waited; the clock does not
     reach the minute;
   - **a picture's delete does the same**: a picture removed
     (`write_note_removing_blob`) on a full account;
   - **many deletes, one read**: a pass sending several deletes reads
     the storage once;
   - **a refused delete frees nothing**: a delete refused
     `record_changed`, inside the minute, reads no storage;
   - **the free outlives a pass that ended before its push**: the
     delete taken, the pass ended by a failure after it; the next pass,
     inside the minute, reads;
   - **a retry answered "nothing left" still counts**: the first
     delete's answer lost (`lose_next_record_delete_answer`), the retry
     answered 200 with 0; that pass reads;
   - **not full, no read**: a pass with a delete taken on an account
     that is not full sends no `GET /account/storage`;
   - **the person's story through the application API**
     (`application_full.rs`): full, `EmptyTrash`, then a `SyncPass`
     inside the minute leaves the full state with nothing waiting for
     room.
   Harness: `core/crates/keepclone-sync/tests/support` (`FakeServer`
   with `set_limit_bytes`, `requests()`, `ManualClock`, `Device`); the
   application claim on `TwoDevices` as F144's tests are.
3. The two calls in `transfer.rs` and `pass.rs`; tests green;
   `server_states.rs` and F144's five tests untouched and green.
4. Docs (Files to modify), in the same change.
5. The core gate, then the live suite on a stack of the branch's own;
   results in `50-result.md`.

## Boundaries

- **The floor does not move.** `READ_WHILE_FULL_EVERY_MILLIS` stays
  60 000; `push()`'s check is not edited; `server_states.rs` is not
  edited. A pass with no free reads exactly as today.
- **The judgment does not change.** `storage_answered`,
  `StorageFigure::has_room_since`, the baseline, `room_answered`, the
  fold (`fold_queued_into_checkpoints`, one step — T096's V9) and
  `Refusals` stay as they are. A free never sets the account `Ok`
  itself; only a read that found room does (ADR-0028 §3).
- **No new network step and no new parked call.** The read is the
  existing `Out::RoomRead`. No new `Out` variant, no `RecordPlan`
  field.
- **What a delete answer does to the rows does not change**:
  `settle_delete`, `forget_record`, `owe_deletes_waiting_on`,
  `owe_fetch_of_deleted` and which answers settle or end the pass stay
  as they are. Only the forget is added, on the 2xx arm.
- **No change above the engine**: `messages.rs`, `api.rs`, the
  generated binding, `keepclone-core/src` (the facade's
  `read_storage_on_next_push` doc included — it still says what
  `SyncNow` asks for, which stays true) and `mobile/` are not edited.
- **The transfer pass is not touched** beyond `blob_delete_answered`:
  its 507 read, its uploads while full and its free stay as they are.
  Pictures waiting for room go up on the next transfer after the read
  found room, as after F144's tap.
- **The exit flush is not given deletes.**
- **No ADR edit**; `frontend/` is read-only.

## Definition of done

The product checks (`doc/toolbox.md`), each run from the repo root:

```sh
cd core && cargo fmt --check
cd core && cargo clippy --all-targets -- -D warnings
cd core && cargo test
cairn arch check
WEB_PORT=<port> BACKEND_PORT=<port> docker compose -p <project> up --build -d
cd core && KEEPCLONE_SERVER_URL=<url> cargo test -p keepclone-core --test live_sync --test live_convergence --test live_account --test live_session --test live_attachments -- --ignored
docker compose -p <project> down -v
```

The stack is the branch's own, started with
`KEEPCLONE_SYNC_MAINTENANCECRON="*/2 * * * * *"` as the live row says;
never the shared one. The live suite is the regression check for an
engine change; it has no full-account case and none is added (the
limit is set only by hand in the database, `backend/README.md`).

Not run, because nothing they cover changes: the binding's build and
regeneration, `fvm dart format`, `fvm flutter analyze`,
`fvm flutter test`, `fvm flutter test tool/measure`, the backend suite,
the emulator walk (V7).

Assumptions about the tree, for the executor to check before the first
edit:

- `last_storage_read` is stamped only in `storage_request()` and read
  only in `push()`; `read_storage_on_next_push()` is its only other
  writer.
- Both ways into `AccountState::Full` (`record_ack` via `FullRead`,
  `mark_account_full` via the transfer's `StorageRead`) read the
  storage at once.
- Steps 2 and 3 run before the pull in every `RecordPass::Sync`, and
  `RecordPass::ExitFlush` sends no delete.
- The fake server's storage figure drops once a purge or a blob delete
  is answered (`fake_server.rs` `storage()`), as the backend's does.
- `application_full.rs`'s `TwoDevices` can trash a note and send
  `EmptyTrash` (as `application_empty_trash.rs` does).

## Risks

- **A limit of zero refuses again.** With `set_limit_bytes(Some(0))`
  the read after the free finds room (less stored than the baseline),
  the push sends everything, and the server refuses it `account_full`
  again; the test then shows a second full state, not the claim. The
  limit has to leave room for what waited once the deleted note is
  gone. F144's walk met the same shape.
- **A free too small for what waits.** Any drop below the baseline
  counts as room (`has_room_since`), so a small delete ends the full
  state, the push is refused, and the account is full again with a new
  baseline: one extra push and read per free. Same judgment as a read
  on the floor; not this task's to change.
- **A 204 for a picture never stored** (removed before its upload)
  triggers a read that finds no room and runs the fold once. At most
  one per removal (V1).
- **A transfer 507 between the free and the push** stamps the time and
  takes a new baseline after the free; the push then waits the minute.
  Only an account that was not full before the 507 meets it, since a
  full account sends no upload.
- **Rebase.** `B230` (backlog) may edit `push.rs`; `B186` (ready) is in
  the same slice. Whoever lands second rebases.
