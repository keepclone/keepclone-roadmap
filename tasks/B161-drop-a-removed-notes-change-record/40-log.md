# Log

## Execution, under a lead

Branch `fix/B161-drop-a-removed-notes-change-record`, cut from
0119513b (main at the time; the plan was read at 1de4f4ee). The lead's
brief took over `roady task start` and `roady task review` (no status
command run) and the store commit; it gave permission to commit the
code on the task branch.

### Assumptions about the tree, checked at 0119513b

```yaml
open_notes.remove at three places only:
  held: account/notes.rs 407 (close_note), 613 (reopen_reset_note),
        632 (refresh_open_note); grep over crates/ finds no other
changed_notes the only caller of forget_reset_views and
take_changed_open_notes:
  held: application.rs 346-348; take_changed_open_notes is also called
        in tests/account_sync.rs (account-level, no facade)
every refresh is followed in its step by changed_notes:
  held: bring_open_notes_up is called by bootstrap (account.rs 294,
        reached only from enrolment.rs 562, before any Application) and
        record_stepped (389), which record_start and record_answer
        reach. Facade callers: record.rs 85 and 124, both through
        after_record_step -> record_events -> changed_notes (record.rs
        182, 270). flush_on_exit (sync.rs 488) drives its steps inside
        one command, then pulled() -> changed_notes (sync.rs 455, 476);
        no command is served between those steps
Editors::log and ::hold only after an account call that needs a session:
  held: every log_of/editors.log follows absorb_unseen (take_text_changes)
        or open_note's Ok; hold follows note_anchor; no use of
        editors outside editor.rs
carets_held public and test-only:
  held: editor.rs 535, read by tests/application_editor.rs only
no test asserts NoteNotOpen for a ResolveCaret after a purge:
  held: the ResolveCaret uses in tests (application_editor, _view,
        session, keystroke_over_a_session) are none after a purge
```

The plan's line numbers in `editor.rs`, `application.rs`,
`application_rows.rs` and the docs were still right at 0119513b.

### Notes

- The tests went to `application_rows.rs`, beside the purge test whose
  helper (`an_open_note_purged_elsewhere`) they build on. The second
  claim's note is open in the same scenario, so one helper
  (`editors_over_a_purge`) arranges both.
- Two test names first ran past 80 columns once rustfmt put the brace
  on their line; they were shortened.
- One doc line outside Files to Modify was made incomplete by the
  change and restated: `application-api.md`, "An anchor never leaves
  the core" ("`CloseNote` drops every caret of that note"), now names
  the step that ends the session too.
- Running the new tests on the real base source after the commit
  (`git checkout 0119513b -- core/crates/keepclone-core/src`) was
  refused by the session's permission classifier. The base evidence in
  `50-result.md` is the tree with only the `forget_ended_sessions()`
  call left out, run before it was added.
- The module head of `editor.rs` said a `Start` is "the one thing that
  drops them all"; that stays true for the shell's sessions, and a
  paragraph after it says a pass step can end one too.
- 2026-10-13 review round 1 at f35f1335: exit accept, 0 findings, no RFC; the reviewer ran its own probes (the base-source check the executor was refused ran for the reviewer and matched). Noticed by the reviewer, not findings: the unreachable NoteNotOpen arm in resolve_caret; no test pins the sweep running after forget_reset_views (veto row 6); one 96-column line in sync.md.
