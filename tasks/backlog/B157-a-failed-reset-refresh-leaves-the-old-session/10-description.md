# Keep a pre-reset session from writing into the reset row after the refresh that reopens it failed

# Abstract

A fork reset rewrites the open note's row with the pulled version; the
refresh after the pass then reopens the note's session from that row,
so no keystroke carries pre-reset history into it. When the reopen
fails, the reset is kept in `unapplied_resets` and the **pre-reset
session stays open** until a later refresh succeeds, which happens only
after the next pass. Every keystroke in between is written by
`merge_edit` into the reset row from a session that still holds what
the fork moved into the copy. The shell is not told: no `NoteChanged`
is raised and `B151`'s view restart does not run.

# Context

## The path, at ebeff18

```yaml
core/crates/keepclone-core/src/account.rs:
  270-293  every pass kind ends in refresh_after
  321-332  refresh_after: refresh_open_notes, then the purge strip; the
           error is answered, nothing retries
core/crates/keepclone-core/src/account/notes.rs:
  472-487  refresh_open_notes: resets taken from the engine go into
           unapplied_resets; a note that fails keeps its reset
  489-520  refresh_open_note: a reset note -> read_note, then
           open_session(stored); an error in either returns before
           reset_open_notes and changed_open_notes are written
  329-333  close_note drops the unapplied reset
core/crates/keepclone-core/src/application/editor.rs:
  389-393  forget_reset_views restarts only the notes in
           reset_open_notes: none, when the reopen failed
core/crates/keepclone-sync/src/engine.rs:
  1160-1205 merge_edit: an import that waits is refused (B050); one that
           does not is merged into the row
```

## What it costs

Two outcomes, and which one a keystroke meets is not traced:

```yaml
the_import_waits:     B050 refuses it; the editor re-reads (from the
                      same pre-reset session) and every later keystroke
                      is refused the same way: B156's loss, and every
                      pass ends Refused until a refresh succeeds
the_import_applies:   the pre-reset history merges into the reset row:
                      what the fork put in the copy comes back into the
                      note, beside the other device's version, and syncs
```

The failure that opens it is a read or a decode of the reset row
failing, transient in the ordinary case (a database busy, a keyring
briefly locked), so the window is usually one pass long. `F151`
re-founds the refresh on the page's step and requires the fork-reset
gap shut there; it does not claim a refresh that fails. `B151` handles
the reset that succeeds.

## After F151 (added 2026-09-26)

`F151`'s plan (`30-plan.md`, its refresh decision, D10 and D11) takes
the open-note refresh into the page's step: `refresh_after`
(`account.rs:321-332` above) goes, and its done gate greps for it
gone. A reopen that fails in a step keeps its reset
(`notes.rs:485-499` at d4517683) and the next *step's* refresh retries
it, so the pre-reset session's window runs to the next step, not the
next pass. D10 leaves the fix here and says this task "re-reads its
paths after F151"; D11 says `B156` is reached only through this
window, which `F151` does not widen.

So the line references in "The path" are ebeff18's and move with
`F151`; preparation re-reads them on `F151`'s result. The goal and the
acceptance criteria stand, with "the refresh after the pass" read as
"the refresh in the step". Depends on `F151`: the code this fixes is
rewritten there.

## Fix shapes (not decided)

```yaml
retry_before_serving:
  a note in unapplied_resets is reopened before any command touching it
  is served (edit, read, hold), and the reset events raised then;
  cost: an error there has to answer that command
refuse_until_applied:
  an edit to a note whose reset is unapplied answers NoteNotOpen (or
  ViewOutOfDate), so the shell reconciles, and its OpenNote reopens from
  the reset row; cost: a new refusal path; the shell's reconcile does
  the retry
```

## Placement: v2.1

Needs a fork reset under an open editor and a failed read of the reset
row in the same pass; `B050` already makes the waiting half loud.

## Neighbours

- `B050` (done): the refusal that makes a waiting import loud.
- `B151` (done): the reset that succeeds; its restart runs only then.
- `B156`: what the editor does with the refusal this window produces.
- `F151`: moves the refresh into the page's step; this task's fix must
  survive that move (or land inside it).
- `B155`: another path by which a session and its log part company.

## Open questions

- Which fix shape; and whether a write from the pre-reset session into
  the reset row waits or applies (trace it, with a test for each).

# Goal

No write reaches a fork-reset note's row from the session that predates
the reset, whether or not the refresh after the pass succeeded, and the
shell is told the note changed once the reset is applied.

# Acceptance Criteria

- A core test: a fork reset of an open note whose reopen fails once
  (a fault injected into the read), then an `Edit`: the row is not
  merged with the pre-reset session's history. Red at ebeff18.
- After the reopen succeeds, `NoteChanged` is raised for the note and
  views drawn before the reset are refused (`B151`'s criterion holds
  on this path too).
- `refresh_open_notes`' doc comment and `core/doc/architecture/sync.md`
  say what happens between a failed reopen and the next.
- The core gate in `core/CLAUDE.md` is clean.

# Evidence

- `core/crates/keepclone-core/src/account.rs:270-332` (at ebeff18)
- `core/crates/keepclone-core/src/account/notes.rs:329-333, 472-520`
- `core/crates/keepclone-sync/src/engine.rs:1160-1205`
- `F151`'s description, "The fork-reset gap stays shut"; its
  `30-plan.md`, D10 and D11, and `refresh_after`'s removal
- Found in `B050`'s review, 2026-09-26
