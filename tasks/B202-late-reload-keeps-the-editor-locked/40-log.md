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

## Review round 1, 2026-10-18

Reviewer, in its own worktree detached at tip `38d44e9d` (base
`cd8aa6e1`). Exit: **back**, one finding.

### The race, from the code

```text
SD  a lock landing while the reconcile's read is out

 editor                         core (answers in send order)
 reconcile: Note ─────────────▶ 1
 pin / caret Edit / refresh ──▶ 2
 ◀──────────── 1: the note
 ResolveCaret ────────────────▶ 3   (sent only after 1 answered)
 ◀──────────── 2: trouble / refused read / NoSuchNote -> lock or gone
 ◀──────────── 3: the caret
 base: only _writeRefusal checked -> _show clears the lock, draws 1
 tip:  _closed || _gone || unreadable -> return, nothing drawn
```

`_burstSentAgain` has one caller (open_note_editor.dart 1092), two
statements after the new check with no await between, so the removed
`if (unreadable || _gone) return true;` could not be reached.

### Checks run

```yaml
gates at tip: analyze no issues; fvm flutter test 2414 passed
boundaries: diff touches _reconcileNow's check, _burstSentAgain's
  branch and doc, the readRefusal and unreadable docs, editor.md, two
  test files. open(), _show, refresh, _wants, _checklist, restore,
  _styled, _picture, the hold path, screen code, core/,
  mobile/packages/, mobile/lib/core/, test/support/: untouched. No
  added Dart line over 80 characters
mutation 1 (executor; `_closed || _gone || _writeRefusal != null`):
  red: 1026, repaint refused, pin trouble, screen pin trouble
mutation 2 (executor; `_closed || unreadable`):
  red: gone no burst ('milk and eggs'), gone with burst (2 operations)
probe A (`_closed || _gone`, unreadable dropped):
  red: the four of mutation 1 and 3058 (write refusal, B156)
probe B (open() guarded with `_gone || unreadable`):
  red: "a read that answers after the lock takes it away", "a first
  read that met it and a second that answers leave an editor that
  takes edits", screen "is read again by Try again, and then edits",
  screen "... Try again draws it". open() must stay unguarded; it does
probe C (new check moved after the generation check):
  both editor test files green (exit 0) - see finding 1
```

### Finding 1: "none is owed" is asserted by checks that cannot fail

The plan puts the check before the generation check "so a locked
editor is not left owing a read", and its claims say "after any of
these, no read is sent and none is owed (pendingReconcile is null)".
No test stages a lock together with a moved generation, so the four
`pendingReconcile` checks pass whatever the order. Probe C (check moved
after the generation check): `open_note_editor_test.dart` and
`note_editor_screen_test.dart` exit 0.

The case is reachable. A probe test in the trouble group - read out,
the person types `milk!`, its `Edit` meets `stopsAnswering` for
`Command_Edit`, then release - passes at the tip and fails under
probe C:

```text
B202 probe: typed while out, edit meets trouble [E]
  Expected: null
  Actual: <ReconcileReason.remote>
```

Nothing a person sees changes (no read runs while locked), so this is
a test gap, not a defect. Asked: a test of that shape that is red when
the check moves after the generation check, and the mutation recorded
here.

### Noted

- The trouble tests use `stopsAnswering` on one command kind and say
  it stands for `CoreAnsweredOtherwise`, as the plan allows; the
  assertion is `CoreUnavailable`, the fake's case.
- editor.md 1207 runs past 80 characters (Markdown; no rule names it).
- 2026-10-18 lead: review round 1 at 38d44e9d, exit back, 1 finding (no test fails when the new check moves after the generation check), reviewer ran its own probes. Executor adds the test for round 2.

## Review round 2, 2026-10-18

Finding 1, answered with a test. In the trouble group of
`open_note_editor_test.dart`: "a character typed while the
reconcile's read is out, its edit meeting it, leaves no read owed on
the locked editor". The read is out, the person types `milk!`, its
`Edit` meets `stopsAnswering` for `Command_Edit`, then the read
answers. The typing moves the generation, so this is the one staging
where the order of the two checks matters. It checks the order it
rests on (`_checkResolvedAfter<Command_Edit>`), trouble, refusedAnAct,
the fields ('milk!'), `pendingReconcile` null and no read after.

Mutation (the reviewer's probe C): the new check moved after the
generation check. `open_note_editor_test.dart`: 181 passed, 1 failed,
only the new test:

```text
a core that stops answering after the draw locks the editor a
character typed while the reconcile's read is out, its edit meeting
it, leaves no read owed on the locked editor [E]
  Expected: null
  Actual: <ReconcileReason.remote>
```

`note_editor_screen_test.dart` under the same mutation: 133 passed,
none failed. Reverted. The comment at the check now says why it comes
before the generation check.

Also fixed: the reviewer's noted `editor.md` line over 80 characters
(the third cause's paragraph, from this task's rewrap).

Gates on the new tip `190fa95d` (the task commit amended): format 0
changed, analyze no issues, `fvm flutter test` 2415 passed,
`cairn arch check` no findings.

## Review round 2 verdict, 2026-10-18

Reviewer, worktree detached at tip `190fa95d`. Exit: **accept**.

```yaml
finding 1: closed
  rerun: the check moved after the generation check, full
    `fvm flutter test`: 2414 passed, 1 failed - only "a character typed
    while the reconcile's read is out, its edit meeting it, leaves no
    read owed on the locked editor" (Expected: null, Actual:
    <ReconcileReason.remote>). Reverted
  new test: stages a moved generation with a lock, checks the order it
    rests on, trouble, refusedAnAct, fields 'milk!', nothing owed, no
    read after
  comment at the check: says why it comes before the generation check;
    true
gates at the tip: fvm flutter test 2415 passed; analyze no issues
diff since 38d44e9d: the test, the two-line comment, one editor.md
  rewrap; nothing else
```

Noted: `editor.md` 1208 ("again is the retry; ... and what") is
still over 80 characters; the rewrap moved the overflow to the next
line. Markdown; no rule names it.
- 2026-10-18 lead: round 2 at 190fa95d, exit accept, 0 findings; reviewer ran its own probes both rounds. Rebased without conflict onto 78e67c58; mobile suites and cairn arch check rerun by the lead.
