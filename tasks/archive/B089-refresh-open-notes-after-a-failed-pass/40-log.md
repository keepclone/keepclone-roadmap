# B089 log

## Baseline (c8a1578, before any edit)

Branch `fix/B089-refresh-open-notes-after-a-failed-pass` cut from
c8a1578 (the plan was written at b48d854; nothing it names moved).

```yaml
cargo fmt --check:        clean
cargo clippy -D warnings: clean
cargo test:               937 passed, 0 failed, 39 ignored
generated-files status:   prints nothing
```

## Red first

Six of the new tests failed on the unchanged sources:
`a_refused_pass_announces_the_open_note_its_pull_moved`,
`the_pass_after_a_refused_pass_does_not_announce_its_change_again`
(the pass after it found the edit and announced it),
`going_to_the_background_refused_announces_what_the_flush_pulled`,
`going_away_refused_announces_what_the_flush_pulled`,
`a_note_a_refused_pass_purged_is_closed_and_announced`,
`a_flush_after_a_refused_pass_does_not_announce_its_change_again`, and in
`application_view.rs`
`a_note_a_refused_pass_reset_forgets_what_was_counted_against_it`, whose
edit against the stale session failed `Internal` ("the delta builds on
history from before this checkpoint") — the hazard itself, one step
worse than a silently accepted old view.

Five claims already hold before the fix and are seen red only under a
mutation: the reply stays `Refused`, a pull that applied nothing
announces nothing, a refused pass enters no activity, raises no notice,
and leaves `last_attempt_failed` as it found it.

## Mutations (each applied alone, its test run, the file restored)

```yaml
M1 restore the ? in sync_pass:
  mutation: account.rs sync_pass, `Ok(self.engine.sync_pass().await?)`
  red:      a_refused_pass_announces_the_open_note_its_pull_moved
M2 return the refresh's Ok:
  mutation: refresh_after answers `refreshed?` then
            `answered.unwrap_or(PassOutcome::Completed)`
  red:      a_pass_refused_after_its_pull_still_answers_the_refusal
M3 skip changed_notes in the Err arm:
  mutation: application.rs pass Err arm raises reproject + restate
            instead of pulled()
  red:      a_note_a_refused_pass_reset_forgets_what_was_counted_against_it
            (the old view's edit was applied, not refused)
M4 restore the flush's empty Refused arm:
  mutation: shell_lifecycle returns `(reply, Vec::new())` on Refused
  red:      going_to_the_background_refused_announces_what_the_flush_pulled
M5 mark every open note:
  mutation: refresh_open_notes inserts every open id into
            changed_open_notes at the top of its loop
  red:      a_refused_pass_whose_pull_brought_nothing_announces_no_note
M6 re-mark in the next pass:
  mutation: take_changed_open_notes clones the set instead of taking it
  red:      the_pass_after_a_refused_pass_does_not_announce_its_change_again
M7 call record_pass on Err:
  mutation: pass Err arm calls record_pass(PassOutcome::Completed)
  red:      a_refused_pass_enters_no_activity
M8 the Err arm raises notices:
  mutation: pass Err arm raises pulled() extended by raise_notices()
  red:      a_refused_pass_raises_no_notice_and_the_next_pass_does
            (one NoticeRaised on the refused pass)
M9 the Err arm sets last_outcome:
  mutation: pass Err arm sets
            last_outcome = Some(ServerUnavailable { status: 418 })
  red:      a_refused_pass_leaves_the_last_attempt_as_it_found_it
```

## Decisions inside the plan

- The shared helper is `flushed()` renamed `pulled()`: it is now what a
  flush and a refused pass raise, and "flushed" would misname the second.
- B086's helper `an_edit_a_refused_pass_did_not_announce` became
  `an_edit_a_refused_pass_pulled` and answers the reply and events; its
  claim that the edit is on this device stands, "nothing announced it"
  is the claim this task reverses. B086's
  `a_flush_announces_what_a_refused_pass_left_unannounced` became
  `a_flush_after_a_refused_pass_does_not_announce_its_change_again`: the
  claim it carried — a flush announces what moved since the last
  announcement — holds, and the last announcement is now the refused
  pass. `coming_back_to_the_foreground_announces_no_open_note` is
  unchanged and passes.
- The order assertion of `a_flush_announces_the_open_note_it_moved` is
  factored into `assert_the_pull_is_announced`, so the refused pass and
  the refused flush pin the same order (views, note, status, nothing
  else). Its `only_moves` check does not pin "no notices on a refused
  pass": no fixture it runs over has a copy in the ledger, so a notice
  raised there would have nothing to raise. That default is pinned by
  `a_refused_pass_raises_no_notice_and_the_next_pass_does` (M8).
- The purge test asserts the closed note answers `NoteNotOpen` to a
  read: the application's `Note` refuses a note no session holds before
  it asks the store. "Closed" is the acceptance criterion's claim.
- `bootstrap` goes through the same `refresh_after`; its one caller is
  enrolment, where no note is open, so no test drives it.

## Review: two test gaps, two doc points

The review accepted with four points, all closed in the one commit:
M8 and M9 above pin the notices and restated-status defaults;
`refresh_after`'s doc and "The events" said the next pass retries a
failed refresh, which is false — `refresh_open_notes` takes the
engine's resets before its loop, so a refresh that fails part-way loses
the resets it did not reach, on either engine answer (50-result.md,
Follow-up); and "A refusal moved nothing" (the projection section) is
scoped to write commands, with `NoticeRaised` and "A record pass raises
notices" saying "a completed pass".

## Rebase onto 9cb4bf5 (F131)

Rebased at the coordinator's request onto 9cb4bf5, where F131 landed
(`Phase::NoAccount { cause }`). No conflicts: F131 changed
`application/session.rs`, `messages.rs` and the session sections of
`application-api.md`, and this task changes "The events"; both sides
stand in the doc. A refused pass never carries `Failure::SignedOut` (a
401 is a `Break`), so F131's signed-out drop and this task do not meet.
The gate after the rebase, sources touched:

```yaml
cargo fmt --check:        clean
cargo clippy -D warnings: clean
cargo test:               953 passed, 0 failed, 39 ignored
generated-files status:   prints nothing (against 9cb4bf5)
```

## Rebase onto bace7f9 (F136)

After the review points, the branch is one commit rebased onto bace7f9
(F136, Dart only); no conflicts. The gate there, sources touched:

```yaml
cargo fmt --check:        clean
cargo clippy -D warnings: clean
cargo test:               955 passed, 0 failed, 39 ignored
generated-files status:   prints nothing (against bace7f9)
```
