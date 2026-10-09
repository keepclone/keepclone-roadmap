# Test that conflict detection still works while a note is open in the editor

# Abstract

When a person is typing in an open note and a sync finds that note's
history cut off by another device (a fork), the typed text must survive
as a copy and the person must be told. Every part of that is tested,
but in separate tests at separate layers; no test drives the whole case
through the API a shell uses, with the typed text not yet due to be
sent. This task adds that one test, or is deprecated if the maintainer
finds the existing tests enough.

# Context

**A fork** (ADR-0040, ADR-0027): another device cut the note's history
past what this device holds. This device keeps what it owes of the note
as a new note (the copy), resets the note to the account's state, and
raises a notice. "Owes" means the row has a `due_at` or rows in the
outbox (`fork.rs:154`, `owes_an_edit`).

**The filed claim is out of date.** It said every fork test ran with no
editor holding the note. At `aea760ac`:

```yaml
F108's criterion: "a pass over an open note leaves ... its fork
                  detection intact"

the fork is detected while a session holds the note, as with none:
  account_sync.rs  an_open_note_a_fork_resets_is_opened_again_on_the_
                   accounts_state (F098, reworked by B093): the laptop
                   types into the open note, the phone runs past the
                   horizon; one notice, the note reads as the account
                   has it, the copy holds what was typed, typing after
                   reaches the phone. The pass runs the seal of open
                   records over the note (pass.rs:429).
  sync keystrokes.rs a_fork_reset_survives_the_next_keystroke (T024):
                   the same at the engine, the note held open there
  sync notes.rs    a_note_behind_the_horizon_forks_once_into_a_copy_
                   and_a_notice (F098): the closed-note case, with the
                   same assertions

what the open session sees, and what the shell is told:
  account_sync.rs  the reset tests of B093 and B157: a reset note is
                   reopened on the reset row, or closed and reported
                   changed when it will not reopen; each reset is
                   applied once
  application_view.rs (B041, F151): NoteChanged{Remote}; every view
                   drawn before the reset answers ViewOutOfDate; a read
                   after it answers a new view a keystroke lands under;
                   the same for a flush and a refused pass; the reopen
                   happens in the pull step that reset the note
  application_rows.rs a_horizon_copy_raises_one_notice_naming_both_
                   sides (F109): NoticeRaised, once — on a closed note

an owed edit not yet due makes a copy:
  sync notes.rs    an_unsealed_edit_owed_for_a_note_purged_elsewhere_
                   is_kept_as_a_copy (B088): the tombstone case;
                   owes_an_edit is shared with the horizon case
```

**What no single test shows:** a shell holding the note open in its
editor, typing text whose `due_at` is still ahead when the pass pulls the
fork, and in that pass hearing both that the note moved and that a copy
was kept, with the copy holding the text. This is the common real case:
a device back after months, the person typing before the first sync
finishes. The tombstone version of it has such a test
(`application_record.rs`, `a_tombstone_drops_the_session_in_the_step_of_
its_page`, B088); the horizon version does not.

Decided (open to veto in `30-plan.md`): the recommendation is to
deprecate this task; if it is kept, it is the one test above, in the
core crate's facade tests, changing no source.

# Goal

A person typing in an open note when a fork arrives is shown, by one
test at the shell's API, to keep what they typed as a copy and to be
told so — or the task is deprecated as covered.

# Acceptance Criteria

- One test drives a shell that holds a note open and has typed into it,
  text not yet due, when a pass pulls a fork of that note. It shows, for
  that pass: the shell is told the note moved and is raised one notice
  naming the note and its copy; the note reads as the account has it;
  the copy holds what was typed; a view drawn before the pass is
  refused; the other device ends with the note as the account had it
  and the copy holding the typed text.
- No source file under `core/crates/*/src` changes.
- `cd core && cargo fmt --check`, `cargo clippy --all-targets -- -D
  warnings` and `cargo test` are clean.

# Evidence

- `F108`'s `10-description.md` — the criterion
- `core/crates/keepclone-sync/src/fork.rs:154` — `owes_an_edit`
- `core/crates/keepclone-sync/src/pass.rs:1-33`, `:429` — pull before
  the seal of open records
- `core/crates/keepclone-core/src/account/notes.rs:558`, `:587` —
  `refresh_open_notes`, `reopen_reset_note`
- `core/crates/keepclone-core/src/application/editor.rs:495` —
  `forget_reset_views`
- the tests named in Context
- `ADR-0027`, `ADR-0040` — what a fork is and what is kept
