# Plan

## Analysis

### What the push path does today

```
SyncEngine.flush()                     SyncService.push()
  1 replay held                          lockAccount(accountId)
  2 pull to drain -> record_heads        refusedRecords(snapshots)   <- shape only
  3 _gate()       -> hold or release       group by record_id
  4 _pushQueued() -> _deliver()            fault(): id shape, blank, size
  5 advance cursor                       store each snapshot of every kept group
```

`SyncEngine._gate` (`sync_engine.dart:699`) reads the outbox, groups it by
record and asks `_holdFor` for one of five reasons or none. The fork rule is
`_isFork` (`:841`): a row is a fork iff its `parentChangeId` is neither one
of this device's own queued change ids nor `record_heads.clientChangeId`.
The head it reads was written by the pull that ran moments earlier
(`_apply` -> `_rememberVersion` -> `SyncRepository.trackHead`,
`sync_repository.dart:319`), and by the ack of this device's own pushes.

**That head is a read, and the push that follows it is a second round trip.**
Between them another device can land a version. The gate then passes a row
whose parent is genuinely stale, the server appends it, and it becomes the
record's newest version everywhere. `SyncService.push` has nothing to say
about it: `refusedRecords` (`SyncService.kt:99`) looks only at each
snapshot's shape.

`SyncEngine._reportInboundFork` (`:558`) is the only thing that happens
today, on the receiving side, and it logs.

### What already exists and is reused whole

| piece | where | what it gives this task |
| --- | --- | --- |
| the advisory lock | `SnapshotsRepository.lockAccount` | `push` already holds it before it reads anything |
| per-record refusal | `SyncService.refusedRecords` | a group is refused whole, the rest of the batch stores, the answer stays 200 |
| the rejection channel | `RejectedSnapshotDto` + `rejected` | reason codes the client keeps on a row |
| `OutboxHold.conflict` | `outbox_hold.dart` | the row state a refusal maps onto, with a sentence already written for it |
| `_resolveFork` -> `RecordGateway.resolveFork` | `sync_engine.dart:859` | keep-both, per record, per kind |
| head tracking | `record_heads` | the `seq` a push claims is already stored, per record |

### Why `seq` and not the parent

`parent_change_id` lives inside the ciphertext (ADR-0027 §1), so the server
cannot read it (ADR-0001). `seq` is the server's own plaintext column and
"the newest version of this record is seq N" is a fact it already holds; the
device's pull cursor already implies it. So the check learns the server
nothing new, which is the whole reason it is allowed to exist.

## Implementation Strategy

**A compare-and-swap on `seq`, named per record, checked under the lock the
push already takes.**

```
push request
  snapshots: [ {client_change_id, record_id, content_json}, ... ]
  expected_seq_by_record_id: { "<record_id>": 42, "<other_id>": 0 }

refuse the group iff there exists a row of that record with
    deleted = false
    seq > expected
    client_change_id NOT IN (this batch's change ids for that record)
```

Four properties fall out of that one formula, and each is why it is written
this way:

- **`0` names a root.** `seq` starts at 1 and `accounts.last_seq` starts at
  0, so 0 is already this system's word for "the position before the first
  sequence" — the pull cursor uses it too. A record with no versions and a
  record with versions go through the same comparison with no null branch.
- **An absent key is no claim.** A client that predates the field sends an
  empty map, every record is unchecked, and the push behaves exactly as it
  does today. The field is additive, so `apiVersion` does not bump
  (ADR-0029 §1).
- **Excluding this batch's own change ids is what keeps replay safe.** A
  client that lost its ack retries verbatim; its rows are already stored, so
  the record's newest version is *above* the expectation it names. Without
  the exclusion the retry would be refused and the guarantee that "a
  replayed push stores nothing new and consumes no sequence" would be gone.
  Excluding by change id rather than by "is the newest one ours" also covers
  a partly-stored batch.
- **`deleted = false` keeps deletion where it belongs.** A tombstone is not
  a version of the record's content, and counting it would manufacture a
  **silent loss**: a device that has not yet pulled the tombstone would have
  its edit refused, and then `_forget` — which drops the record's head, its
  domain rows *and* its outbox rows in one transaction — would take the
  refused row with it when the tombstone arrives. ADR-0027's r5 is a
  preference claim owned by the user and it forbids exactly that; ADR-0027's
  2026-08-12 revision (`F012`) says an edit for a note the account deleted
  becomes a note of its own. Dropping it is neither. The client's own gate
  has no opinion about a purged record either — its head is forgotten — so
  counting tombstones would have the server enforce a rule the gate does not
  have, which is the fourth special case this design exists to remove.

**The check is a coordination mechanism, not a security control.** A client
can name any `seq` it likes — a large one passes everything — exactly as it
can write a payload claiming a parent it never read. That is the boundary
`doc/design-notes/2026-08-20-one-conflict-algorithm.md` already accepted as
undetectable by a blind server, and the same shape `RECORD_ID_PATTERN`'s doc
already states about itself. Say so where the rule is documented rather than
letting a reader infer a guarantee that is not there.

**On the client, a refusal is the same fact the gate already knows, arriving
from the other direction.** `record_heads` says the head is X; the server
says it is not. That is `OutboxHold.conflict` — no sixth reason, so
ADR-0028 §1's "the catch never widens beyond these" stands. The next flush
pulls the winning version, the head moves, `_isFork` recomputes the same
conflict, and `resolveFork` keeps both. Nothing new resolves anything.

```
flush n     gate: parent == head, release
            push: refused, record_version_moved
            hold the branch as conflict

flush n+1   pull: the winning version lands, head moves
            gate: parent != head -> conflict -> resolveFork
                  -> the note keeps both sides, the rows leave the outbox
```

### Shapes rejected on the way

- **A per-snapshot `expected_seq`.** The expectation is a fact about the
  record, not about a version: a chain of three snapshots for one record
  would repeat it three times and the server would need a rule for what to
  do when they disagree.
- **A nullable map value for a root.** Explicit, but it costs a nullable on
  both sides and a null branch in the check, for a case `0` already names.
- **A sixth `OutboxHold`.** Most explicit, and it obliges an ADR-0028
  revision, a new sentence in `record_attention_text.dart`, a severity and a
  remedy — for a state that clears on the very next pass.
- **Leaving a refused row plainly queued.** Smallest diff, but it is the
  state ADR-0028 names as the thing to avoid: a row that looks queued and is
  silently re-examined every five seconds, with nothing on the records
  screen saying a push was turned away.
- **Making the check reject a client that names nothing.** It would refuse
  every push from a build that predates the field, which is exactly what
  ADR-0029's additive rule exists to prevent.

## Files to Modify

### Backend

| file | why |
| --- | --- |
| `sync/dto/SyncDtos.kt` | `PushRequest` gains `expectedSeqByRecordId: Map<String, Long> = emptyMap()`; new reason constant `RECORD_VERSION_MOVED = "record_version_moved"`; extend `RejectedSnapshotDto.field`'s doc to cover a refusal no snapshot field is at fault for |
| `sync/SnapshotsRepository.kt` | a query that answers "does a content version of this record above `seq` exist that this batch did not write" — `select exists(...)`, `deleted = false`, `client_change_id not in (:ids)` |
| `sync/SyncService.kt` | `refusedRecords` takes the account and the whole request; shape faults first, then the expectation; `push` passes `caller.accountId` |
| `src/test/.../sync/SyncApiTest.kt` | the cases below |
| `backend/tool/smoke_test.py` | one check over HTTP: a push naming a version another device replaced is refused by name |

Precedence inside `refusedRecords` is **shape first, expectation second**. A
malformed or oversized snapshot is a row the server will never accept, and
the client must hear that rather than "try again with a fresher expectation".

### Frontend

| file | why |
| --- | --- |
| `sync/data/dto/sync_dtos.dart` | `PushRequestDto` gains `expectedSeqByRecordId`; `build_runner` regenerates |
| `sync/domain/sync_transport.dart` | `push` gains `{required Map<String, int> expectedSeqByRecordId}`, documented as a key per record in the batch with `0` for "no version yet" |
| `sync/domain/http_sync_transport.dart` | pass it through to `PushRequestDto` |
| `sync/domain/mock_sync_transport.dart` | accept and ignore it — it stores nothing, so nothing can race |
| `sync/domain/outbox_hold.dart` | `const String recordVersionMoved` beside `refusedWholeRequest`, documented as the one server code that is **not** permanent; `errorType`'s doc no longer says it only accompanies `rejectedPermanently` |
| `sync/data/sync_repository.dart` | `headSeqsOf(Iterable<String>) -> Future<Map<String, int>>`, mirroring `minWriteOf` |
| `sync/domain/sync_engine.dart` | `_pushQueued` builds the expectations from the released rows and hands them to `_deliver`; `_holdRejected` maps `recordVersionMoved` to `OutboxHold.conflict`; `_reportInboundFork`'s message and doc say what an occurrence now means |
| `test/sync/*` | the fakes gain the parameter; the cases below |

The expectations are read **after** `_gate` returns, from the same
`record_heads` rows the gate read. A record with no head names `0` — this
device believes the account has no version of it, and if the account does,
the push is refused, which is correct.

### Documentation

| file | what changes |
| --- | --- |
| `doc/adr/0027-fork-detection-and-resolution.md` | a dated revision: the gate is enforced by the account rather than extended by the writer; §2's "the overwritten side is recoverable from retained history, which is F013's job" retired — the anomaly is reported and never repaired; `binds` gains `backend/.../sync/SyncService.kt` and `doc/architecture/wire-contract.md`, each supported by a sentence in that revision |
| `doc/architecture/wire-contract.md` | a section beside "A push is atomic per record": what a push claims, the `0` convention, what an absent claim means, and the trap below |
| `doc/architecture/sync-loop.md` | the gate list gains "or the server said so"; the **Forks** section's inbound paragraph stops promising recovery and says reported-never-repaired; the **Convergence** paragraph says the wire stays linear because the account enforces it, not because writers cooperate |
| `doc/architecture/versioning.md` | one sentence: a client that names no expectation is checked against none, which is why the field did not bump the floor |
| `frontend/doc/architecture/outbox-gate.md` | the `conflict` bullet: it now has two sources, this device's head comparison and the server's refusal |
| `backend/doc/architecture/api.md` | the push section: the claim, the formula, and why replay still works |

**The trap** (`doc/architecture/traps/schema.yml` shape, on
`wire-contract.md`, binding `backend/.../sync/**` and
`frontend/lib/sync/**`): *a stale expectation must not refuse the pusher's
own replay.* It is the one thing here that a reader would get wrong — the
obvious implementation compares the expectation against the record's newest
`seq`, which breaks the idempotent-retry guarantee the moment a batch is
retried after its answer was lost.

## Task Checklist

1. **Backend wire.** `PushRequest.expectedSeqByRecordId`, the
   `record_version_moved` constant, the `field` doc.
2. **Backend query.** The `exists` query on `SnapshotsRepository`, with its
   doc naming the two exclusions and why each is there.
3. **Backend check.** `refusedRecords` gains the expectation branch, after
   the shape faults; `push` passes the account id. Confirm by reading that
   nothing moved above `snapshots.lockAccount`.
4. **Backend tests**, in `SyncApiTest`:
   - a push naming the record's newest version is stored
   - a push naming a version another device replaced is refused, with
     `record_version_moved` and no field
   - the refusal names every snapshot of that record's group
   - a refused record leaves every other record of the batch stored
   - a first version names `0` and is stored
   - naming `0` for a record that already has a version is refused
   - a chain of one device's own versions is stored in one batch
   - a partly-stored batch replayed verbatim is still stored and allocates
     nothing new
   - a push that names no expectation at all is stored, as an old client's is
   - a purged record's tombstone does not refuse a push that follows it
5. **Frontend wire.** DTO, `build_runner`, transport signature, HTTP
   transport, mock transport, the five test fakes.
6. **Frontend read.** `SyncRepository.headSeqsOf`.
7. **Frontend push.** `_pushQueued` builds and passes the expectations.
8. **Frontend refusal.** `_holdRejected` branches on the reason;
   `recordVersionMoved` becomes `OutboxHold.conflict` carrying the server's
   code as the row's error type, with a log line naming the record.
9. **Frontend report.** `_reportInboundFork`'s doc and message.
10. **Frontend tests**:
    - a push names each record's head `seq`, and `0` for a record with no
      head (`sync_engine_test.dart`)
    - a record refused for racing is held as `conflict`, not
      `rejectedPermanently` (`outbox_gate_test.dart`)
    - the next flush pulls the winning version and the branch becomes a
      conflict copy — the whole round trip, end to end
    - the request body carries `expected_seq_by_record_id`
      (`http_sync_transport_test.dart`)
    - two devices race one note against a real backend and both sides
      survive (`test/integration/live_backend_sync_test.dart`, which skips
      itself when no backend is running)
11. **Smoke test.** One HTTP check for the refusal.
12. **Docs and the ADR revision**, in this same pass.
13. **The gate below.**

## Boundaries

- **`SyncService.push`'s ordering does not change.** The batch is still
  walked once in request order, refused records stepped over, sequences
  still contiguous — `firstSeq == cursor + 1` is what echo suppression
  rests on (`PushResponse`'s doc, ADR-0012). The check happens before any
  storing, in `refusedRecords`, and reads nothing while the batch is being
  written.
- **Nothing reads inside `content_json`, ever** (ADR-0001). The comparison
  is over `seq` and `client_change_id`, both plaintext columns the server
  already stores. No new column, no new index on content, no logging of a
  payload.
- **Do not add a sixth `OutboxHold`.** ADR-0028 §1 says the catch never
  widens beyond the five, and a refusal for racing is `conflict` by that
  ADR's own definition.
- **Do not touch `_isFork`, `_holdFor` or `_passGate`'s structure.** The
  client-side gate keeps working exactly as it does; this task adds a second
  enforcement point, it does not move the first one.
- **Do not touch `RecordGateway.resolveFork`, `NoteService._writeConflictCopy`
  or anything downstream of them.** Keep-both is the resolution this refusal
  routes into, unchanged. `F013` landed on main on 2026-08-21 (`7d91616`)
  and owns the review surface, `copy_cause` and everything that replaced the
  rewritten title; `F061` owns what a delete says about copies. Neither is
  in scope.
- **Do not bump `apiVersion` or touch `ApiVersionFilter`.** The field is
  additive by construction, which is the point of the empty-map default
  (ADR-0029 §1).
- **Do not make the expectation mandatory** for any client, whatever it
  declares. An absent claim means "unchecked", and that is the whole
  compatibility story.
- **Do not count tombstones**, and do not otherwise change what a purge and
  a push do to each other. ADR-0013 owns deletion.
- **Do not extend the server's answer beyond the reason code.** No "the
  current seq is N" hint in the rejection: the client learns the number by
  pulling, which it is about to do anyway, and a hint would be a second way
  to learn a fact with no second consumer.
- **`_reportInboundFork` stays.** It is defence in depth against a client
  without the check, and this task changes what it *means*, not whether it
  runs.

## Definition of done

```sh
cd backend  && ./gradlew test                 # green, including the new cases
cd frontend && fvm dart run build_runner build --delete-conflicting-outputs
cd frontend && fvm dart format .
cd frontend && fvm flutter analyze            # no issues
cd frontend && fvm flutter test               # green
```

By hand, against a running stack (`cd backend && docker compose up --build -d`):

```sh
cd backend  && python3 tool/smoke_test.py     # every check passes
cd frontend && fvm flutter test test/integration/live_backend_sync_test.dart \
    --dart-define=KEEPCLONE_SERVER_URL=http://localhost:8080
```

Read-back checks:

```sh
grep -rn "F013's job" doc/                    # returns nothing
grep -rn "recordVersionMoved" frontend/lib/sync/domain/sync_engine.dart
cairn context backend/src/main/kotlin/com/keepclone/backend/sync/SyncService.kt
```

The last one should name the new trap and ADR-0027 among what binds the
file; if it does not, the trap or the `binds` edge was not written.

## Risks

| risk | what would show it | what to do |
| --- | --- | --- |
| The expectation refuses a client's own replay, breaking idempotency | `a replayed push stores nothing new and consumes no sequence` and its partly-refused sibling fail | the batch's own change ids must be excluded from the comparison — this is the trap, write the test first |
| An empty `not in (:ids)` list makes the SQL invalid | every push fails against Postgres | a record only reaches the check because it has snapshots in the batch, so the list is never empty; assert it rather than guarding it |
| The refusal loops: refused, re-pushed, refused again | the same record refused on consecutive flushes in the live test | the pull that precedes the push moves the head, so the gate finds the fork; a record whose winning version cannot be applied is quarantined and frozen instead, so it never reaches the push. Verify both by reading `_applyOrHold` — a held version does **not** advance the head |
| Settings, which resolve a fork by pushing anyway (ADR-0027 §3), now cost a round trip | the live test's settings assertions slow or flap | expected: the second flush names the new head and the push lands. Confirm it takes one extra flush and not more |
| A stale expectation is computed before `resolveFork` runs and is wrong by the time the push goes out | a record refused immediately after a fork resolution | build the expectations **after** `_gate` returns, never inside it |
| `record_heads` has no row for a record the account does have — a device whose local state was rebuilt | that device's every push refused | it is refused once, then the pull re-establishes the head; the rejoin path already re-reads the whole log before pushing (`_flush`, `rejoinNeedsReconciling`) |
| The five test fakes drift from the real transport | analyze fails, or a fake silently ignores the new argument | the parameter is required, so the compiler names every one |

## Written against

`298cb50`, with every anchor re-checked against `main` at `7d91616` — the
`F013` merge, which landed during this preparation. It added a 2026-08-21
revision to ADR-0027 (append after it, do not collide with it) and rewrote
parts of `frontend/doc/architecture/outbox-gate.md`. The two sentences this
task has to retire both survive there: ADR-0027 §2's "which is F013's job"
and `doc/architecture/sync-loop.md`'s inbound paragraph.
