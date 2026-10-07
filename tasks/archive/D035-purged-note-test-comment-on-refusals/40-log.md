# D035 — log

Executed under the lead of v2.1, on branch
`doc/D035-purged-note-test-comment-on-refusals` cut from `main` at
327f6ab2. V1 (the drafted comment, with the pointer) was the lead's
decision, read 2026-10-07; taken as drafted.

## Assumptions

- The comment is at `application_rows.rs:331-335`: held. Same words,
  wrapped differently from the quote in `10-description.md`; the test
  below it (336-383) is unchanged since the plan, B182, B157 and B113
  included.
- `application_record.rs` has
  `a_keystroke_after_the_step_that_purges_its_note_is_kept_nowhere`:
  held, at line 543.
- `mobile/doc/architecture/editor.md` describes the editor closing on
  `NoSuchNote`: held (lines 705, 786-794, 865-878).
- The page's terms moved: the paragraphs the plan cites at
  `application-api.md:2066-2086` are at 2114-2138 now; the wording
  ("the step that applied its tombstone drops its session") is the same.

Lead, review round 1: exit accept, 0 findings, no RFC; the reviewer read the code the comment describes. Rebased by the lead onto main d666ebff (clean): tip 7a9a5061; cargo fmt --check and cargo test --no-fail-fast re-run by the lead on the agent2 target, every suite ok.
