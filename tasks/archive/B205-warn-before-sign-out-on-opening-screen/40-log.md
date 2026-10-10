# Log — B205

## Execution, 2026-10-10

Branch `fix/B205-warn-before-sign-out-on-opening-screen`, cut from
`f7f7c30f`. Under a lead: the lead runs `roady task start` / `review`
and the store commit; this session committed in keepclone with the
maintainer's permission passed on by the lead.

### The plan's assumptions, checked against the tree

```yaml
no question before core.signOut() on the opening screen, and only
opening_screen_test taps its Sign out:
  held. grep "'Sign out'" over mobile/test and mobile/tool:
  no_secret_is_rendered_test.dart:128 and phase_route_test.dart:336
  tap the account screen's; confirm_step_test.dart builds its own
  dialog
the account screen's sign-out words appear in no doc:
  held. grep "Changes that have not reached" and "Sign out and delete"
  finds account_screen.dart and two tests, no page
lib/auth/widgets may reach shared:
  held. cairn context: "may reach shared mobile/lib/shared/**";
  cairn arch check: no findings
```

### The two-taps test could not fail on a missing guard

With the `_busy` guard removed from the opening screen's `_signOut`,
the test that taps `Sign out` twice before a frame still saw one
question. The navigator absorbs every pointer from the moment it
pushes a route until its next frame (`NavigatorState`, an
`AbsorbPointer` it flips on push), so the second pointer never reaches
the button. A press that is not a pointer, TalkBack's
`SemanticsAction.tap`, does get through: a second test sends one in
the same frame, and without the guard it found two questions. Both
tests are kept: the pointer one is the criterion as a person meets it
and fails on the base; the TalkBack one is what fails without the
guard. `auth.md`'s "One pop, ever" now says this, and its `trap:`
block names both screens.

### Frames

Drawn from a throwaway test at `08c7fcf7` into `artifacts-08c7fcf7/`
(ignored by the task's `.gitignore`); the test was deleted after the
run. At font scale 2 the words scroll and the buttons stay below.

### Boundary note

`opening_screen.dart` also gains one import line for
`confirm_sign_out.dart`, outside `_signOut`; there is no other way to
reach the function. `B040`'s rebase meets that line and `_signOut`.

## Review round 1, 2026-10-10 (reviewer)

Read at `08c7fcf7` (detached, own worktree), base `f7f7c30f`.
Exit: **accept**. No finding breaks a criterion, a boundary or a veto
row.

### Gates

```yaml
fvm flutter analyze:  No issues found
fvm dart format .:    250 files, 0 changed
fvm flutter test:     All tests passed, +2197
cairn arch check:     no findings
```

### Mutations (each restored with git checkout; tree clean after)

```yaml
base _signOut (no question, no guard):
  opening_screen_test: all 5 new tests red
cancel through _stopWith(null):
  red: "cancelled, signs nothing out and keeps both ways out"
  (Found 0 widgets with the keysUnusable sentence)
opening screen's `if (_busy) return` removed:
  red only: "a second press in the same frame from TalkBack asks once"
  (Found 2 widgets "Sign out and delete"); the pointer test stays
  green, as the executor said
account screen's `if (_busy) return` removed:
  account_screen_test all green, "signing out two taps ask once"
  included: its two-taps test cannot fail on a missing guard
```

### The five cases, on paper and checked

```yaml
1 cancel:   _busy back to false, _said untouched; reason, Try again,
            Sign out shown and enabled (test + mutation 2)
2 confirm:  one SignOut; success -> _stopWith(null) draws "Opening
            your account…" until the phase route moves to the connect
            screen; failure -> "Signing out did not finish. Try
            again." with both buttons. Same as the base after the yes
3 two taps: guard set synchronously before confirmSignOut; touch is
            also dropped by the navigator, TalkBack only by the guard
4 open in flight: the buttons are not drawn while _open runs
            (said == null) and are disabled while the question is up.
            Own probe (throwaway test, deleted): Sign out by touch,
            then a TalkBack press on Try again in the same frame ->
            opens 2, questions 1, signOuts 1. So a second Open can run
            under the question. In the app, if it succeeds the phase
            moves, the opening screen unmounts, and a yes sends
            nothing (`!mounted`). Never a SignOut without the question,
            never two
5 account:  guard, messenger and navigator captured, _busy, question,
            mounted check, signOut, snackbar, popUntil: same order as
            the base; only the call changed
```

### Criteria

```yaml
asks first, the account screen's words:  shown. One function, both
  call sites; "names what it costs" red on the base
two quick taps ask once:                 shown. TalkBack test is the
  one that guards the flag (mutation 3)
cancelled keeps reason and both buttons: shown (test, mutation 2)
confirmed signs out as today:            shown. One Command_SignOut,
  last; reason gone
account screen as before:                shown. Its tests unchanged
  and green; the diff moves only the call
```

Frames: light, dark and font scale 2 show the account screen's words;
at scale 2 the text scrolls and both buttons stay reachable.

Boundaries held: in `opening_screen.dart` only the import, `_signOut`
and its doc comment; `confirm_step.dart`, core and `frontend/`
untouched; no new sentence after signing out.

### Findings

1. Low, doc wording. `auth.md` "One pop, ever": "The same flag guards
   both sign-outs" follows a paragraph naming `_leaving`; both
   screens' flag is `_busy`. A reader sent there by the trap block
   looks for `_leaving` in `account_screen.dart` and
   `opening_screen.dart` and does not find it. "The same shape, a
   `_busy` flag set before the question is built" says it.
2. Low, outside this task. The account screen's "two taps ask once"
   test stays green with that screen's guard removed (mutation 4). The
   fix is the TalkBack test this task added, on that screen.
3. For `B040`. `_open` has no re-entry guard. A TalkBack press on
   Try again in the frame of Sign out starts an Open under the
   question (probe in case 4). Harmless today; B040 rewrites `_open`
   and should check `_busy` there too.
- 2026-10-10 lead: review round 1 at 08c7fcf7, exit accept, 3 findings (low: auth.md names a flag _leaving that does not exist, both screens use _busy; low, outside the task: the account screen's two-taps test cannot catch a missing guard, the TalkBack test this task added would, noted for B204 which owns that screen's sign-out next; a note for B040: _open has nothing stopping a second call, B040 rewrites it). The first is fixed in one more round with the rebase onto be168c67. No RFC. The reviewer ran the gates, three mutations and a probe in its worktree.
- 2026-10-10 executor: finding 1 fixed: "One pop, ever" now says both sign-outs take the same shape, a `_busy` flag set before the question is built. Finding 2 is under "Noticed" in 50-result.md, for B204. Finding 3 is B040's; nothing done here. Rebased onto be168c67 with no conflict (main changed nothing under mobile/lib since f7f7c30f), folded into one commit, new tip 05dd3b8f. Gates there: analyze no issues, format 0 changed, test +2198 all passed, arch check no findings. Frames moved to artifacts-05dd3b8f/.
- 2026-10-10 reviewer, review round 2 at 05dd3b8f: exit accept. `git diff 08c7fcf7 05dd3b8f -- mobile/lib mobile/doc` is the one `auth.md` paragraph, now naming the `_busy` flag; finding 1 closed. `git diff be168c67 05dd3b8f --stat` shows the same six files as round 1. `fvm flutter test`: +2198, all passed. Nit: the new paragraph breaks "The\nnavigator" onto a line of its own; it renders the same.
- 2026-10-10 lead: review round 2 at 05dd3b8f, exit accept, 0 findings (1 nit, a word alone on a line); rebased onto de64d9a1 in agent1, no conflict, tip 02de26ec, shell gates run again (2205 passed). Accepted. Frames under artifacts-05dd3b8f/ open to veto on rows 1 to 3.
