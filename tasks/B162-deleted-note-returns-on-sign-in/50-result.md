# B162 result

## Commit

ce7a63db on the task branch `fix/B162-deleted-note-returns-on-sign-in`:
one commit on f35f1335, made by the executor with the lead's permission.
The lead's brief took over the commit, the status changes and
`roady task review`; the store is not committed here.

```text
fix(sync): keep a note deleted elsewhere from coming back after a rejoin

A note made here whose push the server stored, with the answer lost
before the server signed the device out, looked never sent. Once
another device deleted it for good and its tombstone was collected,
the rejoined device pushed it again and the server stored it as new:
the deleted note came back on every device under its old id.

Each push now flags its records before it goes. An ack clears the
flag; any other status, or a push that made no connection, puts back
only the flags that push set. A rejoin judges a flagged note as it
judges a stored one, so an unnamed one comes back only as a copy with
the notice.

Closes B162
```

## Summary

- Migration 0012 adds `sync_records.push_unanswered`.
- `deliver` (`push.rs`) flags every record of a batch in a transaction
  before the push is parked, and remembers which records it newly
  flagged (`Out::Push.flagged`).
- `push_answered` reads the raw answer (`Heard`):
  - An ack clears the flag of every record in the batch, inside
    `record_ack`'s transaction. The batch carries each record's queued
    rows again, and the server answers a replay with its seq.
  - Any other status except 502 and 504, or `NotConnected`, clears only
    the flags this push set. A flag an earlier unanswered push left
    stands, because the answer says nothing about that push.
  - No status, a lost body, 502 or 504 leave every flag.
- `Unreachable::NotConnected` is new. The native adapter returns it for
  a reqwest connect error; `stop_or_response` reads it as
  `BeforeHeaders`, so the pass outcome a person sees is unchanged.
- `store::await_reread` also marks a note with the flag. B158's
  settle, tombstone and copy code is unchanged.
- Fake server: `lose_next_push_answer` stores and then loses the body
  (veto row 11); `set_unreachable` answers `NotConnected` (row 12).

## Acceptance Criteria

```yaml
1 the sequence ends with no row under N and a copy with the notice; fails at the base:
  evidence: tests/rejoin.rs a_note_whose_push_went_unanswered_returns_only_as_a_copy
  shows: passes on the branch. Run at 0119513b (test added, nothing else)
    it fails on "a row was stored under the purged id". Mutation M1
    (await_reread ignores the flag) fails it the same way.
2 a note whose push never connected, or was never tried, pushes under its id, no notice:
  evidence:
    - rejoin.rs a_note_whose_push_never_connected_is_sent_under_its_id_after_a_rejoin
      (mutation M2: NotConnected kept as "may be stored" fails it)
    - never tried: B158's a_note_the_account_purged_while_this_device_was_away_is_forgotten
      (its note written while signed out) still passes
    - request_bounds.rs a_refused_connection_is_one_never_made,
      a_failed_tls_handshake_is_a_connection_never_made, and
      an_upload_to_a_route_that_never_connects_ends_within_the_connect_bound
      (now NotConnected) show the adapter's side; mutation M7 (never
      NotConnected) fails all three. a_server_that_never_answers_is_unreachable_within_the_bound
      still answers BeforeHeaders.
3 a note whose push the server answered (stored or refused) is judged as today:
  evidence:
    - rejoin.rs a_note_whose_push_was_answered_503_is_sent_under_its_id_after_a_rejoin
      (mutation M4a: every 5xx keeps the flag fails it, and B158's
      a_copy_made_before_the_sign_out_and_never_stored_is_kept_and_sent)
    - rejoin.rs a_note_whose_push_was_refused_is_kept_under_its_id_after_a_rejoin
      (400; mutation M4b: a 4xx keeps the flag fails it)
    - rejoin.rs a_note_refused_inside_an_ack_is_kept_under_its_id_after_a_rejoin
      (an envelope_invalid refusal inside an ack; mutation M9: the
      unflag line in record_ack removed fails it on "the refused note
      was judged")
    - stored: rejoin.rs a_note_whose_push_went_unanswered_and_the_account_kept_is_kept
      and B158's a_note_named_only_by_its_own_echo_is_kept (mutation M6,
      the flag read by unnamed_by_reread instead of setting the mark,
      fails both)
4 a push whose process ended before its answer counts as "may be stored":
  evidence:
    - rejoin.rs a_push_whose_pass_ended_before_its_answer_counts_as_perhaps_stored
      (the pass cancelled, and the engine dropped and the database opened
      again, each with the push stored and its answer never handed back).
      Mutation M5 (flag set only once the answer is lost, not before the
      send) fails it; run with each case first, both fail.
    - rejoin.rs a_push_never_connected_after_an_unanswered_one_leaves_the_note_doubtful
      (mutation M3: NotConnected clears every record's flag fails it)
    - rejoin.rs a_push_answered_503_after_an_unanswered_one_leaves_the_note_doubtful
      and a_sign_out_on_the_push_after_an_unanswered_one_leaves_the_note_doubtful:
      the exit flush pushes without pulling, after an unanswered push,
      and is answered 503 or 401. Mutation M8 (a status that is not an
      ack clears every record's flag) fails both on "a row was stored
      under the purged id".
5 the docs say which notes a rejoin judges and why:
  evidence: core/doc/architecture/sync.md (the rejoin trap: SD, "A push
    sent without an answer counts as stored", which answer clears the
    flag: an ack every record's, any other answer only the flags that
    push set; the cost; the tables; step 10), core/doc/architecture/account.md
    (the rejoin rows and paragraph), doc/architecture/deletion.md
    (Resurrection), doc/architecture/sync-loop.md ("A device that rejoins
    starts the log over", its false sentence restated).
  not done: ADR-0013. Veto row 10, the lead's decision; RFC022 carries it.
6 the core gates are clean:
  evidence: see Tests.
```

Mutations: each made by hand in the slot, the named tests run and seen
red, the change restored; `git diff` checked clean of them before the
gates ran.

## Changes

```yaml
core/crates/keepclone-storage/src/migrations.rs: step 0012
core/crates/keepclone-storage/tests/storage.rs: BEFORE_STEP_TWELVE in
  every older step's test; a_file_at_step_eleven_gains_the_unanswered_push_flag_on_no_record
core/crates/keepclone-sync/src/ports.rs: Unreachable::NotConnected
core/crates/keepclone-sync/src/http/native.rs: connect error -> NotConnected
core/crates/keepclone-sync/src/http.rs: NotConnected read as BeforeHeaders
core/crates/keepclone-sync/src/store.rs: flag_unanswered_push,
  unflag_unanswered_push; await_reread reads the flag; module table
core/crates/keepclone-sync/src/push.rs: deliver flags; push_answered,
  record_ack and account_for_the_answer clear, keep or restore; Heard
core/crates/keepclone-sync/src/pass.rs: Out::Push carries flagged
core/crates/keepclone-sync/src/rejoin.rs: doc names the second kind of note
core/crates/keepclone-sync/src/blobs.rs: its step-9 test drops the new column too
core/crates/keepclone-sync/tests/rejoin.rs: ten cases, helpers
core/crates/keepclone-sync/tests/request_bounds.rs: two cases, one moved
core/crates/keepclone-sync/tests/convergence.rs: outcome moved (row 11)
core/crates/keepclone-sync/tests/server_states.rs: outcome moved (row 11)
core/crates/keepclone-sync/tests/support/fake_server.rs: rows 11 and 12
docs: listed under criterion 5, plus core/doc/architecture/storage.md
  (the migration list)
```

Expectations moved under veto row 11: convergence.rs
`a_push_whose_answer_was_lost_is_retired_when_its_row_comes_back` and
server_states.rs `an_edit_sealed_during_a_failing_push_stays_queued`
asserted `ServerUnavailable { status: 503 }` after
`lose_next_push_answer`; they now assert `Unreachable`. Their claims
(the row retired when it comes back; the edit stays queued) are
unchanged and still asserted. request_bounds.rs
`an_upload_to_a_route_that_never_connects_ends_within_the_connect_bound`
moved from `BeforeHeaders` to `NotConnected` (Risks, second item): its
server never accepts.

## Tests

```yaml
cd core && cargo fmt --check:                           clean
cd core && cargo clippy --all-targets -- -D warnings:   clean
cd core && cargo test --no-fail-fast:  1881 passed, 0 failed, 60 ignored
cairn adr check:                                        no findings
rejoin.rs (new cases create notes under random ids):    20 runs, 22 of 22 each
new tests: 10 in rejoin.rs, 2 in request_bounds.rs, 1 in storage.rs
```

No device step and no live test (veto row 9).

## Documentation

Updated: the five pages under criterion 5 and storage.md. Left alone:
ADR-0013 (row 10; its "A record it has never seen on the server is a
note made here and not yet pushed" is now false for a push sent without
an answer, which is RFC022's question).

## Follow-up

- The case without a sign-out (description, "The same root") stays as
  reported: it needs a wire change.

## Noticed

- On a full account, the fold into one checkpoint drops an unanswered delta's row, and the ack that then refuses the checkpoint `account_full` clears the flag although that delta may be stored. Not filed: the reviewer and the lead agree it is real in code and practically unreachable.
