# Refuse a keystroke drawn against a note a fork reset replaced, whatever view it names

# Abstract

A fork reset replaces the open note's document with the pulled version
(ADR-0027 §4; the local edit becomes the copy). The core then gives the
note a fresh view log, and a fresh log starts at view 0. A shell whose
drawn view is also 0 names the view the core holds, so its next
keystrokes are applied **unrebased**, at offsets counted in the text it
drew, against a document it never drew. The doc comment says the next
operation answers `ViewOutOfDate`; that is true only for a view above 0,
and view 0 is the ordinary case, because a shell's own typing does not
move its view.

# Context

## The path, at 74b466f

```yaml
core/crates/keepclone-core/src/application/editor.rs:
  375-386  forget_reset_views: `logs.insert(note_id, ViewLog::default())`
           - the doc comment: "The next operation carrying one is
             ViewOutOfDate, and the shell reads the note again"
  151      edit: `!holds(view)` refuses; holds(0) is true on a fresh log
  397-417  rebased: `is_current(view)` takes no transform at all
  447-470  account_for: the shell's own writes rebase the kept entries
           and absorb only automatic commits, so typing leaves the view
           where the last read put it
core/crates/keepclone-core/src/application/view_log.rs:
  53-57    ViewLog derives Default: view 0, no entries
  73-82    holds / is_current
core/crates/keepclone-core/src/application.rs:
  307-314  changed_notes: forget_reset_views, then NoteChanged per note
core/crates/keepclone-core/src/account/notes.rs:
  500-506  refresh_open_note: a reset note's session is opened afresh
           from the reset row and recorded for take_reset_open_notes
core/crates/keepclone-core/tests/application_view.rs:
  833-910  the three reset tests arrange a drawn view of 1 and pin
           `view() == 0` after the reset: the bug stated as the contract
```

**Reproduced at 74b466f** with a throwaway test through
`Session::dispatch`: a drawn view of 0, a reset pulled under it, then
`InsertText { at: 3, "Z" }` and `Backspace { caret: 2 }` against view 0.
Both answered `Edited`; the note read `yyZyyyy…`, the character inside
the other device's run and one of its characters gone.

So the refusal the comment promises depends on the number the shell
happens to hold: a shell that absorbed a remote change or an automatic
commit (a list marker) since its last read names a view above 0 and is
refused; one that only typed names 0 and is not.

## What a person sees

Two devices edit one note, this one offline with the editor open. On
reconnect the pass forks: the other device's version becomes the note
and this device's becomes the copy, with a notice (ADR-0027 §5,
ADR-0030). The editor gets `NoteChanged` and reads the note in the
first gap between keystrokes (`mobile/doc/architecture/editor.md`, "A
late answer may not rewind the field"). Every keystroke sent before
that read lands at its own offset in the other device's text:

```text
this device drew:  Buy milk|            (typing " and eggs")
the note becomes:  Call the plumber     (the other device's version)
keystrokes in flight " an" at 8..11:  Call the an plumber
a backspace at 8:  Call th plumber      (a character nobody here saw)
a selection delete over its own words: takes the other device's words
```

The copy holds what this device wrote up to the reset, not these
keystrokes. The damaged text is the note, and it syncs to every
device. A delete taking text the person never saw is the anomaly the
view log exists to prevent (`view_log.rs` `rebase_operation`, D2).

## Placement

A fork under a live editor is rare (ADR-0027: this device edited
offline while another edited the same note), and the window is the
keystrokes between the reset pass and the shell's read. But the
outcome is text written into or deleted from a version the person never
saw, silently and everywhere, which is the data-loss half of the rule
that places a task in v2.0 — the same class as `B115` (a keystroke at
the wrong offset beside a remote insert), which v2.0 holds.

## The fix

No rebase exists across a reset: nothing relates an offset in the
document that is gone to one in the document that replaced it. So the
only right answer to a view issued before the reset is the refusal the
comment already promises. The log keeps counting instead of starting
again: a reset restarts it in place, nothing kept and its view one past
the highest the old log issued, so every view the shell drew before the
reset fails `holds` and a read after it names the new number. No
message changes.

Handing the shell a fresh view with the reset event was rejected: the
keystrokes that misplace are already queued behind the pass when the
event is raised, naming the number the core reuses, so only the core
can tell them apart — by never reusing it.

## Neighbours

- `B115` (landed, in 74b466f): the insertion tie in `ViewLog::rebase` and
  `rebase_operation`. It changes how a held view is rebased, not which
  views are held; no conflict, but both touch `view_log.rs`.
- `B041` (done): built the view log's rebase and `forget_reset_views`.
- `B152`: a `ViewOutOfDate` on a keystroke drops everything typed until
  the next read. This task turns today's misplaced keystrokes into
  refused ones, so after it every reset with typing in flight reaches
  `B152`'s loss (the keystrokes are lost either way; after this they
  damage nothing).
- `F151`: re-founds the reset's refresh on one page step; the view log
  has to be restarted in that step too. It gets the restart as one
  in-place call, and `forget_reset_views`' comment saying it must run
  before any operation is served against the reopened session.
- `T045` (ready): comments on `KEPT` and the bound's paragraph in
  `application-api.md`, the same section this task adds to; no
  conflict in behaviour.

## B152 stays in v2.1 (default, open to veto)

What the person sees after this task: typing offline, they reconnect;
the note turns into the other device's version and a notice says theirs
was kept as a copy. The one or two characters typed while that pass
answered are in neither — refused, then repainted away with the rest of
the local text, which the copy holds up to the reset. Today those
characters land inside the other person's words on every device, and a
backspace deletes a character nobody here saw. A lost keystroke at a
rare, announced swap is the lesser loss, and where refused text typed
against a replaced version should go (the note or the copy) is
`B152`'s open product question, which a data-integrity fix should not
wait on. Alternative: move `B152` into v2.0 and land the two together.

## Open questions

- None left to the executor. The `B152` placement above is a default
  for the maintainer to confirm.

# Goal

An operation named against any view the core issued before a fork
reset is refused with `ViewOutOfDate`, whatever number it names, and
writes nothing; the doc comment says what is true.

# Acceptance Criteria

- A core test through the application API: open a note, type without
  any unseen change (view 0), fork-reset the note under the open
  session, then send an `InsertText` and a `Backspace` against view 0.
  Both are refused with `ViewOutOfDate` and the note reads as the pulled
  version. Red at 74b466f.
- The same with a drawn view above 0 stays refused (today's behaviour,
  pinned).
- After the shell reads the note again, the view the read answers is
  above every view drawn before the reset, and an operation naming it
  is applied where it was typed. No test pins `view() == 0` after a
  reset.
- No message, binding or `mobile/` change.
- `forget_reset_views`' doc comment and the view log's paragraph in
  `core/doc/architecture/application-api.md` say how a reset retires
  every earlier view.
- The core gate in `core/CLAUDE.md` is clean.

# Evidence

- `core/crates/keepclone-core/src/application/editor.rs:151, 375-386,
  397-417, 447-470` (at 74b466f)
- `core/crates/keepclone-core/src/application/view_log.rs:53-82`
- `core/crates/keepclone-core/src/application.rs:307-314`
- `core/crates/keepclone-core/src/account/notes.rs:500-506, 578-589`
- `core/crates/keepclone-core/tests/application_view.rs:833-910`
- The throwaway reproduction in B151's preparation, 2026-09-26
- Found in `T045`'s and `B050`'s preparation, 2026-09-26
- `ADR-0027` §4-5, `ADR-0030`; `B041`'s result; `B115`
