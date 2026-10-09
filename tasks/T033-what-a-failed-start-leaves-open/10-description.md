# Close every open note at start, even when one of them fails

# Abstract

When the app's screen restarts while the core keeps running, `Start`
closes every note left open. If the database refuses the write that
closes one, the core stops there: the notes after it in id order stay
open, the notes before it are closed, and nothing says which. Four
places in the code and the core's API page describe a different
outcome, so a developer writing an app on the core cannot know what
state a refused `Start`, or a refused sign-out, leaves.

# Context

`Start` is what a restarted shell sends before it can draw. A first
`Start` in a process finds nothing open; a second one finds whatever
the previous screen left open — after a hot restart, or when Android
rebuilds the app's screen inside a process it kept. It drops every
view, then closes every editor session. Closing a note *seals* it:
the edit it owes is made due at once, so the next pass sends it.
Nothing typed is ever lost by closing; every operation is already
stored.

What the code does at `12fc8927`:

```yaml
application.rs:610           Application::start
  views.clear()
  close_every_editor()       # application/editor.rs:204
    held, answered, logs     # every caret and view log dropped first
    account.close_open_notes()   # account/notes.rs:412
      for each open note, in id order:
        close_note(id)?      # :402 — drops the session, then the seal
                             # write; the `?` stops the loop
  Err -> Reply::Refused
```

After a refused `Start`:

```yaml
notes before the failing one:  closed, sealed
the failing note:              closed (its session is dropped before the
                               seal write), not sealed: its edit goes
                               out on its cadence, 5 s by default,
                               instead of at once
notes after it:                still open, with their undo stacks, but
                               every caret and view of theirs dropped
the refusal:                   the store's failure; names no note
```

The same function runs before a sign-out (`application/session.rs:548`),
so a refused sign-out leaves the same split.

What the person sees today: the start screen's "keepclone did not start.
Try again." (`mobile/lib/start_screen.dart`, the `other` case). Each Try
again closes the notes the last one did not reach, so a refused `Start`
clears after at most one tap per note that fails. Nothing written is
lost. The harm is to the contract, not to the notes: these statements
are false today —

```yaml
application.rs:601-609     doc on `start`: the success path only
session.rs:241-243         "a session that could not be sealed is not a
                           session that has been dropped"
session.rs:526-528         "a close that fails hands the account back
                           untouched"
application-api.md:367-368 "`Start` itself refuses nothing"
application-api.md:2778-2781 "a sign-out refused because an editor would
                           not seal writes nothing"
```

No other task fixed it: no commit since the task was filed touches
`close_open_notes` or `close_every_editor`, and no task in the archive
names it.

Decided (open to veto, `30-plan.md`): every session is closed even when
a seal fails, and the refusal is the first failure. A refused `Start`
then leaves no editor session open, so the refusal has nothing to name
and no core message changes. `Start` still refuses, so the person still
sees the start screen once; the next Try again starts.

# Goal

A refused `Start` and a refused sign-out each leave one stated outcome —
no editor session open — and a test holds the core to it.

# Acceptance Criteria

- When the store refuses the seal of one open note among several, a
  `Start` closes every one of them: afterwards none answers as open, and
  every note whose seal was written owes its edit at once.
- The `Start` is still refused, and the next `Start` answers `Started`.
- A sign-out refused the same way also leaves no editor session open,
  and the next sign-out goes through.
- A refused single-note `CloseNote` has closed the note and restates
  the status, as a close that went through does (V5): a trashed note
  left out of the trash's instant for being open is named again.
- The doc comments on `start`, `close_every_editor` and
  `close_open_notes`, the two comments in `session.rs`, and the two
  passages of `application-api.md` say what a refused `Start` and a
  refused sign-out leave; the doc on `close_note_and_restate` and the
  API page say what a refused `CloseNote` leaves.
- `cd core && cargo fmt --check`, `cargo clippy --all-targets -- -D
  warnings` and `cargo test` are clean.

# Evidence

- `F108`'s `50-result.md` — the review that found it
- `core/crates/keepclone-core/src/account/notes.rs:402-417` —
  `close_note` and the loop that stops at its first error
- `core/crates/keepclone-core/src/application.rs:601-618` — `start` and
  its doc comment
- `core/crates/keepclone-core/src/application/session.rs:241-243`,
  `:526-528` — the two comments that describe an all-or-nothing close
- `core/doc/architecture/application-api.md:361-369`, `:1020-1026`,
  `:2773-2781` — the pages `Start` and a refused sign-out are specified
  on
- `D023`'s `50-result.md` — triaged as rare
