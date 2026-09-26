# U016 log

Branch `doc/U016-keystrokes-queued-behind-a-purging-pass`, cut from
`38031365` (main; F151's tip).

## Baseline at 38031365

```yaml
cargo fmt --check: clean
cargo clippy --all-targets -D warnings: clean
cargo test --no-fail-fast: 1383 passed / 0 failed / 53 ignored
  (the run counted 1384: the new test was written while cargo was still
  building and was compiled into application_record's target, where it
  passed. 1384 - 1 = 1383 is F151's recorded tip count at this sha)
diff --stat over sync/src, application, bindings, mobile/lib, packages: empty
grep 'NoSuchNote`] to a read' notes.rs: line 567 (the wrong comment)
grep "queued/typed behind the pass" editor.md: nothing already (below)
grep "could not be kept" application-api.md: nothing
grep ADR-0013 entry / alternative: nothing
cairn adr check: no findings
cairn adr graph ADR-0013: depended on by ADR-0027, ADR-0028; no other edge
```

## Re-read against F151's landed code (38031365)

```yaml
refresh_in_the_step: holds. Account::record_stepped (account.rs:368)
  calls bring_open_notes_up -> refresh_open_notes right after
  engine.record_answer, synchronously; refresh_open_note (notes.rs:509)
  removes the session of a note that no longer reads. No await between
  the tombstone's apply and the drop. A's window is one round trip.
harness: a_pass_holding (application_record.rs:114) holds call `at` by
  not polling it. It takes one `at`; the test needs a command while the
  page is out AND after its step, so a sibling helper
  a_pass_holding_each (meanwhile told the call's index, events per step)
  was added beside it. F151's helper is unchanged.
tombstone_test: a_tombstone_drops_the_session_in_the_step_of_its_page,
  tests/application_record.rs (not application_rows.rs): D1 puts the
  new test right after it and its helpers (position, copy_of,
  note_of_closed), which it reuses.
arrangement: F151's (a_note_being_written, sync, there reads it,
  delete_record there, pass) rather than application_rows.rs's
  an_open_note_purged_elsewhere, which opens through the account and not
  the application. The note is deleted with delete_record without a trash
  first, as F151's test does: the server drops every row for a tombstone,
  so the pull brings the same page either way.
call_index: the page carrying the tombstone is call 0 (the test asserts
  the first request is POST PULL_PATH and that call 0's step raised
  NoteChanged { Remote }); call 1 is out after the page's step.
editor.md: F151 already restated both "behind the pass" sentences to the
  page's step and a round trip ("What was typed after the page's step is
  in neither note."; "A read, a keystroke or a caret that reaches the
  core after it"). What was left for U016: the clause's reason (said,
  not kept; Keep keeps nothing) and "a character or none".
sentence: "What you typed last could not be kept." is true under F151's
  code: an after-step keystroke is refused and kept nowhere (the test).
description: F151 had already rewritten 10-description's window section.
```

## Decisions and their source

```yaml
option_A: the maintainer, 2026-09-26 — no rescue
adr_0013_revision: the maintainer, 2026-09-26 — authorised for this
  task: a Revisions entry bounding r4 to "what the copy keeps is what
  the core took", one alternative, revised: updated; written as the plan
  drafted it, dated 2026-09-26 (the landing date)
D1, D2: the plan's defaults, confirmed by the lead's brief
```

## Deviations and corrections

```yaml
plan_claim_note_count: the plan says "one copy (the note count grows by
  one)". The purged note leaves as the copy comes, so the count is
  unchanged; the test asserts the device's note ids are exactly [copy]
  (it held only the purged note before), which is the claim meant
no_second_mutation: the plan offered two mutations; the session-drop
  removal was run (below). The refresh-at-the-end mutation was not.
application_rows_comment: tests/application_rows.rs:333 still says "a
  read or a keystroke queued behind the pass"; not in Files to Modify,
  left and filed under Findings
```

## Red under the mutation

Mutation: `refresh_open_note` no longer drops the session of a note
that no longer reads (`self.open_notes.remove(id);` removed,
notes.rs:510).

```text
run 1 (the test as written):
panicked at crates/keepclone-core/tests/application_record.rs:656:5:
assertion `left == right` failed
  left: [Edited { changed: true, automatic: false, caret: Some(21), can_undo: true, can_redo: false }, Done]
 right: [Refused { failure: NoteNotOpen { .. } }, Refused { failure: NoSuchNote { .. } }]

run 2 (the refusal check skipped, to show kept_nowhere is not vacuous):
panicked at crates/keepclone-core/tests/application_record.rs:583:5:
assertion `left == right` failed
  left: ["2477a22c-…", "581ab8c9-…"]
 right: ["581ab8c9-…"]
```

The after-step keystroke, accepted by the kept session, is written back
under the purged id: the device holds a note beside the copy. Both
restored; green after.

## Tip

`63da9fb5`, one commit on the branch. 1384 passed / 0 failed / 53
ignored; fmt and clippy clean; every Definition-of-done line as
expected (50-result.md). The commit hook's `cairn arch check` printed
the base's 10 slice notices, as F151 recorded.

Review (1977983f): accept, no defects. The lead changed one word in the
take_changed_open_notes comment ("a step has changed") and amended it;
tip 63da9fb5.
