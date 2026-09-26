# Plan

## Analysis

Line numbers at `a556344`.

```yaml
where a log is made:
  core/crates/keepclone-core/src/application/editor.rs:
    72-76    open_note: a note the account did not hold gets
             ViewLog::default(), view 0, overwriting any log left for it
    365-373  absorb_unseen: entry(..).or_default()
    395-397  log_of: entry(..).or_default()
where a log is dropped:
    86-93    close_note: logs.remove
    100-104  close_every_editor (Start, and the session lifecycle's
             closed() at application/session.rs:416-424): logs.clear
    389-393  forget_reset_views: restart in place (B151), view + 1
  core/crates/keepclone-core/src/account/notes.rs:496-499
             a note that no longer reads loses its session in the
             refresh; its log stays in Editors.logs until a Start
where a view is judged:
  core/crates/keepclone-core/src/application/view_log.rs:
    68-72    ViewLog { view, entries }, derives Default
    83-97    oldest / holds / is_current
    128-143  restart
  editor.rs:151, 236  edit and hold_caret refuse `!holds(view)`
```

**The mechanism** (reproduced, `10-description.md`). A shell that has
only typed since its read names the view that read answered - 0 for a
note it opened with nothing unseen since. Close drops the log; reopen
inserts one at 0; a keystroke naming 0 then `holds` and `is_current`,
and `rebased` (editor.rs:404-424) takes no transform: the offsets
counted in the text drawn before the close are written into the text
a pass moved while the note was closed. A view above 0 is refused only
because the fresh log has not reached it yet; once its count grew past
the old number it would be taken as current too.

**What the core can know.** `OpenNote` names a note and nothing else;
there is one client and no owner per session. What an operation brings
is a view number, and it tells an old draw from a new one only if no
number is issued twice for the note in this process. So the fix is in
the numbering, not the session.

**Where the shell stands after it.** Unchanged. The refused keystroke
(`ViewOutOfDate`) wants a reconcile (`open_note_editor.dart:1042-1056`);
the reconcile running for the `NoteNotOpen` reads the note and hands
over the new view; the next keystroke names it. No loop: the read
answers a view the log holds. The keystrokes refused in the gap are
repainted away (`B152`).

```text
SD  editor (view v)          core                         (after the fix)
    |-- Edit(n, v) ---------->| NoteNotOpen
    |-- OpenNote n ---------->| log n: view = floor  (floor > v)
    |-- Edit(n, v, at 12) --->| holds(v)? no -> ViewOutOfDate, nothing
    |                         |   written
    |-- Note n -------------->| NoteRead { view: floor }
    |-- Edit(n, floor, ..) -->| current: applied where typed
```

## Implementation Strategy

**No log issues a view number a dropped log already reached.** The
facade keeps one number for the process, the floor: one past the
highest view any log it dropped had reached. Every log it makes starts
there, and dropping a log (close, `Start`, a fork reset, a leftover
overwritten by an open) raises it. A reset is then "drop and make":
`B151`'s claim, by the same rule.

```yaml
Editors:
  floor: u32                       # 0 until a log is dropped
  retire(note_id)                  # remove the log, raise the floor to
                                   # its view + 1
  a log made on demand or by open  # ViewLog starting at the floor
ViewLog:
  a constructor at a given view (with no entries); restart removed -
  its reasoning moves to the floor's doc, which states the one rule
open_note (not held):   retire any leftover, then a log at the floor
close_note:             retire
close_every_editor:     retire every log (the floor survives Start)
forget_reset_views:     retire and make, per reset note
absorb_unseen, log_of:  or_insert_with a log at the floor
```

The first open of a note in a process still answers 0 (the floor is 0
until something is dropped), so tooling that opens a note and names 0
(`bindings/flutter/examples/second_device.rs`,
`mobile/tool/measure/core_bridge_test.dart`) keeps working.

Rejected on the way:

```yaml
reference_count_on_the_session:
  OpenNote counts holders, CloseNote releases one. Answers only a second
  holder's close, not Start or a future B157 close; needs every opener
  balanced (the copy review opens again on every remote NoteChanged and
  closes once, so it would leak a count and hold the session for the
  process's life); touches mobile and reverses the "no reference count"
  contract in application-api.md. Its one gain - the editor keeps its
  undo stack across the review's late close - is a finding.
per_note_floor:
  a map of retired views per note; keeps every note's first open at 0.
  Default open to veto: one number is enough, since a view only names
  its own note's log, and it has no entry per note ever closed.
keep_ViewLog::restart_beside_the_floor:
  two mechanisms for one claim; the reset becomes a drop and a make.
  Open to veto if the executor finds the restart reads better in place
  (the floor must still be raised past the restarted view).
tell_the_shell:
  OpenNote answering a view, or whether it opened anything: a message
  and binding change for what the numbering already settles.
```

## Files to Modify

```yaml
core/crates/keepclone-core/src/application/view_log.rs:
  a constructor at a given view; restart removed; the struct's doc says
  a log starts at the view it is given and why a number is never
  issued twice. Module tests keep ViewLog::default() if they use it.
core/crates/keepclone-core/src/application/editor.rs:
  Editors.floor and the retirement; open_note, close_note,
  close_every_editor, forget_reset_views, absorb_unseen, log_of go
  through it. Doc comments: the module head (a session's views), the
  floor (the rule and why: the core cannot tell a reopen under a live
  editor from a fresh open), open_note (a reopen retires every view
  drawn before, whatever its number), forget_reset_views (the F151
  ordering it states today stays).
core/crates/keepclone-core/tests/application_view.rs:
  the reopen tests; B151's view-0 reset arrangement
  (a_window_drawn_at_zero_a_fork_will_reset, 977-992) re-founded, since
  its close-and-reopen no longer answers 0.
other core tests naming a hard-coded view 0 after a CloseNote in the
same process (session.rs, application_rows.rs, application_editor.rs,
application_copies.rs): read the view instead, only where they go red.
core/doc/architecture/application-api.md:
  "What `Start` does to a session" (716-718): a note closed and opened
  again answers a view past every one drawn before the close; the reset
  paragraph (789-793) restated as the one rule. Inside the existing
  trap section; no new trap block.
```

## Task Checklist

1. Baseline: the core gate at the base, recorded (counts).
2. Red at the base, through `Session::dispatch` in
   `tests/application_view.rs`, names containing `reopen`:
   - drawn at 0, closed, the other device's change landed by a pass
     while closed, opened again: an `InsertText` and a `Backspace`
     against 0 are each `ViewOutOfDate`, and the note reads as the pass
     left it (nothing of either written);
   - the same with a view drawn above 0 whose number the reopened log
     reaches again by absorbing (a change landing after the reopen):
     refused - the claim is "whatever number", not only 0;
   - after the reopen the view a read answers is above every view drawn
     before the close, and an operation naming it lands where typed.
3. Re-found `B151`'s view-0 reset arrangement so it reaches view 0
   without a close and reopen in this process, and is shown to reset
   (the note reads `pulled()`); its three tests keep their claims.
   `assert_the_old_view_is_spent` keeps `view() > drawn`.
4. The floor and the retirement in `editor.rs`; the constructor in
   `view_log.rs`; `restart` removed. Tests green.
5. Other core tests that went red for naming 0 after a close: read the
   view. Record which in the log.
6. Doc comments and the two paragraphs in `application-api.md`.
7. Show the load-bearing claim fails: make `open_note` start its log at
   0 again and see the reopen tests go red; restore the in-place reset
   without raising the floor and see the reset tests go red; record the
   output in the log.
8. Done gate; `50-result.md` with the proposed commit, the findings
   below, and `B152`'s loss named as known.

## Boundaries

```yaml
messages:     no change to Command, Reply, Failure or the Note answer;
              no binding regeneration. The fix needs none.
crdt:         keepclone-document untouched; account/notes.rs's sessions,
              the reset reopen and refresh_open_note unchanged (the
              leftover log after a remote purge is retired by the next
              open or Start, not by the account).
view_log:     rebase, map_offset, map_range, rebase_operation, tie_of,
              absorb, forget_before, holds, is_current and KEPT unchanged
              - B115's tie and T045's bound are theirs.
editor.rs:    edit, hold_caret, rebased, account_for, caret_tie
              unchanged; a view is judged exactly as today, only the
              number a log starts at moves.
session:      no reference count; OpenNote on an open note keeps the
              session it has; CloseNote still closes it whoever holds it.
mobile:       untouched. The shell's refusal path already reconciles;
              keeping the refused keystrokes is B152's, the review's
              late close a finding.
application:  changed_notes' order (forget_reset_views before the
              NoteChanged it raises) unchanged; where it is called is
              F151's.
```

## Definition of done

```sh
cd core && cargo fmt --check                            # clean
cd core && cargo clippy --all-targets -- -D warnings    # clean
cd core && cargo test --no-fail-fast                    # all green
cd core && cargo test -p keepclone-core --test application_view reopen
                             # green, and lists the new reopen tests
cd core && cargo test -p keepclone-core --test application_view reset
                             # green, B151's six, the view-0 ones included
grep -n "ViewLog::default()\|or_default()" core/crates/keepclone-core/src/application/editor.rs
                             # returns nothing
grep -n "fn restart" core/crates/keepclone-core/src/application/view_log.rs
                             # returns nothing (unless the veto keeps it)
grep -n "the shell draws view 0" core/crates/keepclone-core/tests/application_view.rs
                             # returns nothing: no arrangement reaches 0
                             # by a close and reopen
git diff --stat -- mobile core/crates/keepclone-document core/bindings core/crates/keepclone-core/src/application/messages.rs
                             # returns nothing
```

No device step: the reachable path needs the copy review's `OpenNote`
queued behind a pass, the person leaving it and opening the same note
inside that pass, a change landing while the note is closed, and typing
in the reopen's gap. `cairn context` changes only if a trap block is
added, which this plan does not do.

## Risks

```yaml
the_view_zero_reset_arrangement:
  B151's own note says that without the import the pull did not reset
  the note in its arrangement; the new one may need another way to
  reach 0 (the note written and pulled before this process first opens
  it). Shown by the test asserting the note reads pulled(). If no
  arrangement reaches 0 under a reset, say so in the log: view 0 is
  then only a first open's, and the reset tests pin a view above it.
hard_coded_zero_elsewhere:
  a test or tool naming 0 after a CloseNote of any note in the same
  process now meets ViewOutOfDate. The contract always said to name the
  view a read answered; fix the test, not the floor. Mobile's fake-core
  tests are unaffected; mobile/tool/measure opens its note first.
a_new_application_resets_the_floor:
  the session lifecycle's closed() (sign-out, the server's drop) makes
  a fresh Application with the floor at 0. No editor outlives that (the
  account screen pops to the first route); stated in the floor's doc,
  not handled.
F151_moves_the_call:
  a parked record pass must retire a reset note's log before serving
  any operation against the reopened session; the doc comment keeps
  saying so.
```

## Findings (to file, not to fix here)

- The copy review's late `CloseNote` (`copy_review_screen.dart:168-171`)
  closes a session an editor opened meanwhile on the same note: the
  editor loses its undo stack and carets and the keystroke that meets
  `NoteNotOpen` (after this task, nothing is misplaced).
- A note that no longer reads loses its session in the refresh
  (`account/notes.rs:496-499`) but keeps its view log in
  `Editors.logs` until the next `Start`.
