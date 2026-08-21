# Result

## Commit

```
feat(sync): let the server refuse a push that raced another device

A device reads a record's head, and the push that follows it is a
second round trip. Another device can land a version in between: the
outbox gate passes a row whose parent is genuinely stale, the server
appends it, and it overwrites text nobody ever saw. Nothing was
broken and nothing was malicious.

A push now claims, per record, the seq it believes it is superseding,
and the server refuses that record's group when another writer has
moved it since. The claim is over seq -- the server's own plaintext
column -- so a blind server learns nothing new. A refusal is the same
fact the gate finds locally, arriving from the other direction: the
row is held as a conflict and the next pass pulls, re-gates and keeps
both.

Tombstones stay out of the comparison, and so do the batch's own
change ids, which is what keeps a replayed push storable. A client
that claims nothing is checked against nothing, so the field is
additive and the API floor did not move.

Closes B022
```

## Summary

The outbox gate (ADR-0027 §2, built by `B010`) was a courtesy the writer
extended. It is now a rule the account enforces.

`PushRequest` gains `expected_seq_by_record_id`, a map beside `snapshots`:
one key per record, whose value is the `seq` the pushing device believes is
that record's newest, and `0` for a record it believes the account has none
of. Under the advisory lock `push` already takes, and before anything is
stored, a record is refused when the log holds a non-deleted version of it
above the named `seq` that this batch did not write.

The three parts of that formula are each load-bearing, and a reviewer should
check them in this order:

- **shape faults first** (`SyncService.refusedRecords`) — a snapshot the
  server will never accept must not be answered with "try again with a
  fresher number";
- **`deleted = false`** — counting a tombstone would refuse an edit from a
  device that has not pulled the deletion, and that edit is then dropped for
  good when the tombstone arrives;
- **the batch's own `client_change_id`s excluded** — this is the trap. The
  obvious implementation compares against the record's newest `seq`, which
  breaks idempotent retry the first time a client loses an ack.

On the client the refusal maps to `OutboxHold.conflict`, not
`rejectedPermanently`: no sixth hold, no new sentence on the records screen,
and the next flush pulls the winner, recomputes the same fork against it and
keeps both through the path `F013` already owns.

## Changes

### Backend

| file | what it now does |
| --- | --- |
| `sync/dto/SyncDtos.kt` | `PushRequest.expectedSeqByRecordId`, defaulting to an empty map; `RECORD_VERSION_MOVED`; `RejectedSnapshotDto.field`'s doc covers a refusal no field is at fault for |
| `sync/SnapshotsRepository.kt` | `hasVersionAbove(...)` — one `select exists`, with both exclusions and why each is there; asserts its exclusion list is never empty rather than guarding it |
| `sync/SyncService.kt` | `refusedRecords` takes the account and the whole request, shape faults first and the expectation second; `movedPast` is the one call into the query |
| `sync/SyncApiTest.kt` | eleven cases (below) |
| `tool/smoke_test.py` | check `9b` — a push naming a replaced version is refused by name, and lands once it names the version that won |

### Frontend

| file | what it now does |
| --- | --- |
| `sync/data/dto/sync_dtos.dart` | `PushRequestDto.expectedSeqByRecordId`, serialised as `expected_seq_by_record_id` |
| `sync/domain/sync_transport.dart` | `push` takes `{required Map<String, int> expectedSeqByRecordId}`; required, so the compiler named every fake |
| `sync/domain/http_sync_transport.dart` | passes it through |
| `sync/domain/mock_sync_transport.dart` | accepts and ignores it — nothing else writes to that store |
| `sync/domain/outbox_hold.dart` | `recordVersionMoved`, documented as the one server code that is not permanent; `OutboxHold.conflict` gains its second source; `errorType` no longer claims to accompany only `rejectedPermanently` |
| `sync/data/sync_repository.dart` | `headSeqsOf(Iterable<String>)`, mirroring `minWriteOf` |
| `sync/domain/sync_engine.dart` | `_expectationsFor` builds the claim from `record_heads` **after** the gate has run; `_deliver` carries it; `_holdRejected` branches on the reason and logs a race at info, not warning; `_reportInboundFork` says what an occurrence now means |

### Documentation

| file | what changed |
| --- | --- |
| `doc/adr/0027-...md` | a 2026-08-21 revision: the gate is enforced by the account; §2's "recoverable from retained history, which is F013's job" retired in favour of reported-never-repaired; `binds` gains the backend push path and the wire contract |
| `doc/architecture/wire-contract.md` | **A push names what it supersedes**, and the trap **A stale expectation must not refuse the pusher's own replay**, binding `backend/.../sync/**` and `frontend/lib/sync/**` |
| `doc/architecture/sync-loop.md` | the flush diagram; the gate's `conflict` bullet has two sources; the Forks section states the enforcement and drops the recovery promise; Convergence says the wire stays linear because the account enforces it |
| `doc/architecture/versioning.md` | why a field the server checks only when a client sends it does not move the floor |
| `frontend/doc/architecture/outbox-gate.md` | `conflict` has two sources and one meaning; every server reason but this one is permanent |
| `frontend/doc/architecture/sync-engine.md` | the flush diagram named a `push` signature that no longer exists |
| `backend/doc/architecture/api.md` | the claim, the three exclusions, and why it is not a security control |

## Tests

```
cd backend  && ./gradlew test                     BUILD SUCCESSFUL
cd frontend && fvm dart run build_runner build    285 outputs
cd frontend && fvm dart format .                  clean
cd frontend && fvm flutter analyze                No issues found!
cd frontend && fvm flutter test                   All tests passed (1397, 1 skipped)
```

**Backend**, all in `SyncApiTest`:

- a push naming the record's newest version is stored
- a push naming a version another device replaced is refused, under
  `record_version_moved` and with no `field`
- a record refused for racing takes its whole chain with it
- a record refused for racing leaves the rest of the batch stored
- a record's first version names `0` and is stored
- naming `0` for a record that already has a version is refused
- a device's own chain of two versions is stored in one batch
- **a push replayed after its ack was lost is still stored** — the trap
- replaying a partly stored batch names the same expectations and still
  allocates nothing
- a push that names no expectation is checked against nothing
- a tombstone does not refuse a push that follows it

**Frontend**:

- `sync_engine_test.dart` — a push names each record's head `seq`, and `0`
  for a record with no head; and the whole round trip: a version that lands
  mid-push still keeps both sides
- `outbox_gate_test.dart` — held as `conflict` and not
  `rejectedPermanently`, carrying the server's code; the next pass resolves
  it and the rows leave; the branch never reaches the record it forked; the
  rest of the batch is delivered
- `http_sync_transport_test.dart` — the request body carries
  `expected_seq_by_record_id`

Both engine fakes now enforce the check the way the backend does, so every
existing test in those files is running against it too.

**By hand, against a running stack.** The shared `:8080` stack belongs to
the main checkout and other worktrees, so an isolated one was built from this
branch instead:

```sh
cd backend && BACKEND_PORT=8090 docker compose -p keepclone-b022 up --build -d
cd backend && python3 tool/smoke_test.py --base-url http://localhost:8090
    # 75/75 checks passed, including 9b
cd frontend && fvm flutter test test/integration/live_backend_sync_test.dart \
    --dart-define=KEEPCLONE_SERVER_URL=http://localhost:8090
    # 12/12, including "a note raced between two devices keeps both sides"
```

That live case forces the interleaving with a decorator around the real
transport — both requests are real ones against the real server — and asserts
device A's row is held as `conflict` with `record_version_moved` before the
next pass turns it into a copy that reaches device B. The isolated stack is
still up; `docker compose -p keepclone-b022 down -v` removes it.

**It is the first case in that file that needs a same-revision server**, so
it begins with a probe: two raw-HTTP pushes that ask whether the backend
enforces the claim, and `markTestSkipped('… predates the push claim')` if it
does not. That is why the plain `fvm flutter test` above reports one skip —
the shared `:8080` stack is older than this branch. The probe speaks raw HTTP
rather than going through the device's transport on purpose: one that went
through the client would also stand down when the *client* stopped sending
the claim, and that is the regression this file exists to catch.

**Read-back:**

- `cairn adr check`, `cairn arch check` — no findings
- `cairn context backend/.../SyncService.kt` names ADR-0027 and the new trap
- `grep -rn "F013's job" doc/adr/` — empty. The one remaining hit in the
  repository is `doc/design-notes/2026-08-20-one-conflict-algorithm.md:171`,
  the `adr_revisions_owed` entry quoting the sentence this task retires; a
  design note is dated thinking and was left alone.

## Documentation

Updated in this pass: the seven files above. Deliberately left alone:

- `record_attention_text.dart` — its `conflict` sentence ("waiting behind a
  newer version of the record") is already true of a server-reported one, and
  the plan's boundary was no sixth hold and no new sentence.
- `doc/adr/0028-outbox-gate.md` — the five reasons are unchanged and §1's
  "the catch never widens beyond these" still stands.
- `doc/adr/0029-api-version-negotiation.md` — the field is additive by
  construction, so nothing about the floor changed.
- `doc/design-notes/2026-08-20-one-conflict-algorithm.md` — dated thinking.

## Follow-up

- **A root refused for racing is not copied.** A row with a null parent is
  not a fork by `_isFork`, so a record this device believes is new, refused
  because the account already has one, is released on the next pass and
  appended on top. Same outcome as before this task, and for a v4 id
  collision it is arguably right — but it is the one refusal that does not
  end in keep-both, and nothing says so outside this file.
- **`B023`** (stop a lost ack forking a device against its own write) sits in
  the same push path and was untouched.
- The server still answers only with a reason code, never with the `seq` the
  record actually reached. That was a boundary, not an oversight: the client
  learns the number by pulling, which it is about to do anyway.
