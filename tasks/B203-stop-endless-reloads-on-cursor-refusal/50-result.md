# B203 result

Branch `fix/B203-stop-reloading-when-the-caret-is-refused`, from main
`cd8aa6e1`, tip `03b5fe22`. Committed by the executor with the lead's
permission (the lead's brief took over the commit and the status
steps: no `roady task review` was run; the lead sets the status).

## Commit

```text
fix(editor): stop reloading the note when the core refuses the caret it handed over

Every draw holds the caret, and a hold refused NoteNotOpen or
ViewOutOfDate asked a read. A core that refused the view it had just
handed over looped through read, draw and hold without end: CPU,
battery and the core's queue, with nothing said.

A hold now asks one read per view it named. A view number is never
given out twice for a note while the app runs (ADR-0043), so a read
that cures the refusal hands over a later view. A second refusal at
the same view asks nothing and is logged once by its case: its read
is already asked, or the core refused the view it had just handed
over. The field keeps the caret it draws and goes on taking typing.

Closes B203
```

## Summary

`_holdCaret` passes the view it sent to the refusal path.
`_holdRefused` remembers the view of the last refused hold that asked
a read (`_holdReadAskedAt`). A `NoteNotOpen` or `ViewOutOfDate` refusal
at that same view asks no read. It is logged once at warning
(`_holdStopped`, with its own once-flag `_loggedHoldStop`). The rest
of the path is unchanged:

- `_endsWhenGone` still runs first.
- A fault asks nothing and logs nothing.
- `_holdInTrouble` and the lock are untouched.

Look at `_holdRefused` and the five new tests at the end of the group
"a read no second read cures ends the asking".

## Acceptance Criteria

| Criterion | Evidence | What it showed |
|---|---|---|
| ViewOutOfDate at the handed-over view: one read, then none; editable, typing sent and kept | open_note_editor_test: "a caret hold refused at the view the read handed over asks one read and no more, and the editor takes typing" | green; at the base reads 20 (the fake's bound), want 1 |
| NoteNotOpen with the session kept: one reopen and read, then none | "a caret hold refused as not open while the session stays open reopens and reads once, and no more" | green; at the base reads 20; mutation "bound for ViewOutOfDate only" turns it red (20) |
| A moved view still leads to one read; a later move one read again | "a caret hold refused on each of two views the core moved past asks one read for each" (the fake's own retire, as the core refuses) | green, also at the base; mutation "once per editor" turns it red (1, want 2) |
| The refusal is judged by the view the hold named (veto row 3) | "a caret hold refused after a read moved the editor past its view leaves the next view its own read". No caret is held, so the read draws view 1 before the Hold@0 refusal lands | green; mutation "compare and remember `_view`": whole suite `+2414 -1`, only this test red (Expected 1, Actual 0) |
| A fault still asks nothing | existing "a caret hold refused as a fault asks no read, and the editor edits on" | green, unchanged |
| First stop logged once, by case, nothing of the note | "the first stop is logged once at warning, by its case and nothing of the note" | green: one record, contains `ViewOutOfDate`, not `milk`/`mi!lk`; at the base 0 records; mutation "no once-flag" gives 2 |
| The person sees nothing new and keeps typing | note_editor_screen_test: "a core refusing the caret at the view it hands over reads once more, says nothing, and the note takes typing" | green: reads 2, field editable and shows `milk!`, no SnackBar, no lock sentence; at the base reads 21 |
| editor.md says the bound | `mobile/doc/architecture/editor.md`, "a refused caret hold" entry | names one read per view and the log line. It says why, quoting ADR-0043 r4. It names both ways one view is refused twice: a second hold before the read lands, or a faulty core |
| analyze and test clean | `fvm flutter analyze`: No issues found. `fvm flutter test`: +2415, All tests passed | base: 2409 tests, all green |

## Changes

```yaml
mobile/lib/notes/editor/open_note_editor.dart:
  _holdReadAskedAt, _loggedHoldStop: the bound and its once-flag
  _holdCaret: takes the view in a local and hands it to _holdFailed
  _holdFailed, _holdRefused: carry the view; the bound and its doc,
    including when _view has moved past the hold's view
  _holdStopped: the one log line
mobile/test/notes/editor/open_note_editor_test.dart:
  five tests in 'a read no second read cures ends the asking';
  _heldViewRefused (the defect, commented as such)
mobile/test/notes/editor/note_editor_screen_test.dart:
  _Note.refusesEveryHold (bounded at 20, as its reads), one group with
  one test; _heldViewRefused
mobile/doc/architecture/editor.md:
  the "a refused caret hold" entry states the bound
```

## Tests

```yaml
fvm dart format .:          0 changed
fvm flutter analyze:        No issues found
fvm flutter test:           2415 passed (base 2409)
cairn arch check:           no findings
by hand or on a device:     none; the plan names none
```

## Documentation

`mobile/doc/architecture/editor.md`: the refused caret hold entry only.
Left alone: the lock paragraph (B202's) and the typing bound's text
(B201's). No ADR change: ADR-0043 r4 already carries the rule the bound
rests on.

## Follow-up

None filed. Noticed:

- The log line can appear once on a correct core when two holds at one
  view are both refused before the read answers. It does no harm, its
  words say what the editor did, and editor.md names the case.

Tip after the rebase onto 23fdf916: e9e8f54b (the same change; suites rerun green by the lead).
