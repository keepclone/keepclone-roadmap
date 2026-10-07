# D035 — plan

Prepared 2026-10-07 against `main` at 484bc7cb, under a lead; the
maintainer was away. Still needed: the stale sentence is unchanged.

## Open to veto

| # | Default taken | Why | The alternative |
|---|---|---|---|
| V1 | Replace the doc comment with the text drafted below, which points at `application_record.rs`'s test by name. | The goal's wording, in the terms `application-api.md:2066-2086` uses ("the step that applied its tombstone drops its session"); the pointer is the AC's "may". | No pointer: shorter, and a reader finds the other side of the step only through the page. |

## Analysis

```yaml
core/crates/keepclone-core/tests/application_rows.rs:
  331-335: the doc comment; "a read or a keystroke queued behind the
           pass" is the stale reason
  336-385: the test: OpenNote, sync_as(.., 1), then Note and Edit
           -> NoteNotOpen, OpenNote -> NoSuchNote, CloseNote -> Done
core/doc/architecture/application-api.md:2066-2086: the page's terms
core/crates/keepclone-core/tests/application_record.rs:543:
  a_keystroke_after_the_step_that_purges_its_note_is_kept_nowhere
```

Since `F151` a command is served while the record pass is out, so
nothing waits "behind the pass". The test sends its read and its
keystroke after `sync_as` returned, which is after the step that
applied the tombstone; the assertions are right.

## Implementation Strategy

Replace lines 331-335 with this comment (each line within 80
characters):

```rust
/// What an editor open on the purged note reads, and all it reads: the
/// pass reports the note moved, and the step that applied its tombstone
/// dropped its session. So a read or a keystroke sent after that step is
/// refused as not open, and opening it again is refused for good. The
/// shell stops asking on that last one and closes
/// (`mobile/doc/architecture/editor.md`). `application_record.rs`'s
/// `a_keystroke_after_the_step_that_purges_its_note_is_kept_nowhere`
/// pins both sides of the step.
```

## Files to Modify

```yaml
core/crates/keepclone-core/tests/application_rows.rs: the doc comment
  above an_editor_open_on_a_note_purged_elsewhere_is_told_it_moved_then_refused
```

## Task Checklist

1. Check the assumptions below.
2. Replace the comment.
3. Grep the diff for history words ("no longer", "used to", "now",
   "queued"); none may appear in the new text.
4. Run the Definition of done.

## Boundaries

- The comment only. No assertion, no test name, no helper
  (`an_open_note_purged_elsewhere`), and no other test in the file.
- `application-api.md` is not edited: it is already right, and `B111`
  (in progress) edits that page.
- Independent of `B182`, `D029` and `D030`; may land before them. If
  `B182` has landed and changed lines 331-385, re-read the test and
  keep the comment true to what it then asserts.

## Definition of done

```sh
cd core && cargo fmt --check
cd core && cargo clippy --all-targets -- -D warnings
cd core && cargo test
cairn context core/crates/keepclone-core/tests/application_rows.rs
cairn adr check
cairn arch check
```

Assumptions about the tree:

- `application_rows.rs:331-335` still holds the comment quoted in
  `10-description.md`.
- `application_record.rs` still has a test named
  `a_keystroke_after_the_step_that_purges_its_note_is_kept_nowhere`.
- `mobile/doc/architecture/editor.md` still describes the editor
  closing on `NoSuchNote`.

## Risks

- None that changes behaviour: a comment-only change. A typo in the
  test name the comment cites would mislead; the executor checks it
  against the file.
