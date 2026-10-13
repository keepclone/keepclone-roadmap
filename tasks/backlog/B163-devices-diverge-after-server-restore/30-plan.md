# B163 plan

**SIGNAL: the mechanism is the maintainer's to choose (RFC023).** It changes
the wire for every future client, adds a fact the server stores
(ADR-0012), changes a rule `doc/recovery.md` states, and needs a new
ADR, which `doc/adr/00-RULES.md` says is argued before it is written.
The plan is written up to the fork ("The fork", below), and from there
under the recommended option A. Status stays `backlog`.

## Open to veto

Prepared under a lead; the maintainer was not in the session. Each row
is a default taken; the lead or the maintainer may overturn it. Rows 1
to 3 are the fork; the rest hold under option A.

```yaml
1:
  chosen:   option A - the server gives each account's log an identity;
            every sync call names the identity the device holds and the
            highest position it has seen; a position above the log's
            end mints a new identity; any other identity is refused
            log_restarted
  rejected: B (the device checks alone), C (an operator step)
  why:      only A tells a second device after the first has put its
            notes back and the log has grown past the second's place
2:
  chosen:   the device reads the log again from 0 and puts back a
            checkpoint of every record it holds
  rejected: drop what the re-read does not name, as a rejoin does
  why:      dropping loses every note written between the backup and
            the restore, on every device, which is what the milestone
            rules out; the cost is that a note deleted forever after
            the backup comes back once
3:
  chosen:   a restore from a backup is a supported operation; the
            operator docs say what it does to devices
  rejected: a documented limit
  why:      doc/security.md already tells operators to back up the
            database and restore the log with its key material
4:
  chosen:   every live record is put back, not only those touched above
            the restored end
  rejected: only records whose applied_seq is above the restored end
  why:      applied_seq is raised on an echo; an own row acked out of
            order and not yet echoed when the restore came is missed.
            The cheaper rule also needs the restored end stored. The
            cost is one checkpoint per record per device, once
5:
  chosen:   the identity is a random UUID in a table of sync's own, one
            row per account, created on first need
  rejected: a column beside accounts.last_seq; a counter
  why:      sync/ writing accounts.last_seq is the one documented
            cross-slice write (backend/doc/slices/sync/sync.md) and
            stays the only one; a counter would mint again a value
            devices already hold when a backup is restored twice
6:
  chosen:   per account, not per server
  rejected: one identity for the whole database
  why:      an account that lost no writes never makes its devices
            read the log again
7:
  chosen:   two request headers on every /sync/ call,
            Keepclone-Log-Id (absent until the device has one) and
            Keepclone-Log-Seen (absent means 0); the pull answer carries
            log_id; the refusal is 409 {"error": "log_restarted",
            "log_id": "<the current one>"}
  rejected: fields in each request body; a response header
  why:      one place in the core's request builder, as the API version
            header (ADR-0029); a response header changes the Http
            port's Response, both adapters and every fake. Both names
            go on the CORS allow list. The new identity is committed
            before the refusal goes out - in a transaction of its own,
            or by a check that runs before the transactional service
            call - never thrown out of a @Transactional method as
            record_changed is: that rolls the identity back with the
            refused call, and a quietly behaves like b
8:
  chosen:   a call naming a position above last_seq (Seen, a pull's
            cursor, a checkpoint's pulled_through_seq, a delete's
            applied_seq) with the current identity or none mints a new
            one, under the account lock and checked again once it is
            held; a call naming another identity is refused with the
            current one and mints nothing
  rejected: mint on any mismatch
  why:      a mismatch means the identity was already replaced; minting
            again would send every device round a second time
9:
  chosen:   a refused call reads and writes nothing: no row, no seq, no
            compaction, no device cursor
  rejected: write the device cursor as pull does today
  why:      a cursor written above the log never comes down (greatest),
            and would let maintenance collect tombstones this device
            has not read yet
10:
  chosen:   Seen is the highest seq the device heard in this log (a
            pull's next cursor, an ack's last_seq), stored beside the
            cursor, kept across a rejoin, set to 0 by a restart
  rejected: the cursor alone
  why:      a device behind the restored end whose own rows were stored
            above it has a low cursor and still lost rows
11:
  chosen:   the restart is one transaction - the new identity, cursor
            0, Seen 0, no last pull; every live record owes a checkpoint
            now, its queued rows folded into it, what the device knew
            of the server's copy (stored version, sizes, applied_seq)
            cleared; a record deleted here names 0, so a log that still
            holds it refuses the delete and the note is fetched back
            once; quarantine and waiting rows dropped; rejoin marks and
            unanswered-push flags cleared; own_sequences emptied
  rejected: keep the quarantine and waiting rows
  why:      both are keyed by seq, and the re-read brings rows at the
            same seqs with other content; a row this device could not
            read is put back by the device that wrote it
12:
  chosen:   a rejoin's re-read under way when the restart comes ends
            without its absence verdict: its notes are put back, not
            forgotten
  rejected: leave B158's verdict to run after a restore
  why:      a device enrolled after the backup is signed out by the
            restore (its token is gone) and rejoins; with the verdict,
            the notes it alone holds from after the backup are
            forgotten. doc/recovery.md's "signs in again" paragraph
            changes with it
13:
  chosen:   a sync pass that meets log_restarted pulls from 0 in the
            same pass; an exit flush sends nothing more and leaves the
            re-read to the next start
  rejected: end every pass at the restart
  why:      the put-back needs a drained pull anyway, and the exit
            flush has no time for a full read
14:
  chosen:   no notice, no new PassOutcome, no change to the core's
            messages, the Flutter binding or the shell
  rejected: a notice "your server was restored"
  why:      the milestone adds nothing a person can do; nothing is
            lost, and nothing waits on the person
15:
  chosen:   pictures added after the backup are not in this task; the
            follow-up is B231 (a device sends again the pictures it
            holds after a restart)
  rejected: re-upload every confirmed picture here
  why:      the server answers a download it lacks with "not yet" for
            good, so it is real; but it is a transfer change with its
            own bandwidth question, and this task is already backend,
            core and wire. Filed as B231
16:
  chosen:   one task, backend and core on one branch
  rejected: split into a backend task and a core task
  why:      one repository; a server answering log_restarted to a core
            that does not know it holds a push whole as refused for
            good (409 is in http.rs's REFUSED)
17:
  chosen:   a new ADR (next free number), refining ADR-0012 (what the
            server stores and what breaks without it) and ADR-0013 (an
            absence after a restore is not a deletion); ADR-0003 cited,
            not revised
  rejected: revisions only
  why:      a new mechanism with its own alternatives; ADR-0013's rule
            changes only in the restore case
18:
  chosen:   tests on three harnesses - the core's fake server with a
            restore switch, the backend's integration tests with the
            restore made in SQL inside the test, and one live case
            against a stack of one's own restored with pg_dump and
            pg_restore; no new crate dependency
  rejected: live only; a test-only endpoint on the server
  why:      the fake and Testcontainers make every case repeatable;
            the live case is the one that proves the two sides agree
19:
  chosen:   smoke_test.py gains one check: a pull naming a position
            above the log's end is answered log_restarted
  rejected: none
  why:      backend/CLAUDE.md: a new guarantee gets a smoke check
20:
  chosen:   the core reads log_restarted once, in http.rs's
            record_answer_of, beside 401 and 426, and hands the pass
            one outcome to run the restart on
  rejected: read the code at each call site (pull, push, delete,
            fetch)
  why:      one place no call site can misread; read at a site, a
            push would hold its rows as refused for good, or a
            delete's 409 would be read as record_changed (engineering
            review of RFC023)
```

## The fork

The person's side, from `10-description.md`: today a device signed in
across a restore silently misses rows, and the notes the restore lost
live only on devices. What has to be decided is who notices, and what
the device then does.

| | A: log identity (recommended) | B: device checks alone | C: operator step |
|---|---|---|---|
| What changes | server stores one id per account; every sync call names it and the device's highest seen position | the server stops lifting a cursor above its log's end; the device compares | docs: after a restore, revoke every device; each rejoins |
| First device after a restore | finds it | finds it | rejoins; forgets notes from after the backup |
| Second device, log already grown past its place | finds it (the id changed) | misses rows, silently | rejoins |
| Notes written between backup and restore | put back by every device that holds them | put back by the first; the second's own may be lost | lost on every device |
| Person's effort | none | none | every device signed in again, with an API key and the recovery code |
| Wire | two request headers, one answer field, one refusal code | one behaviour change | none |
| Server state | one table, one row per account | none | none |
| Hole | log grown past every old device's place by devices that joined after the restore, before any old device syncs | see row 3 | — |
| Hard to undo | the headers bind future clients | little | nothing |

**The one criterion:** must a second device that syncs after the first
has put its notes back still find the restore? If yes, A is the only
option. B fails exactly then: the first device's put-back is one
checkpoint per record, which grows the log past the second device's
place in the common case. C loses data by construction.

The second fork (row 2), put back or drop, is decided by the
milestone's "nothing lost": dropping loses every note written between
the backup and the restore on every device; putting back brings a note
deleted after the backup back once. Google Keep has no restore a person
sees; its promise is that a note a device holds is not lost, and A with
put-back keeps it.

## Analysis

Traced at d4d93c9b, not run (no build in this session).

```yaml
restore: the whole database goes back to the backup - log, accounts.last_seq,
         sync_device_cursors, auth_devices, account_key_material
restored_end: M; a device D signed in across it holds cursor C > M
devices_enrolled_after_the_backup: their token is gone: 401, signed out,
  rejoin when enrolled again (B158), whose verdict forgets what the
  re-read does not name
D_pulls: SyncService.pull answers max(C, M) = C and writes D's server
  cursor to C (greatest); rows M+1..C, pushed after the restore by
  others, are never delivered to D
D_pushes: its rows land at M+1..; record_ack sees first_seq != C + 1,
  puts the seqs in own_sequences; finish_pull drops those <= C
D_checkpoints: pulled_through_seq C > last_seq is refused out_of_range,
  held rejected-permanently (push.rs Refusals); once last_seq >= C the
  same kind of checkpoint is stored and compacts its record's deltas
  up to C, other devices' post-restore deltas included
D_deltas_reach_others: built on history the server lost; they wait, and
  once a pull drains they are quarantined missing-history
  (core/doc/architecture/sync.md, "A row waiting on its history")
D_deletes: applied_seq names a seq of the lost history; once the log
  regrows past it, a newer row of another device does not stop the purge
B_behind_M: a device whose cursor is below M but whose own pushes were
  acked above M: its cursor is no evidence; if its process lived across
  the restore, own_sequences holds seqs another device's rows now have,
  and apply.rs 141 skips those rows as its echo
the_core_on_a_409_today:
  pull: SyncError::UnexpectedStatus, the pass errors
  push: hold_whole_request, every row rejected-permanently
  delete: read as record_changed, the record refetched
```

**Why the server cannot find a restore alone.** Everything it could
remember is in the database the restore replaced. Only devices hold
evidence: a position the server handed out that is above its log's
end. `accounts.last_seq` never goes down otherwise (it is a counter,
not `max(seq)`), so such a position means a restore. One device's
evidence is enough under A: the new identity then tells every device.

## Implementation Strategy

Under option A and the rows above.

```text
SD  a restore found, and put right

phone D (id E0, seen 120)   server (restored: id E0, last_seq 100)   tablet T (id E0, seen 118)
  pull cursor 120 ------------>  120 > 100: mint E1 under the lock
                                 refuse, write nothing
  <---- 409 log_restarted E1
  restart (one transaction)
  pull from 0, id E1 -------->  rows 1..100, log_id E1
  drained: checkpoint of every live record
  push, id E1 --------------->  stored at 101..
                                                       pull, id E0, seen 118 (<= last_seq now)
                                id E0 != E1: refuse
                                                       <---- 409 log_restarted E1
                                                       restart; re-read; put back
```

**Backend.** A Flyway migration creates sync's table of log identities.
Every `/sync/` call reads the two headers before it reads or writes
anything: a different identity is refused; a position above
`last_seq` mints a new identity under the account lock, checked again
once held, and is refused with it. Pull reads without the lock, as
today, and takes it only to mint. The pull answer carries `log_id`.
The refusal is mapped in `SyncController` with a handler of its own
(ADR-0025), but the new identity is committed before it: a mint in a
transaction of its own, or the check before the transactional service
call (row 7). Thrown out of a `@Transactional` method as
`record_changed` is, the mint would roll back with the refused call. `positionFault`'s doc stops claiming
the log only grows. The identity is never logged.

**Core.** `sync_cursor` gains the identity and Seen (a migration).
`http.rs`'s request builder adds both headers to record calls only.
Seen is raised in the transaction that saves a page's cursor and in
`record_ack`'s. `record_answer_of` in `http.rs` reads `log_restarted`
once, before any other reading of a 409, as it reads 401 and 426
(row 20); the pass then runs the restart (row 11) in one transaction
and pulls from 0 (row 13). After the drain, the seal step finds every
live record owing a checkpoint, and the push sends them through the
paths that exist: account full, a behind checkpoint, a deleted record.
The restart lives beside `rejoin.rs`, documented the same way. A
rejoin keeps the identity and Seen (row 10), so a device the restore
signed out finds the restore on its first pull after enrolling.

**Rejected on the way:** a server-start epoch (every upgrade would
make every device read the log again, and a restore under a running
server is missed); a hash chain over the log (needs a stored value per
seq that compaction cannot delete; U005's ground); the core comparing
`next_cursor < cursor` alone (option B).

## Files to Modify

```yaml
backend:
  src/main/resources/db/migration/V6__<name>.sql: sync's log identities
  src/main/kotlin/com/keepclone/backend/sync/:
    a repository for the identities (new): read, create, mint
    SyncService.kt: the check on pull, push, purgeRecord, fetchRecords,
      purgeSnapshots; pull answers log_id; positionFault's doc
    SyncController.kt: the headers in; log_restarted out, own handler
    dto/: LOG_RESTARTED; PullResponse.logId
  src/main/kotlin/com/keepclone/backend/config/SecurityConfig.kt:
    both header names allowed
  src/test/kotlin/com/keepclone/backend/sync/: a restored-log test (new)
  src/test/kotlin/com/keepclone/backend/support/ApiTestClient.kt: headers
  tool/smoke_test.py: one check (row 19)
core:
  crates/keepclone-storage/src/migrations.rs: 0013, the two columns
  crates/keepclone-storage/tests/storage.rs: the step's test
  crates/keepclone-sync/src/wire.rs: header names, LOG_RESTARTED,
    PullResponse.log_id
  crates/keepclone-sync/src/http.rs: headers on record calls
  crates/keepclone-sync/src/store.rs: the cursor's two fields; the
    restart's statements; module doc's table
  crates/keepclone-sync/src/<restart>.rs (new): the restart
  crates/keepclone-sync/src/pass.rs: pull and delete answers; Seen
  crates/keepclone-sync/src/push.rs: push answer; Seen in record_ack
  crates/keepclone-sync/src/fetch.rs: fetch answer
  crates/keepclone-sync/src/rejoin.rs: doc - what it keeps
  crates/keepclone-sync/tests/support/fake_server.rs: identity, check,
    a restore switch
  crates/keepclone-sync/tests/<restore>.rs (new)
  crates/keepclone-core/tests/live_convergence.rs, live_support: the
    live case
docs:
  doc/adr/<new>.md, doc/adr/README.md
  doc/architecture/wire-contract.md: the log's identity, the refusal
  doc/architecture/sync-loop.md: a restored log; the rejoin section
  doc/recovery.md: "What if I lose the server?" both devices
  doc/security.md: operators - a restore is supported; integrity line
  core/doc/architecture/sync.md: tables, the pass, a trap, live tests
  core/doc/architecture/storage.md: migration list
  backend/doc/slices/sync/sync.md, backend/doc/architecture/api.md,
  backend/doc/architecture/persistence.md, backend/README.md (operator)
  doc/toolbox.md: the live row names the new case
```

## Task Checklist

1. Check the assumptions below against the tree.
2. Write the core's first restore case on the fake server and see it
   fail at the base.
3. Backend: migration, repository, the check, the mapping, CORS; its
   tests; smoke check.
4. Core: migration, wire, headers, Seen, the restart, each answer;
   fake server.
5. The cases below, each shown to fail without what it guards.
6. Live case against a stack of one's own.
7. ADR, then docs; `cairn adr check`.
8. The gates.

### What the tests must prove

Each is a claim; the executor picks the setup and the mutation.

Core, fake server (`core/crates/keepclone-sync/tests/`):

- A device signed in across a restore receives a row another device
  pushes after it. Fails at the base.
- A note made on that device after the backup is on the server after
  its next drained sync, and a device enrolled afterwards has it.
- A second device signed in across the restore, syncing after the
  first has put its notes back and the log has passed its old place,
  receives every row and puts back its own.
- A device whose cursor is below the restored end but whose own rows
  were stored above it finds the restore.
- A push, a delete or a fetch answered `log_restarted` holds no row as
  refused, triggers no refetch, and leads to the re-read.
- A note deleted here before the restart is not purged over a row of
  the restored log; it comes back.
- A rejoin's re-read cut across by a restart forgets no note.
- A restart cut off part-way through its re-read resumes, and puts back
  only once the pull drains.
- No device restarts when nothing was restored (an ordinary server
  restart keeps the identity).

Backend (`./gradlew test`, Testcontainers, through `ApiTestClient`):

- A pull naming a position above the log's end is refused with a new
  identity and writes no device cursor.
- A call naming the old identity is refused after the log has grown
  past every position it names.
- A push or delete refused so stores nothing, spends no seq, compacts
  nothing.
- A call without the headers, and one with the current identity and
  positions within the log, behave as today.
- Two calls presenting evidence at once mint one identity.

Live (`live_convergence`, against a stack of one's own):

- Two devices, the database dumped, a note made, the dump restored,
  then a note on the second device: both devices end with both notes.

## Boundaries

- **The server reads nothing new of a record** (ADR-0001). The check
  reads the identity, `last_seq` and the numbers the call names. The
  identity and Seen are never stored per device and never logged
  (ADR-0012).
- **`sync/` writes no more of `accounts`** than `last_seq` (row 5).
- **Do not change the cursor's `greatest` upsert or tombstone
  collection.** A refused call writes no cursor (row 9); nothing else
  in maintenance changes.
- **Do not change what `settle_the_reread`, `apply_tombstone` or the
  copy do.** A restart only clears the marks (row 12).
- **No new PassOutcome, no change to `messages.rs`, the Flutter
  binding, the wasm binding's surface or `mobile/`** (row 14).
- **Pictures stay as they are** (row 15): `transfer.rs` and `blobs.rs`
  untouched.
- **The checkpoint rules stand**: a checkpoint only after a drained
  pull in the same sync; `pulled_through_seq_behind_checkpoint` stays a
  retry.
- **No new crate or Gradle dependency** (row 18).
- **Do not add a column to `sync_snapshots`.**

## Definition of done

Product checks (`doc/toolbox.md`), each its own line:

```sh
cd backend && ./gradlew test
cd core && cargo fmt --check
cd core && cargo clippy --all-targets -- -D warnings
cd core && cargo test
cairn adr check
```

Live, against a stack of one's own brought up from this branch, taken
down with `-v` afterwards:

```sh
WEB_PORT=<port> BACKEND_PORT=<port> docker compose -p <project> up --build -d
cd backend && python3 tool/smoke_test.py --base-url <url> --web-url <url>
cd core && KEEPCLONE_SERVER_URL=<url> cargo test -p keepclone-core --test live_sync --test live_convergence --test live_account --test live_session --test live_attachments -- --ignored
```

No phone step: the shell does not change.

Assumptions about the tree, checked before the first edit:

- The backend's newest migration is `V5__attachment_blob_deleted.sql`;
  the core's newest step is 0012.
- `SnapshotsRepository.maxSeq` reads `accounts.last_seq`, and nothing
  lowers that column.
- `SyncService.pull`, `push`, `purgeRecord`, `fetchRecords` and
  `purgeSnapshots` are every `/sync/` call; the core never calls
  `snapshots:purge`.
- `http.rs`'s `request` builds every record call's headers, and blob
  calls go through the same builder.
- `PassOutcome` and `SyncError` reach the bindings; nothing the restart
  needs adds a variant to either.
- `own_sequences` lives only in memory on `SyncEngine`.
- Postgres in the stack can run `gen_random_uuid()` without an
  extension.

## Risks

- **The mint rolled back with the refused call.** Thrown from a
  `@Transactional` method, the new identity never commits, and a
  behaves like b. The backend test "a call naming the old identity is
  refused after the log has grown past every position it names" fails
  then; so does the core's second-device case on the fake server if
  the fake mints the same way.

- **The hole in A.** If devices that joined after the restore push
  more rows than the restore lost before any old device syncs, an old
  device whose identity still matches has no evidence and misses rows
  as today. Shows as a missing note on that device; stated in the ADR
  and `doc/recovery.md`.
- **A large account puts back many checkpoints at once** — B230's
  case, a push too large to be answered in time. Shows as a pass that
  ends unreachable after a restart on a large account.
- **A full account** keeps the put-back queued until there is room;
  nothing is lost, the put-back waits (ADR-0035).
- **A purge collected while a rejoining device was away** comes back if
  a restart meets that rejoin (row 12). Rare: both at once.
- **CORS**: a header missing from the allow list breaks the browser's
  client only (F099); the smoke test's preflight section shows it.
- **`note_index` is derived from documents**; the restart changes no
  document, so it stays valid
  ("A derived table is invalidated by the database").

## Noticed

- Pictures added after the backup are lost from the server and asked
  for as "not yet" for good by other devices (row 15): filed as B231,
  placement proposed v2.1 after B163.
- `Account.lastSeq` is a writable JPA field, saved only by
  `RegistrationService` today. A later save of a loaded `Account` could
  write an old `last_seq` back and look like a restore to every device
  (the same under a and b). Not filed.
