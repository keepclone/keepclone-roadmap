# Result

## Commit

```text
feat(sync): keep syncing while the app is open, and explain the copy

Nothing in mobile/ ever sent a pass after the one Command.Open runs,
so a phone left open sent and received nothing until it was
restarted. The core already answered when it wanted to be asked
again; no shell asked. One SyncClock now arms a single timer at the
earliest instant on Schedule and re-arms it after every action, and a
lifecycle observer tells the core where the app is, so what is owed
is sealed and sent on the way out.

The app also said nothing about sync at all. The app bar gains an
indicator drawn from the core's own two axes — health before
activity, colour from loudness alone — and it opens a screen saying
what is happening, what it costs in both directions, when the next
pass is, and which rows are set aside, with a retry only where the
core says one would work. Two banners sit over the list for the two
things worth interrupting it for.

A device away past the horizon keeps its edit as an ordinary note
ranked above every other, and until now nothing said so: the list
simply showed a duplicate. The notice it raises now has a banner that
explains it and a screen that shows the copy beside what the account
has, with Keep both and Delete the copy. Not now hides the banner and
tells the core nothing, because acknowledging destroys the only
record that the note is a copy.

No rule moved into Dart. The status, the schedule, the loudness and
the remedy are read, never derived, and there is no Timer.periodic
under lib/sync/.

Closes F115
```

## Summary

`mobile/lib/sync/` is new and is the whole of this change; `main.dart`
wraps the open phase in it, and the notes list fills the two slots
`F112` reserved. The reviewer's two questions are the clock
(`sync_clock.dart` and `test/sync/sync_clock_test.dart` — when a pass is
sent, and why it cannot spin) and the copy review
(`copy_review_screen.dart`, `test/sync/copy_notice_test.dart` — two
outcomes, both core commands, in that order).

All ten of the plan's open-to-veto defaults were taken as written. Two
things in the plan needed resolving and are in `40-log.md`: the
countdown had to tick without `Timer.periodic`, which it does as a
re-armed one-shot; and the two list ports draw nothing where sync is not
running, so the list stays a screen that can be pumped on its own.

## Changes

```yaml
new, mobile/lib/sync/:
  sync_running.dart        the one port `app` reaches: the timer, the
                           WidgetsBindingObserver, the presence, and the
                           InheritedNotifier that publishes it down
  sync_clock.dart          one Timer over Schedule's three instants, the
                           per-kind memory that stops an already-past
                           instant spinning, the one guard every pass
                           goes through — due, coming back to the front
                           or Sync now, one at a time and never beside
                           each other — and the AppLifecycleState
                           mapping
  sync_presence.dart       a ChangeNotifier holding the Status and the
                           unacknowledged notices; read on mount, the
                           stream a refresh signal, the local hide
                           behind *Not now*, and the clock's pass as the
                           port a surface asks one through. It notifies
                           nothing once it has been disposed
  sync_words.dart          every sentence about sync: the cells of
                           ADR-0032 §4, the two impact sentences, the
                           set-aside reasons, the refusal sentences and
                           a relative time. No widgets
  copy_words.dart          the notice's and the review's wording, kept
                           apart because a copy's cause is note content
  sync_screen.dart         ADR-0032 §6's page: the headline, what a full
                           account costs, both impacts, the countdown,
                           Sync now, and the set-aside section
  copy_review_screen.dart  opens and reads both notes, renders each as
                           read-only text, side by side above 600 px and
                           stacked below, closes both on the way out.
                           Only the core's NoSuchNote means gone: a note
                           that answers it leaves the copy alone, a copy
                           that answers it leaves the notice and the way
                           to stop it coming back, and a core that will
                           not answer says which of the two reads failed
                           and offers nothing
  widgets/sync_status_action.dart  the AppBar port: glyph, colour,
                           badge, tooltip, semantics, and the pulse
  widgets/sync_banners.dart        the sliver port, three banners deep
  widgets/systemic_hold_banner.dart   worded from systemicRemedy alone
  widgets/update_required_banner.dart a banner and not a gate
  widgets/copy_notice_banner.dart     Review and Not now
  widgets/set_aside_card.dart         the held and quarantined rows, the
                           retry where can_retry says one works, and the
                           refusal where the list could not be read
new, mobile/test/sync/:
  sync_clock_test.dart          17  the timer, the one guard, what a
                                    clock that stopped mid-action does,
                                    and the mapping
  sync_running_test.dart        14  mount, the stream, the lifecycle,
                                    the pass that waits for the one in
                                    flight, and the open phase going
                                    away under a read
  sync_words_test.dart          19  the cell table and the sentences
  sync_status_action_test.dart  11  the glyphs, the colours, the badge,
                                    the name and the route
  sync_screen_test.dart         14  the page, the set-aside section and
                                    a list the core would not give
  sync_banners_test.dart         8  which banner on which state
  copy_notice_test.dart         13  the banner and the review, including
                                    the two answers that are not "gone"
  fake_timers.dart                  a clock and a Timer a test moves
  status_fixture.dart               a Status, a held row, a quarantined
                                    row and a Note, with one cell moved
changed:
  mobile/lib/main.dart          `_open()` wraps the list in SyncRunning
  mobile/test/phase_route_test.dart
                                one test over the real route: the open
                                phase syncs with nothing tapped, which
                                is what holds that wrap in place
  mobile/lib/notes/list/notes_list_screen.dart
                                the two reserved SizedBox.shrink()s
                                become `const SyncStatusAction()` and
                                `const SyncBanners()`, and their two
                                placeholder comments go with them.
                                Nothing else in the file moved
  mobile/doc/slices/sync/{meta.yml,sync.md}   new slice
  mobile/doc/slices/app/meta.yml        an edge to sync via
                                sync_running.dart
  mobile/doc/slices/list/meta.yml       an edge to sync via the two
                                widget ports
  mobile/doc/slices/README.md           a row
  mobile/doc/architecture/sync.md       new, with four `trap:` blocks
  mobile/doc/architecture.md            the index gains a row, the shape
                                gains lib/sync/, and the open phase now
                                says sync runs over it
```

Nothing under `core/`, `frontend/`, `mobile/lib/core/`,
`mobile/test/support/`, `mobile/packages/` or `mobile/tool/` is touched,
and `mobile/pubspec.yaml` gains no entry.

## Tests

`cd mobile && fvm flutter test` — **704 passing**, from 607 at the branch
point: 97 new, and no core library present.

Every load-bearing claim was proved able to fail. Twenty-eight mutations,
each with its red output, are in `40-log.md`: the pass the timer sends
and the re-ask that follows it, the three lifecycle states and the two
that send nothing, the lifecycle command reaching the core at all, the
status being read on mount rather than waited for, *Not now* and
*Review*, the retry offered only where `can_retry` says so and the row
leaving the list when it works, the `Trash` before the acknowledgement,
and a refusal never reaching a screen as the core wrote it — and, from
the review round, the wrap in `main.dart` itself, the guard that keeps
two passes from overlapping, the two that stop a clock reporting or
re-arming after it stopped, the presence that must not notify once it
is disposed, and the three answers the copy review now tells apart; and,
from the delta review, *Sync now* going through the clock's guard rather
than past it, a waiter released when the clock stops under it, and the
unreadable sentence naming the read that failed.

### The done gate

```sh
cd mobile && fvm dart format .        # Formatted 118 files (0 changed)
cd mobile && fvm flutter analyze      # No issues found!
cd mobile && fvm flutter test         # All tests passed!  (704)
cairn adr check                       # no findings
cairn arch check | grep -c "mobile/"  # 0  (the 10 findings are the
                                      #     core registry's, unchanged
                                      #     from the baseline)

grep -rn "^import 'package:keepclone_core" mobile/lib | wc -l   # 1
grep -n "slot `F115` fills" …/notes_list_screen.dart            # nothing
grep -rn "Timer.periodic" mobile/lib/sync/                      # nothing
grep -rnE "\b(Health|Loudness|Severity|Remedy|Activity)\." mobile/lib \
  --include=*.dart | grep -v "^mobile/lib/sync/"                # nothing
grep -rn "syncPass()" mobile/lib/sync/                          # 3 matches
```

### By hand, by the maintainer, on a phone against a stack of this branch

None of these can be seen in a widget test. A held row and a horizon copy
are **not** on the list: neither can be produced on a device without
moving a clock ninety days, and both are proved by widget test.

| # | What must be shown | Result |
|---|---|---|
| 1 | With the app open and untouched, a pass runs and repeats — not once at launch and then never | |
| 2 | A second device's edit lands live in an open editor, with no tap (re-runs `F113`'s device check 4) | |
| 3 | Stop the stack: the indicator moves off healthy and the sync screen says why. Start it again: it clears with no restart | |
| 4 | Send the app to the background and bring it back: what was owed is sealed and sent, and the schedule resumes | |
| 5 | Open the sync screen with a pass due and watch the countdown run down and reset | |

## Documentation

`mobile/doc/architecture/sync.md` is new and is the whole of this scope:
the clock and the one guard every pass goes through, what the core
answers about sync and what it does not — including where the storage
bar `ADR-0032`'s 2026-09-14 revision asks for is not drawn, and that
`F123` is the task that would carry the figure — connectivity being fed nowhere, the copy with its two
outcomes and the two answers that are not either of them, a list the
core will not give, the lifecycle mapping and what Android may never
deliver, where each surface is hosted and which single test holds the
wrap in place, and how the slice is tested. Four `trap:` blocks bind the code
they are about, and `cairn context` was run against that code to confirm
each one is surfaced:

```yaml
Command.Start's replay is gone before an open-phase surface exists:
  sync_presence.dart, sync_running.dart
The schedule is three instants, not a period:  sync_clock.dart
Health is rendered before activity:            sync_words.dart,
                                               widgets/sync_status_action.dart
The systemic banner reads systemicRemedy alone:
                                               widgets/systemic_hold_banner.dart
```

`mobile/doc/slices/sync/` is the new slice, the index and the registry
README name it, and `app` and `list` carry their new edges with the
reason each port exists. `mobile/CLAUDE.md` was left alone: it lists no
screens.

`frontend/doc/` and `frontend/lib/` are untouched — the wording was read
from there and nothing was imported.

## Follow-up

- **No `doc/toolbox.md` rows for this slice's gate lines.** The four
  greps above (no `Timer.periodic`, the five axes inside the slice, the
  slot comments gone, a pass actually sent) are standing invariants of
  the sync slice and have no row. `F112` left the same gap for its own
  `.pinned` grep; the two are one small editing pass on that page.
- **`mobile/test/sync/fake_timers.dart` is a second shared fake**, which
  `mobile/CLAUDE.md` allows only for `test/support/fake_core_client.dart`.
  The reasoning is in `40-log.md`; whether that rule should name the
  clock seam too is the maintainer's call, and the file would move to
  `test/support/` if so.
- **The warn colour is `colorScheme.tertiary`.** Material 3 has no
  warning role and the seed is amber, so `primary` is already the colour
  a warning would want. The client this replaces had an explicit
  `StatusColors.warning` token. Whether this app grows one belongs with
  the task that gives `mobile/` a colours file of its own.
- **Nothing below `SyncRunning` can notice the wrap is missing.** Both
  list ports answer an absent presence by drawing nothing, so the whole
  of sync rests on one test of the composition root. That is written
  down in `sync_running.dart` and on the page; an assertion instead
  would make `test/notes/list/`'s thirteen tests stand up a sync world,
  which is another slice's tests.
- **The indicator's pulse has no test.** `ADR-0032` r4 asks for the
  activity to be gently animated and it is, but a repeating animation
  never lets `pumpAndSettle` return, so the tests pump fixed frames and
  assert the glyph rather than the fade. The trap is on the page; the
  claim is not covered.
- **`Status.isStuck` and `Status.hasUndeliveredWork` are read by nothing
  here.** `isStuck` is an input to a ladder the core already ran, and
  `hasUndeliveredWork` is the question a closing tab asks — which is
  `ADR-0037`'s web target, not this shell. Neither is a gap in this unit;
  both are worth a look when the sign-out dialog is built.
