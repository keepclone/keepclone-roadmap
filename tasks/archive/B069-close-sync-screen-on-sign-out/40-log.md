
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
- 2026-10-09 lead, round 2: exit back at 32480e07; round-1 fix holds (probe passes, mutation red); 1 new finding: the editor's More sheet opens after a refused read with context.mounted alone (_readStamps note_editor_screen.dart:887-894, _openMoreSheet editor_bottom_bar.dart:226-232), lands over the sign-in screen and its Delete throws on an unmounted widget; 1926 passed. Executor resumed.

## Review round 3

The more-sheet finding is fixed in `4c500052`, along with four more
sites of the same shape.

- Fix: `_openMoreSheet` takes its `ModalRoute` before `readStamps`,
  and opens the sheet only while that route is current.
- Claim: `note_editor_screen_test` "the more sheet, its read refused
  as the editor is closed from outside, is not shown over the screen
  beneath".
  - Setup: the read is refused `SignedOut` and held, then the routes
    are popped to the first and the read is released one frame later.
  - It expects no exception, no `BottomSheet` and no "Labels".
  - Red before the guard: one `BottomSheet` found. I ran it again with
    the guard dropped: red, that claim alone.
- The second read covered every `showDialog` and
  `showModalBottomSheet` in `lib/`, and every helper that wraps one.
  These five opened a dialog or a sheet after an awaited reply, from a
  screen over the notes, with `mounted` as the only guard:

  | Site | What it opened | Status |
  | --- | --- | --- |
  | `editor_bottom_bar.dart` `_openMoreSheet` | the more sheet | fixed above |
  | `note_editor_screen.dart` `_trash` | "Delete note?" after the trash-window read | guarded |
  | `open_label_sheet.dart` `openLabelSheet` | the label sheet after the `LabelsCarried` read, from the editor | guarded |
  | `show_recovery_kit.dart` `showRecoveryKit` | the kit after the mint, from the account screen and settings | guarded |
  | `devices_screen.dart` `_keyForANewDevice` | the new-device kit after the mint | guarded |

  - Each guard has its own claim. In each, the reply is held, the
    routes are popped from outside, and the reply is released one frame
    later:
    - `note_editor_screen_test`: "the trash question …" and "the label
      sheet …".
    - `account_screen_test`: "a kit minted as the account is closed
      from outside …".
    - `devices_screen_test`: "one minted as the screen is closed from
      outside …".
  - Mutation: the four guards dropped at once. Red, exactly these four
    claims (+167 -4).
  - The two kit sites differ from the others. A kit minted for a screen
    the person already left is now not shown, as one dismissed is not,
    and the account's row goes on saying it is not saved. On the
    server's drop the mint is refused anyway, so this only shows after
    back.
- Read and left alone:
  - Dialogs opened straight from a tap, with no await before them:
    `confirmStep` on the account and devices screens, the passphrase
    removal, the devices rename, the viewer's "Delete this image?",
    the labels screen's two questions, the editor's Delete forever, the
    colour sheet, the checklist question and the add sheet.
  - The list's own sheets and questions (labels, trash, sort): they
    are opened from the first route, which stays current, and their
    reads are refused on the drop.
  - The kit offer: fixed in round 2.
- Docs: `auth.md` says the same check holds before a dialog or a sheet,
  and names the five sites.

- 2026-10-09 lead, round 3: executor guarded the More sheet and four more sites of the same shape (trash question, label sheet, showRecoveryKit on account and settings, the new-device key) at 4c500052, each with a claim red without its guard; 1931 passed. One behaviour change named for the reviewer: back during a kit mint no longer shows the minted kit afterwards (the row still says Not saved yet). Same reviewer re-checks at 4c500052.
- 2026-10-09 lead, round 3: exit accept at 4c500052, 0 findings; the kit-after-back change judged the obvious reading; 1931 passed. Lead rebased onto e0130df0 (clean): f2e254fa, 5f97af99, 6ccc1c7e; re-ran format, analyze, 1931 tests, cairn checks. Accept at 6ccc1c7e; the maintainer reads veto rows 1-3 (the widened Goal) at the accept.
