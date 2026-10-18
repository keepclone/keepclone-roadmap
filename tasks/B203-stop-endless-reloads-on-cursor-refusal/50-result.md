# B203 result

Branch `fix/B203-stop-reloading-when-the-caret-is-refused`, from main
`cd8aa6e1`, tip `d7960be7`. Committed by the executor with the lead's
permission (the lead's brief took over the commit and the status
steps: no `roady task review` was run; the lead sets the status).

## Commit

```text
fix(editor): stop reloading the note when the core refuses the caret it handed over

Every draw holds the caret, and a hold refused NoteNotOpen or
ViewOutOfDate asked a read. A core that refused the view it had just
handed over looped through read, draw and hold without end: CPU,
battery and the core's queue, with nothing said.

A hold now asks one read per view it named. Views never repeat
(ADR-0043), so a second refusal at the same view meets only a faulty
core; it asks nothing and is logged once by its case. The field keeps
the caret it draws and goes on taking typing.

Closes B203
```

## Summary

`_holdCaret` passes the view it sent to the refusal path. `_holdRefused`
remembers the view of the last refused hold that asked a read
(`_holdReadAskedAt`); a `NoteNotOpen` or `ViewOutOfDate` refusal at that
same view asks no read and is logged once at warning
(`_holdStopped`, own once-flag `_loggedHoldStop`). Everything else on
the path is as it was: `_endsWhenGone` first, a fault asks nothing and
logs nothing, `_holdInTrouble` and the lock unchanged. Look at
`_holdRefused` and the four new tests at the end of the group "a read
no second read cures ends the asking".

## Acceptance Criteria

| Criterion | Evidence | What it showed |
|---|---|---|
| ViewOutOfDate at the handed-over view: one read, then none; editable, typing sent and kept | open_note_editor_test: "a caret hold refused at the view the read handed over asks one read and no more, and the editor takes typing" | green; at the base reads 20 (the fake's bound), want 1 |
| NoteNotOpen with the session kept: one reopen and read, then none | "a caret hold refused as not open while the session stays open reopens and reads once, and no more" | green; at the base reads 20; mutation "bound for ViewOutOfDate only" turns it red (20) |
| A moved view still leads to one read; a later move one read again | "a caret hold refused on each of two views the core moved past asks one read for each" (the fake's own retire, as the core refuses) | green, also at the base; mutation "once per editor" turns it red (1, want 2) |
| A fault still asks nothing | existing "a caret hold refused as a fault asks no read, and the editor edits on" | green, unchanged |
| First stop logged once, by case, nothing of the note | "the first stop is logged once at warning, by its case and nothing of the note" | green: one record, contains `ViewOutOfDate`, not `milk`/`mi!lk`; at the base 0 records; mutation "no once-flag" gives 2 |
| The person sees nothing new and keeps typing | note_editor_screen_test: "a core refusing the caret at the view it hands over reads once more, says nothing, and the note takes typing" | green: reads 2, field editable and shows `milk!`, no SnackBar, no lock sentence; at the base reads 21 |
| editor.md says the bound | `mobile/doc/architecture/editor.md`, "a refused caret hold" entry | names one read per view, the log line, why (ADR-0043) |
| analyze and test clean | `fvm flutter analyze`: No issues found. `fvm flutter test`: +2414, All tests passed | base: 2409 tests, all green |

## Changes

```yaml
mobile/lib/notes/editor/open_note_editor.dart:
  _holdReadAskedAt, _loggedHoldStop: the bound and its once-flag
  _holdCaret: takes the view in a local and hands it to _holdFailed
  _holdFailed, _holdRefused: carry the view; the bound and its doc
  _holdStopped: the one log line
mobile/test/notes/editor/open_note_editor_test.dart:
  four tests in 'a read no second read cures ends the asking';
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
fvm flutter test:           2414 passed (base 2409)
cairn arch check:           no findings
by hand or on a device:     none; the plan names none
```

## Documentation

`mobile/doc/architecture/editor.md`: the refused caret hold entry only.
Left alone: the lock paragraph (B202's) and the typing bound's text
(B201's). No ADR change: ADR-0043 already carries the rule the bound
rests on.

## Follow-up

None filed. Noticed:

- Veto row 3 (judge the refusal by the hold's own view) has no test
  that tells it from reading `_view` at the refusal.
- The log line can appear once on a correct core when two holds at one
  view are both refused before the read answers; harmless, and its
  words say what the editor did.
