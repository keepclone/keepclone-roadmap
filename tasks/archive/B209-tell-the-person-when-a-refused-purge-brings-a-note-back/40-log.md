
- 2026-10-09 lead: the preparer reported two signals. H1, in its words: "the RFC's 400 case never happens ... Sending that delete again after the refetch is unsafe". Filed as RFC005, which blocks B209; the plan is written for its option A. H2, ADR-0013's wording: RFC001's answer authorises the reword ("B209 ... rewords ADR-0013's 2026-10-07 revision"), so the lead takes the plan's draft as the default, open to veto; the maintainer reads the landed words at the accept. B209 stays at backlog until RFC005 is answered.

- 2026-10-09 lead: preparer signal "B209 cannot start until F153 lands ... adding F153 to depends_on is yours to decide" — lead added F153 to depends_on; no RFC.
- 2026-10-09 lead: preparer signal "V9 rewords an older revision entry in place ... the maintainer may want to see it at the accept" — RFC001 authorises that form; the ADR text is drafted in the task and named in 50-result.md for the maintainer; no RFC.

## Execution

Cut from main `e5d8095f` (F153 landed), in slot agent2, under a lead:
the lead started the task and takes over `roady task review` and the
commit in this repository's branch.

Assumptions, checked at `e5d8095f` before the first edit:

- `fetched` the one place a refused record is applied back,
  `forget_refused_deletes` the one place `returning` is built: held.
  `fetched` also serves the bootstrap's fetch, with `owed` empty, so
  `returning` is empty there.
- `received_records` taken only by `strip_purged_after_pull`: held.
- `record_events` builds a record step's events, `pulled` the flush's,
  `start_and_announce` replays the stored notices: held.
- No exhaustive `match` on `CoreEvent` outside `keepclone-core`
  (`actor.rs` and the example build or `find_map` with a wildcard;
  wasm names none); every Dart switch on it has a default or tests one
  variant (`sync_running.dart` has `default`): held.
- The flush drives the same steps: held, with a detail the plan did not
  name. `ExitFlush` sends no record deletes at all, and it pulls (and so
  refetches) only when the last pull is older than
  `HORIZON_MILLIS - EXIT_WITHOUT_PULL_MARGIN_MILLIS` (60 days). So C10
  needs a fetch owed from an earlier pass and a flush 60 days on; the
  race file's "owed across an exit flush" arrangement never fetches in
  the flush.
- `B187`: held; the account's answer is `DeletedForever::HasUnreadChange`,
  the vocabulary's `Failure::NoteHasUnreadChange`. The three doc
  sentences are where the plan says. `account/notes.rs`
  `delete_forever`'s doc also says "with no notice (ADR-0013)": a doc
  this change makes false, edited.
- `B183`: held.
- `apply_pulled` answers true for a row it held in the quarantine, so
  the engine's set (the rows `fetched` moved) can name a record that
  only has held rows; V3's filter in the account (notes this device
  holds, `record_ids(Note)`, tombstoned excluded) is what drops it.
  A held row makes no `sync_records` row (`hold_row`).

What happened beyond the plan:

- C10 is arranged as above: the refusal lands in a pass whose pull
  finds no network (`answer_only_the_next_pulls(0)`), so the fetch is
  owed, and `Background` runs 60 days later. The race file's own
  exit-flush arrangement is kept as it was; it never fetches in the
  flush.
- V3 got a test the plan did not list: the phone's fetch brings only
  rows written under a newer key (a tablet with `device_with_a_newer_epoch`
  writes until the account holds its checkpoint), so every row is held
  and nothing is named. Without it the account's filter could be
  dropped with every test green (mutation below).
- The core test went red first on a stub (the engine's set declared and
  taken, never filled): C1, C2, C3, C6, C7, C10 red; then green.
- `Raced` replaces the race helper's tuple, so the race's events reach
  the tests; the existing four race tests and the no-copy test read it.
- `record.rs` `returned_notes` names nothing when the account's read
  fails, as `raise_notices` does; the set is taken either way. Logged
  as a choice: the note is in place, and the next command reading the
  account fails where it is answered.
- The widget test's first run failed on `pump()`: the event reaches the
  listener after the frame, so the snackbar showed only on the next
  one. The tests settle after each raise.
- A `LabelsChanged` doc line in `messages.rs` ran past 80 columns
  (a joined line); rewrapped in the same edit, since the file is
  regenerated anyway.

Mutations, each run and reverted (outputs `B209-mutation-*.txt` in
the session scratchpad):

| mutation | went red |
|---|---|
| account names every taken id, no notes filter | `a_note_back_only_as_rows_held_unread_is_not_named` |
| event raised after the status | both `…names_the_note_on_the_phone_alone` |
| engine names every owed id, rows or not | `a_fetch_that_finds_the_note_deleted_…`, `a_fetch_that_finds_nothing_left_…` |
| event raised in the flush too (`pulled`) | `a_note_an_exit_flush_fetched_back_is_named_by_the_next_pass` |
| a delete that ended (no network, 5xx) owes a fetch (`pass.rs`) | `a_delete_that_fails_for_a_while_names_nothing_and_is_sent_again` |
| shell: Open does nothing; several notes get the one-note sentence | S1, S2 |
| shell: `_heard` drops the arm | S1, S2, S3 |

Committed `bcc2a923` on the task branch under the lead's permission;
the gates on that tree are in 50-result.md. Status left to the lead.
- 2026-10-09 lead: B166 found messages.rs:132 and :229 say a retried picture "waits twice as long", false at the hour cap (the longer of twice the stall's cost and twice the last wait, capped at the hour). Fold in if this task comes back from review; else the next message change carries it.
- 2026-10-09 lead, round 1: exit back at bcc2a923, 1 finding (no test pins RFC005's rule that a 400 stays as B182 left it: making a 400 owe a fetch kept 1113 tests green), noticed V10 untested and ADR-0013 draft line 540 promising Open when several notes come back; no signal; probes ran (10 mutations, 9 red), every suite green (core 1670, mobile 1918, measure 5, bindings twice identical). Lead folds in: the 400 test, a V10 test, the messages.rs sentence from B166, and the draft line made true. Executor resumed.

## Review round 1

Answered at `85a04517` (on `bcc2a923`):

- **Finding, the 400 untested.** `FakeServer::refuse_next_record_delete_as_invalid`
  answers the next record `DELETE` 400 `applied_seq_invalid` and carries
  out nothing. `a_delete_refused_as_malformed_is_forgotten_with_no_fetch_and_no_word`
  (race file): over two passes, one `DELETE`, no `records:fetch`, no
  event, the note in neither list. Mutation, the reviewer's: `pass.rs`
  `record_delete_answered` treats `status == 400` as `record_changed` →
  the test red (`left: (1, 1)`: a fetch went); reverted.
- **V10 fold-in.** `a note back replaces the message already showing`
  (`notes_list_note_back_test.dart`): the count sentence, then the
  one-note sentence; only the second is found. Mutation:
  `removeCurrentSnackBar` dropped from `_say` → that test red; reverted.
- **B166's sentence.** `messages.rs` `SyncNow` and `TryPictureAgain`
  docs: "waits twice as long" → "waits longer each time … until its wait
  is the longest" (true today, where the waits cap at
  `LONGEST_WAIT_MILLIS` and `LONGEST_STALL_WAIT_MILLIS`, and after
  B166). Bindings regenerated twice: md5 of 9 files identical; only
  `messages.dart` changed (doc comments), so the library is unchanged
  and `tool/measure` was not run again.
- **ADR-0013 draft.** "shows a short message with a way to open the
  note" → "shows a short message, with a way to open the note when one
  came back". Named in 50-result.md.
- **Nit.** notes-list.md: "emptied from the trash by its seven days" →
  "taken by the trash once its seven days are up".
- 2026-10-09 lead, round 2: executor added the 400 test (mutation red), the V10 toast test (mutation red), the messages.rs retry sentence, the ADR-0013 draft line made true, at 85a04517; core 1671, mobile 1919, bindings twice identical. Lead rebased onto 6ccc1c7e (B166, B069; clean): 69f12dc1, 7de4dd54. Same reviewer re-checks at 7de4dd54 with every suite.
- 2026-10-09 lead, round 2: exit back at 7de4dd54, 1 finding (messages.rs:133 at 98 characters; the generated messages.dart copies it); round-1 finding closed; every suite green (core 1680, mobile 1936, measure 5, bindings twice identical). Lead rewrapped the paragraph, regenerated the bindings twice (hashes equal), amended: tip 7b99aff9. Same reviewer re-checks at 7b99aff9.
- 2026-10-09 lead, round 3: exit accept at 7b99aff9, 0 findings; core 1680, mobile 1936, bindings clean. Accept at 7b99aff9; the maintainer reads ADR-0013's reworded 2026-10-07 entry and the new 2026-10-09 entry (V9) at the accept.
