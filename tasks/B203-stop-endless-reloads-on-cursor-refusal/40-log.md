- 2026-10-18 lead: prepared under a lead; ready, no signal. Executor in its own worktree from cd8aa6e1, beside B201 and B202 (text overlap in editor.md only).

## Execution, 2026-10-18

Branch `fix/B203-stop-reloading-when-the-caret-is-refused`, cut from
main `cd8aa6e1`; tip `d7960be7`.

### Assumptions (30-plan.md, Definition of done)

```yaml
line numbers: shifted. At cd8aa6e1 the hold path sits at 950-1013
  (_holdCaret 950, _holdFailed 966, _holdRefused 998), _resentAgainst
  278, _loggedHoldTrouble 292. Read by name, not by number.
_holdRefused has one caller, _holdFailed; _holdFailed one, onError:
  held (grep of open_note_editor.dart)
_holdCaret is the only place a HoldCaret is sent, and sends nothing
  while !acceptsEdits: held. lib/ has one call of _core.holdCaret.
  _holdCaret has eight callers, not only draws (typing 723, caret move
  841, row and checklist paths); none changes the bound
_Core.refusesEveryHold refuses at most `times` (default 20); OpenNote
  answers Done with no new view unless closesTheSession: held
_Note answers every HoldCaret with caretHeld: held (before this task)
CoreRefused.toString names the case only: held,
  'CoreRefused(${failure.runtimeType})'
```

### Notes

- The base run of the full suite picked up the new tests: they were
  written while it ran, and lib/ was still the base. That run is the
  red-at-base record: 2410 passed, 4 failed, all four new. Base
  without the new tests: 2409.
- The per-view test (two real moves, one read each) is green at the
  base by design: it guards the bound against becoming once per
  editor. Its mutation is below.
- The log line can also be written by a correct core, rarely: two holds
  sent at one view and both refused before the read answers. The
  second asks nothing, which is right (its read is already asked), and
  its line says what the editor did ("a caret hold refused again at
  its view asks no read"), not that the core is faulty.
- Veto row 3 (the hold's own view, not `_view` at the refusal) has no
  test of its own: in every staging `_view` and the hold's view are
  the same when the refusal lands. Not filed; a nit.

### Mutations (each on lib/, editor test file, then reverted)

```yaml
none (the base, lib/ unchanged):
  hold refused ViewOutOfDate at the handed-over view: reads 20, want 1
  hold refused NoteNotOpen, session kept: reads 20, want 1
  first stop logged: 0 records, want 1
  screen test: reads 21, want 2
bound once per editor (`_holdReadAskedAt != null` for the compare):
  red: "a caret hold refused on each of two views the core moved past
  asks one read for each" -- Expected <2>, Actual <1>
no once-flag on the log:
  red: "the first stop is logged once at warning ..." -- length 2,
  want 1
bound for ViewOutOfDate only (NoteNotOpen left unbounded):
  red: "a caret hold refused as not open while the session stays open
  reopens and reads once, and no more" -- Expected <1>, Actual <20>
```

Each run's whole output is in the executor's scratchpad, prefixed
`B203-`; none was rerun to see more.
