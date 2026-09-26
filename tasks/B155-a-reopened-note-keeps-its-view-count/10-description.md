# Refuse a keystroke drawn before its note was closed and opened again, whatever view it names

# Abstract

The core numbers the views of an open note from a log it keeps per
session. Closing the note drops the log; opening it again inserts a
fresh one at view 0. A shell still drawing the note from before the
close, whose view is also 0 (the ordinary case: its own typing does not
move the view), is then taken as current, and a keystroke it sends
between the reopen and its read is applied **unrebased** against a
document a pass moved while the note was closed. `B151` fixed the same
shape for a fork reset (`ViewLog::restart`: the count runs on); this is
the neighbour that fix does not claim. The fix is one rule for both: no
log issues a view number a dropped log already reached.

# Context

## The path, at a556344

```yaml
core/crates/keepclone-core/src/application/editor.rs:
  68-81    open_note: `if !held { logs.insert(note_id, ViewLog::default()) }`
           - "there is no reference count, so one CloseNote closes it and
             a second screen holding the note opens it again"
  86-93    close_note: `logs.remove(note_id)`; close_every_editor 100-104
           clears them all
  142-153  edit: `!holds(view)` refuses; holds(0) is true on a fresh log
  365-373, 395-397
           absorb_unseen and log_of: `entry(..).or_default()`, the same
           fresh log at 0
  389-393  forget_reset_views: B151's restart, the reset case only
core/crates/keepclone-core/src/application/view_log.rs:
  68-72    ViewLog derives Default: view 0, no entries
  88-97    holds / is_current
  128-143  restart
core/crates/keepclone-core/src/account/notes.rs:
  472-487  refresh_open_notes walks open notes only: a pass that moves a
           closed note raises no NoteChanged for it
mobile/lib/notes/editor/open_note_editor.dart:
  623-640  _sendEdit: every operation names `_view`, sent unawaited
  768-782  the reconcile: on NoteNotOpen it sends OpenNote, then reads;
           keystrokes typed after it started are sent meanwhile, naming
           the drawn view
```

## Reproduced at a556344

A throwaway test in `tests/application_view.rs` (reverted): the shell
draws "Oat milk" at view 0, closes the note, the other device's
`oat ` lands by a pass while it is closed, the shell opens it again and
sends against view 0:

```yaml
InsertText at 8 "!":   Edited; body "oat Oat !milk"  (drawn after "milk")
Backspace caret 8:     Edited; body "oat Oatmilk"    (took the space, not
                                                      the "k" drawn)
drawn view 1, then the same close/land/reopen, InsertText at 9:
                       ViewOutOfDate { view: 1, held: 0 } - refused, as
                       every view above 0 is
```

## Which shell paths close a note another screen holds

```yaml
reaches_it:
  mobile/lib/sync/copy_review_screen.dart:165-172:
    _readNote: an OpenNote answered after the review went is closed
    (`if (!mounted) { await _close(noteId) }`). If the person left the
    review and opened the same note (or the copy) from the list while
    that OpenNote was queued, the editor's OpenNote found the session
    held, and the review's late CloseNote closes the editor's session.
    The core serves commands one at a time from its actor's mailbox
    (core/bindings/flutter/src/actor.rs), so a pass ahead of the
    review's OpenNote stretches the window to the pass's length.
not_a_second_holder:
  copy_review_screen.dart:110-118 (dispose):
    closes what it opened, but the review is pushed from the list's
    banner (copy_notice_banner.dart:48, list 1068) and never over an
    editor: both are routes over the list.
  open_note_editor.dart:440-447 (_closeSession):
    one editor per note; the editor is pushed from the list
    (notes_list_screen.dart:332, 371) or the sync screen's row card
    (sync/widgets/row_card.dart:64-72), and neither is reachable from
    an editor.
  sync screen's set-aside card: pushes an editor, holds no session.
  the list's batch actions: send no OpenNote or CloseNote.
  a purge: DeleteForever does not close the session
    (application/notes.rs:163-175); a remote purge drops it in the
    refresh (account/notes.rs:496-499) and the reopen answers
    NoSuchNote, which ends the editor.
  Start: closes every session (a restart; the shell's views are gone
    with it).
```

The core cannot tell "opened again by a shell still drawing it" from
"opened fresh": `OpenNote` carries a note id and nothing else, one
client drives every screen, and sessions have no owner. A view number
is the only thing an operation brings that could tell them apart, and
only if the core never issues it twice.

Future closes land in the same place: `B157`'s "refuse until applied"
would close a pre-reset session and let the shell's reconcile reopen
it.

## What the person sees

`B151`'s: a character inside another device's words, or a backspace
taking a character nobody here saw, written into the note and synced
everywhere. Keep never places text somewhere the person did not type
it. After the fix, the keystrokes in the gap are refused and repainted
away by the read that follows (`B152`'s loss), and the editor's undo
stack is gone with the closed session - both of which a review closing
another screen's session already costs today.

## Decided in preparation (open to veto)

```yaml
fix: a view floor on the facade, not a reference count
  why: it answers any reopen whoever closed (the review's late close,
    Start, a future B157 close), is one number and no message change,
    and folds B151's restart into one rule. A reference count answers
    only a second holder, needs every opener balanced - the review
    opens again on every remote NoteChanged (copy_review_screen.dart:
    99-106) and closes once - and changes the shell and the "no
    reference count" contract in application-api.md.
  alternative: both, the count keeping the editor's undo stack across
    the review's late close; filed as a finding instead.
floor_scope: one number for the process, raised when a log is dropped
  alternative: one per note (a map entry per note closed), which keeps
    every note's first open at view 0.
placement: v2.0, after B151, as filed
  alternative: v2.1 beside B152 - the reachable path needs a late
    review close, a remote change while closed and a keystroke in the
    reopen's gap.
```

## Neighbours

- `B151` (done): the fork-reset case; its restart folds into the floor.
- `B152`: after this, the keystrokes in the gap are refused and lost
  rather than misplaced.
- `B157`: a close of a pre-reset session would be safe to reopen.
- `F151`: moves where a reset's views are retired; it calls the same
  retirement this task introduces.
- `T082`: pins that the editor sends `CloseNote` once; unaffected.

# Goal

An operation named against any view the core issued before its note's
log was dropped - by a close, a fork reset or a `Start` - is refused
with `ViewOutOfDate`, whatever number it names, and writes nothing.

# Acceptance Criteria

- A core test through the application API: open a note, read it
  (view 0), close it, land a change from the other device by a pass
  while it is closed, open it again, then send an `InsertText` and a
  `Backspace` against view 0: both `ViewOutOfDate`, the note as the
  pass left it. Red at a556344 (answering `Edited`, as reproduced).
- After the reopen, the view a read answers is above every view drawn
  before the close, and an operation naming it is applied where it was
  typed.
- A shell drawing view 0 under a fork reset is still refused (`B151`'s
  claim), with an arrangement that reaches view 0 without a close and
  reopen in the same process.
- `open_note`'s and `close_note`'s doc comments and
  `core/doc/architecture/application-api.md` ("What `Start` does to a
  session", and the reset paragraph under "An offset is counted in the
  view the operation names") say what a close, a reset and a `Start` do
  to earlier views.
- The core gate in `core/CLAUDE.md` is clean.

# Evidence

- `core/crates/keepclone-core/src/application/editor.rs:68-104, 142-153,
  365-397` (at a556344)
- `core/crates/keepclone-core/src/application/view_log.rs:68-143`
- `mobile/lib/sync/copy_review_screen.dart:99-172`
- `mobile/lib/notes/editor/open_note_editor.dart:623-640, 768-782`
- The reproduction above, 2026-09-26
- Found in `B151`'s review, 2026-09-26
