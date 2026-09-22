# Refuse to delete forever a note that is not in the trash

# Abstract

`DeleteForever` tombstones whatever note it names without checking that
it is trashed, so an Empty trash or a Delete forever confirmed on one
phone destroys a note another device restored meanwhile.

# Context

```yaml
the person:
  phone A has the trash open and its question "Empty trash?" up. On
  phone B they restore a note from the trash. Back on A they confirm:
  the restored note is deleted forever, on both phones, with no undo.
  The same holds for one card's Delete forever on A after its note
  was restored on B.
why:
  Command::DeleteForever -> Application::delete_forever
  (application/notes.rs, ~76) -> Account::delete_record ->
  SyncEngine::delete_record (keepclone-sync engine.rs:580), which
  tombstones the record if it exists at all. Nothing reads TrashedAt.
before:
  the old client's NoteService.emptyTrash read the trashed ids inside
  one transaction (frontend/lib/notes/domain/note_service.dart:390),
  so a note restored before the transaction was not in the list. This
  is a regression the core has to close, not a new feature (v2 holds
  what frontend shipped).
```

Keep deletes forever only from the trash: a note outside it has no
Delete forever at all, so a command that reaches past the trash is one
Keep never offers.

`F120`'s shell narrows the window by reading the trashed ids after the
confirmation, not before it; the window stays open between that read
and the commands, and across devices only the core can shut it.

Decided here:

- The refusal is the core's, per note: `DeleteForever` of a note whose
  `TrashedAt` is unset writes nothing and answers `Refused`.
- None of the existing `Failure` variants says it: `NoSuchNote` would
  tell the shell the note is gone when it is on the list. So this adds
  a variant (working name `NotInTrash { note_id }`) — **a message
  change: the bindings regenerate, so this runs alone** among branches
  that regenerate them, in the slot `F125`, `F128`, `F130` and `F131`
  also take. The shell says it in one sentence ("Restored on another
  device — not deleted") or, for an Empty trash, skips the note
  silently and deletes the rest.

Open:

- Whether the check and the tombstone need one storage transaction, or
  the core's serial command handling already keeps a pull from landing
  between them. Read at preparation; the answer decides whether the
  check lives in `Application::delete_forever` or beside
  `SyncEngine::delete_record`.
- A note trashed, restored and trashed again between the question and
  the confirmation is trashed at the moment of the command, and is
  deleted. That matches Keep's model (it is in the trash) and is not
  treated as a hole.

# Goal

Deleting forever only ever takes a note that is in the trash at the
moment the command runs.

# Acceptance Criteria

- `DeleteForever` of a note that is not trashed — never trashed, or
  restored — writes nothing and answers `Refused` with the new
  `Failure` variant naming the note; the note stays, with its content.
- A test in the core restores a trashed note and then deletes it
  forever, and sees the refusal and the note intact; seen red first.
- `DeleteForever` of a trashed note still tombstones it (existing
  tests stay green).
- The trash's sweep (`F126`) is unaffected: a note past its window is
  still trashed, so the sweep takes it. If `F126` has landed, a test
  says so; if not, `F126`'s description names this refusal.
- The new variant is documented on `Failure` (what it means, what a
  shell does with it) and the bindings are regenerated in the same
  change.
- `cd core && cargo fmt --check`, `cargo clippy --all-targets -- -D
  warnings` and `cargo test` are clean.

# Evidence

- `core/crates/keepclone-core/src/application/notes.rs` —
  `delete_forever`, no trashed check
- `core/crates/keepclone-sync/src/engine.rs:580` — `delete_record`
  tombstones any record it finds
- `core/crates/keepclone-core/src/application/messages.rs` — `Failure`,
  no variant for "not in the trash"
- `frontend/lib/notes/domain/note_service.dart:390` — `emptyTrash`,
  the ids read inside the transaction
- `F120` review — the finding
