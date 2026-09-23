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
  `TrashedAt` is unset writes nothing and answers `Refused` with
  `Failure::NoteNotInTrash { note_id }` — named beside `NoteNotOpen`,
  in the trash's own word (`Command::Trash`, `ViewFilter::Trash`, the
  shell's "no longer in the trash"). None of the existing variants says
  it: `NoSuchNote` would tell the shell the note is gone when it is on
  the list. **A message change: the bindings regenerate, so this runs
  alone** among branches that regenerate them, in the slot `F125`,
  `F128`, `F130` and `F131` also take.
- **The check lives in `Application::delete_forever`, and needs no
  shared storage transaction.** One command runs at a time — the
  phone's actor drains one mailbox on one thread and `block_on`s each
  `dispatch(&mut self)`, and a pull happens only inside
  `Command::SyncPass` — and the check and the tombstone are
  synchronous, with no `.await` between them, so no pull can land
  between the read and the write. `SyncEngine::delete_record` stays
  record-generic; the trash is a note's register, not the engine's.
- A note that is not on this device at all answers `NoSuchNote`, as
  `Trash` and `Restore` of one already do; today it answers `Done`.
- A restore made on B that A has **not yet pulled** is not visible to
  A's check; that race is ADR-0013 r4's (an edit reaching a purged note
  comes back as a copy, and the person is told), not this task's.
- A note trashed, restored and trashed again between the question and
  the confirmation is trashed at the moment of the command, and is
  deleted. That matches Keep's model (it is in the trash).
- The shell maps the new variant in this branch, because it regenerates
  the bindings anyway: one card's Delete forever says "Restored on
  another device — not deleted."; Empty trash skips the note silently
  and deletes the rest.

# Goal

Deleting forever only ever takes a note that is in the trash at the
moment the command runs.

# Acceptance Criteria

- `DeleteForever` of a note that is not trashed — never trashed, or
  restored — writes nothing and answers `Refused` with
  `Failure::NoteNotInTrash { note_id }`; the note stays, with its
  content, and no view event is raised.
- A core test restores a trashed note and then deletes it forever, and
  sees the refusal and the note intact; seen red first.
- `DeleteForever` of a trashed note still tombstones it and a later
  pass leaves nothing to pull; the existing test that deleted an
  untrashed note trashes it first.
- `DeleteForever` of a note this device does not hold answers
  `NoSuchNote`.
- `F126` (the trash sweep) has not landed: its description names this
  refusal, so the sweep deletes only what it reads as trashed within
  the same command.
- `Failure::NoteNotInTrash` is documented on the enum (what it means,
  what a shell does with it) and in `core/doc/architecture/
  application-api.md`; the bindings are regenerated in the same change.
- In `mobile/`, one card's Delete forever answered `NoteNotInTrash`
  says "Restored on another device — not deleted."; an Empty trash with
  such a note deletes the rest and says nothing about it. Both by widget
  test, and `mobile/doc/architecture/notes-list.md` states the core's
  refusal instead of its absence.
- The core gate (`cargo fmt --check`, `cargo clippy --all-targets -- -D
  warnings`, `cargo test`) and the mobile gate (`fvm flutter analyze`,
  `fvm flutter test`) are clean.

# Evidence

- `core/crates/keepclone-core/src/application/notes.rs` —
  `delete_forever`, no trashed check
- `core/crates/keepclone-sync/src/engine.rs:580` — `delete_record`
  tombstones any record it finds
- `core/crates/keepclone-core/src/application/messages.rs` — `Failure`,
  no variant for "not in the trash"
- `core/bindings/flutter/src/actor.rs:220` — one thread, one command at
  a time, each `block_on`'d to its reply
- `frontend/lib/notes/domain/note_service.dart:390` — `emptyTrash`,
  the ids read inside the transaction
- `mobile/lib/notes/list/trash_screen.dart:138,174` — the shell's
  comments naming the core's missing check
- `F120` review — the finding
