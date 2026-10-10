# B162 plan

## Open to veto

Prepared under a lead; the maintainer was not in the session. Each row
is a default taken; the lead or the maintainer may overturn it.

```yaml
1:
  chosen:   an unnamed note that may have been stored ends as B158 ends
            any purged note with an edit owed - a copy under a new id,
            with the deleted_elsewhere notice
  rejected: forget it, as Keep would
  why:      the device cannot tell "stored, answer lost" from "never
            arrived"; forgetting loses a note nobody else saw in the
            second case. ADR-0013 r4 (the maintainer's preference):
            never silently discard, never silently undo a delete
2:
  chosen:   core only; no wire or server change
  rejected: the server keeps the change ids of purged records for
            good and answers a replay of one as "stored, then deleted"
  why:      only that reaches Keep, but it is the permanent trail
            ADR-0013 rejected by name, it revises tombstone collection
            (ADR-0003, ADR-0013), and it needs a design round
3:
  chosen:   a per-record flag, push_unanswered, set in the transaction
            before a push goes out, for every record with a row in it
  rejected: set it when the answer fails; or flag the outbox row
  why:      set before sending, a process killed mid-push still leaves
            it; one flag per record is what the per-note mark reads
4:
  chosen:   the flag clears when an answer says either way: any 2xx or
            4xx status, 500, 503 or 507
  rejected: clear only on an ack
  why:      a refusal is the server saying it did not store the row
5:
  chosen:   it stays on no status at all (headers or body lost) and on
            502 or 504
  rejected: every 5xx keeps it
  why:      502 and 504 are what a gateway sends when it lost the
            backend's answer; the backend's own 5xx come before or
            instead of a store. Keeps B158's guard that a copy
            answered 503 is kept and sent
6:
  chosen:   a push that made no connection (no route, refused, TLS
            failed, the connect bound expired) leaves each flag as it
            was before that push
  rejected: treat it as "may be stored"
  why:      a phone offline for months would turn every note its exit
            flush tried to send into a copy with a notice after a
            rejoin
7:
  chosen:   Unreachable gains a third variant, NotConnected, which the
            native adapter returns for a reqwest connect error
  rejected: a connectivity probe, or reading the pass's earlier answers
  why:      the adapter is the one place that knows; every other
            caller reads NotConnected as it reads BeforeHeaders
8:
  chosen:   no drained pull clears the flag
  rejected: clear every flag when a pull drains
  why:      not needed - a stored row's echo sets delivered_version,
            which marks the note anyway; a row never stored is pushed
            again and answered
9:
  chosen:   no live test
  rejected: a live case on a stack
  why:      the wire fact (a replay after a collected purge is stored
            anew) is read off the backend and shown by B158's live
            case; a lost answer cannot be produced live without a
            fault injector
10:
  chosen:   no ADR edit in this task (the lead's decision: an ADR
            changes only on the maintainer's word). RFC022 asks the
            maintainer for a dated revision of ADR-0013 saying which
            notes its set difference counts; this task's work stands
            either way
  rejected: a dated ADR-0013 revision inside this task
  why:      its "A record it has never seen on the server is a note
            made here and not yet pushed" is false for a push sent
            without an answer, and only the maintainer words an ADR
11:
  chosen:   the fake's lose_next_push_answer stores, then loses the
            body (AfterHeaders), instead of answering 503
  rejected: keep the 503
  why:      under row 5 a 503 says "not stored"; the fake must not give
            a status the backend cannot give after a store
12:
  chosen:   the fake's set_unreachable answers NotConnected
  rejected: leave it BeforeHeaders
  why:      it stands for "offline" in every test that uses it
```

Cost of row 1: a note made here, in a push that never reached the
server, whose device then had no further pass before it was signed out,
comes back after the rejoin as a copy with a notice that says it was
deleted elsewhere, which is not true. Its content is intact. It needs
the same rare order of events as the bug itself.

## Analysis

What the code does at 061fb618:

```yaml
core/crates/keepclone-sync/src/rejoin.rs:
  rejoin: cursor 0, signed-out forgotten, store::await_reread, in one
  transaction
core/crates/keepclone-sync/src/store.rs:
  276-296  await_reread marks notes (absence_is_delete types) with
           delivered_version IS NOT NULL AND tombstoned = 0
  50-91    RecordRow; the column list; awaiting_reread is read and
           written only by the four functions that name it
core/crates/keepclone-sync/src/push.rs:
  50-57    push returns at once while any note is marked
  191-200  deliver: builds the batch request and parks the pass; the
           one place every push goes out (first send, a full
           account's checkpoints, a checkpoint sent again)
  204-237  push_answered: reads the raw Answer through
           record_answer_of; Ended (no answer, 5xx, 401, 426) returns;
           Refused holds the whole request; Answered runs record_ack
  250-290  record_ack: retire sets delivered_version for each stored
           row
core/crates/keepclone-sync/src/pass.rs:
  641-717  apply_page clears the mark of each row's record;
           settle_the_reread runs apply_tombstone on each note still
           marked, on the empty page only
core/crates/keepclone-sync/src/apply.rs:
  apply_tombstone: a note owing an edit (due_at or outbox rows), not
  in this device's trash, becomes a copy with deleted_elsewhere
core/crates/keepclone-sync/src/ports.rs:
  193-200  Unreachable { BeforeHeaders, AfterHeaders }; BeforeHeaders
           covers a refused connection and a bound that expired after
           the request went out alike
core/crates/keepclone-sync/src/http/native.rs:
  56-70    exchange: bounded() drops the reqwest error, so a connect
           failure and a timeout both become BeforeHeaders
core/crates/keepclone-sync/src/http.rs:
  221-250  stop_or_response: BeforeHeaders -> Ended(Unreachable),
           AfterHeaders -> BodyLost
core/crates/keepclone-storage/src/migrations.rs:
  latest step 0011
core/crates/keepclone-sync/tests/support/fake_server.rs:
  717-720  lose_next_push_answer: stores, then answers 503
  617-619  set_unreachable: BeforeHeaders
backend (read only):
  SyncService.kt 344-356 and V1__init.sql 148: a replay is found by
  its client_change_id on the stored row; the purge deletes the row,
  collection deletes the tombstone, and a replay after both is stored
  as new
```

A note whose first push was stored with the answer lost has an owed
outbox row, `delivered_version` empty, `created_here` set: the same
row as a note never sent. Nothing the device keeps today tells them
apart, and after a collected purge nothing the server keeps does.

## Implementation Strategy

The device records what it does not know. Before a push goes out, each
record with a row in it is flagged "may be stored". An answer that
says either way clears it; no answer, or a gateway's 502 or 504, keeps
it; a push that made no connection puts each flag back as it was. The
rejoin marks a note that has the flag as it marks one with
`delivered_version`. From there B158's machinery runs unchanged: a
re-read that names the note clears the mark (a stored row's echo also
retires the outbox row); one that drains without naming it ends the
note, and the owed row makes it a copy with the notice.

Shapes rejected on the way, beside the veto table:

- Mark every note with an owed row at a rejoin. A note written while
  signed out would become a copy with a false notice: B158's
  `a_note_the_account_purged_while_this_device_was_away_is_forgotten`
  forbids it.
- Push the doubtful rows before the re-read settles, to let the server
  answer. After a collected purge the server stores them, which is the
  bug.

## Files to Modify

- doc/architecture/sync-loop.md, "A device that rejoins starts the log
  over": its last sentence ("only those the account stored") is false
  after this task; restate it (added by the lead on RFC022's review).

```yaml
core/crates/keepclone-storage/src/migrations.rs:
  0012: sync_records.push_unanswered INTEGER NOT NULL DEFAULT 0, with
  the comment the other steps carry
core/crates/keepclone-storage/tests/storage.rs:
  the migration-step tests, as B158 did for 0008
core/doc/architecture/storage.md:      the migration list
core/crates/keepclone-sync/src/ports.rs:
  Unreachable::NotConnected, documented: no connection was made, so
  the server cannot have read the request
core/crates/keepclone-sync/src/http/native.rs:
  keep the reqwest error long enough to return NotConnected for a
  connect error
core/crates/keepclone-sync/src/http.rs:
  stop_or_response reads NotConnected as it reads BeforeHeaders
core/crates/keepclone-sync/src/store.rs:
  the flag's functions (set for a batch, clear for a batch, restore);
  await_reread also marks a flagged note; the module doc's table
core/crates/keepclone-sync/src/push.rs:
  deliver sets the flags in a transaction before parking; the Push it
  parks remembers which records it newly flagged; push_answered
  clears, keeps or restores by the answer (veto rows 4 to 6)
core/crates/keepclone-sync/src/pass.rs:
  only if Out::Push needs the extra field
core/crates/keepclone-sync/src/rejoin.rs:
  the doc comment names the second kind of note it marks
core/crates/keepclone-sync/tests/support/fake_server.rs:
  veto rows 11 and 12
core/crates/keepclone-sync/tests/rejoin.rs:
  the cases below
core/doc/architecture/sync.md:
  the tables section (the column); the rejoin trap: the sequence, the
  flag, its cost; the paragraph that says a lost-ack note is not
  marked goes
core/doc/architecture/account.md:    the rejoin rows say which notes
doc/architecture/deletion.md:        the Resurrection paragraph names
                                     the doubtful note
doc/adr/0013-deletion-via-tombstone-and-purge.md:
  a dated revision, by doc/adr/00-RULES.md
```

## Task Checklist

1. Check the assumptions below against the tree.
2. Write the rejoin case first and see it fail at the base.
3. Port: `NotConnected`, the native adapter, the classifier, the fake.
4. Migration 0012 and its storage tests.
5. The flag: set in `deliver`, cleared, kept or restored in
   `push_answered`; `await_reread` reads it.
6. The cases below, each shown to fail without what it guards.
7. Docs and the ADR-0013 revision; `cairn adr check`.
8. The core gates.

### What the tests must prove

Each is a claim; the executor picks the setup and the mutation.

- The sequence in the description ends with no row under N's id on the
  server after the rejoin, and with a copy of N with the
  `deleted_elsewhere` notice on the laptop. Fails at the base.
- A note whose push made no connection pushes under its own id after a
  rejoin, with no notice.
- A note whose push was answered with a refusal, or a 503, is not
  marked by a later rejoin: it pushes under its own id, no notice.
- A push whose process ended before the answer leaves its records
  flagged (a pass cancelled, or dropped, while the push is out).
- A push that made no connection after an earlier unanswered one
  leaves the earlier flag standing.
- A flagged note that the re-read names is kept, its row retired by
  the echo.
- The native adapter returns `NotConnected` for a refused connection
  and not for a server that accepts and then says nothing
  (`tests/request_bounds.rs` is where the adapter is driven).

## Boundaries

- **Do not touch the server, the wire contract or a binding.** The fix
  is core only (veto row 2); the Flutter binding and the wasm binding
  see none of `Unreachable`.
- **Do not change what `settle_the_reread` or `apply_tombstone` do.**
  The copy, the trash rule and the notice are B158's and ADR-0013's;
  this task changes only which notes are marked.
- **`awaiting_reread` stays inside its four functions** (the rejoin
  trap's rule). The new flag gets functions of its own; `RecordRow`
  and `save_record` neither carry nor write either column, so an
  upsert cannot clear the flag by accident.
- **Do not change the push guard** (`push.rs` 55): nothing goes while
  a note is marked.
- **Do not change how a pass ends on `NotConnected`.** It is
  `PassOutcome::Unreachable`, as `BeforeHeaders` is; the status the
  person sees must not change.
- **Account records stay out**: `await_reread` keeps its
  `absence_is_delete` filter.
- **Do not change the request bounds** (`RequestBounds`, the phase
  rules in sync.md's "Every request is bounded by phase"): B211 and
  B214 are open there.

## Definition of done

Product checks (`doc/toolbox.md`):

```sh
cd core && cargo fmt --check
cd core && cargo clippy --all-targets -- -D warnings
cd core && cargo test
cairn adr check
```

Assumptions about the tree, checked before the first edit:

- `deliver` in `push.rs` is the only function that builds a push
  request.
- `Unreachable` is matched only in `http.rs`'s `stop_or_response`;
  elsewhere it is constructed (the fake, the engine's and the
  facade's test fakes).
- No binding re-exports `Unreachable`.
- The latest migration step is 0011.
- `lose_next_push_answer` is used in `tests/convergence.rs`,
  `tests/rejoin.rs` and `tests/server_states.rs`, and nowhere else.
- `apply_tombstone` counts a queued outbox row as an owed edit.
- `reqwest::Error::is_connect` is true for a refused connection, a
  failed TLS handshake and an expired connect timeout.

## Risks

- **Tests that assert a pass outcome after `lose_next_push_answer`**
  change from `ServerUnavailable` to `Unreachable` under veto row 11.
  Shows as a failing assertion in one of the three files; the test's
  claim decides whether its expectation moves.
- **A `request_bounds.rs` case asserts `BeforeHeaders` for what is a
  connect failure.** Shows when the adapter changes; the case moves to
  `NotConnected` if its server never accepts.
- **The outer headers bound expiring during the connect** comes out as
  `BeforeHeaders`, so "may be stored". The cost is row 1's false
  notice, never a lost note.
- **A flag set on a record deleted here** is harmless: `await_reread`
  skips tombstoned rows, and `forget_record` takes the row.

## Noticed

- The sibling in the description (the same lost answer with the
  tombstone still alive brings N back as a copy) is the same root and
  needs a wire change; reported to the lead, not filed.
