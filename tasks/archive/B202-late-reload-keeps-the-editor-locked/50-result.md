# B202 result

Branch `fix/B202-late-reload-keeps-the-editor-locked`, tip
`190fa95d`, cut from main `7d7281fb` and rebased onto `cd8aa6e1`
(B200 landed). The rebase merged cleanly; B200's text in
`_burstSentAgain`'s doc and in the resend section of `editor.md` is
kept as it landed.

## Commit

```text
fix(editor): keep a locked editor locked when a late read answers

A reconcile read sent before a lock could be drawn after it. Its
ResolveCaret goes out only once its Note has answered, so a pin, a
caret move or a repaint sent meanwhile is answered first, and its
answer can lock. The draw then cleared the lock: the note took typing
under a sentence saying it could not, and forgot the lost act. Only a
write refusal and a kept burst were guarded.

One check in _reconcileNow now covers every cause of the lock and a
note found gone; the burst-only branch it replaces is removed.

Closes B202
```

## Summary

`_reconcileNow` returns without drawing when, after its awaits, the
editor is closed, gone or `unreadable` (any of the three causes). The
check stays before the generation check. `_burstSentAgain` lost its
`if (unreadable || _gone) return true;` branch and the doc paragraph
about it: its one caller now returns before reaching it. `open()`,
`_show`, `refresh`, the hold path and the sentences are unchanged.

## Acceptance Criteria

```yaml
trouble lands while the read is out; read answers, editor stays locked:
  test: open_note_editor_test "a reconcile's read out when a pin meets
    it answers on a locked editor, and draws nothing"
  shows: trouble CoreUnavailable, unreadable, refusedAnAct true, body
    and shownBody 'milk' (the read said 'milk and eggs'), title empty,
    pendingReconcile null, no read after
  base: red (trouble null). Mutation 1 turns it red again
no read owed after the lock, the check before the generation check:
  test: "a character typed while the reconcile's read is out, its edit
    meeting it, leaves no read owed on the locked editor"
  shows: the typing moves the generation and its Edit meets trouble;
    locked, fields 'milk!', pendingReconcile null, no read after
  mutation 3 turns it red, and nothing else (Actual:
    ReconcileReason.remote)
same for a refused read:
  test: "a repaint refused as a fault while the reconcile's read is out
    locks, and that read draws nothing"
  shows: readRefusal Internal, fields unchanged, refusedAnAct false,
    nothing owed, no read after
  base: red (readRefusal null). Mutation 1 turns it red again
note found gone while the read is out; draws nothing, nothing resent:
  tests: "a pin that finds it gone while the reconcile's read is out
    leaves that read undrawn" and "a burst whose note is found gone
    while the reconcile's read is out is not sent again, and the field
    keeps it"
  shows: gone, fields unchanged ('milk', and 'milk!' with the burst),
    one operation sent, nothing asked after but the read's own caret
  base: the first red (body 'milk and eggs'); the second green (B152's
    branch). Mutation 2 turns both red - the second resends the burst
    into the gone note
on the screen: the lock's sentence, the person's text, no typing taken:
  test: note_editor_screen_test "a pin that meets it while another
    device's edit is being read stays locked once that read answers"
  shows: the core sentence with "What you typed last could not be
    kept." on screen, body field read-only and showing 'milk', a typed
    'milk!' sends no edit
  base: red (field not read-only). Mutation 1 turns it red again
what holds today still holds:
  tests: 2881 (write refusal's late read), 1026 (burst on a locked
    editor), 992 (burst of a gone note), the groups at 345 and 771,
    screen "is read again by Try again, and then edits" and "a first
    read refused as a fault says it could not be opened, and Try again
    draws it", editor "a read that answers after the lock takes it
    away" (Try again before the first draw)
  shows: all green after the change. 1026 now rests on the new check:
    mutation 1 turns it red
editor.md says it once, for every cause:
  mobile/doc/architecture/editor.md, lock section: new paragraph "A
    reconcile read already out when the lock lands draws nothing",
    covering the three causes and gone, with why and why open() is not
    checked. The third cause's sentence and the resend section point
    to it rather than restating it
analyze and test clean:
  fvm flutter analyze: No issues found
  fvm flutter test: 2415 passed, none failed
```

Mutations (run, then reverted):

```yaml
1 `_closed || _gone || _writeRefusal != null`:
  red: editor trouble, editor refused read, screen trouble, and 1026
2 `_closed || unreadable`:
  red: editor gone (no burst), editor gone with a kept burst (2
    operations sent)
3 the check moved after the generation check (review round 1):
  red: only "a character typed while the reconcile's read is out ...
    leaves no read owed"; the screen file stays green
```

## Changes

```yaml
mobile/lib/notes/editor/open_note_editor.dart:
  _reconcileNow: one check, closed, gone or unreadable, with the
    reason and why it comes before the generation check.
    _burstSentAgain: the lock/gone branch and its doc removed.
    readRefusal and unreadable docs: a read already out when the lock
    lands no longer clears it
mobile/test/notes/editor/open_note_editor_test.dart:
  five tests in the groups the plan names; helpers _checkResolvedAfter
  (the staging's order), _checkKeptAsLocked, _purgedUnderAPin,
  _askedSince. The file's own _Core, no change to it
mobile/test/notes/editor/note_editor_screen_test.dart:
  one test in "a core that stops under the drawn note locks it and
  says why", over WithholdingCore and the file's _Note
mobile/doc/architecture/editor.md:
  the lock section's new paragraph; the third cause's sentence and the
  resend section's paragraph shortened to point to it
```

## Tests

```yaml
fvm dart format .: 0 changed
fvm flutter analyze: No issues found
fvm flutter test: before 2396 passed at 7d7281fb; 2401 at a390bb92;
  2414 after the rebase onto cd8aa6e1 (B200's tests in, 5 of ours
  new); 2415 at 190fa95d (review round 2's test)
cairn arch check: no findings
by hand or on a device: none; the plan names none
```

## Documentation

Updated: `mobile/doc/architecture/editor.md` as above. Left alone: the
`trouble` getter's doc and `_readRefusal`'s ("cleared by `_show` and by
nothing else") stay true. No ADR: the lock section already said only
`_show` clears the lock.

## Under a lead

The lead's brief took over: the branch base (`7d7281fb`), the status
changes (no `roady task start` or `roady task review` run; the task
was already in-progress), the commit (made on the task branch with the
lead's permission), and the store commit of this file and the log.

## Follow-up

None new. The reads asked after a lock stay `T113`'s; the hold path
`B203`'s. `B200` landed first; this branch is rebased onto it.

Tip after the rebase onto 78e67c58: dd3a1423 (the same change; suites rerun green by the lead).
