# Plan: Keep Undo in the editor when the copy review closes the same note late

## Open to veto

Defaults taken in preparation, under a lead, with the maintainer away.
Each holds unless the maintainer strikes it.

| # | Chosen | Rejected | Why |
| --- | --- | --- | --- |
| 1 | The fix is in `copy_review_screen.dart` alone: as it goes, the review closes every note it has sent `OpenNote` for, the answer still out included, and it never sends a `CloseNote` later | (a) a holder count in the core: `OpenNote` counts up, `CloseNote` down; (b) holder tokens in the core: `OpenNote` answers a token, `CloseNote` names it; (c) a holder registry in `mobile/lib/core/` that sends `CloseNote` for the last holder only | Commands run in send order (ADR-0038; `BridgeCoreClient.send` hands the core one lane command at a time), so a close sent at `dispose` runs after the review's own open and before anything sent later. No message, contract or binding changes. (a) breaks on any unbalanced pair: one open too many keeps a session for the process's life, and a trashed note stays out of the emptying while open; one close too many is this bug again. (b) changes two messages, the bindings and every shell. (c) needs balanced opens too, and the web shell would repeat it |
| 2 | `Start`'s close of every session stays out of scope | Fold it in | A different cause: the shell restarted the core and knows no session. application-api.md, "What `Start` does to a session", names the loss |
| 3 | A note whose `OpenNote` was refused is closed on the way out too; the answer is ignored as today | Close only opens that answered `Done`, and track the ones still out | One rule is simpler. The core answers `Done` to any `CloseNote` (`engine.rs` `close`; T083's "a CloseNote of any note is Done"), and no screen holds a note while the review over it is up (assumption below) |
| 4 | `depends_on: T083` | Write against 1de4f4ee | At 1de4f4ee the copy review world's `_open` is never cleared by `CloseNote`, so no test there can see a close end a session. T083's `FakeCoreClient` keeps sessions in send order and refuses a read of a note no session holds |
| 5 | The test names the claim; whether the second opener is a real `NoteEditorScreen` over the same fake or a bare `OpenNote` through the same client is the executor's choice | Prescribe a real editor | The claim is the core's session state, which the fake shows either way; the sync slice may reach `note_editor_screen.dart` if the executor wants the editor |
| 6 | The test "a note still opening when the review is closed is closed once it opens" is restated to the new rule, not deleted | Delete it | Its claim, that no session is left open, is the second criterion. Its check that the last command is `CloseNote(copy-1)` reads the late close and may no longer hold, since `dispose` closes two notes in set order |
| 7 | Nothing new is said to the person | A message when a session is lost | After the fix no session is lost this way |

No signal: no ADR or principle is broken, nothing shipped, the scope is
one screen, its test file and one doc paragraph.

## Analysis

At 1de4f4ee, `mobile/lib/sync/copy_review_screen.dart`:

- `_readNote` (175-191) sends `OpenNote`, and only once it answers adds
  the id to `_opened`. If the screen went meanwhile it sends
  `CloseNote` then and answers null: the late close.
- `dispose` (122-131) closes every id in `_opened`, so an open still
  out is not among them; the late close was its safety net.
- An `async` function runs to its first `await` at once, so
  `_core.openNote` and `_core.closeNote` reach `CoreClient.send` in the
  order the screen calls them (`core_client.dart` `answerTo`).
- `BridgeCoreClient.send` (`mobile/lib/core/bridge_core_client.dart`)
  hands a lane command to the bindings only once every earlier one has
  answered. `OpenNote` and `CloseNote` are lane commands.
- The core's `open_note` keeps a session already open, and one
  `CloseNote` ends it whoever opened it (`application/editor.rs`
  166-201).

So a `CloseNote` sent at `dispose` for an open still out runs right
after that open, and before any `OpenNote` an editor sends once the
review has gone. The late close becomes unnecessary, and with it the
order in the description's diagram.

Who sends `OpenNote` in `mobile/lib`: the review (`_readNote`) and the
editor (`open_note_editor.dart` `open` and the `notOpen` reconcile).
The review is built only in `sync/widgets/copy_notice_banner.dart`,
shown on the notes list and the sync screen; no editor is under it.

After the screen goes nothing sends an `OpenNote`: `dispose` cancels the
event subscription, `_read` checks `mounted` between its two reads, and
`_reread` is called only while mounted. That has to stay true, since an
open sent after `dispose` would now never be closed.

Tests at T083's tip (be50edda), `mobile/test/sync/copy_notice_test.dart`:

- `_HeldReply` wraps the world's `FakeCoreClient` in a `WithholdingCore`
  and holds one answer and every answer after it, in send order.
- `FakeCoreClient` applies `OpenNote`, `CloseNote` and `Start` to its
  held sessions as each is sent, which is the order the core runs them.
- ~692 "a read still under way when the review is closed opens nothing
  after it", ~716 "a note still opening when the review is closed is
  closed once it opens", ~807 "both sessions are closed when the screen
  is popped".

## Implementation Strategy

1. The review records a note as one to close when it sends `OpenNote`
   for it, not when the open answers. `dispose` closes every note
   recorded, as it does now.
2. `_readNote` sends no `OpenNote` once the screen is gone, and sends no
   `CloseNote` at all; where the open answers after the screen went it
   only answers null.
3. Doc comments on the set, `dispose` and `_readNote` say the rule and
   why the order holds (commands run in send order), and stop
   describing the late close.

Rejected on the way: rows 1 (a)-(c) of the table above; waiting in
`dispose` for the open to answer (`dispose` cannot await, and a close
sent later is the bug).

## Files to Modify

```yaml
mobile/lib/sync/copy_review_screen.dart:
  when a note is recorded for closing; the late close removed; the
  doc comments on the set, dispose and _readNote
mobile/test/sync/copy_notice_test.dart:
  the new test for the first criterion; ~716 restated to the new rule
mobile/doc/architecture/sync.md:
  the paragraph "The answer does not stay as first drawn" (~559-568),
  "one still under way when the screen goes closes what it opens":
  the review closes, as it goes, every note it sent OpenNote for, and
  why the order holds; and "closes both on the way out" (~518) if it
  then reads wrong
```

## Task Checklist

1. Check the assumptions below against the tree; T083 must have landed.
2. Write the test for the first criterion and see it fail at the base.
   Claim: after the review has gone with its `OpenNote` for a note
   still out, and a second screen has opened that note, the second
   screen's session is still held once the review's open has answered;
   no `CloseNote` of that note is sent after the second screen's
   `OpenNote`.
3. Change `copy_review_screen.dart` (strategy 1-3).
4. Restate ~716. Claim: a note whose open was still out when the review
   went is closed, by a `CloseNote` sent after that `OpenNote`, and
   nothing is sent once the held answers come in.
5. Keep ~692 and ~807 passing unchanged: no `OpenNote` after the screen
   went, and both notes closed on the way out.
6. Update `mobile/doc/architecture/sync.md`.
7. Run the product checks.

## Boundaries

- Nothing under `core/` changes, nor `core/doc/architecture/
  application-api.md`: the contract (no reference count, one
  `CloseNote` ends a session) stays as written.
- `mobile/lib/notes/editor/` is not touched: the editor's open, its
  `notOpen` reconcile and its single close (T082) stay as they are.
- `mobile/lib/core/` and `mobile/test/support/` are not touched: no
  holder registry, and T083's fakes stay as T083 left them.
- When the review reads (`_onEvent`, `_reread`, the two reads in
  `_read`) and what it draws do not change.
- The review's other commands and their tests (`KeepNote`,
  `KeepCopyContent`, `Restore`, the acknowledgement) do not change.

## Definition of done

Product checks (`doc/toolbox.md`):

```bash
cd mobile && fvm dart format .
cd mobile && fvm flutter analyze
cd mobile && fvm flutter test
```

Assumptions about the tree, to check before the first edit:

- T083 has landed, and `FakeCoreClient` keeps held sessions as commands
  are sent; `_HeldReply` answers in send order.
- `_readNote` is the review's only sender of `OpenNote`, and `_close`
  its only sender of `CloseNote`.
- `CopyReviewScreen` is built only in `copy_notice_banner.dart`, and no
  route puts it over an editor of either of its notes.
- `OpenNote` and `CloseNote` are lane commands in `BridgeCoreClient`
  (not in `_answeredByItsCall`).
- The core answers `Done` to a `CloseNote` of a note no session holds.

## Risks

- A later route that puts the review over an editor of the same note
  would have the review's `dispose` end that editor's session, at once
  rather than late. Not reachable today (assumption above); a holder
  count would be the answer then, and that is a core task.
- A future change that sends `OpenNote` after `dispose` would leave a
  session nothing closes. Test ~692 would show it.
- If T083's fakes change before this runs, the claim in step 2 may
  need another observable; the claim stays the same.
