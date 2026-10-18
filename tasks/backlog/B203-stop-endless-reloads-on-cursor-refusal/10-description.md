# Stop the editor reloading without end when the core refuses the cursor

# Abstract

Each time the editor draws a note it tells the core where the cursor is,
and if the core refuses because the screen looks out of date, the editor
reloads the note and tells it again. If a fault in the core makes it
refuse the very version it just sent, this repeats without end, uses
battery and says nothing; it was seen running for 110 seconds in a test.
The editor should stop after one reload, as it already does for typing.

# Context

Found in `B152`'s review round 1, 2026-09-27 (its `40-log.md`,
"Findings to file": killed at 110 s). Read again at main `7d7281fb`.

Terms: a *hold* is `HoldCaret`, the editor asking the core to keep a
marker at the cursor; it names the *view* (the version of the note the
field shows, `Note.view`). A *draw* is `_show`, which every read ends
in.

```yaml
mobile/lib/notes/editor/open_note_editor.dart (7d7281fb):
  949-963   _holdCaret: sends HoldCaret(at, view: _view); its error to
            _holdFailed
  965-971   _holdFailed: a refusal to _holdRefused, anything else to
            _holdInTrouble
  990-1012  _holdRefused: NoteNotOpen -> read (notOpen), ViewOutOfDate
            -> read (refused), anything else -> nothing. Its doc says
            why: "a hold refused for a reason the read does not change
            ... would be refused again after the read it asked for,
            without end"
  1239-1268 _show; 1301 (_showBody) and 1329 (_showRows) hold the
            caret on every draw
the loop:
  read -> view v -> _show -> HoldCaret(v) refused ViewOutOfDate ->
  _holdRefused -> read -> view v -> ...
  the same with NoteNotOpen: the reopen answers Done and keeps the
  session (an open note stays open), the read hands over v again
B152's bound for typing (_resentAgainst, 275-278): typing refused
  against the view the read handed over is sent once more, then not
  again; holds have no such bound
```

A correct core cannot refuse a view twice in this way: a view number is
never given out twice for a note while the app runs (ADR-0043 r4), so a
refusal the read cures is followed by a read that hands over a new view.
Only a core that refuses the view it has just handed over meets the
same view twice. `B133` trusts the core; this is the one place a defect
in it spins the shell (CPU, battery, the core's queue) instead of
leaving the caret unheld.

Google Keep shows nothing like this: its cursor never makes the note
reload while you type. A missing marker costs only where the cursor
lands when another device's edit arrives; the field keeps the cursor it
drew, as it does today for a hold refused as a fault.

Decided (by the preparer, open to veto in `30-plan.md`): the bound is
per view and covers both refusals that ask a read; the stop is logged
once; no new sentence.

# Goal

A hold refused for a view a refused hold already asked a read for asks
no further read; the field keeps the cursor it drew, as a hold refused
for any other reason already does.

# Acceptance Criteria

- A core that refuses every hold `ViewOutOfDate` at the view it hands
  over: after a draw, one read is sent and no more, and the editor
  stays editable — typed text is sent and kept.
- The same for a core that refuses every hold `NoteNotOpen` while
  keeping the session: one reopen and read, then no more.
- A hold refused for a view the core has since moved past still leads
  to one read, and a later move to a new view leads to one read again.
- A hold refused as a fault still asks nothing (as today).
- The first stop in an editor is written to the app log once, by the
  failure's case and nothing of the note.
- `mobile/doc/architecture/editor.md` says the bound where it lists what
  a refused caret hold leads to.
- `cd mobile && fvm flutter analyze` and `fvm flutter test` are clean.

# Evidence

- `mobile/lib/notes/editor/open_note_editor.dart` at `7d7281fb`:
  949-1012, 1239-1268, 1301, 1329
- `mobile/test/notes/editor/open_note_editor_test.dart` at `7d7281fb`:
  2203 and 2223 (the hold refused as a fault, and once for a moved
  view; both green); `_Core.refusesEveryHold` (3374) bounds its
  refusals at 20
- `core/doc/architecture/application-api.md`, "An offset is counted in
  the view the operation names" (view numbers never repeat)
- `B152`'s `40-log.md`, review round 1, "Findings to file"
