
- 2026-10-09 lead: the preparer widened the Goal (veto rows 1-3, every screen over the notes closes on leaving the open phase, as B133 accepted record already handed the editor case to this shape); no signal reported, lead takes the widening as the default, open to veto, ai_confidence capped at 3 by the store rule; no RFC.

## Execution, 2026-10-09

Branch `fix/B069-close-sync-screen-on-sign-out`, cut by the lead's brief
from `e5d8095f` (main with F153 landed); that hash stands for the plan's
"rebase onto F153's landing". The lead's brief took over the status
changes, `roady task review` and the commit.

Assumptions, checked before the first edit:

- PhaseChanged the only way the home route leaves open: held.
  `_attempt` sets `_phase` only from the start and Try again, both
  drawn while `_phase` is null.
- Nothing pushed in start, NoAccount or Enrolled: held. No `Navigator`,
  `showDialog` or sheet in `connect_screen.dart`, `opening_screen.dart`
  or `start_screen.dart`, nor in what they import.
- The four sites the only pop-after-await guarded by `mounted` alone:
  held. Every other pop in `lib/` is in a tap handler, guarded on the
  route already (editor back, trash, gone close, popups, colour sheet),
  the account's `popUntil(isFirst)`, or the viewer's post-frame
  `maybePop`, which cannot pop the first route.
- F153 left `main.dart`, the four sites, `auth.md`, `editor.md` and
  `app.md` alone: held (`git diff --stat 9f22fa4a e5d8095f -- mobile`).
- The core raises PhaseChanged before the reply that caused it: held
  for the route; the in-app sign-out test raises it inside `SignOut`'s
  answer, as the bridge orders it, and lands on the connect screen
  with the snackbar.

A move that stays in open: none raises one. The core's `moved_to`
(session.rs) announces a phase only when it differs from the last, so
checklist step 2's fourth claim has no path to drive; the condition
`_phase is Phase_Open && phase is! Phase_Open` stays, untested.

Dead end: the route claims first failed for the account, the editor
and the kit question with the fix in place. `pump()` then
`pump(1s)` starts the exit animation's ticker on the second frame, so
the routes were still drawn. Four frames of 250 ms each take them off.
- 2026-10-09 lead, round 1: exit back at 552687e2, 1 finding (a kit dialog shown after the phase moved lands over the sign-in screen: main.dart:258-263 hands the route context to the kit offer, offer_recovery_kit.dart:80-88 guards with context.mounted alone), no signal; probes ran (two mutations, 5 + 5 tests red), 1925 passed. Lead: fix in the task with its own test. Executor resumed.

## Review round 2

Finding 1, a kit dialog over the connect screen: fixed in `32480e07`.

- Fix: `offerRecoveryKitOnce` takes a required `stillOpen`, read with
  `context.mounted` before each of its three dialogs. `PhaseRoute`
  passes `() => _phase is Phase_Open`. `_followed` sets `_phase` as
  the event lands, before the refused `RecoveryKit` reply. The
  reviewer's hint holds: a context from inside the open subtree would
  still be mounted then.
- The first shape put both checks in one closure. The analyzer
  flagged it (`use_build_context_synchronously`, 3 infos), so each
  check is written inline.
- Claim: `phase_route_test.dart` "the server dropping an open account
  as it answers the kit asked for, shows nothing over the sentence".
  Its `RecoveryKit` raises `PhaseChanged(NoAccount(signedOut))`, then
  answers `Refused(SignedOut)`.
  - Red before the fix: `Found 1 widget with type "AlertDialog"`.
  - Mutation: `stillOpen: () => true` in `main.dart`. Red, the same
    claim alone (+28 -1). It was run again on the final shape.
- Other dialogs and sheets shown after a reply, checked by reading,
  none changed:
  - The kit from settings or from the account screen
    (`show_recovery_kit.dart`): a refused mint says a snackbar and
    shows no dialog, and only a mint the core took shows the kit.
  - The list's trash question: a refused trash-window read says a
    snackbar and returns.
  - The editor's trash question: a refused window read says it was
    not moved and returns.
  - The devices screen's kit after a new key: shown only on success.
  - The editor's more sheet: shown after a re-read. On the drop the
    route's pop has already taken the editor, and the sheet is
    pushed only if the read did not lock it. This one was read, not
    tested.
  - The only route that hands its own long-lived context to a
    reply-driven dialog is the kit offer.
- Docs: `app.md` gives the dialog's side of the same window.
- `50-result.md` updated in place.

- 2026-10-09 lead, round 2: executor fixed the kit-dialog finding at 32480e07 (stillOpen check beside context.mounted; route test red without it); 1926 passed. Same reviewer re-checks at 32480e07.
