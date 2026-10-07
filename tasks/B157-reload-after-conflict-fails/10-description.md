# Keep an open note correct when its reload after a sync conflict fails

# Abstract

When a sync conflict splits a note that is open in the editor, the app
keeps this device's version as a copy, resets the note to the other
device's version, and reloads the open editor from it. If that reload
fails, the editor goes on working on the old version, the screen is not
told, and every change made to the note until a later reload succeeds
is refused (the field then says it could not be saved) and dropped when
that reload lands.

# Context

## The path, at f759ff94 (after F151)

```yaml
core/crates/keepclone-core/src/account/notes.rs:
  487-501  refresh_open_notes: resets taken from the engine go into
           unapplied_resets; a note that fails keeps its reset
  503-534  refresh_open_note: a reset note -> read_note, then
           open_session(stored); an error in either returns with the
           pre-reset session still in open_notes
  339-348  close_note drops the unapplied reset
  390-415  edit_note, 1199-1215 apply_to_note: the session takes the
           change, then engine.write_note merges it into the row
core/crates/keepclone-core/src/account.rs:
  111-118  the unapplied_resets field
  378-429  record_stepped, bring_open_notes_up: every step of a record
           pass, and every flush, ends in refresh_open_notes
core/crates/keepclone-sync/src/fork.rs:
  58-98    behind_horizon: the reset row is a blank note plus the
           arriving checkpoint, so it is shallow at the checkpoint's root
core/crates/keepclone-sync/src/engine.rs:
  1193-1244 merge_edit: an import that errors or waits is refused and
           the transaction rolls back
core/crates/keepclone-document/src/loro/document.rs:
  794-812  import: a delta depending on history before this document's
           shallow root fails with BehindCheckpoint
```

## What a write in the window does (traced, not run)

The pre-reset session holds history up to where this device stood
before it went past the horizon. The reset row is shallow at a root cut
after that. A change typed into the session depends on the session's
last change, which the row's version covers but which lies before the
row's root. So `merge_edit`'s import fails with `BehindCheckpoint`, the
write rolls back, and the command answers `Internal`. The row stays
correct and nothing reaches another device. Neither outcome the first
draft named (a waiting import, or a merge of the copy's text back into
the note) follows from the code; the first test of the plan records
which answer the base actually gives.

What the person meets in the window:

- every edit, pin, colour or label change to the open note is refused;
  after `B156` the editor locks and says the note could not be saved;
- the editor shows the pre-reset text, which is also in the copy;
- whatever was typed stays in the session only, and goes when a later
  refresh reopens the note on the reset row;
- every record pass ends `Refused` with the read's error while the
  reopen keeps failing.

## When the window opens

Only when the refresh in the reset's own step cannot read or reopen the
reset row it has just written. No transient cause was found on a
device: the core has one connection (ADR-0038, "Why one writer"), so
the database is not "briefly busy", and a local row is not sealed, so
no keyring is read. What remains is a storage fault or a row that will
not decode, which a later read may not cure: the window can then last
as long as the note stays open. Rare, but the cost falls on the person
typing.

## Decided (defaults open to veto, listed in `30-plan.md`)

- **A reset that will not reopen ends the session**, as a tombstone
  already does: the note is reported changed in that step, a read or an
  edit after it answers `NoteNotOpen`, and the shell's existing answer
  to that (`OpenNote`, then a read; `B152`'s handover of what was typed)
  reopens the note on the reset row, with every view drawn before
  refused. Nothing then waits for a later refresh, so `unapplied_resets`
  goes.
- No message change, no binding change, no shell change.

## Neighbours

- `B050` (done): the refusal that keeps a waiting local import out.
- `B151` (done): the view log renewed when the reopen succeeds.
- `B152` (done), `B156` (review): what the editor does with
  `NoteNotOpen` and with any other refusal.
- `B161`: the view log a refresh leaves when it ends a session; this
  task adds one more such path and does not fix it.
- `B136`: the engine's kept copy; untouched here.
- `D045`: a refused write leaves the session ahead of the row.

# Goal

No write reaches a fork-reset note's row from the session that predates
the reset, whether or not the reopen in the reset's step succeeded, and
the shell is told in that step and recovers by opening the note again.

# Acceptance Criteria

- A core test: a fork reset of an open note whose reopen fails (a
  fault injected into the read), the read then healed, then an `Edit`
  of the note: it is refused `NoteNotOpen`, and the note as stored and
  as the other device pulls it is the reset note alone. Red at
  f759ff94.
- In the step whose reopen failed, `NoteChanged { Remote }` is raised
  for the note; an `OpenNote` after the heal answers `Done`, the read
  after it shows the reset note, and an operation naming a view drawn
  before the reset is `ViewOutOfDate` (`B151`'s criterion on this path).
- An `OpenNote` while the row still will not read is refused and holds
  no session over the pre-reset document.
- A pass whose reopen failed still ends with that failure.
- `refresh_open_notes`' doc comment, `core/doc/architecture/sync.md`
  and `core/doc/architecture/application-api.md` say that a reset that
  will not reopen ends the session, and nothing says a reset waits.
- The core gate in `core/CLAUDE.md` is clean.

# Evidence

- `core/crates/keepclone-core/src/account/notes.rs:339-348, 487-563`
  (at f759ff94)
- `core/crates/keepclone-core/src/account.rs:111-118, 378-429`
- `core/crates/keepclone-sync/src/fork.rs:58-98`,
  `engine.rs:1193-1244`
- `core/crates/keepclone-core/tests/account_sync.rs:378-525`: the
  reset scene and its `StoredRows` fault (`support/unreadable_note.rs`)
- `core/doc/architecture/sync.md:495-507`, "A local edit's import never
  waits"; `application-api.md:2007-2024`
- `F151`'s plan, D10 and D11
- Found in `B050`'s review, 2026-09-26
