# Stop the editor reloading without end when the core refuses the cursor

# Abstract

Each time the editor draws a note it tells the core where the cursor is,
and if the core refuses because the screen looks out of date, the editor
reloads the note and tells it again. If a fault in the core makes it
refuse the very version it just sent, this repeats without end, uses
battery and says nothing; it was seen running for 110 seconds in a test.
The editor should stop after one reload, as it already does for typing.

# Context

Found in `B152`'s review round 1, 2026-09-27, while probing `B152`'s
bound (its `40-log.md`, "Findings to file": killed at 110 s); read at
b79caf1f.

```yaml
mobile/lib/notes/editor/open_note_editor.dart:
  ~790-810 the hold: _core.holdCaret(noteId, at, view: _view), its
    error to _holdFailed
  838-858 _holdRefused: NoteNotOpen -> read (notOpen), ViewOutOfDate ->
    read (refused), anything else -> nothing ("Every draw holds the
    caret again, so a hold refused for a reason the read does not
    change ... would be refused again after the read it asked for,
    without end")
  1067ff _show: every draw, and each holds the caret again
the loop:
  read -> view v -> _show -> HoldCaret(v) refused ViewOutOfDate ->
  _holdRefused -> read -> view v -> ...
B152's bound: typing refused against the view the read handed over is
  sent once more and then said; holds have no such bound
```

The reference is `B152`'s own answer for typing: a refusal of the view
just handed over is bounded — sent once more, then no further. `B133`
trusts the core; this is the one place a defect in it spins the shell
(CPU, battery, the core's queue) rather than showing a stale caret.

# Goal

A hold refused for the view the last read handed over asks for no
further read; the field keeps the caret it drew, as a hold refused for
any other reason already does.

# Acceptance Criteria

- An editor test with a fake core that refuses every `HoldCaret`
  `ViewOutOfDate` at the view it handed over: after a draw, a bounded
  number of reads is sent (one), and the editor stays editable. Red at
  the base (the loop; the test times out or counts reads).
- A hold refused for a view the core has since moved past still leads
  to one read, as today.
- `cd mobile && fvm flutter analyze` and `fvm flutter test` are clean.

# Evidence

- `mobile/lib/notes/editor/open_note_editor.dart:838-858, 1067ff` at
  b79caf1f
- `B152`'s `40-log.md`, review round 1, "Findings to file", and its
  `50-result.md`, Findings
