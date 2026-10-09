# B069 review, round 1

Tip reviewed: `552687e2`, base `e5d8095f` (merge-base with main). The
reviewer did not write the change. Worked in its own worktree,
detached at the tip; every mutation and probe was reverted with
`git checkout`, and `git status --short --untracked-files=all` was
empty at the end. No device was used; the tests ran on the fake core.

## Gates, run again at the tip

```yaml
fvm dart format --output=none --set-exit-if-changed .:  exit 0
fvm flutter analyze:          No issues found
fvm flutter test:             1925 passed ("All tests passed!")
cairn arch check:             no findings
cairn adr check:              no findings
cairn context mobile/lib/main.dart:
  lists the trap "Leaving the open phase pops every route pushed over it"
git grep B069 (frontend aside): tip nothing; base editor.md:1058, so the
  check can fail
```

## Mutations run by the reviewer

```yaml
m1 the call to _closeWhatIsOverTheNotes in _followed commented out
   (main.dart:213), test/phase_route_test.dart:
   red: closes the sync screen and lands on the sentence (AppBar found);
        leaves nothing asking for the schedule (Expected <3>, Actual <8>);
        closes the account screen; closes an open note;
        closes the recovery kit question
   green: signing out from the account screen … says so (a regression
        check, as the result says)
m2 the four guards removed at once (kit _saveIt, passphrase _changing,
   copy review _popThisRouteOnly back to `if (mounted)`, editor
   _confirmDeleteForever), the four site test files:
   red, exactly the five new claims and nothing else:
     account_screen_test  a save that lands after its dialog was closed …
     passphrase_screen_test  a change that lands after the screen was …
     copy_notice_test  Keep the copy landing as the review is closed …
     copy_notice_test  a notice found dealt with as the review is …
     note_editor_screen_test  a Delete forever landing as the editor …
```

## The orderings, on paper

```yaml
in-app sign-out: the core raises PhaseChanged before SignOut answers.
  The fake keeps that order: raise() adds to an async broadcast stream
  before send() builds Future.value(answer), so the event's microtask
  runs first. _followed pops the account screen (the confirmation was
  already popped by confirmStep); the reply then shows the snackbar
  through the messenger taken before the await, and the account's own
  navigator.popUntil(isFirst) finds only the first route: a no-op.
  Reversed order also ends on the first route (row 6 holds).
a popped route: removed from the navigator's present routes at once,
  so isCurrent and isActive are false, but its State stays mounted for
  the exit animation. A pop guarded by mounted alone then pops the
  route beneath; the four guards read isCurrent. The editor's
  _closeOnceGone and _closePopupsOverTheEditor read isActive, also safe.
popUntil and PopScope: pop() ignores canPop; the editor's
  onPopInvokedWithResult does nothing when didPop is true.
```

## Fakes

The new site tests answer the held command `Done` after the route was
popped from outside: what the real core answers to back pressed during
the command. On the server's drop the real core refuses instead; the
guards do not read the answer, and the kit's Saved, the editor's Delete
forever and the copy review's NoSuchNotice pop on a refusal too. The
route tests' fake keeps answering `Schedule` after the drop, which the
real core would refuse: that makes "no Schedule afterwards" stricter,
not looser. No test leans on an answer the core could not give.

## Boundaries

`sync_screen.dart`, `sync_status_action.dart`, `sync_screen_test.dart`,
`pubspec.*` and `core/` are untouched (`git diff --name-only`). No
router, no nested navigator, no new dependency. Only the four named pop
sites changed. Added lines over 80: one, the link line in `app.md:99`,
which cannot wrap.

## Dialogs and sheets, against Keep

Keep closes everything over the notes to its account picker when the
account is removed. The build matches for what is open at the moment of
the move. The reviewer's probes, through the real `PhaseRoute`, passed:
the more sheet over an open note, and the "Sign out?" confirmation over
the account screen, are both gone after the drop, with the signed-out
sentence on screen. In the suite only the kit question (a dialog) is
covered; no sheet and no dialog over a page is.

## Findings

1. A dialog is pushed after the move, over the connect screen.
   `mobile/lib/main.dart:258-263` hands the kit offer the route's own
   context, which outlives the open phase, and
   `mobile/lib/auth/offer_recovery_kit.dart:80-88` shows "The kit could
   not be made just now. You can ask for it again at any time, under
   Account." on any failure of `RecoveryKit`, guarded by
   `context.mounted` only. When the server's sign-out is what answers
   that `RecoveryKit`, the core raises the move first, the route pops
   everything, and the dialog then lands over the connect screen. That
   makes `mobile/doc/slices/app/app.md:94-95` ("No route is pushed in
   any other phase") false, and the Goal ("nothing of it is left on
   screen") unmet on this path. Shown by a probe added to
   `test/phase_route_test.dart` and then discarded: the kit question
   up, "Show the kit" tapped, `RecoveryKit` raising
   `PhaseChanged(NoAccount(signedOut))` then answering
   `Refused(SignedOut)`, eight frames of 250 ms:

   ```text
   B069 probe P3 the kit asked for as the server drops [E]
   Expected: no matching candidates
     Actual: _TextContainingWidgetFinder:<Found 1 widget with text
     containing The kit could not be made just now: [ Text("The kit could
     not be made just now. You can ask for it again at any time, under
     Account.", ...) ]>
   ```

   The signed-out sentence was found in the same run. It is not a
   regression: on the base nothing pops at all. A context from inside
   `_open()` does not close it, since the reply lands in a microtask
   before the frame that unmounts the open subtree; `_phase`, set
   synchronously in `_followed`, is known in time.

## Noticed

- No claim covers a sheet or a dialog over a page; the probes above
  are cheap to keep.

## Exit

back: finding 1, in a file the task changed and fixable with its own
claim, or the `app.md` sentence narrowed and the case filed, as the
lead chooses. Every acceptance criterion is otherwise shown, and each
load-bearing test fails when what it guards is removed.
