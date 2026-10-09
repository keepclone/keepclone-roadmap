# Log

- 2026-10-09 lead: the preparer reported two signals. (1) Rows L1 and L2 change how the auth questions and the trouble panels look, not their words: a veto row with frames, not an RFC; the maintainer sees them at the accept. (2) Part B widens the mobile/CLAUDE.md rule on where fakes live to name the shared holding fake: the task title already asks for the test fakes written once, so the widening is inside the task; lead's decision, open to veto, no RFC. Split: Part B (the test fakes) becomes its own task by task-split; T063 keeps Part A.

## Execution (executor under the lead, branch refactor/T063-write-repeated-dialogs-and-sentences-once, cut from 3d04d23a)

Assumptions, checked at 3d04d23a:

- The two sentences where the inventory says: held in part. F134 and T062 moved the editor's lines (signed-out 541 and 1055, core-gone 547). The plan missed one copy: the editor's `#` picker (`_pickerRefused`) also spells three of the labels' refusals, "A label needs a name.", "That label is no longer there." and "Your labels could not be changed. Try again.". The criterion "spelled once" covers it. So the editor now takes them from `label_words.dart`, and the editor → labels edge gains that file as a port. "That label is no longer there." is not a create refusal. It went into `label_words.dart` too, because the labels screen and the picker both say it.
- `confirmStep` is called only from account, devices and connect: held.
- No auth test finds a FilledButton: held (the grep is empty).
- Only `note_editor_screen_test.dart` taps the editor's delete forever: broken. `note_purged_elsewhere_test.dart:206` taps `TextButton, 'Delete'` after a Delete forever too. The full run failed there ("Found 0 widgets with type "TextButton" that are ancestors of widgets with text "Delete""). That is the intended S3. I changed the tap to 'Delete forever'. T117 edits the same file, at its holding fake, on other lines.
- `cairn arch check` was clean before: held.

Files the forecast missed: `core/doc/architecture/sync.md` (a trap binds the moved `confirm_delete_forever.dart`) and `test/notes/editor/note_purged_elsewhere_test.dart` (above).

Frames: `artifacts-1c6f862/` in this task's directory. They are drawn from 1c6f8629 (the commit), with `-before-3d04d23` frames from the base. The scratch test is beside them.

- 2026-10-09 lead: executor tip 1c6f8629 over 3d04d23a; rebased onto 42c76bb0 (main after T079) with no conflict, tip b2d52235; reviewed at b2d52235. The executor reported three signals (a plan assumption broke: note_purged_elsewhere_test also taps delete forever; a third copy of the labels' sentences in the editor's picker, folded in; three files edited outside the plan's forecast). Lead's judgment: all inside the task's goal and Boundaries, no decision open, no RFC. The frames under artifacts-1c6f862/ were drawn at the pre-rebase tip.

- 2026-10-09 lead, review round 1: exit accept, 0 blocking findings, 1 nit (in the result under Noticed), no RFC; the reviewer ran every probe itself (golden_path_check.py not run: no device). Tip b2d52235, one commit over 42c76bb0 (main); accepted.
