# Name the missing neighbour, not the moved note, when MoveNote is refused

# Abstract

When a neighbour named in a drop is gone, `refused()` puts the moved
note's id into `Failure::NoSuchNote`. A shell then cannot tell "your
note is gone" from "a neighbour moved away".

# Context

```yaml
# at 7b8e129
core/crates/keepclone-core/src/application/notes.rs:
  :66-72 move_note -> done -> refused(error, note_id)
  :130-139 refused: NoSuchNote | RecordDeleted
             -> Failure::NoSuchNote { note_id: <the moved note> }
core/crates/keepclone-core/src/account/notes.rs:
  :530-531 rank_of(previous)?, rank_of(next)? - self.note(neighbour)
           fails with the same NoSuchNote/RecordDeleted, and the id is
           lost there
```

If the moved note is gone, the card goes. If a neighbour is gone
(deleted forever on another device, say), the moved note is still
there: the view is drawn again and the person drops the card again.
F119's drop already does that for any refusal. The resume redraws the
core's order, and the shell says one sentence. Today both cases
answer `NoSuchNote { note_id: <moved> }`, which reads as the first.

**No `Failure` variant.** `NoSuchNote { note_id }` carries the id of
the record that is missing, and a shell tells the cases apart by
comparing it with the note it moved. It never needs to know which
neighbour it was, because the redraw names the new neighbours. The
message shape does not change, so the bindings do not regenerate and
the task does not run alone. Open to veto in the plan.

# Goal

A refused `MoveNote` names the note that is actually missing.

# Acceptance Criteria

- A neighbour that is not on this device, or is deleted, answers
  `NoSuchNote` with that neighbour's id. Nothing is written, and the
  manual view's order is unchanged.
- The moved note missing still answers its own id. If the moved note
  and a neighbour are both missing, the moved note's id wins.
- `Command::MoveNote`'s doc and the API page's MoveNote paragraph say
  which id a refusal names.
- Tests in `keepclone-core/tests/application.rs` cover each case.
- No `Failure` variant or field changes. The bindings and `mobile/`
  are untouched.
- `cargo fmt --check`, `cargo clippy --all-targets -- -D warnings` and
  `cargo test` are clean.

# Evidence

- `core/crates/keepclone-core/src/application/notes.rs:66-139`
- `core/crates/keepclone-core/src/account/notes.rs:517-547`
- `mobile/lib/notes/list/notes_list_screen.dart:280-309`: one sentence
  for any refused move, and the resume in a `finally`
- B068 (archived) shaped `delete_forever`'s refusal in `application/`,
  on the same serial-dispatch argument this task's probe relies on
- B077 owns `Account::move_note` and `rank_between`, the seam next to
  this task
