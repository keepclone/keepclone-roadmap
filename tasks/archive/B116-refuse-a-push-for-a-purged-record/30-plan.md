# Plan — B116

## Analysis

Read at `d04fe2b`. Ranked by what the change turns on.

### 1. The server stores a push for a tombstoned record

- `SyncService.kt:89-114` `push`: takes the account lock (`:91`),
  computes `refusedRecords`, then stores every other group in request
  order. `:173-196` `refusedRecords`: per record group, `shapeRefusal`
  (`:182`), then `positionRefusal` (`:183`, `:212-235`), then room
  (`chargeFor`, `:188`, `:253-265`). **Nothing asks whether the record
  holds a tombstone.**
- `SyncService.kt:401-414` `purgeRecord`, under the same lock:
  `deleteRecordVersions` (`SnapshotsRepository.kt:366-374`, every row
  with `deleted = false`), then `replaceTombstone` (`:385-407`: one row,
  `deleted = true`, `content_json` null, no `kind`). **No tombstone when
  nothing was removed** (`:406`). So after a purge a record is its
  tombstone alone, and "the record holds a tombstone" is one indexed
  read of `record_id` and `deleted` — the server's whole purge ledger.
- A replay (`store`, `:322-332`) is found by `client_change_id`. A row
  stored before the purge is deleted by it, so its replay is no longer
  a replay to the server and would be stored today; after this change it
  is refused like any other row of the record.
- Collection (`SnapshotsRepository.kt:465-473`) drops a tombstone once
  every device's cursor is past it. A device holding queued rows for
  the record has not pulled the tombstone, so its own cursor holds the
  tombstone on the account until it pulls — except a device signed out
  meanwhile, which stops syncing (`pass.rs:199-206`).
- Codes: `dto/SyncDtos.kt:119-173`, `RejectedSnapshotDto` `:187-191`
  (`field` null when no field is at fault), `PushResponse` `:214-219`.
  `account_full` lives in `account/` and is the precedent for a code on
  every row of a group with no field.

### 2. What the core does with a refusal today

- `push.rs:251-288` `Refusals::of`: `account_full` and
  `pulled_through_seq_behind_checkpoint` put the record in `waiting`;
  **every other code, an unknown one included, goes to `for_good`**
  (`:277-284`) and `record_ack` holds those rows
  `RejectedPermanently` with the server's reason (`:140-143`).
- `push.rs:59-62, 67-90`: a behind record is answered by
  `pull_to_drain`, a reseal, the gate and one more `deliver`, only when
  `checkpoints != Forbidden` — the exit flush without a pull skips it.
- `pass.rs:100-131`: every pass pulls (`:112`) before it seals and
  pushes (`:120-124`). `pass.rs:148-165`: the exit flush pushes without
  a pull while the last pull is recent (`:164`), otherwise pulls and
  pushes with `Checkpoints::Allowed` (`:153-162`).
- `apply.rs:86-88`: a tombstone row is handled first, before echo and
  own-row checks. `apply.rs:122-143` `apply_tombstone`:
  `fork::deleted_elsewhere` (copy), `merge_deleted_into_adopted`,
  picture deletes, `forget_record`.
- `fork.rs:137-140` `owes_an_edit`: `due_at` or any outbox row —
  `store.rs:378-389` `outbox_rows_of` reads every row, held or not.
  **So a refused row, queued or held, makes the copy**; the copy is
  built from the stored document (`fork.rs:120-125`), which holds the
  edit whatever the outbox says.
- `record_ack` (`push.rs:144-153`): the cursor jumps only when the ack's
  `first_seq == cursor + 1`. A tombstone this device has not pulled sits
  between its cursor and any `seq` the push allocates, so a partly
  refused push never steps the cursor over it.
- `account_records.rs:203-230`: a labels or devices record's tombstone
  replays the stored document into the adopted record, so a refused
  entry there reaches the account through the adopted record. Notes
  are the only record the application deletes
  (`keepclone-core/src/application/notes.rs:169`).

### 3. The application API does not change

`NoticeCause::DeletedElsewhere` exists (`messages.rs:1347`, mapped in
`rows.rs:210`); the notice is the `sync_notices` row `fork.rs` already
writes. A held row's reason crosses as `error_type: Option<String>`
(`messages.rs:1271`) and `HoldReason::RejectedPermanently` exists
(`status.rs:68-76`, `messages.rs:1318`). No `Command`, `Reply`,
`Event`, `Failure` or `NoticeCause` changes, no regeneration, so no
runs-alone slot.

### 4. The API version and its floor do not move

ADR-0029 §1: the version is bumped "only by a breaking change";
`versioning.md:55-60`: a check that refuses no build predating it does
not move the floor. A core without this task holds a `record_deleted`
row for good (`push.rs:277-284`), stores nothing for the deleted record,
and still makes the copy when the tombstone arrives (`owes_an_edit`
counts held rows) — a spurious hold until the next pull, never a loss.
And nothing has shipped. ADR-0027's 2026-08-21 entry moved no floor
for the same reason.

### 5. The fake server

`tests/support/fake_server.rs` is shared by `keepclone-sync` and
`keepclone-core` tests (`two_devices.rs:14`). `refusal` (`:880-905`)
has no tombstone check; `refuse_record` (`:313-323`) is a switch that
refuses any record with any code. Its `purge` (`:1048-1063`) writes a
tombstone even when nothing was stored, which the backend does not
(a finding, below). Nothing in it can land a purge between a device's
pull and its push.

### 6. Docs that state the opposite today

`core/doc/architecture/sync.md:583-586` ("is not caught here: the
server stores it under the purged id"), `:180-181` (the push step's
list of codes that keep rows queued), `wire-contract.md:87-106`,
`sync-loop.md:45-50`, `backend/doc/architecture/api.md` (the refusal
list near `:122` and `:198`), `backend/doc/slices/sync/sync.md:43`,
ADR-0028 §3 (`:132-155`, the refusals that are neither permanent nor
temporary), ADR-0027 `:499-504`.

## Implementation Strategy

```text
SD  an edit pushed for a note purged elsewhere

 device B                      server                       device A
                                                 purge ◀── delete forever
                               tombstone T, no live row
 push rows of N ─────────────▶ N holds T?
                               refused record_deleted,
                               every row of N, no seq
 rows of N stay queued ◀────── 200 { rejected: [...] }
 may pull? (Checkpoints::Allowed)
   yes: pull_to_drain now ───▶ ... T ...
   no (exit flush, no pull): next pass pulls first
 apply_tombstone(N): the refused rows are owed ─▶ fork::deleted_elsewhere
   copy C + notice DeletedElsewhere; forget N and its rows
 N still here after that pull?  held rejected-permanently, record_deleted
 next pass: seal C (a checkpoint) ─▶ stored ─────────────────▶ pulls C
```

**Backend.** A new code `RECORD_DELETED = "record_deleted"` in
`SyncDtos.kt`, documented like its neighbours. `refusedRecords` reads
which of the push's record ids hold a tombstone once, before the loop,
through one repository method, `tombstonedRecordIds(accountId,
recordIds)`, that selects `record_id` where `deleted = true` and names
no other column. The order per group becomes **shape, tombstone,
position, room**: a malformed row still hears it is malformed; a
tombstoned record is never charged against the room nor told
`account_full`, which the core would wait out. Every row of the group
carries `record_deleted` with `field` null, as `account_full` does —
no row is at fault. The status stays 200.

**Core.** `wire.rs` gains `RECORD_DELETED`. `Refusals::of` puts a
`record_deleted` record in `waiting` and in a list of its own, so its
rows stay queued. When `checkpoints == Allowed`, `push` pulls once for
both the behind records and the deleted ones — one pull per push, not
two — then reseals and resends the behind ones as today, and holds
`RejectedPermanently`, reason `record_deleted`, every outbox row of a
deleted record the pull did not forget. With `Forbidden` (the exit flush
without a pull) nothing more happens in the flush; the next pass pulls
before it pushes, so the rows are never sent again before the
tombstone arrives. The copy is `B088`'s, untouched: the tombstone arm
reads the owed rows and the stored document. The copy is sealed and
pushed by the next pass, as any note due now.

**Fake server.** `refusal` refuses a record holding a tombstone
`record_deleted`, after the `refuse_record` switch and before position
and room, as the backend orders it, and names it on every row as it
does `account_full`. A switch lands a purge of a named record just
before the next push is answered, for the between-pull-and-push case.

Rejected on the way:

- **A client-side check instead** (skip a record the device suspects is
  deleted): the device cannot know about a purge it has not pulled,
  which is the whole case.
- **Hold the rows (today's unknown-code path) and let the tombstone's
  copy forget them**: no loss, but every such edit shows as a record
  that could not be sent, `can_retry` offers a retry the server will
  refuse, and the derived-id case below is held with no word of why.
- **Keep the rows queued and never hold**: a record re-created here
  under an id whose tombstone this device already pulled (the settings
  record's id is derived; `Account::delete_record` reaches it) would be
  refused on every pass for as long as the tombstone lives.
- **Pull in the exit flush too**: the exit flush pushes without a pull
  so leaving the app does not wait on reading the log (`pass.rs:133-141`);
  one refused request per exit costs less than that.
- **One code at the one row at fault plus `record_group_refused`**: no
  row is at fault, and the core would have to read the group to learn
  the record's fate; `account_full` already set the shape.
- **A new HTTP status or a per-request refusal**: ADR-0028 §4, a push
  is atomic per record.

## Open to veto (defaults taken; the maintainer confirms at `ready`)

| # | Question | Default | Alternative |
| --- | --- | --- | --- |
| 1 | The code | `record_deleted`, on every row of the group, `field` null, like `account_full`; the name mirrors the blob store's `blob_deleted` | `record_purged`, or `tombstoned` |
| 2 | When the copy is made | A push that may pull pulls once in the same pass (the `behind_checkpoint` precedent), so the copy and notice come with the pass that was refused; the exit flush without a pull leaves it to the next pass, which pulls first | Always the next pass: less code in `push.rs`, a notice one cadence later, and no bound on the derived-id case without a flag of its own |
| 3 | A record that pull does not end | Held `rejected-permanently`, reason `record_deleted`: refused on every pass otherwise, while its tombstone lives | Leave it queued; one refused request per pass until the tombstone is collected |
| 4 | Order on the server | Shape, tombstone, position, room | Tombstone first: a malformed row for a deleted record then hears `record_deleted` and is forgotten with it, never held as malformed |
| 5 | The live case | In `live_convergence` (notes live there); `live_sync` drives the settings record only | In `live_sync`, over the settings record: the wire refusal alone, no copy |
| 6 | ADR records | ADR-0027 revision (reasoning reversed), ADR-0028 revision (§3 gains a third "neither"), ADR-0013 revision (what an edit pushed after a purge becomes), `push.rs` added to ADR-0013's `binds` | ADR-0027 alone, the others' prose left |
| 7 | One task or two | One task, three phases — backend, core, docs — since one ADR entry and one wire page describe both halves | Split at the wire: backend + wire page + ADR-0027 first (safe alone: today's core holds the refused rows and the tombstone still copies them), core + ADR-0028 second |

## Files to Modify

```yaml
backend/src/main/kotlin/com/keepclone/backend/sync/dto/SyncDtos.kt:
  RECORD_DELETED, with why it is not permanent for the record's edit
backend/src/main/kotlin/com/keepclone/backend/sync/SnapshotsRepository.kt:
  tombstonedRecordIds; record_id and deleted only
backend/src/main/kotlin/com/keepclone/backend/sync/SyncService.kt:
  refusedRecords' order and the tombstone refusal; push's KDoc
backend/src/test/kotlin/com/keepclone/backend/sync/SyncApiTest.kt:
  the refusal through the endpoint
backend/src/test/kotlin/com/keepclone/backend/sync/TombstoneCollectionTest.kt:
  a push after collection is stored
backend/tool/smoke_test.py:        one check of the refusal (backend
                                   CLAUDE.md: a new guarantee)
backend/doc/architecture/api.md:   the code in the refusal list
backend/doc/slices/sync/sync.md:   the push paragraph near :43
core/crates/keepclone-sync/src/wire.rs:   RECORD_DELETED
core/crates/keepclone-sync/src/push.rs:   Refusals, the same-pass pull
                                          shared with behind, the hold
core/crates/keepclone-sync/tests/support/fake_server.rs:
  the tombstone refusal; a purge landing before the next push answers;
  its module doc
core/crates/keepclone-sync/tests/notes.rs:          the note cases
core/crates/keepclone-sync/tests/account_records.rs: the labels case
core/crates/keepclone-core/tests/live_convergence.rs: the live case
core/doc/architecture/sync.md:     pass step 10; the tombstone trap's
                                   last paragraph; a trap for the new
                                   code beside the behind_checkpoint one
doc/architecture/wire-contract.md: the code, in the refusal section
doc/architecture/sync-loop.md:     beside behind_checkpoint (:45-50),
                                   and the copy section (:197-213)
doc/architecture/deletion.md:      Resurrection: an edit pushed after a
                                   purge is refused and comes back
doc/toolbox.md:                    live_convergence's description names
                                   the new case
doc/adr/0027-fork-detection-and-resolution.md: revision, revised:
doc/adr/0028-outbox-gate.md:       revision, revised:
doc/adr/0013-deletion-via-tombstone-and-purge.md: revision, revised:,
                                   binds gains push.rs
```

## Task Checklist

1. Baseline: every line of the done gate before the first edit; note
   `cairn arch check`'s count.
2. Backend tests, seen red — claims:
   - a push naming a tombstoned record is refused `record_deleted` on
     every row, `field` absent, no `seq` for it, while another record
     in the same batch is stored and the range covers it alone;
   - afterwards the record holds its tombstone alone (a sibling pulls
     the tombstone and no row of the record after it);
   - a row pushed and acked before the purge, replayed after it, is
     refused and stored nowhere;
   - on a full account a tombstoned record is refused `record_deleted`,
     not `account_full`;
   - once the tombstone is collected, a push of the record is stored;
   - a replayed push of a live record is answered as before.
3. Backend: the constant, `tombstonedRecordIds`, the refusal, KDoc.
4. Fake server: the refusal and the purge-before-next-push switch; the
   existing core suite stays green on it before any engine change.
5. Core tests, seen red — claims:
   - exit flush after a purge elsewhere: rows refused, still queued,
     none held; the next pass leaves the copy with the edit, the
     `DeletedElsewhere` notice, no row of the purged id anywhere on
     this device; the server holds the tombstone alone for that id;
   - between pull and push: the refused pass itself ends with the copy
     and the notice, and pulled once more, not twice; the next pass puts
     the copy on the account and a second device reads its text;
   - a note in this device's trash refused so: no copy, nothing queued
     (r5);
   - a record the same-pass pull does not end is held
     `rejected-permanently` with reason `record_deleted`, and the next
     pass sends no push for it;
   - `behind_checkpoint` and `record_deleted` in one ack: one pull, the
     behind record resent, the deleted one copied;
   - a labels record refused so: its entry is in the adopted record
     after the pass.
6. Core: `wire.rs`, `push.rs`.
7. The live case in `live_convergence`: purge on A, B edits and exits,
   B passes; B holds the copy, the server holds no live row of the
   purged id. It compiles in the gate; it runs by hand (below).
8. Docs and the three ADR revisions (drafts below); the new trap binds
   `push.rs`; `cairn adr check`.
9. The done gate; then the by-hand runs.

### ADR-0027 revision (draft)

```markdown
- **<date>** — A push for a record the account holds a tombstone for is
  refused, and the 2026-08-21 entry's reason for leaving tombstones out
  no longer holds (task `B116`).

  That entry kept tombstones out of the check because refusing an edit
  from a device that had not pulled the deletion would drop the edit
  when the tombstone arrived, the silent loss r5 forbids. Since
  ADR-0013's 2026-09-24 revision a tombstone that reaches a device
  still owing an edit of the note keeps the edit as a note of its own,
  and a refused row is an edit still owed. Refusing is now what brings
  the edit back. Storing it is what loses it: the ack retires the rows,
  the tombstone then finds a note that owes nothing, and the rows stay
  on the account under the purged id, where every other device imports
  them into a note it cannot read.

  So the server refuses such a record's rows as `record_deleted`, on
  the tombstone row alone — a fact the log already holds in plaintext
  ([ADR-0001](0001-server-never-reads-note-content.md)) — and the
  device answers by pulling, which brings the tombstone and the copy.
  It is still no check of a race: nothing names the version a push
  supersedes, as the 2026-09-17 entry says. A tombstone already
  collected refuses nothing; a push after that is ADR-0013's
  resurrection case.
```

### ADR-0028 revision (draft)

```markdown
- **<date>** — A third refusal is neither permanent nor temporary
  (task `B116`). `record_deleted` says the account deleted the record
  for good: the device pulls, and the tombstone the pull brings ends
  the record and every row it queued, after keeping a note's owed edit
  as a note of its own
  ([ADR-0013](0013-deletion-via-tombstone-and-purge.md)). Nothing is
  held for it. A record that pull does not end — its tombstone is
  already behind this device's cursor — is held as rejected for good,
  because the server refuses the same rows for as long as the
  tombstone lives.
```

### ADR-0013 revision (draft)

```markdown
- **<date>** — **An edit pushed after the purge is refused, and comes
  back the same way** (task `B116`). The 2026-09-24 entry reaches an
  edit the device still owes when the tombstone arrives; an edit it
  pushed after the purge and before pulling it was stored under the
  purged id, acknowledged, owed by nobody, and lost when the tombstone
  came. The server now refuses a push for a record holding a
  tombstone, reading the tombstone and nothing of the push, so the edit
  stays owed and the tombstone keeps it as a note of its own. A
  tombstone already collected refuses nothing: resurrection, above, is
  unchanged.
```

## Boundaries

- **The server reads `record_id` and `deleted` for the refusal and
  nothing else** (ADR-0001, ADR-0012): no `content_json`, no `kind`, no
  new column, no new table, nothing written by the refusal.
- **The refusal happens under the account lock `push` already takes**,
  in the same transaction as the store; no second lock, no read before
  `lockAccount`.
- **Replay, compaction, the ceiling's rules and `purgeRecord` keep their
  meaning**: a live record's replay is answered as before, a
  tombstoned record is never charged against the room, and the purge
  endpoints are not touched (backend CLAUDE.md, ADR-0035 §4).
- **`fork.rs`, `apply.rs` and `store::forget_record` are not edited**:
  the copy, its rule 1 (r5) and its notice are `B088`'s, reached through
  the rows the refusal leaves owed.
- **`behind_checkpoint` keeps its behaviour**; it shares the pull, not
  its reseal. `account_full` keeps its behaviour.
- **The exit flush does not pull** when it pushes without one today
  (`pass.rs:164`).
- **No change to the application API** (`messages.rs`, `rows.rs`, the
  bindings) and so no regeneration; if one seems needed, stop and ask —
  it would need the runs-alone slot.
- **The editor is `B119`'s**: an editor open on the note spins on
  `NoSuchNote` after the same-pass pull as it does after any pull that
  brings a tombstone; nothing in `mobile/` changes here.
- **Tests use the fake's tombstone refusal**, never `refuse_record` with
  the new code, so they prove the fake answers as the backend does.
- **`frontend/` is read-only.**

## Definition of done

```sh
cd backend && ./gradlew test                              # all green
cd core && cargo fmt --check                              # clean
cd core && cargo clippy --all-targets -- -D warnings      # clean
cd core && cargo test                                     # all green
grep -n '"record_deleted"' backend/src/main/kotlin/com/keepclone/backend/sync/dto/SyncDtos.kt   # 1 line
grep -n -A15 "fun tombstonedRecordIds" backend/src/main/kotlin/com/keepclone/backend/sync/SnapshotsRepository.kt | grep -c "content_json"   # 0
grep -n "RECORD_DELETED" core/crates/keepclone-sync/src/wire.rs      # 1 line
grep -n "RECORD_DELETED" core/crates/keepclone-sync/src/push.rs      # >= 1
grep -n "record_deleted" core/crates/keepclone-sync/tests/support/fake_server.rs   # >= 1
grep -n "stores it under the purged id" core/doc/architecture/sync.md            # nothing
grep -c "record_deleted" doc/architecture/wire-contract.md backend/doc/architecture/api.md core/doc/architecture/sync.md   # each >= 1
grep -c "B116" doc/adr/0027-fork-detection-and-resolution.md doc/adr/0028-outbox-gate.md doc/adr/0013-deletion-via-tombstone-and-purge.md   # each 1
git diff --stat -- core/crates/keepclone-core/src/application core/bindings mobile   # empty
cairn adr check                                           # no findings
cairn arch check                                          # the baseline's count
```

**By hand, after the gate** (they belong to no task's gate; the result
records each run, or says it was not run and why): a stack of your own
from this branch (`doc/toolbox.md`, `WEB_PORT=… BACKEND_PORT=… docker
compose -p <project> up --build -d`), then
`cd core && KEEPCLONE_SERVER_URL=<url> cargo test -p keepclone-core
--test live_convergence -- --ignored` and
`cd backend && python3 tool/smoke_test.py --base-url <url> --web-url
<url>`; take the stack down with `-v`.

### Mutations a reviewer repeats

| Mutation | Must turn red |
| --- | --- |
| drop the tombstone check in `refusedRecords` | the backend refusal test |
| check room before the tombstone | the full-account claim |
| read `record_id` only where `deleted = false`, or skip the check for a replayed change id | the replay-after-purge claim |
| map `record_deleted` to `for_good` in `Refusals::of` | "still queued, none held" |
| drop the same-pass pull | the between-pull-and-push claim |
| pull twice when both codes come back | the one-pull claim |
| drop the hold of a record the pull did not end | "the next pass sends no push for it" |
| remove the fake's tombstone refusal | every core claim above |

## Risks

- **A tombstone this device already pulled** cannot end a record
  refused for it. Only a record re-created here under the same id gets
  there — the settings record's derived id through
  `Account::delete_record`, which tests use and the application does
  not. The hold (veto #3) bounds it; a test names it.
- **The fake and the backend disagree on a purge of a record never
  stored** (the fake writes a tombstone, the backend does not), so with
  the refusal the fake refuses a push the backend would store. No core
  flow pushes a record after purging one it never stored; filed, not
  fixed here.
- **The same-pass pull meets an open editor** exactly as any pull
  bringing a tombstone does (`B119`); nothing new, but it is now one
  pass earlier.
- **An older core** holds `record_deleted` rows for good until the
  tombstone's copy forgets them; nothing shipped, so no such build is
  in anyone's hands.
