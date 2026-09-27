# B152 result

## Commit

Three commits on `fix/B152-keep-typing-across-a-view-refusal`, base
`dd978bfe`, tip `f64b659f`; only the last carries the footer.

```text
193cc5d9 fix(editor): keep typing the core refused for an out-of-date view
94a52a3d fix(editor): say when typing could not be placed, and offer it to copy
f64b659f doc(editor): say what a keystroke refused for its view leads to

Closes B152
```

## Summary

A keystroke refused `ViewOutOfDate` (a view retired by a close and
reopen, a `Start` or a fork reset) or `NoteNotOpen` made the editor read
and repaint. Every keystroke until that read named the same view, was
refused too, and was painted away. The shell now keeps the burst:

```yaml
kept:        per field (body with its rows, title), the text the first
             typed value refused ViewOutOfDate / NoteNotOpen since the
             last draw was counted in, and every typed operation refused
             after it, in the order sent; cleared by every draw
note unmoved: the read's text equals that text in every field the burst
             touched -> the read's view is taken, the field is not
             written, and the refused operations are sent again in order
             as they were sent (a backspace stays a backspace, nothing
             between two places is touched, the undo steps are the
             typing's); the read its answer asks for draws and writes
             nothing
note moved:  (a fork reset, a pass while closed, a replacement split by
             the refusal) -> nothing sent; the read is drawn and the
             screen says "This note changed while you typed. What you
             typed last could not be placed." with Copy (what the
             refused operations inserted, title before body); a
             delete-only burst without Copy
bound:       one resend per view a read hands over; the same view
             again -> repaint and the sentence, nothing sent a third time
locked:      a read landing on a locked or gone editor draws nothing:
             the lock keeps the field, the burst in it, and says it lost
             typing
today's path: any other refusal kind; a burst holding a value refused
             otherwise; a note now trashed (the trash's sentence)
```

Where to look hardest:

- `_burstSentAgain` in `open_note_editor.dart`:
  - the equality check per field (`bodyTextOf(note)`, `note.title`, both now tested);
  - the all-or-nothing resend;
  - the view taken without `_show`;
  - the order of the guards.
- `_typedRefused` and `_sendAgain`: the replay is exact only because every
  typed operation from the first refused one to the read is refused too
  (the view is sticky until a read). An operation taken after a refused
  one would break that, and the core does not answer that way.
- The counted-in text is taken in `_bodyReported`, `_titleReported`,
  `_acceptRow` and `_splitRow` before `_shown` moves.
- The once-per-view bound (`_resentAgainst`). The follow-up read is the
  `refused` reconcile's own read, not a fifth reason.

## Changes

```yaml
mobile/lib/notes/editor/open_note_editor.dart:
  _Typed (field, counted-in text) on every value the keystroke path
  draws ahead; _typedRefused keeps the counted-in text and the refused
  operation (_Sent) per field, or marks a value refused otherwise;
  _burstSentAgain, _sendAgain, _typedIn, _forgetTheBurst between the
  read and _show; takeUnplacedTyping for the screen; _show forgets the
  burst; the _afterRefusal comment restated
mobile/lib/notes/editor/note_editor_screen.dart:
  _sayWhatCouldNotBePlaced, a listener that says it once per burst
mobile/lib/notes/editor/widgets/say_why_disabled.dart:
  sayTypingCouldNotBePlaced: the sentence, Copy through Clipboard.setData
  (the recovery kit's path); a clipboard that refuses is logged, never
  with the text
mobile/test/notes/editor/open_note_editor_test.dart:
  the fake core writes what it takes and refuses a retired view or a
  closed session as the core does; the 739-761 test pins the keeping;
  group "a keystroke refused for a view the core no longer holds is
  kept", 23 tests
mobile/test/notes/editor/note_editor_screen_test.dart:
  group "typing the note moved under is said, and handed over", 3 tests
mobile/doc/architecture/editor.md:
  the refused row, the viewOutOfDate bullet, a new trap section "Typing
  refused for its view is sent again where the note did not move"
  (the replay, the moved case, the bound, the lock, the snackbar as the
  only copy), and Command.start's keystrokes kept
```

## Tests

```text
fvm dart format .           Formatted 221 files (0 changed)
fvm flutter analyze         No issues found!
fvm flutter test            1678 at base -> 1704 (+26: 23 editor, 3 screen;
                            the 739-761 test rewritten in place)
cairn arch check            10 findings (unused), as the baseline
boundary git diff --stat    empty (core/, mobile/packages/, mobile/lib/core/,
                            mobile/lib/sync/, frontend/)
grep the new group          one line
grep "never a retry"        nothing
grep ReconcileReason        automatic, refused, remote, notOpen
```

Every claim was red at the base or under a named mutation (round 1: M1-M11; round 2: the lock
returning false, R2, the one-stretch resend), in `40-log.md`. No device
step (none can be staged). I skipped the optional emulator check on the lead's
instruction, because another agent was using the emulator.

## Documentation

`mobile/doc/architecture/editor.md` as above; `cairn context` hands the
new trap to both the editor and the screen. `mobile/doc/slices/editor/`
has no sentence on refusals and is unchanged. The core's docs
(`application-api.md`, `KEPT`'s comment) stay true and are untouched.

## Findings

- **B156 meets `_typedRefusedOtherwise`.** An `Internal` refusal of a
  typed value now also stops a later view burst from being resent or
  handed over (the burst is repainted, silently). B156 decides what an
  `Internal` write refusal says; whatever it says should cover that
  burst too.
- **The bound's sentence is the moved one.** A core refusing the view it
  just handed over (a core defect) is said as "This note changed while
  you typed", which is not what happened; only the second half is.
- **A reconcile read that answers after the lock landed clears it and
  writes over the kept fields** when no burst is kept (`_reconcileNow`
  checks only `_closed` and the generation). Pre-existing, B142's
  ground; reachable only if an answer can overtake an earlier command's.
- **A core refusing every hold for the view it hands over loops**
  (`_show` holds, `_holdRefused` reads, `_show` holds). Pre-existing,
  a core defect only.
- **The sentence is the only copy, and a later snackbar replaces it.**
  Documented in the trap; a greyed control's sentence said after it
  takes the typing with it.

## Follow-up

None beyond the findings.
