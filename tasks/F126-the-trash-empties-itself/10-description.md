# Take a note off the account when its time in the trash is up

# Abstract

Nothing sweeps the trash: past the window a note is only hidden from
the view, so it stays stored on every device and keeps syncing for ever
unless somebody taps Delete forever. The core gets the sweep the Dart
client ran on every pass.

# Context

```yaml
core/crates/keepclone-core/src/application/messages.rs:1008
  ViewFilter::Trash - "the trashed notes still inside the retention
  window (ADR-0013)"
core/crates/keepclone-core/src/application/views.rs:131-153
  admits(): standing.trashed_at.is_some_and(|at| at >= trashed_after)
  - a filter, and nothing else; its doc says "the purge that takes it
  off the account is another unit's"
core/crates/keepclone-core/src/application.rs:583-588
  trash_window_start(): now minus the account's window, what the trash
  shows "and what a purge would leave alone"
core/crates/keepclone-document/src/account/settings.rs:24,72-75
  DEFAULT_TRASH_WINDOW_DAYS = 7; the account's value rides the settings
  record
core/doc/architecture/application-api.md:447-451 ("The trash window")
  "Nothing here deletes on a timer: a note past the window is in no
  view at all and the purge that takes it off the account is another
  unit's"
```

No unit owns it. Searching the core for a purge or a sweep finds label
purging and the tombstone that follows an explicit `DeleteForever` —
nothing reads a note's age in the trash and acts.

`DeleteForever` (`Account::delete_forever`, `account/notes.rs`) reads
the stamp and writes the tombstone in one transaction
(`SyncEngine::checked_write`), and the next pass's step 3 sends
`DELETE /sync/records/{id}`. That is the act a purge is (ADR-0013's
2026-08-13 revision: "the same act"), and it is the one the sweep uses.

The Dart client did it unattended, at the end of every ordinary flush,
after its pull and its push: `note_repository.dart:595-599` queries
what was trashed before the cutoff, `note_service.dart:1455-1459`
unions that with what a person asked to be rid of, the notes handler
offers it as purgeable, and `sync_engine.dart:224-227`, `:1134-1142`
purges each one. A flush that could not reach the server purged
nothing.

Keep deletes a trashed note after seven days, and the window here is
the account's setting rather than a constant. A note nobody deletes by
hand is currently kept, synced and paid for indefinitely — against
`ADR-0013`, and against what the trash screen (`F120`) says happens.

# Goal

A note whose time in the trash is up leaves the account by itself, on
every device.

# Acceptance Criteria

- At the end of every sync pass that pulled to the end of the log
  (`PassOutcome::Completed`), the core deletes for good each note this
  device holds whose `trashed_at` is older than the account's window;
  the next pass sends its delete, as for `DeleteForever`.
- The window is the settings record's value as the sweep's own
  transaction reads it: a change to it takes effect at the next pass,
  without a restart. A value that will not read, or is not a positive
  number of days, sweeps nothing.
- A pass that did not pull to the end — offline, a 5xx, signed out —
  and the exit flush sweep nothing.
- A note a session holds open is not swept while it is open; the first
  completed pass after it closes sweeps it.
- A device that has been offline past the window agrees with the rest:
  a restore another device made while it was away survives its return,
  a note another device already purged is dropped without a copy, and
  two devices sweeping the same note leave it gone from the account
  with no copy anywhere.
- `core/doc/architecture/application-api.md` and the doc comments in
  `views.rs` and `application.rs` stop handing the purge to nobody and
  name the unit.
- Core tests cover a note inside the window, one past it, one deleted
  by hand, a window changed between passes, an open note, a pass that
  did not complete, and a device offline across the boundary.
- `cd core && cargo test` and `cargo clippy --all-targets -- -D
  warnings` are clean.

# Evidence

- `F120`'s preparation — no retention sweep exists anywhere
- `core/crates/keepclone-core/src/application/views.rs:131-153`
- `core/doc/architecture/application-api.md:447-451`
- `core/crates/keepclone-document/src/account/settings.rs:24`
- `frontend/lib/sync/domain/sync_engine.dart:224-227`, `:1134-1142` and
  `frontend/lib/notes/domain/note_service.dart:1455-1459` — the sweep
  the Dart client ran, from `B004`
- `ADR-0013` — deletion via tombstone and purge
