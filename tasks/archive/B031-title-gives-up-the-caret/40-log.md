# Log

## Baseline

Taken on the branch before the first edit, from `main` at `a449f4f`:

```text
cd frontend && fvm flutter analyze     No issues found!            exit 0
cd frontend && fvm flutter test        All tests passed! (1963)    exit 0

grep -rn "hasFocus && editorState.selection == null" lib/
  note_editor_screen.dart:1459
grep -rn "the field keeps focus; it is the caret that moved" test/
  note_editor_screen_test.dart:1060
grep -n "The title's focus node outlives the caret it took" \
  doc/architecture/editor-screen.md
  226
```

All three grep lines answer as the plan expects them to today, so none of
them was a line whose own expectation was already met.

## The plan was right about the focus move and short one half of it

`keyboardService.enable()` moves focus exactly as the plan measured. It does
not move the IME, and on this screen the two have to travel together.

The plain `selection =` setter does not clear `selectionExtraInfo`, and
`EditorState.apply` only overwrites it when the transaction carries one of
its own (`editor_state.dart:155`, `:447`). Only `updateSelectionWithReason`
assigns it unconditionally. So the `selectionExtraInfoDoNotAttachTextService`
that `_onTitleFocusChanged` sets when the title takes the caret is *still
standing* at the next caret move — and on the path this task exists for, that
next move is `_addAChecklistLine`'s plain-setter restore. The keyboard
service returns at the first line of `_onSelectionChanged` and attaches
nothing; the title's field, losing focus, closes the connection it does still
hold; the keyboard drops under the reader mid caret-move. That is the plan's
first risk, reached by a mechanism the plan did not name.

So `_onBodyCaretChanged` hands the IME over with the focus:
`keyboardService.enableKeyBoard(caret)` beside `enable()`. Both are published
API. The extra attach is inert where the service attached anyway — `attach`
reuses a live connection and re-sends the same editing value — and it makes
the outcome independent of listener registration order, which is the other
way to have fixed it and depends on the screen's listener running before the
package's.

**A widget test on this host cannot reach that state, and the by-hand check
is what has to confirm it.** Probed: after tapping the title with the caret
in the body, `selectionExtraInfo` reads `null` in a widget test — the test
host builds AppFlowy's *desktop* selection service, whose tap handling issues
an `updateSelectionWithReason` that clears the key on the way. A device
builds the mobile one. So `the keyboard follows the caret out of the title`
passes with `enableKeyBoard` removed; it is kept on the source rather than on
that test.

## `_showWhatArrived` was unreachable from any widget test

The plan's fourth test claim — that a session whose `EditorState` is replaced
still gives the title up on the new one — could not be written, and the
reason was not this task's code.

`EditorSession._showWhatArrived` awaited `_subscription.cancel()`. That is
the trap `frontend/doc/architecture/testing.md` already carries, and its
`binds:` already names `editor_session.dart`: with nothing to unwind, the
cancel completes on the root zone's microtask queue, which no widget test
turns. The swap never happened inside the test and the only symptom was
`A EditorSession was used after being disposed` at teardown. Every other
cancel in the class is already `unawaited`; this one was the outlier.

Changed it to `unawaited`, which is what the trap page prescribes, and the
test then passes. Outside the plan's file list, and taken because covering
the plan's own claim required it — the alternative was to leave a required
claim unproven.

The test still fakes the *trigger*: `applyRemote` reaches an open session
through a stream and a drift read, neither of which completes under a pumped
fake clock. `ArrivingVersionNoteService` announces the arrival from the test
body and answers the document read from memory; the swap itself and the
screen's answer to it are real.

## Two doc claims outside the plan's list were left false by the change

- `_handOffToTheBody`'s comment called itself "the one thing on this screen
  that moves focus by hand". There are now two.
- The `editor-screen.md` paragraph on `selectionExtraInfo` said the key
  "clears itself". It does on the tap route and not on the others, which is
  the whole of the trap above.

Both corrected in place.

## Not done

The by-hand device check. No device is attached in this environment, so the
four device claims in the plan are unverified — including the one the plan
flags as the thing to re-read rather than argue: whether a tap in a body line
strands the title on a device at all.
