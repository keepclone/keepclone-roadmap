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

## Review (fresh reviewer, branch `review/F142`)

### Seams

- Rebased 10a7a8e (on 947ddda) onto 3aaf64e (F132, B093). One conflict:
  `core/doc/architecture/application-api.md`, the refused-pass
  paragraph B093 rewrote. Resolved on B093's text with "the labels"
  added to the flush order it names; nothing else touched.
- F116 (76ed6dd) has since landed on `main`; not rebased onto. A trial
  `git merge-tree 3aaf64e 76ed6dd <this>` is conflict-free. Both edit
  `notes_list_screen.dart` (F116: imports, the `_arrivals` field and
  its dispose line, `presence:` on the two `NoteEditorScreen` pushes in
  `_writeANewNote`/`_tapped`, the build moved into `_scaffold`; F142:
  three fields after `_labelsUnread`, the subscription in
  `initState`/`dispose`, `_heard`, `_covered`, `_theLabels`,
  `_theAccount`/`_theSettings`) and `notes-list.md` (F116 at :250,
  F142 at :549-575). The nearest hunks: `_theLabels` just above
  `_writeANewNote`, and the two `dispose` lines.

### Gates (after the review changes)

- core: `cargo fmt --check` clean; `cargo clippy --all-targets -D
  warnings` clean; `cargo test` 75 suites, 1025 passed, 0 failed (1022
  at the rebased executor commit, before the three tests below).
- bindings: `flutter_rust_bridge_codegen generate` rewrote only the
  variant's doc comment in `messages.dart` (the doc was edited, below);
  every other generated file was byte-identical to the committed one,
  and a second run changed nothing. Collision check prints nothing.
- plan greps: `labelsChanged` in `messages.dart` and
  `messages.freezed.dart`; "no event for labels" nowhere.
- mobile: `dart format` 0 changed; `flutter analyze` no issues;
  `flutter test` 1245 passed.

### Mutations (each run, seen red, restored)

| Mutation | Red |
|---|---|
| raise unconditionally | no-op trash, note-only pass, flush-then-pass, 5 flush/refused-pass vector tests |
| pass compare after `restate` | pass order; labels before notices |
| pass compare after the notices | labels before notices (new) |
| compare listed names, not entries | pulled merge |
| no compare in `pulled()` | flush that pulls a trash |
| no compare in `pass` | four pass tests |
| raise per changed entry | two pulled changes |
| drop the label-command guard | refused/note command read no labels (new) |
| compare after a refusal | same (new) |
| no seed in `Application::new` | first pass pulling no label (new) |
| list: no subscription | three `LabelsChanged` widget tests |
| list: act on the event while covered | trashed-and-restored; note-open (new) |
| list: no owed mark in `_heard` | note-open (new); nothing caught it before |
| list: no owed read on leaving a route | four return tests |

The executor was right that the guard and the refusal compare cannot
fail through events on one database: the entries compare equal. Two
accounts over one database file (`TwoDevices::device_at`) move the
labels under an application without it comparing, which makes "a note
command, or a refused one, reads no labels" an observable claim.

### Judged

- `pulled()` compare: a correction of a fact, not a change of rule.
  The plan's rule (raised exactly when entries differ from the last
  announced; order views, notes, labels, notices, status) is unchanged;
  its premise that a flush or refused pass raises nothing stopped
  holding with B091/B092, and `application-api.md` already said a
  flush announces what it pulled "then and not at the next pass".
- Drag: offered only under Notes with the manual sort (`_offersDrag`),
  never on a label view, so no drag is ever on a deleted label's view;
  an event during a drag on Notes reads the labels and keeps the view.
  A batch on a label view deleted elsewhere: the view goes home under
  the batch's pause (`showAnother` opens and draws regardless), the
  selection prunes to the new view, the run's snackbar still follows.
- B073's go-home (`_kept`) unchanged; start, drawer-open and return
  reads kept (`_theLabels` marks the return read owed).

### Changes

- Tests: `a_refused_command_and_a_note_command_do_not_read_the_labels`
  (two accounts over one file); `a_pass_says_the_labels_moved_before_
  its_notices`; `a_first_pass_that_pulls_no_label_raises_no_labels_
  changed`; the refused-command test asserts the two label commands
  are refused and the two note commands taken; widget test "a label
  trashed elsewhere while a note is open sends its view home on
  return".
- `two_devices.rs`: `device_at(location)`, with `device()` over it.
- Docs: `CoreEvent::LabelsChanged`'s comment names the flush and the
  refused pass (Dart doc regenerated); over-long lines reflowed in
  `application-api.md` and `notes-list.md`.
- Squashed to one commit, the executor's message unchanged (the
  reasons did not move).
