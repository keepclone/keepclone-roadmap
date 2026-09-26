# Plan

## Analysis

Line numbers at `74b466f` (B115 landed; the description's were at
`e185e52`).

```yaml
the reset:
  core/crates/keepclone-core/src/account/notes.rs:
    500-506  refresh_open_note: a note with an unapplied reset is opened
             afresh from the reset row (open_session), recorded in
             reset_open_notes and changed_open_notes
    585-589  take_reset_open_notes drains that set
  core/crates/keepclone-core/src/account.rs:321-337
    refresh_after runs the refresh whatever the engine answered, inside
    the same command as the pull
  core/crates/keepclone-core/src/application.rs:307-314
    changed_notes: forget_reset_views, then one NoteChanged per note.
    Every path that pulls reaches it in the same command: the pass
    (application.rs:291), pulled() for a flush or a refused pass
    (application/sync.rs:318), the transfer (sync.rs:422)
the log:
  core/crates/keepclone-core/src/application/editor.rs:
    382-386  forget_reset_views: logs.insert(note_id, ViewLog::default())
             - the doc comment (375-381) promises ViewOutOfDate for "the
               next operation carrying one"
    151      edit: `!holds(view)` refuses
    405      rebased: `is_current(view)` takes no transform at all
    447-470  account_for: the shell's own writes rebase the kept entries
             and absorb only automatic commits
  core/crates/keepclone-core/src/application/view_log.rs:
    53-57    ViewLog derives Default: view 0, no entries
    73-82    holds (oldest <= view <= self.view) / is_current
the shell:
  mobile/lib/notes/editor/open_note_editor.dart:
    109      _view, set only from a read (_show 834, _showRows 854)
    566-583  _sendEdit names _view on every keystroke, never waiting
    958-969  NoteChanged (any origin but its own command) wants a
             reconcile; it runs in the first gap with nothing in flight
    985-1000 ViewOutOfDate wants a reconcile; nothing else happens
```

**The mechanism.** A shell that has only typed since its last read names
the view that read answered; a note it opened and never saw an import
or an automatic commit on names 0. A fork reset (ADR-0040's horizon
case, ADR-0027 §4: this device owed an edit, so it typed without
absorbing anything) replaces the log with `ViewLog::default()`. The
keystrokes the shell sends between the reset command and its reconcile
name 0, the fresh log holds 0 and is at 0, so `edit` takes them as
current and writes them unrebased, at offsets counted in the text the
shell drew, into the document that replaced it. A shell whose view is
above 0 is refused, as the comment says; the existing tests
(`tests/application_view.rs:833-910`) arrange `drawn == 1` on purpose
and pin `view() == 0` after the reset (:902-907), which is the bug
stated as the contract.

**Reproduced at `74b466f`**, with a throwaway test (reverted): the
existing `a_window_a_fork_will_reset` arrangement, with the note closed
and opened again after its import so the read answers 0; after the
reset pass, `InsertText { at: 3, "Z" }` and `Backspace { caret: 2 }`
against view 0 both answer `Edited`, and the note reads `yyZyyyy…`: the
character landed inside the other device's run and the backspace took
one of its characters. Without the import the pull did not reset the
note in that arrangement (it imported, view 1, rebased), so whatever
arrangement the red test uses has to be shown to reset.

**Where the shell stands after the fix.** It is unchanged: a refused
keystroke wants a reconcile (`_afterRefusal`), the read hands over the
new view, and the next keystroke names it. The keystrokes refused in
between are repainted away (`B152`); the copy holds what this device
wrote before the reset, not those. No loop: the read answers a view the
log holds.

## Implementation Strategy

**The log keeps counting across a reset** (the filed default, kept).
A reset restarts the note's log in place: no entries, and a view one
past the highest the old log issued. Every view drawn before the reset
is then at most the old count, below the new log's oldest, and fails
`holds`; a read after it answers the new number, which holds.

```yaml
primitive:
  ViewLog::restart(&mut self)  # entries cleared, view + 1; in place
  forget_reset_views: self.log_of(&note_id).restart() for each note
    take_reset_open_notes names - never an insert of a default log
```

Rejected on the way:

```yaml
hand_the_shell_a_view_with_the_reset:
  a NoteChanged or a reset event carrying the new view. The keystrokes
  that misplace are already queued behind the pass when the event is
  raised, naming the number the core reuses; only the core can tell
  them apart, by never reusing it. It is also a message and binding
  change for nothing the restart does not do.
a_rebase_across_the_reset:
  nothing relates an offset in the replaced document to one in the new
  one; the refusal is the only right answer (the description, "The fix").
a_process_wide_floor:
  new logs of any note, on open too, start above every view any log has
  issued, which would also cover a note closed and reopened under a
  live editor (Findings). Wider than this task, and it moves the view a
  first open answers; kept out, open to veto.
```

## Files to Modify

```yaml
core/crates/keepclone-core/src/application/view_log.rs:
  ViewLog::restart, and its doc: what a reset retires and why the count
  keeps running. A unit test in the module only if the facade tests
  cannot name the claim.
core/crates/keepclone-core/src/application/editor.rs:
  forget_reset_views restarts the log in place; its doc comment says
  every view drawn before the reset is refused, whatever number, and
  that the restart has to happen before any operation is served against
  the reopened session (the command that reopened it, today).
core/crates/keepclone-core/tests/application_view.rs:
  the view-0 reset tests, and the existing three moved off `view() == 0`
  (see Checklist).
core/doc/architecture/application-api.md:
  "An offset is counted in the view the operation names": one bold
  paragraph, a reset keeps the count running and retires every earlier
  view. Inside the existing trap section, so no new trap block.
```

## Task Checklist

1. Baseline: the core gate on the base, recorded.
2. Red at the base, through `Session::dispatch` in
   `tests/application_view.rs`, beside the three reset tests:
   - a note open with the shell's drawn view 0 and a fork reset pulled
     under it: an `InsertText` and a `Backspace` against view 0 are
     each `ViewOutOfDate`, and the note reads as the pulled version,
     with nothing of either written;
   - the same reset with a drawn view above 0 stays refused (the three
     existing tests carry it; keep them);
   - after the reset the view the read answers is above every view
     drawn before it, and an operation naming it is applied where it
     was typed.
   The pass is enough for the view-0 case; the flush and the refused
   pass reach the same `forget_reset_views` and are already pinned for
   a view above 0.
3. Replace `assert_the_old_view_is_spent`'s `view() == 0` with the
   claim above; its message says the count runs on.
4. `ViewLog::restart`; `forget_reset_views` calls it. Tests green.
5. Doc comment of `forget_reset_views` and the paragraph in
   `application-api.md`.
6. Show the load-bearing claim fails: restore the insert of a default
   log and see the view-0 tests go red; record the output in the log.
7. Done gate; `50-result.md` with the proposed commit, naming `B152`'s
   loss as known and where it stands.

## Boundaries

```yaml
messages:     no change to Command, Reply, Failure or the Note answer;
              no binding regeneration. The fix needs none.
crdt:         keepclone-document untouched; the reset, the copy and the
              session reopen in account/notes.rs are not changed.
view_log:     rebase, map_offset, map_range, rebase_operation, tie_of,
              absorb and KEPT unchanged - B115's tie and T045's bound
              are theirs. restart is additive.
editor.rs:    edit, hold_caret, rebased, account_for unchanged; open_note
              and close_note keep ViewLog::default() (the reopen case is
              a finding, not this task).
mobile:       untouched. The shell's refusal path already reconciles;
              keeping the refused keystrokes is B152's.
application:  changed_notes' order (forget_reset_views before the
              NoteChanged it raises) unchanged; where it is called is
              F151's.
```

## Definition of done

```sh
cd core && cargo fmt --check                            # clean
cd core && cargo clippy --all-targets -- -D warnings    # clean
cd core && cargo test                                   # all green
cd core && cargo test -p keepclone-core --test application_view reset
                                   # green, and lists the new view-0 tests
                                   # (their names say "reset")
grep -n "ViewLog::default()" core/crates/keepclone-core/src/application/editor.rs
                                   # one line, open_note's; none in
                                   # forget_reset_views
grep -n "starts again" core/crates/keepclone-core/tests/application_view.rs
                                   # returns nothing
git diff --stat -- mobile core/crates/keepclone-document core/bindings
                                   # returns nothing
```

No device step: a fork reset under a live editor with keystrokes in
flight cannot be staged by hand (it needs an offline edit on this
device, a checkpoint past the horizon on another, and typing during the
reconnect pass's reply). `cairn context` changes only if a trap block
is added, which this plan does not do.

## Risks

```yaml
the_red_test_does_not_reset:
  an arrangement where the pull imports rather than resets passes at
  the base for the wrong reason (seen in the probe). Shown by the test
  asserting the note reads as the pulled version, not the shell's.
a_reset_with_no_log:
  forget_reset_views for a note the facade holds no log for would
  restart a default one at 1; harmless (no shell drew it), and log_of
  already creates one on demand.
F151_moves_the_call:
  once the record pass parks, a command can be served between a page's
  reopen and a pass-end forget_reset_views; the restart then comes too
  late. The doc comment states the ordering so F151 finds it; F151's
  description already names the step.
```

## Findings (to file, not to fix here)

- A note closed under a live editor (`copy_review_screen`'s dispose
  closes the session the editor holds; there is no reference count)
  reopens with a log at 0, so a keystroke sent between the reconcile's
  `OpenNote` and its read, naming 0, is applied unrebased against a
  document a pass may have moved while it was closed.
