# F142 log

## Baseline (947ddda, before the first edit)

- core: `cargo fmt --check` clean; `cargo clippy --all-targets -D warnings`
  clean; `cargo test` 75 suites, 1008 passed, 0 failed (run in a detached
  scratch worktree of 947ddda, because the first run raced this branch's
  first edit to `messages.rs`).
- mobile: `dart format` 0 changed; `flutter analyze` no issues;
  `flutter test` 1216 passed.

## Drift against the plan (written at 5b6e62a)

- **A refused pass and a flush now raise what their pull moved**
  (B091/B092): `pass`'s `Err` arm and `shell_lifecycle` both end in
  `sync.rs`'s `pulled()` — views, open notes, status. The plan's
  premise ("a failed pass raises nothing"; "a flush … is announced by
  the next finished pass") no longer holds. Taken as a fact to correct,
  not a fork: the compare goes into `pulled()` too, between the notes
  and the status, so a flush or refused pass that pulled a label change
  says so itself. The plan's load-bearing test "a flush that pulled a
  label trash is announced by the next pass | re-seed silently on a
  flush" became "a flush that pulls a label trash says so, and the next
  pass does not | no compare in `pulled()`". The order and the
  payload-free shape are unchanged.
- Line numbers moved (`write_and_follow` :217, `pass` :256,
  `_readLabels` :173); the seams were where the plan said. B076's
  `LabelNameInUse { label_id }` and B075's `LabelNotInTrash` do not touch
  this change. The transfer path (`transferred`) pulls no record and
  gets no compare.
- The done gate names `agent2/core/target`; the lead's instruction
  replaced it with `keepclone/core/target` and every build used that.

## Decisions inside the plan

- **The shell's "covered" is a count of routes, not the view's pause.**
  The plan said "while a route covers it (view paused)"; `OpenNotesView`
  is also paused by a drag and by a batch run, with the list in sight,
  and an event deferred by those would wait for a route that may never
  come. The three route sites (`_pushAndDrainOnReturn`, `_theAccount`,
  `_theSettings`) now go through one `_covered` wrapper that counts and
  reads an owed `Labels` on leaving. `_theLabels` marks a read owed
  before pushing, which keeps the return read the plan's boundary keeps,
  once.
- `labels_screen.dart`'s class comment said "there is no event saying
  the labels changed"; only that clause was removed (doc-only, the
  screen's behaviour untouched per the boundary).

## Tests seen red

- Core: the eight new tests ran against the variant with no compare
  anywhere: the six claiming an event failed, the two claiming none
  passed. Mutations, each restored after: raise unconditionally (the
  no-op trash, note-only pass and flush-then-pass tests go red); pass
  compare moved after `restate` (the order test); compare names and
  trashed flags instead of entries (the merge test); no compare in
  `pulled()` (the flush test).
- Not observable through events, by design: dropping the label-command
  guard in `write_and_follow`, or comparing after a refusal. The compare
  is by value, so a note command or a refusal finds the entries equal
  and raises nothing either way; the guard is a cost rule (T040), not a
  behaviour. The refused/note-command test pins "none" against
  unconditional raising combined with a dropped guard.
- Mobile: removing the subscription turns both "elsewhere … on
  LabelsChanged" tests red; acting on the event while covered turns
  "trashed and restored on the labels screen keeps its view" red.
