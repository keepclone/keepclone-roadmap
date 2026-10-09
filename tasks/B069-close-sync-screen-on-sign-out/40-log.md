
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
