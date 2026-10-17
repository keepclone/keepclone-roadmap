# Log — B126

- 2026-10-10 prepared from main `7a590648` against the tree T061
  leaves; `depends_on: T061`. Held in backlog. The preparer reported a
  signal: "the two outcomes lead to opposite work, a code change versus
  only a test. I would have the maintainer run the one-minute check
  before execution rather than open an RFC." The lead opened RFC019 on
  it, with the maintainer as required reviewer; it blocks this task.
- 2026-10-17 lead: the maintainer ran the Keep check and accepted RFC019 option a: the mode ends after Archive and after Unarchive in a label view, with a toast and Undo. Written into Context; V1 and checklist step 0 closed; ai_confidence 3 -> 4. Still waits on T061.

## Execution, from 106ba3cb

Branch `fix/B126-a-batch-in-a-label-view-ends-selection` in slot agent3,
cut from 106ba3cb as the lead's brief says. The lead set `in-progress`
and takes the store commit and `roady task review`.

Assumptions in the Definition of done, checked at 106ba3cb:

- `_run` reads `changesByPerson` around one `actOnNotes` call, keeps
  `holdRefused`, and its `BatchOutcome` names `applied` and `refused`:
  held (`notes_list_screen.dart` 552-575).
- `_archiveSelection` gets its ids from the bar (`_changedBy`) before the
  run and offers Undo over `outcome.applied` with `holdRefused: false`:
  held (648-668).
- `NotesSelection.holdOnly` and `changesByPerson` are as on main: held
  (`selection.dart` 25-53; `holdOnly` uncounted, the prune uncounted).
- The test file's fake answers `ActOnNotes` (`_Keep._actOn`) and
  `WithholdingCore` can hold it (`withholds: (command) => command is
  Command_ActOnNotes`, used by B057's tests): held.
- Group 'a label view' exists and asserts `ActOnNotes` batches
  (`_batch(...)`), not per-note `SetArchived`: held.
- Risk "T061 reshapes `_run` more than its plan says": did not happen;
  the hold is still inside `_run`.

Notes from the run:

- The parameter is `endsSelection` on `_run`. `_run` now reads the hold
  as `outcome.isClean ? endsSelection : holdRefused`, so the undo
  (`holdRefused: false`, no `endsSelection`) never touches a selection,
  clean or not.
- Red at the base, before the code change: claims 1-4 failed (mode
  still on; claim 4 found the count `2`, the archived note still
  selected beside the new one). Claims 5-8 (both claim-6 tests) passed
  at the base: they pin behaviour that must not change, and each was
  made to fail by a mutation instead (`50-result.md`).
- Claim 6 "back pressed meanwhile leaves the mode closed" cannot fail
  under any mutation of the new rule I found: nothing in the end can
  re-select. It stays as a guard on B057's rule in a label's view and
  the result says so.
- `_archiveSelection`'s doc comment lost the sentence about a mixed
  selection's undo taking the whole selection: the undo's ids are
  `applied`, and the selection it would have read has ended.
- 2026-10-18 lead, review round 1: exit accept (0 findings; one nit: the back test guards nothing on its own, kept as harmless). Gates and five mutations rerun by the reviewer; every check could run. Tip a2fa11cf.
