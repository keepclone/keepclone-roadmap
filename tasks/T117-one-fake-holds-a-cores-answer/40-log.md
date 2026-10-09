# Log

- 2026-10-09 lead: T079 landed (42c76bb0). Readied and launched from 42c76bb0. Lead's decision: T117 does not wait for F133 (blocked by RFC012, open) and takes note_checklist_body_test.dart now; F133 rebases over it. T063 is executing on the same two test files on different lines; whichever lands second rebases.

## Execution (executor, from 42c76bb0)

- Assumption "every decorator in the inventory asks its wrapped core at
  once and delays only the answer": held. Each of the 22 calls
  `send` on the wrapped core first and wraps only `sent.reply`. Two
  test fakes outside the inventory do not: `_InOrder`
  (note_pictures_test) delays the send itself, and `_HeldStart`
  (phase_route_test) is a whole fake, not a decorator. Both stay.
- Inventory re-read at 42c76bb0: unchanged since 3d04d23a; F134, T062
  and T079 left every decorator in place.
- The shared fake is generic over what it wraps
  (`WithholdingCore<C extends CoreClient>`, `final C inner`).
  open_note_editor_test reads `core.client.commands` on 82 lines,
  most of them assertions; a typed `inner` let a three-line extension
  in that file keep them as they are.
- `_MintAfter` (account, devices): kept the tests' `mintAfter` future;
  `_pump` wraps the fake and calls `release()` when the future
  completes. No test body changed.
- `_HoldingPass` (sync_clock): the six tests now set
  `core.client.withholds = _isPass` and call `core.client.release()`
  in place of setting and completing `holdingPass`. `holdingStatus`
  stays: it delays the fixture's status read, not a core answer.
- `_HeldReply` (copy_notice_test) stays: it holds the first send of
  one command and not a second equal one. A predicate would hold every
  equal send; keeping it also leaves the file to T063's import change.
- checklist_editor_test's `_Core.release()` uses `letThrough()`, not
  `release()`: its hold follows the `holdsReads` flag, which the
  shared `release()` would have switched off for good.
- Timing risk from the plan (a picked command sent after `release()`
  answering a microtask later in the list copies) did not show: every
  file stayed green as it was swapped.
- Files outside Files to Modify: note_pictures_test.dart (its
  `_InOrder` comment named `open_note_editor_test`'s `_Holding` as the
  example; now names why it is not the shared one),
  mobile/doc/slices/core/core.md and mobile/doc/architecture.md (both
  list what is in test/support/).

- 2026-10-09 lead: executor tip 9d1ee67d over 42c76bb0; rebased onto b2d52235 (main after T063) with no conflict, tip 68d04e7f; reviewed at 68d04e7f.

- 2026-10-09 lead, review round 1: exit accept, 0 blocking findings, 5 non-blocking, no RFC; the reviewer ran every probe itself. The lead sends finding 1 back as a fold-in (a held failing answer is reported as uncaught while held) with a test of the fake that also guards the selective release (finding 2), and allows a doc-comment-only edit to fake_core_client.dart (finding 4) as a keep-docs-true exception to the Boundary, lead's decision.

## Review round 1

The lead rebased the branch onto b2d52235 (main after T063) with no
conflict; the reviewed tip is 68d04e7f. Fixes in a second commit,
599210f4.

- Finding (a held answer that fails is reported as uncaught while it
  is held): fixed. `send` calls `ignore()` on the reply at once, so
  the zone does not see the failure as unhandled. The future the
  caller gets still fails on release. The class doc says what happens
  to a failed held answer.
- The fake's own tests: put in `test/core/withholding_core_test.dart`,
  not beside the fake. mobile/CLAUDE.md does not say where a test of
  test support goes. `test/core/` is where `golden_path_test.dart`
  already tests `test/support/golden_path.dart`, and the core slice's
  page calls `test/core/` "what this slice claims". Four tests: a
  failed answer, `letThrough(which)`, `releaseOldest()`, `release()`.
  Each of the first three fails against its mutation: no `ignore()`
  ("Bad state: gone" reported as uncaught), `letThrough` ignoring
  `which`, `releaseOldest` releasing the newest.
- Exception to the Boundary on `fake_core_client.dart`, allowed by the
  lead: only its doc comment changed. It called itself "the one shared
  fake in this tree"; it now names the harness and `WithholdingCore`
  as part of the same exception, as mobile/CLAUDE.md does.

- 2026-10-09 lead: round-2 executor tip 599210f4 over b2d52235; rebased onto 1f65aa71 (main after B061) with no conflict, tip 7d57e193 (two commits); reviewed at 7d57e193.

- 2026-10-09 lead, review round 2: exit accept, 0 findings, no RFC; the reviewer ran its probes itself. Tip 7d57e193, two commits over 1f65aa71 (main); accepted.
