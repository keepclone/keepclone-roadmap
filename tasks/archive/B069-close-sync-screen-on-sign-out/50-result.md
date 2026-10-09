# Result — B069

## Commit

Committed under the lead's brief on branch
`fix/B069-close-sync-screen-on-sign-out`, cut from `e5d8095f`, rebased by the lead onto `e0130df0` (B166
landed; no conflict; the lead re-ran format, analyze, 1931 tests and
both cairn checks at the rebased tip).

- The tip is `6ccc1c7e` (before the rebase `4c500052`).
- `f2e254fa` (before the rebase `552687e2`) carries the main change and the `Closes B069` footer.
- Two later commits name B069 in their body without a footer keyword:
  - `5f97af99` (was `32480e07`), "fix(auth): show no kit dialog once the account has
    closed".
  - `6ccc1c7e` (was `4c500052`), "fix(editor): open no sheet or dialog over a screen
    already closed".

The message of `f2e254fa`:

```text
fix(sync): close every screen over the notes when the account closes

The route swapped the widget MaterialApp.home draws and nothing else.
Every screen, dialog and sheet the open phase pushed sat on the one
navigator above it, so a server sign-out left the sync screen asking
for the schedule every second, an editor open over a closed account,
and the account screen or the kit question over the connect screen.

Leaving the open phase now pops every route over the first one. The
popped routes stay mounted through their exit animation, and the
core answers commands in flight NoAccount inside it, so the four
screens that close themselves after a reply now pop only while their
own route is current: the kit's Saved, a passphrase change, the copy
review's choices and the editor's Delete forever.

Closes B069
```

## Summary

- `main.dart`: a `PhaseChanged` that moves the phase from open to
  anything else pops every route above the first, then draws the new
  phase. This is option (c), veto row 1.
- The four self-closing sites take their `ModalRoute` before the
  await and pop only while it is current, the shape the editor's back
  and trash and the colour sheet already had (veto row 3).
- The kit offer runs on the route's own context, which outlives the
  phase. It now also reads the route's phase before each of its
  dialogs, so a `RecoveryKit` refused by the server's sign-out pushes
  nothing over the connect screen.
- Five screens over the notes open a sheet or a dialog after an awaited
  reply. Each now opens it only while the route that asked is still
  current:
  - the editor's more sheet;
  - its trash question;
  - the label sheet;
  - the kit from the account screen or settings;
  - the kit for a new device.
- Docs:
  - `doc/slices/app/app.md`: the rule and why, as a trap block on
    `main.dart`, and the dialog side of the same window.
  - `doc/architecture/auth.md`: "`mounted` is not enough before a
    pop".
  - `editor.md` and `sync.md` no longer say a route outlives the phase.
- Where to look first:
  - `_followed` and `_closeWhatIsOverTheNotes` in `main.dart`.
  - The `stillOpen` handed to `offerRecoveryKitOnce`.
  - The copy review's `_popThisRouteOnly`, the one site whose shape
    changed.

## Acceptance Criteria

Every new claim was run against the code without its fix and went red.
Each guard claim was written and run before its guard existed. Two
mutations were run:

- Mutation 1: the call to `_closeWhatIsOverTheNotes` commented out.
- Mutation 2: `stillOpen: () => true` in `main.dart`.
- Mutation 3: the four new route checks before a dialog or a sheet
  dropped at once (see the table below).

- **Sync screen gone, connect screen with the sentence.**
  `phase_route_test.dart` "the server dropping an open account closes
  the sync screen and lands on the sentence". It opens the sync screen
  from the indicator over the real `PhaseRoute`, checks "Next sync
  in…" is drawn, so the countdown is mounted, then raises
  `PhaseChanged(NoAccount(signedOut))`. Green with the fix. Under
  mutation 1 it is red: the AppBar "Sync" is still found.
- **No `Schedule` afterwards.** "… leaves nothing asking for the
  schedule": five seconds of clock after the drop send no `Schedule`.
  Under mutation 1 it is red: `Expected: <3> Actual: <8>`.
- **Every other screen or dialog gone.** "… closes the account
  screen", "… closes an open note" (a new note opened from the list's
  `+`) and "… closes the recovery kit question". All are green with the
  fix and all are red under mutation 1.
- **Nothing is pushed after the move.** "… as it answers the kit asked
  for, shows nothing over the sentence". "Show the kit" is tapped, and
  the server's sign-out is what answers `RecoveryKit`: the phase moves,
  then the mint is refused `SignedOut`. Afterwards no `AlertDialog` is
  found and the sentence is.
  - Red before the fix: one `AlertDialog` found.
  - Under mutation 2: red, this claim alone.
- **Nothing is opened over the screen beneath either.** Every sheet or
  dialog opened after an awaited reply from a screen over the notes
  had only `mounted` checked. The editor's more sheet was the
  reviewer's case: its read refused `SignedOut`, the sheet came up
  over the sign-in screen, and its Delete threw. In each claim the
  reply is held, the routes are popped to the first from outside, and
  the reply is released one frame later:

  | Site | Claim (test file) | Red when |
  | --- | --- | --- |
  | `editor_bottom_bar.dart` `_openMoreSheet` | "the more sheet, its read refused as the editor is closed from outside, is not shown over the screen beneath" (`note_editor_screen_test`); it also expects no exception and no "Labels" | before the guard: one `BottomSheet` found; again with the guard dropped |
  | `note_editor_screen.dart` `_trash` | "the trash question, its window read as the editor is closed from outside, …" (`note_editor_screen_test`) | mutation 3 |
  | `open_label_sheet.dart` | "the label sheet, its read landing as the editor is closed from outside, …" (`note_editor_screen_test`) | mutation 3 |
  | `show_recovery_kit.dart` | "a kit minted as the account is closed from outside is not shown over the screen beneath" (`account_screen_test`) | mutation 3 |
  | `devices_screen.dart` `_keyForANewDevice` | "one minted as the screen is closed from outside is not shown over the screen beneath" (`devices_screen_test`) | mutation 3 |

  Mutation 3 dropped those four guards at once. It turned exactly
  their four claims red (+167 -4). `40-log.md` lists the sites read and
  left alone.
- **The four sites pop only their own route.** In each test the route
  is popped from outside by `popUntil(isFirst)`, the way the phase
  pops it. The held reply lands one frame later, during the exit
  animation. Each test was red before its guard and green after:
  - `account_screen_test.dart` "a save that lands after its dialog was
    closed from outside leaves the screen beneath". Red before: `Found
    0 widgets with text "the notes"`.
  - `passphrase_screen_test.dart` "a change that lands after the screen
    was closed from outside leaves the screen beneath". Red before:
    `Found 0 widgets with text "the account"`.
  - `copy_notice_test.dart` "Keep the copy landing as the review is
    closed from outside leaves the page beneath" (`_finish`) and "a
    notice found dealt with as the review is closed from outside leaves
    the page beneath" (`_leaveDealtWith`). Both were red before:
    `Found 0 widgets with type "Scaffold"`. Both still say their
    sentence on the page beneath.
  - `note_editor_screen_test.dart` "a Delete forever landing as the
    editor is closed from outside leaves the screen beneath". Red
    before: `Found 0 widgets with text "write a note"`. It also counts
    exactly one pop.
- **In-app sign-out still lands with its snackbar.** "signing out from
  the account screen lands on the connect screen, and says so". It
  goes through the real route: the drawer, Account, Sign out, then
  `SignOut` raising `PhaseChanged` before it answers. Green. It is a
  regression check: it passes with or without the pop, so it shows that
  the pop does not cost the snackbar. The existing account-screen
  sign-out tests also pass unchanged.
- **Docs.** `app.md`: "Leaving the open phase pops every route pushed
  over it", with a trap block. `cairn context mobile/lib/main.dart`
  now lists it. `auth.md`: "Before a pop, `mounted` is not enough."
  `grep -rn B069` over the repository, `frontend/` aside, finds
  nothing; on the base it found `editor.md:1058`.
- **Gates.** See Tests.

## Changes

```yaml
mobile/lib/main.dart: the pop on leaving open, _closeWhatIsOverTheNotes;
  _open's doc says what is pushed over the list ends through it; the
  kit offer is handed stillOpen, a check of _phase
mobile/lib/auth/offer_recovery_kit.dart: a required stillOpen, read
  with context.mounted before each of its three dialogs
mobile/lib/auth/recovery_kit_dialog.dart: _saveIt pops only its route
mobile/lib/auth/passphrase_screen.dart: _changing pops only its route
mobile/lib/sync/copy_review_screen.dart: _finish and _leaveDealtWith
  pop through _popThisRouteOnly, taken before the await
mobile/lib/notes/editor/note_editor_screen.dart: _confirmDeleteForever
  takes navigator and route before the question, pops only its route;
  _trash asks its question only while its route is current
mobile/lib/notes/editor/widgets/editor_bottom_bar.dart: _openMoreSheet
  opens only while its route is current
mobile/lib/notes/labels/open_label_sheet.dart: opens the sheet only
  while the caller's route is current
mobile/lib/auth/show_recovery_kit.dart: shows the kit only while the
  caller's route is current
mobile/lib/auth/devices_screen.dart: _keyForANewDevice, the same
mobile/test/auth/devices_screen_test.dart: _pump(overAPage:, mintAfter:),
  _MintAfter, one claim
mobile/test/phase_route_test.dart: seven route claims; _openAccount now
  answers what the sync screen, the account, a new note, SignOut and
  RecoveryKit ask
mobile/test/auth/offer_recovery_kit_test.dart: its host passes stillOpen
mobile/test/auth/account_screen_test.dart: _pump(overAPage:, mintAfter:),
  _MintAfter, two claims
mobile/test/auth/passphrase_screen_test.dart: _pump(overAPage:), one claim
mobile/test/sync/copy_notice_test.dart: two claims and the shared step
mobile/test/notes/editor/note_editor_screen_test.dart: _Gate also holds
  DeleteForever, TrashWindow and LabelsCarried; four claims and
  _closeFromOutsideAndRelease
mobile/doc/slices/app/app.md: the trap section, with the kit offer
mobile/doc/architecture/auth.md: mounted is not enough before a pop,
  nor before a dialog or a sheet
mobile/doc/architecture/editor.md: the account-gone sentence; the
  sign-out row; a row for the server's drop while the Trash is out
mobile/doc/architecture/sync.md: a pushed route ends with the phase
```

## Tests

- `cd mobile && fvm dart format .`: changes nothing.
- `cd mobile && fvm flutter analyze`: no issues found.
- `cd mobile && fvm flutter test`: all 1931 tests passed. This
  includes the account screen's sign-out tests, the editor's back,
  trash, gone and lock tests, the copy review's tests and the kit
  offer's tests, none of them changed in what they claim.
- `cairn arch check`: no findings. `cairn adr check`: no findings.
- No device was used. No core build was needed: the tests run on the
  fake core.

## Documentation

- Updated: `app.md`, `auth.md`, `editor.md` and `sync.md`, as listed
  above.
- Left alone: `pictures.md`, "A pushed route is not under
  `SyncRunning`". Its claim is about the presence, and it still holds.
- No ADR was touched.

## Follow-up

- None filed.
- Every dialog and sheet opened after an awaited reply now checks the
  route that asked. `40-log.md`, "Review round 3", lists each site,
  including those read and left alone because no await comes before
  them.
- Changed for the person: a kit minted for a screen they have already
  left by back is no longer shown, as a dismissed one is not. The
  account's row goes on saying "Not saved yet". On the server's drop
  the mint is refused anyway.
- Noticed: back during the kit dialog's save had the same pop-past.
  The dialog has no `PopScope`, and `_leaving` stops only a second tap.
  The same guard closes it.
- Noticed: a passphrase change that lands while its route animates out
  still says "Passphrase set." over the screen beneath. That is true:
  the change landed.
- Not covered by a test: the condition that a move which stays in
  `open` pops nothing. The core never raises such a move
  (`40-log.md`).
