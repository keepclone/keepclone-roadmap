# Plan — B069

Planned against `9f22fa4a` (main `378ec21f` and two ADR doc commits).
Line numbers are at that commit.

**Rebase first.** `F153` is in flight on the sync screen (branch
`feat/F153-sync-screen-says-what-is-missing`, tip `d050130c`). Start
from the hash `F153` lands on `main`, not from `9f22fa4a`; if it has
not landed, stop and say so in `40-log.md`. `F153` adds fields to the
core's `Status`, which this task's tests build through
`test/sync/status_fixture.dart`.

## Open to veto

Defaults taken under a lead, without the maintainer.

| # | Default taken | Rejected | Why |
| --- | --- | --- | --- |
| 1 | The phase route pops every route over the open phase when it leaves open (option c) | (a) the next-pass line stops itself; (b) the sync screen closes itself | Only (c) leaves no stale screen. (a) stops the traffic and leaves the screen; (b) leaves the editor and the account screens over the connect screen. `B133`'s accepted record hands the editor case to this task |
| 2 | Title, Goal and criteria widened from the sync screen to every screen and dialog over the notes | Keep the sync-only scope, file the rest | One rule covers all of them; the editor case is already this task's |
| 3 | The four screens that close themselves after a reply pop only their own route, as the editor and the colour sheet do | Leave them; or guard the home route against a pop | (c) makes their pop-past reachable on the server's drop, and what it would pop is the connect screen: an empty app. A guard on the home route would hide the pop-past, not stop it |
| 4 | The pop happens on any move out of open, whatever the new phase and cause | Only on `NoAccount(signedOut)` | Every move out of open ends what the routes show; no route is pushed in any other phase |
| 5 | `_NextPass` in `sync_screen.dart` is not changed | Also stop it on a refused read | It is disposed with its route; a second stop is a second rule for one fact, in `F153`'s file |
| 6 | The account screen's own `popUntil(isFirst)` after `SignOut` stays | Remove it as now redundant | It is harmless after the phase's pop and keeps the in-app path independent of event order |
| 7 | The new route tests go in `test/phase_route_test.dart`, through the real route | `test/sync/sync_screen_test.dart` | The rule is the route's, and it keeps clear of `F153`'s test file |

## Analysis

```yaml
the_swap (main.dart):
  210-214 _followed: PhaseChanged -> setState(_phase); build (253-270)
    draws ConnectScreen for NoAccount. MaterialApp's one navigator
    keeps every route pushed over the home route; nothing pops them
  278-288 _open: SyncRunning wraps the list only. Its dispose stops
    the clock and the presence (sync_running.dart:73-80)
what_is_pushed_over_open (all on MaterialApp's navigator):
  sync screen: sync_status_action.dart:73-83, systemic_hold_banner.dart
    66-74; copy review: copy_notice_banner.dart:71-80, row_card.dart:65
  editor: notes_list_screen.dart:280, note_pictures.dart:85 (viewer)
  account, settings: main.dart:218-233; devices, passphrase:
    account_screen.dart:225-230
  dialogs and sheets: the kit offer (main.dart:242-248), every
    showDialog / showModalBottomSheet; none is pushed in another phase
the_poller (sync_screen.dart):
  219-250 _NextPassState: Schedule every second, one-shot re-armed,
    cancelled in dispose only. Mounted only once a Status was read
    (88-89, 162): with no Status the screen is a spinner and asks no
    Schedule
the_core (session.rs:501-514):
  the server's drop closes every editor, cancels the passes, answers
  parked commands NoAccount, moves to NoAccount(signedOut). The core
  raises PhaseChanged before the reply that caused it lands
  (mobile/doc/architecture/auth.md, "What a screen must re-check after
  every await")
pop_after_await (the hazard (c) makes reachable):
  a popped route stays mounted through its exit animation, and is no
  longer current from the pop on (note_colour_sheet.dart:67-71,
  note_editor_screen.dart:249-254, editor.md:615-623). Unguarded:
    recovery_kit_dialog.dart:117-141 _saveIt — pops after
      MarkRecoveryKitSaved whatever it answered, no check at all
    passphrase_screen.dart:170-197 _changing — `mounted` only
    copy_review_screen.dart:311-346 _finish, _leaveDealtWith —
      `mounted` only
    note_editor_screen.dart:1029-1050 _confirmDeleteForever —
      `mounted` only
  After (c) the route beneath each is the home route
already_safe:
  account_screen.dart:215 popUntil(isFirst) — a no-op after (c)
  note_editor_screen.dart _leave (249-254), trash (950-953), gone
    close (302-307): route.isCurrent / isActive
  note_colour_sheet.dart _choose: isCurrent
  attachment_viewer.dart:108 maybePop — the first route does not pop
  ChangeNotifier.removeListener after dispose returns at once, so a
    route disposed after SyncRunning's presence is safe
```

## Implementation Strategy

1. **The route pops on the way out of open.** In `_PhaseRouteState`,
   when a `PhaseChanged` moves the phase from open to anything else,
   pop every route above the first, as the account screen's sign-out
   does. The home route then draws the new phase's screen, and the
   popped routes animate out over it.
2. **A self-closing screen closes only itself.** At the four sites,
   take the route before the await and pop only if it is still the
   current one — the editor's and the colour sheet's existing shape.
   Where a sentence is said after the pop, it is still said.
3. **Docs** follow (Files to Modify).

Rejected shapes:

- **A nested navigator for the open phase**, so its routes die with
  the subtree. It moves every push, leaves `showDialog`'s root-navigator
  default on the outer one, needs its own back handling, and rewrites
  what `sync.md` and `pictures.md` say about pushed routes.
- **Keying `MaterialApp` or its navigator on the phase.** It throws
  away the root `ScaffoldMessenger`, so the in-app sign-out's snackbar
  is lost, and disposes routes with no exit animation.
- **Popping in `build`.** Navigation during build; the event handler
  is where the move is known.

## Files to Modify

```yaml
mobile/lib/main.dart:
  _followed (or a helper beside it): the pop on leaving open; the class
  doc of PhaseRoute or _open says why (routes sit above the phase)
mobile/lib/auth/recovery_kit_dialog.dart: _saveIt pops only its route
mobile/lib/auth/passphrase_screen.dart: _changing pops only its route
mobile/lib/sync/copy_review_screen.dart: _finish, _leaveDealtWith pop
  only their route; their doc comments stay true
mobile/lib/notes/editor/note_editor_screen.dart:
  _confirmDeleteForever pops only its route
mobile/test/phase_route_test.dart: the route's claims (Checklist step 2)
the tests beside each site, one claim each (Checklist step 4), where
  the site is already driven at 9f22fa4a:
  test/auth/account_screen_test.dart (the kit dialog's Saved),
  test/auth/passphrase_screen_test.dart,
  test/sync/copy_notice_test.dart (the copy review),
  test/notes/editor/note_editor_screen_test.dart (Delete forever)
mobile/doc/slices/app/app.md:
  under "Routing is on the phase", that leaving open pops every route
  over it, and why; a trap block binding main.dart if the executor
  judges it one (schema: doc/architecture/traps/schema.yml)
mobile/doc/architecture/auth.md:
  "What a screen must re-check after every await": `mounted` is not
  enough before a pop — the route must still be current
mobile/doc/architecture/editor.md:
  1055-1058 no longer hands the editor over the connect screen to
  B069; the row "a sign-out's pop while the Trash is out" (~1199)
  covers the phase's pop on the server's drop too
mobile/doc/architecture/sync.md:
  the paragraph "A pushed route is **not** under `SyncRunning`" (~324)
  says such a route ends with the phase through the route's pop
  (shared with F153: a paragraph F153 does not touch)
```

## Task Checklist

1. Rebase onto `F153`'s landing hash; check the assumptions below.
2. Write the route's claims in `test/phase_route_test.dart`, failing
   first where they can:
   - the sync screen, opened from the indicator over an open account,
     is gone after `PhaseChanged(NoAccount(signedOut))`, and the
     connect screen's signed-out sentence is on screen;
   - after that move, several seconds of clock send no `Schedule`;
   - a page that is not sync's (the account screen is the cheapest to
     reach) and the kit question dialog are gone after the move too;
   - a move that stays in open pops nothing (only if the executor finds
     a path that raises one; otherwise a log line saying there is none).
3. The pop in `main.dart`.
4. Each self-closing site: a claim that its reply, landing after its
   route was popped from outside, leaves the screen beneath on screen;
   then the guard.
5. Run the whole mobile suite: the account screen's sign-out tests, the
   editor's back, trash, gone and lock tests, and the copy review's
   tests pass unchanged.
6. Docs (Files to Modify); grep the docs for any other sentence saying
   a route outlives the phase, or handing the drop to `B069`.
7. Gate (Definition of done).

## Boundaries

- **Do not touch `mobile/lib/sync/sync_screen.dart`,
  `sync_status_action.dart` or `test/sync/sync_screen_test.dart`.**
  The fix does not need them, and they are `F153`'s.
- **`SyncRunning` and `SyncPresence` stay as they are.** They already
  stop with the phase; the defect is only in what sits above it.
- **The editor's lock (`_followTheLock`, `B133`) and its sentences do
  not change.** The pop takes the editor away; the lock still holds for
  any other cause.
- **No change to `account_screen.dart`'s sign-out**, its confirmation
  or its snackbar (row 6).
- **No router, no nested navigator, no new dependency** (ADR-0009, and
  row 1's rejected shapes).
- **Only the four named pop-after-await sites change.** If the executor
  finds another, it is guarded in the same way with its own claim and
  named in the result; a pop that is not after an await is left alone.
- No core change: the core already raises the move; the mobile tests
  run on the fake core and need no library.

## Definition of done

Product checks the paths imply (`doc/toolbox.md`):

```bash
cd mobile && fvm dart format .
cd mobile && fvm flutter analyze
cd mobile && fvm flutter test
cairn arch check
```

Assumptions about the tree, to check after the rebase and before the
first edit:

- `PhaseChanged` is the only way the home route leaves the open phase
  while it is drawn; `_attempt`'s phase is set only at start, before any
  route is pushed.
- No screen is pushed in the start, `NoAccount` or `Enrolled` phases
  (`connect_screen.dart`, `opening_screen.dart` push nothing).
- The four sites under Analysis are the only pops that follow an await
  with `mounted` as their only guard, or none.
- `F153` does not change `main.dart`, `test/phase_route_test.dart`,
  the four sites, `auth.md`, `editor.md` or `app.md`; it does change
  `mobile/doc/architecture/sync.md` and `test/sync/status_fixture.dart`.
- The core raises `PhaseChanged` before the reply that caused it lands
  (`auth.md`), so on the in-app sign-out the route's pop comes first
  and the account screen's own `popUntil` finds only the first route.

## Risks

- **A test that never mounts the countdown passes either way.** With
  no `Status` answered, the sync screen is a spinner and sends no
  `Schedule`; the no-`Schedule` claim must fail without the fix.
- **The countdown and any spinner never settle** (`sync.md`, "Testing":
  `pumpAndSettle` does not return over a countdown).
- **A sentence said by a closing screen can land over the connect
  screen** — the editor's "no longer signed in", the sync screen's
  refused Sync now — when its reply lands during the exit animation.
  The connect screen says the same fact; if one reads wrong there, it
  goes under "Noticed", not into this task.
- **A dialog popped from outside answers null to its opener.** Each
  opener here treats null as dismissed; one that does not would act on
  a closed account. The suite and the kit offer's own test show it.
