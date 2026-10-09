# Log

- 2026-10-09 lead: prepared with no signal, readied. Lead's decision: the preparer's finding that a refused CloseNote has still closed the note (Account::close_note drops the session before the seal write; close_note_and_restate claims "moved nothing") is the same flaw in the same file, so T033 takes it as a veto row V5 with its own test; the executor adds the row. Core slot, after T032.

## Execution (core slot, branch fix/T033-what-a-failed-start-leaves-open from 69dc4fa2)

Assumptions under "Definition of done", checked before the first edit:

- `close_every_editor` is called only from `Application::start` and `Session::closing`: held (grep: application.rs:618, session.rs:548).
- `Account::close_open_notes` is called only from `close_every_editor`: held (grep, editor.rs:208).
- `SyncEngine::close` fails only in its transaction, after `open_records.remove` and `kept.forget`: held (engine.rs:850-856).
- No test asserts that a note stays open after a refused `Start` or sign-out: held. The only other users of a refusing trigger are `a_refused_sign_out_leaves_the_transfer_in_flight` (asserts the pass, not the notes) and `application_record.rs`'s `a_step_that_fails_after_its_page_still_raises_what_the_page_committed` (a pass, not a close).
- `refuse_writes_of` and `stop_refusing_writes` in `tests/session.rs`: held, at :1042 and :1054.

Lead's addition V5 added to `30-plan.md`'s table and to the description's criteria. The Boundaries row that kept the whole single-note `CloseNote` path out conflicts with V5; read as replaced by V5 for `close_note_and_restate` only, and reworded in the plan to say so. `Account::close_note`'s code is unchanged; its doc gained one sentence (the session goes before the seal, so an error means the note is closed all the same), because `close_note_and_restate`'s reason now rests on it.

The trashed note in the V5 test is trashed after the last keystroke: a trashed note refuses `Edit` (`NoteInTrash`), so typing after the trash was not possible.

The three new tests on the unchanged tree (only the tests added, no code change), `cargo test -p keepclone-core --test session -- seal_still_closes refused_close`:

```text
---- a_sign_out_refused_by_one_seal_still_closes_every_note stdout ----
assertion `left == right` failed
  left: ["565b2cbd-88fd-4a02-babe-2e76661c52e2", "5e0a0aff-45b5-43b0-8723-419fb3802685"]
 right: []

---- a_start_refused_by_one_seal_still_closes_every_note stdout ----
assertion `left == right` failed
  left: ["3a909621-2a3c-4128-ae5e-c6265eacb830", "ba754f4c-4d85-46d4-8295-32006d19091a"]
 right: []

---- a_refused_close_has_closed_the_note_and_restates_the_status stdout ----
the trash's instant names the note again: []

test result: FAILED. 0 passed; 3 failed
```

The two notes after the refused one stayed open on the old loop; the refused close raised no event. All three were refused at the seal, so the trigger fired in each.

Also corrected, outside the plan's file list: the doc comment on `a_refused_sign_out_leaves_the_transfer_in_flight` ("writes nothing" became "leaves the transfer in flight"), which said the old all-or-nothing outcome.

- 2026-10-09 lead: executor tip 7cd52048, one commit over 69dc4fa2 (main). The executor reported a plan conflict (a Boundaries row kept the single-note close out, V5 brought part of it in) and resolved it by rewording the row for close_note_and_restate only; lead's judgment: that is what V5 meant, no RFC. Review waits for a core slot: T032 is reviewed first in agent3 (detached at T032's tip; T033's branch stays as a ref), then T033 in agent2 after T032 lands.

- 2026-10-09 lead: rebased onto aea760ac (main after T032) with no conflict, tip b10fca5c; reviewed at b10fca5c in the agent3 slot.

- 2026-10-09 lead, review round 1: exit accept, 0 blocking, 1 non-blocking finding (the test helper's doc says only a close brings a record forward, which a pass also does; the sealed-at-once assertion cannot tell the two apart), no RFC; the reviewer ran every probe itself in agent3. The lead sends the finding back as a fold-in for a re-check.

## Review round 1

Finding (accepted by the lead, folded in): the helper doc on `three_notes_being_written` said only a close that seals a note brings its edit forward. False: every pass also brings every engine-open record due (`seal_open_records`, called from `pass.rs`'s `refetched`). The Start test proved the seal through a pass, so it could not tell a seal at close from the pass's own seal; a close that dropped the later sessions without sealing them passed all three tests.

Changed (in the agent2 slot, on the branch rebased by the lead onto aea760ac):

- The helper doc now says both a seal and a pass bring the date forward, so a test of the seal reads the date before any pass.
- New helpers `due_at_of` (reads `sync_records.due_at` off the file) and `sealed_after_the_refused_one`, called in the Start and the sign-out test right after the refusal and before any pass: the two later notes' `due_at` must be earlier than the refused one's, which stays a cadence away.
- The pass assertion in the Start test stays, reworded: it shows the pass sends what the seals made due and not the refused note's edit.

Mutation, applied to `close_open_notes` and reverted: once a close has failed, remove the later notes from `open_notes` without calling `close_note`. Result:

```text
test a_refused_close_has_closed_the_note_and_restates_the_status ... ok
test a_start_refused_by_one_seal_still_closes_every_note ... FAILED
test a_sign_out_refused_by_one_seal_still_closes_every_note ... FAILED
panicked at crates/keepclone-core/tests/session.rs:1912:5:
the two sealed notes owe their edit at once and the refused one on its cadence: [Some(1700000005000), Some(1700000005000), Some(1700000005000)]
(the same for the sign-out test)
test result: FAILED. 1 passed; 2 failed
```

`git checkout` of `notes.rs` reverted it; the diff of the second commit is `tests/session.rs` only.

- 2026-10-09 lead: round-2 executor tip 9135b01b over aea760ac; rebased onto b3bf7035 (main after B058, mobile only) with no conflict, tip ce56ee9c (two commits); reviewed at ce56ee9c in agent3.

- 2026-10-09 lead, review round 2: exit accept, 0 findings, 1 nit (in the result under Noticed), no RFC; the reviewer ran its probes itself in agent3. Tip ce56ee9c, two commits over b3bf7035 (main); accepted.
