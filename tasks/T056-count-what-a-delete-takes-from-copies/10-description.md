# Say that deleting a note takes nothing from the copies that forked off it

# Abstract

The Dart client counted the copies whose history depends on a note
before it was deleted for good. Under `ADR-0040` that count is always
zero: a copy owns everything it shows. The answer is recorded where
the next reader looks, pinned by core tests, and no count is built.

# Context

```yaml
frontend/lib/notes/domain/note_service.dart:1233-1256
  countHistoryDependentsOf, over liveDependentsByAncestor(forkEdges())
core/crates/keepclone-sync/src/fork.rs
  keep_as_copy: LoroDocument::from_local(peer, &note.document), a new
  random id, forked_from and copy_cause as text marks, first row a
  checkpoint; reseal_shared_pictures gives every shared picture an
  address of its own
core/crates/keepclone-sync/src/engine.rs:580  delete_record
core/crates/keepclone-sync/src/apply.rs:85-98  a tombstone arriving
  both forget the one record and queue the deletes of its own pictures;
  nothing reads forked_from except tests
```

`F061` warned because, under snapshots, a copy's pre-fork versions lived
once, under the original's record id (`ADR-0027` §4, r4: "history is
referenced, never copied"), and a purge took them.

Under `ADR-0040` the copy is made from the device's own document of the
note, history and all, and written to the server as a checkpoint of its
own record. A horizon copy exists only because that device's history of
the note ends behind the horizon, so everything the two notes share is
older than any history a note keeps; the copy holds it as state, in its
own document. What a purge of the original deletes (its rows, its
pictures) the copy has its own of. So the count `F061` showed is
always zero, and `T067`, the shell half, has nothing to warn about.

`ADR-0027` r4 and §4 still describe the snapshot model, and
`mobile/lib/notes/list/widgets/confirm_delete_forever.dart:7-9` and
`mobile/doc/architecture/notes-list.md:591-592` say the core *cannot*
count, which reads as a gap rather than an answer.

# Goal

A reader of the fork, of the purge or of the Delete-forever dialog finds,
where they look, that deleting a note takes nothing from its copies,
and a test fails the day that stops being true.

# Acceptance Criteria

- `doc/architecture/sync-loop.md`'s fork section and
  `core/doc/architecture/sync.md` say a copy owns its text, its pictures
  and its history, and that a purge of the note takes none of it; the
  core page carries it as a trap bound to `fork.rs` and to the
  Delete-forever dialog.
- `ADR-0027` carries a revision retiring r4 for the copy the core makes,
  and `ADR-0040`'s *Relations* sentence on `ADR-0027` says why.
- The mobile comment and the mobile page say there is nothing to count,
  not that the core cannot count it.
- A core test: after the original is deleted for good and every device
  has passed, the copy reads the same text and version it had, on the
  device that made it and on a device that never held the original.
- A core test: a picture the copy shared with the original before the
  fork still opens on the copy after the original's purge and its
  picture deletes have gone out.
- No core query, no message change, no shell count.
- `cargo fmt --check`, `cargo clippy --all-targets -- -D warnings` and
  `cargo test` clean in `core/`; `fvm flutter analyze` clean in `mobile/`.

# Evidence

- `core/crates/keepclone-sync/src/fork.rs:77-121` — the copy is the
  device's own document under a new id
- `core/crates/keepclone-sync/tests/notes.rs:246` — the copy's first row
  is a checkpoint of its own
- `F061` (archive) — the snapshot-era reason for the warning
- `F118`'s preparation — nothing in the core counts what a copy loses
- `ADR-0027` §4, `ADR-0040`
