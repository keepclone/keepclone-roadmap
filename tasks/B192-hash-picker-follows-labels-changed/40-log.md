- 2026-10-18 lead: prepared under a lead; ready, no signal. Executor starts in its own worktree from 488d77c4.

## Execution, 2026-10-18

Branch `fix/B192-open-picker-shows-labels-changed-elsewhere`, cut from
488d77c4 in the executor's own worktree, as the lead's brief said. The
brief took over the status steps: the task was already `in-progress`,
and no roady status command was run.

Assumptions under Definition of done, checked at 488d77c4:

- `CoreEvent_LabelsChanged` heard in `mobile/lib/` only at
  `notes_list_screen.dart:216`: **held** (a grep for `LabelsChanged`
  over `mobile/lib` finds only that `case` and doc comments in the
  same file).
- `NoteEditorScreen` holds no subscription to `core.events`: **held**
  (the editor's only one is `OpenNoteEditor`'s, `open_note_editor.dart:111`).
- `_underCaret` returns null whenever `_editor.acceptsEdits` is false:
  **held** (its first line, `note_editor_screen.dart:437`).
- `FakeCoreClient.raise` reaches a listener through `WithholdingCore`:
  **held** (`withholding_core.dart:79` hands back `inner.events`).
- `core_bindings.dart` re-exports `CoreEvent` and its cases: **held**
  (it exports the whole generated package bar `RustLib` and
  `ExternalLibrary`).

What the plan did not foresee:

- **The plan's Risks said the "after the screen is gone" claim shows a
  subscription outliving the screen. It does not.** With the cancel
  removed, the test still passed: after `dispose`, `_underCaret`
  answers no token (which of its guards answers it was not traced), so
  the leaked handler sends nothing and throws nothing. To let the test fail, the
  shared fake gained `FakeCoreClient.hasListeners` (its broadcast
  controller's `hasListener`), and the test checks it is false once the
  screen is gone. `OpenNoteEditor` and `PictureArrivals`, the editor's
  other two listeners, both cancel in their `dispose`, so the check is
  about this screen's subscription alone. `test/support/` is not under
  any Boundary; the file is named in the result.
- **Over the bridge, answers come in send order** (`WithholdingCore`
  keeps it, ADR-0038). So an ask made before the event cannot answer
  after the event's ask; it answers before it. What the ordering rule
  guards here is that earlier answer — computed before the labels
  moved — being drawn at all while the event's ask is still out. The
  test holds both asks, lets the older one through, and checks the
  rows do not show it, then lets the event's through.
- Two of the nine new tests pass at 488d77c4 as well: "with no token
  under the caret the core is asked nothing" and the closed-editor one.
  The base hears no event at all, so it trivially asks nothing. Both
  are shown able to fail by a mutation of the fix instead (result,
  Acceptance Criteria).
- The two B084 ordering tests ("an answer for a token typed past…",
  "the rows drawn stay while…") still pass with `_askAbout`'s
  `ask != _asks` check removed, for the same send-order reason: the
  older answer lands first and the newer one draws over it. Only the
  new B192 test fails under that mutation. Not fixed here (B084's
  tests, outside this task's claims); one line under Noticed.

Gates at the branch tip 94579037 (one commit on 488d77c4): format 0
changed, analyze no issues, `fvm flutter test` 2372 passed (2363 at
the base). The commit touches `fake_core_client.dart`, which B235
(in progress) also has in its slice; the addition is one getter.
