- 2026-10-18 lead: prepared under a lead; ready, no signal. Executor in its own worktree from 7d7281fb, beside B200 (in review); whichever lands second rebases.

## Execution, 2026-10-18

Branch `fix/B202-late-reload-keeps-the-editor-locked`, cut from main
`7d7281fb` in the executor's worktree.

### The plan's assumptions, checked at 7d7281fb

```yaml
_burstSentAgain has one caller, no await between check and call:
  held. Called only at open_note_editor.dart 1086, two lines after the
  check at 1071; 879 and 1471 only name it in comments
_reconcileWhenReady refuses while unreadable, gone or closed:
  held (1037-1047)
_show is called from open() and _reconcileNow only:
  held (443, 1089)
_changed does not count in _inFlight:
  held (2373-2387); setPinned goes through it
_Core wraps WithholdingCore; stopsAnswering takes a predicate:
  held (3217-3223, 3447)
screen test has _pumpPushed(core:), _lockElsewhere, _cannotBeRead,
_coreStopped:
  held (2290, 2120, 2062, 2091)
line numbers: the plan's (f435e901) still match at 7d7281fb
```

### Staging

- The refused read is staged with a repaint, not with a checklist's
  second `ResolveCaret`. `refresh()` sent while the reconcile's `Note`
  is out, refused as a fault: its `Note` is sent before the
  reconcile's `ResolveCaret`, so its refusal lands first. Red at the
  base; the plan's risk that it would not stage did not happen.
- Trouble is the pin meeting `stopsAnswering` for `SetPinned` only;
  the comment says it stands for `CoreAnsweredOtherwise` on the pin.
- Gone is a purge, then the pin refused `NoSuchNote`, as the core's
  `write_meta` refuses a note it does not hold.
- Every editor test checks the order it rests on: the reconcile's last
  `ResolveCaret` was sent after the locking command
  (`_checkResolvedAfter`). That check passed at the base too, so the
  red was the late draw and not a staging miss.

### Red at the base (7d7281fb code, the new tests)

`fvm flutter test` at the base code with the new tests in place:
2397 passed, 4 failed. The pre-existing suite was 2396 tests, all
green.

```yaml
editor, trouble (pin): trouble null after the late read
editor, refused read (repaint): readRefusal null after the late read
editor, gone, no burst: body 'milk and eggs', expected 'milk'
screen, trouble (pin): body field not read-only after the late read
editor, gone with a kept burst: green at the base - B152's branch in
  _burstSentAgain covered it. It is the claim that the removed branch
  is not missed (mutation 2)
```

### Mutations

```yaml
1 check narrowed to `_closed || _gone || _writeRefusal != null` (the
  base's guard plus gone):
  red: editor trouble, editor refused read, screen trouble, and the
    existing 1026 "a burst whose read lands on a locked editor is not
    sent past the lock" - its branch in _burstSentAgain is gone, so
    the new check carries it
2 `_gone` dropped (`_closed || unreadable`):
  red: editor gone with no burst (body 'milk and eggs'), editor gone
    with a kept burst (2 operations sent, the burst resent into the
    gone note - plan row 2's reason, seen)
```

Both mutations reverted; the files hold the fix.

### Gates on the change

`fvm dart format .` 0 changed; `fvm flutter analyze` no issues;
`fvm flutter test` 2401 passed; `cairn arch check` no findings.
Committed on the task branch as `a390bb92`.

### Noted

- On a lock the kept burst is no longer forgotten by the reconcile
  (it returns before `_burstSentAgain`, whose first act was
  `_forgetTheBurst`). Nothing reads it while locked or gone: no send
  passes the lock, and only `_show` clears or reads past it. Same as
  the write-refusal path did before.
- `tester.enterText` on the read-only body field throws nothing and
  sends no edit; the screen test uses it as the typed character that
  is not taken.

### Rebase onto B200

B200 landed on main as `cd8aa6e1` (with `68f1bec0`). The lead asked for
a rebase: `git rebase cd8aa6e1` merged without a conflict, so nothing
was amended. B200's `_burstSentAgain` doc and its banner paragraph in
the resend section stand as landed; this task's removed branch and the
shortened "A burst whose read lands on a locked or gone editor is not
sent." sit beside them. Reran on the new tip `38d44e9d`: format 0
changed, analyze no issues, `fvm flutter test` 2414 passed,
`cairn arch check` no findings.
