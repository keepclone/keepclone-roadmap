# Let a device that owes very many changes finish its sync

# Abstract

A phone that comes back after a long time offline with very many notes
can owe 65,536 changes at once, and it sends them all as one push of
about 60 MB. The server took about 25 minutes to answer such a push in a
test, while the phone waits 10 seconds for an answer, so it gives up and
sends the whole push again on every pass. For that person sync on that
phone never finishes: the case is rare, but it does not end by itself.

# Context

## Source

Found by B135's executor. B135 made the server answer a push, a fetch
and a purge that name more than 65,535 items, instead of failing with a
500; its `50-result.md`, under Follow-up, holds the measurement below.
Nothing has shipped: no users, no production data.

## The measurement (fact)

```yaml
where: >-
  backend integration test against Postgres (Testcontainers), through
  POST /sync/push; the first version of B135's push test
what: 65,536 well-formed records in one push, all stored
answer: 200
time: 1,516.8 s, about 25 minutes
suite: the backend suite went from 5.5 to 27 minutes with it
kept: >-
  no; B135's final test sends rows malformed by shape, which the server
  refuses before storing, so the suite stays quick (2.4 s)
storage_limit_in_force: >-
  none; keepclone.account.storage.default-bytes is commented out in
  backend/src/main/resources/application.yml
```

The cause was not measured.

## Why the phone never gets the answer (fact, read in the code)

- **The core sends its whole outbox as one push.** The outbox is the
  list of changes a device still owes the server. `deliver` in
  `core/crates/keepclone-sync/src/push.rs` turns every queued row into
  one request body; `store::outbox` reads them with no limit. B135's
  plan (veto row 5) kept it that way on purpose.
- **A push waits at most 10 seconds for its answer.** A push is a record
  request (`Carries::Nothing`), so its bound is
  `RequestBounds::default().headers`, 10 s
  (`core/crates/keepclone-sync/src/ports.rs`). Only a picture upload has
  a bound that grows with its size.
- **Those 10 seconds include sending the body.** The native adapter
  (`core/crates/keepclone-sync/src/http/native.rs`, `exchange`) bounds
  the whole `send()`, which uploads the body and waits for the status.
  60 MB in 10 s needs about 6 MB/s of upload.
- **A push with no answer is sent again whole on the next pass.** So the
  same push times out on every pass.

## What the server does per record (fact, read in the code)

`SyncService.push`
(`backend/src/main/kotlin/com/keepclone/backend/sync/SyncService.kt`)
runs as one transaction, under an advisory lock on the account (a
Postgres lock taken by number, here the account's id, that serialises
pushes of one account). For each record the request names:

```yaml
refusedRecords:   # decides which records are refused, record by record
  shape:     checked in memory; no statement
  tombstone: one statement for the whole request, not per record
  position:  newestCheckpointSeq, one select; findSeq per checkpoint
             that is behind
  room:      bytesAdded, one findSeq select per snapshot;
             StorageCeiling.roomFor, which locks and reads the same
             accounts row ("for no key update") whenever bytes are added
  room_when_a_limit_is_in_force: >-
             roomFor also sums content_bytes over every row the account
             holds, and the blob figures; that grows with the account
  room_on_a_full_account: a savepoint that stores, compacts, measures and
             rolls back
store_loop:       # per snapshot, in request order
  findSeq:       one select
  nextSeq:       "update accounts set last_seq = last_seq + 1
                 ... returning", the same accounts row again
  appendSnapshot: one insert
compact:          # per checkpoint stored: its delete statements
```

So a record costs about six statements, two of them on the one
`accounts` row of the account: about 400,000 statements for 65,536
records, about 131,000 of them on that one row.

## The guess (assumption, not measured)

B135's executor guesses that the time comes from the `accounts` row:
every record updates it (`nextSeq`) and reads it again
(`StorageCeiling.roomFor`) inside one transaction. Postgres keeps every
version of a row this transaction updated until it commits, so each
later read or update may walk more old versions, and the cost per record
grows with the number of records before it. 1,516.8 s over 65,536
records is 23 ms a record on average, far more than six indexed
statements should take; that fits a cost that grows, but it is not a
measurement of one.

Not part of the measurement, but the same shape: on a deployment with a
storage limit, `roomFor`'s sum over every row of the account runs once
per record too.

## Two places a fix could live (not chosen)

- **The server's per-record work in one transaction.** Make
  `SyncService.push` cost about the same per record however many came
  before, for example by allocating sequences or checking room once per
  request rather than once per record. This shortens the server's time;
  it does not shorten sending 60 MB.
- **A page size on the core's push.** Send the outbox in pages of a
  bounded number of rows or bytes, one push per page, each acknowledged
  before the next. This bounds the body and the server's transaction;
  it touches the core's push and its answer handling, and the wire
  contract only if the server must state a page limit.

The two do not exclude each other. The fact that the 10 s include
sending the body bears on the choice: on a link slower than about
6 MB/s of upload, a faster server alone does not get a 60 MB push
answered in time.

## Placement

Placed in no milestone. v2.1's goal admits a found task only if it loses
data or blocks a task already there; it also names "nothing lost or
stuck for good". The lead proposes v2.1 if the maintainer reads "sync
never finishes" as the goal's "stuck for good"; otherwise a later
milestone.

## Open questions

- **What the 25 minutes are made of.** Measure before choosing: time per
  record at, say, 1,000, 10,000 and 65,536 records, and which statement
  grows.
- **Where the fix lives**: the server, the core's push, or both (above).
- **Whether the server's work is kept after the phone gave up.** The
  server likely runs the push to its end and commits; the next push is
  then a replay (every change id already stored), which takes a cheaper
  path in `store`. Whether a replay of 65,536 records is answered within
  10 s was not measured, and does not matter on a link too slow to send
  the body in 10 s.
- **Whether a slow link widens the case.** The same 10 s bound covers
  the upload, so a far smaller push may never be answered on a slow
  link: at 125 kB/s of upload, any push body over about 1.25 MB. This
  was read in the code, not observed. Whether this task covers it, or
  it is filed apart, is for preparation.

# Goal

A device that owes 65,536 or more changes, on a link a phone has, gets
every one acknowledged and ends its sync pass normally, with the bounds
the core uses by default.

# Acceptance Criteria

- The cause of the 25 minutes is measured and written in the task's
  result: which statements grow, and how time per record changes with
  the number of records.
- A test that drives the real boundary (the server through
  `POST /sync/push` against Postgres, or the core against the server)
  has 65,536 well-formed records end acknowledged within the time the
  core's default bounds allow each request.
- The backend suite does not grow by minutes: the test above runs in
  seconds.
- Whatever changes, every decision it touches stays intact: sequences
  in request order with no holes (ADR-0012), a push atomic per record
  (ADR-0028), the storage limit checked under the account's lock
  (ADR-0035), and the server never reading `content_json` (ADR-0001).

# Evidence

- B135's `50-result.md`, Follow-up: 1,516.8 s for one push of 65,536
  stored records; the suite at 27 minutes with that test.
- `core/crates/keepclone-sync/src/push.rs` (`deliver`) and
  `core/crates/keepclone-sync/src/store.rs` (`outbox`): one push holds
  the whole outbox.
- `core/crates/keepclone-sync/src/ports.rs` (`RequestBounds::default`,
  `headers_for`) and `core/crates/keepclone-sync/src/http/native.rs`
  (`exchange`): 10 s for a push, sending included.
- `backend/src/main/kotlin/com/keepclone/backend/sync/SyncService.kt`
  (`push`, `refusedRecords`, `chargeFor`, `store`) and
  `backend/src/main/kotlin/com/keepclone/backend/account/StorageCeiling.kt`
  (`roomFor`): the per-record statements listed above.
