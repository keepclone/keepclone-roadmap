# Name the missing neighbour, not the moved note, when MoveNote is refused

# Abstract

`refused()` puts the moved note's id into `Failure::NoSuchNote` when a
neighbour the drop named is gone. A shell cannot tell "your note is
gone" from "a neighbour moved away", so it cannot recover the right
way.

# Context

```yaml
core/crates/keepclone-core/src/application/notes.rs:
  :65-72, :98-103 move_note -> done -> refused(error, note_id)
  :108-120 refused: NoSuchNote | RecordDeleted
             -> Failure::NoSuchNote { note_id: <the moved note> }
core/crates/keepclone-core/src/account/notes.rs:
  :519-520 rank_of(previous)?, rank_of(next)? - self.note(neighbour)
           fails with the same NoSuchNote/RecordDeleted, and the id is
           lost there
```

The two cases need different answers. If the moved note is gone, the
shell drops the card. If a neighbour is gone (deleted forever on
another device, say), the moved note is still there: the shell reads
the view again and the person drops the card again. Today both answer
`NoSuchNote { note_id: <moved> }`, which reads as the first case.

**No `Failure` variant is needed.** `NoSuchNote { note_id }` already
carries an id, and a shell tells the cases apart by comparing it with
the note it moved. The message shape does not change, so the bindings
do not regenerate and the task does not run alone. Only if preparation
wants a separate `NoSuchNeighbour` does it become a message change and
move into the runs-alone slot after F131.

# Goal

A refused `MoveNote` names the note that is actually missing.

# Acceptance Criteria

- A neighbour that is not on this device, or is deleted, answers
  `NoSuchNote` with that neighbour's id. The moved note missing still
  answers its own id. If both are missing, the moved note's id wins.
- `Command::MoveNote`'s doc (`messages.rs:86-95`) says which id a
  refusal names.
- Tests in `keepclone-core/tests/application.rs` cover each case.
- `cargo fmt --check`, `cargo clippy --all-targets -- -D warnings` and
  `cargo test` are clean.

# Evidence

- `core/crates/keepclone-core/src/application/notes.rs:98-120`
- `core/crates/keepclone-core/src/account/notes.rs:513-540`
- B068 (review) changes the same `refused()`; the later one rebases
