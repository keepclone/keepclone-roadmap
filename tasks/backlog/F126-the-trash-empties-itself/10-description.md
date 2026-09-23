# Take a note off the account when its time in the trash is up

# Abstract

Nothing sweeps the trash: past the window a note is only hidden from
the view, so it stays stored on every device and keeps syncing for ever
unless somebody taps Delete forever.

# Context

```yaml
core/crates/keepclone-core/src/application/messages.rs:813-822
  ViewFilter::Trash - "the trashed notes still inside the retention
  window (ADR-0013)"
core/crates/keepclone-core/src/application/views.rs:133-135
  the rule: standing.trashed_at.is_some_and(|at| at >= trashed_after)
  - a filter, and nothing else
core/crates/keepclone-document/src/account/settings.rs:24
  DEFAULT_TRASH_WINDOW_DAYS = 7, the account's, read through
  application/notes.rs:85-98
core/doc/architecture/application-api.md:277-278
  "Nothing here deletes on a timer: a note past the window is in no
  view at all and the purge that takes it off the account is another
  unit's"
```

No unit owns it. Searching the core for a purge or a sweep finds label
purging and the tombstone propagation that follows an explicit
`DeleteForever` — nothing reads a note's age in the trash and acts.

`DeleteForever` refuses a note that is not in the trash, with
`NoteNotInTrash` (`B068`): the sweep deletes only what it reads as
trashed within the same command, so a restore this device has pulled
is never swept.

The Dart client did, unattended, on every ordinary pass:
`note_repository.dart:595-599` queries what was trashed before the
cutoff, `note_service.dart:1455-1472` unions that with what a person
asked to be rid of now, `note_record_handler.dart:240` offers it as
purgeable, and `sync_engine.dart:226`, `:1134-1142` purges each one.

Keep deletes a trashed note after seven days, and the window here is
the account's setting rather than a constant. A note nobody deletes by
hand is currently kept, synced and paid for indefinitely — against
`ADR-0013`, and against what the trash screen `F120` is building says
happens.

# Goal

A note whose time in the trash is up leaves the account by itself, on
every device.

# Acceptance Criteria

- A unit in the core sweeps notes past the account's trash window and
  deletes them for good, on the sync pass's own schedule.
- The window is the account's setting, not a constant, and a change to
  it takes effect without a restart.
- A device that has been offline past the window agrees with the rest
  rather than resurrecting a note or deleting one twice.
- `core/doc/architecture/application-api.md` stops handing the purge to
  nobody and names the unit.
- Core tests cover a note inside the window, one past it, one deleted
  by hand, and a device that was offline across the boundary.
- `cd core && cargo test` is clean.

# Evidence

- `F120`'s preparation — no retention sweep exists anywhere
- `core/crates/keepclone-core/src/application/views.rs:133-135`
- `core/doc/architecture/application-api.md:277-278`
- `core/crates/keepclone-document/src/account/settings.rs:24`
- `frontend/lib/sync/domain/sync_engine.dart:226`, `:1134-1142` and
  `frontend/lib/notes/domain/note_service.dart:1455-1472` — the sweep
  the Dart client ran, from `B004`
- `ADR-0013` — deletion via tombstone and purge
