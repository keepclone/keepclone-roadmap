# Log

## The checkout's generated tree was stale, and `analyze` could not run

`lib/_gen/**` is ignored rather than tracked, and this worktree's copy
predated `F026` — every reference to `Note.rank` and several drift
companions were errors before a line of this task was written. The plan's
boundary "no `build_runner` run belongs in this task" is about
`NotesListState` gaining no field, which it did not; it is not about the
checkout being buildable. Ran
`fvm dart run build_runner build --delete-conflicting-outputs` once, which
took the count from 35 findings to 11, all of them in the one test file
this task was retargeting anyway. Nothing generated is committed.

## `cairn arch check` reported the new port as an unused `via`

It joins the registry against what **git tracks**, so a `via` whose only
importer resolves to an untracked file reads as unused: with
`settings/domain/device_preferences_service.dart` still untracked, the app
slice's new `frontend/lib/settings/domain/**` entry looked like drift.
`git add -N` on the three new files was enough; the check then reported no
findings. Worth knowing before rewriting a manifest that was right.

## The screen test had to name which frame it was asserting

The plan's risk table calls for a test that catches the list flashing the
default order. `pumpAndSettle` cannot: with or without the `_restored`
gate, the settled list ends up in the stored order — the gate only decides
whether a wrong frame existed on the way there. The test therefore pumps
one frame at a time and asserts the titles on the **first frame that has a
card on it at all**. Removing the gate fails it; asserting after a settle
would not.

## Two things the plan named that the work did not need

- **`NotesListPreferences` grew no `copyWith`.** The plan's checklist did
  not ask for one, and nothing wanted it: the three live on
  `NotesListState` already, the service takes them as two setters, and the
  value is only ever built by reading. A `withOrder` was written and
  deleted before the first test.
- **`defaults` is not a second statement of the defaults.** It resolves as
  `fromStored()` with nothing stored, so there is exactly one place that
  says what an absent preference means. A `const` field would have had to
  restate `manual.naturalDirection` as a literal, which is the drift this
  value exists to prevent.

## The direction invariant is applied on the read only

`setNotesListOrder` writes both values as they were chosen rather than
normalising the direction first. The read has to be defensive regardless —
a row from a later release is the case it exists for — so putting the rule
on the write as well would be a second place for it to be stated
differently. The store can therefore hold `manual` + `descending`; nothing
can read it back as one.
