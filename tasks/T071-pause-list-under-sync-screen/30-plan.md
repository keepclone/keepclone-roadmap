# T071 — plan

Prepared 2026-09-27 against `main` at `4f4693cf`, without the maintainer.
Nothing is held: the one fork (the port's shape) has a default the code
already uses twice, and it and the other defaults are in "Open to veto".

## Analysis

```yaml
the pause, as it stands:
  OpenNotesView.pausedDuring (open_notes_view.dart:247-264):
    pause(); await elsewhere(); resume() in a finally; answers false if
    elsewhere threw. Pauses are counted; the last resume drains the
    unioned pending range once (ViewCount, then ViewWindow).
  _NotesListScreenState._covered (notes_list_screen.dart:280-297):
    counts the covering route, runs pausedDuring, and on the last
    uncover reads the labels if a LabelsChanged was owed.
  _pushAndDrainOnReturn (265-278): _covered around Navigator.push, and
    'That screen could not be opened. Try again.' when it answers false.
  _theAccount / _theSettings (728-739): _covered around a callback the
    composition root supplies.

the pushes that escape it — all in the sync slice, all from a surface
the list hosts:
  SyncStatusAction._open           -> SyncScreen        (list bar, trash bar)
  SystemicHoldBanner "See what is held" -> SyncScreen   (first sliver)
  CopyNoticeBanner "Review"        -> CopyReviewScreen  (first sliver)
  UpdateRequiredBanner             pushes nothing

pushed over the sync screen:
  OpenNoteButton (row_card.dart:65-73) -> NoteEditorScreen.
  Navigator.push's future completes when *its* route pops, and the sync
  screen cannot pop while the editor is above it, so a pause around the
  sync screen's push covers the editor with no change to row_card.dart.

how the list reaches sync today (mobile/doc/slices/list/meta.yml):
  via sync_status_action.dart, sync_banners.dart, sync_running.dart,
  sync_presence.dart; both surfaces `const`, "hosts is all it does".
  The edge runs list -> sync only; sync names nothing of the list.

what a paused view costs the core: the same as an unpaused one. The
core reprojects every open view per command and pass; the shell's pause
saves ViewCount + ViewWindow per ViewChanged and the list's rebuild.
No message and no bindings change is needed or wanted.
```

## Implementation Strategy

**The host hands its surfaces the way it runs a route over itself**, and
each sync surface runs its push through it. The sync slice declares the
type in its own words; the list passes a function it already has the
shape of. This is the shape the code uses twice already: the label
sheet's `RunOverNotes` ("the host supplies it, because a run is the
host's to shape: the notes list pauses its view around it") and the
account and settings callbacks run under `_covered`.

```text
CD — the port, after
 list slice                               sync slice
┌──────────────────────────────┐          ┌──────────────────────────────┐
│ _NotesListScreenState        │          │ typedef RunCovered =          │
│   _covered(elsewhere) ─┐     │          │   Future<void> Function(      │
│   _runCovered(route) ◀─┘     │ passes   │     Future<void> Function()   │
│     says the sentence on     │─────────▶│       route)                  │
│     false                    │ tear-off │ SyncStatusAction(runCovered)  │
│ _ListAppBar, TrashAppBar,    │          │ SyncBanners(runCovered)       │
│ _NotesScrollView carry it    │          │   SystemicHoldBanner(…)       │
└──────────────────────────────┘          │   CopyNoticeBanner(…)         │
          edge list ─▶ sync only          └──────────────────────────────┘

SD — the indicator tapped, an editor opened from the sync screen
 person   SyncStatusAction   list._runCovered   OpenNotesView   Navigator
   │ tap        │                  │                  │             │
   │──────────▶│ runCovered(push) │                  │             │
   │            │────────────────▶│ _covering++      │             │
   │            │                  │ pausedDuring ──▶│ pause()     │
   │            │                  │                  │  push(Sync)│──▶ SyncScreen
   │ Open note, type ...  ViewChanged × n ──────────▶│ union, ask nothing
   │ back (editor), back (sync) ─────────────────────────────────▶│ pop
   │            │                  │                  │ resume():   │
   │            │                  │                  │ ViewCount,  │
   │            │                  │                  │ ViewWindow  │ once
   │            │                  │ _covering--; labels read if owed
```

Shapes rejected:

- **A scope the list publishes and the sync surfaces look up** (an
  `InheritedWidget` holding the list's run). Keeps both surfaces
  `const`, but a host that forgets to publish it gets no pause and no
  error — the silent default that produced this task.
- **The list observes its own route (`RouteAware`, `didPushNext` /
  `didPopNext`)** and pauses under any page route whoever pushed it.
  Catches every future push too, but it needs a `RouteObserver` in
  `MaterialApp` (the composition root), a constructor argument to reach
  it, and it replaces the documented "one call does pause and resume"
  mechanism the list's pushes and its tests are built on — a rewrite of
  a working mechanism to close three call sites.
- **The sync slice pauses the list itself.** It would need the list's
  view, an edge `sync -> list` against the one running `list -> sync`.
- **Pausing in the core (a `PauseView` or closing the view under a
  route).** A message change, with `F144` holding the slot; and what it
  would save is the core's reprojection, which is `T095`'s territory.

## Open to veto

Defaults taken without the maintainer; none changes an ADR.

| # | Default taken | Alternative | Why the default |
|---|---|---|---|
| 1 | The host hands each sync surface a run for its push (`RunCovered`, a sync-owned typedef) | an `InheritedWidget` scope; `RouteAware` on the list | the pattern `RunOverNotes` and the account/settings callbacks already use; no new edge direction, no rewrite of the pause |
| 2 | The run is a **required** parameter | optional, defaulting to "just push" | an optional one is the silent escape this task closes; the cost is that both surfaces stop being `const` |
| 3 | The two banner pushes (systemic hold → sync screen, copy notice → copy review) are in scope | the indicator alone, banners filed apart | same port, same defect, same parameter; the hold banner pushes the very sync screen the title names |
| 4 | The sync routes go through `_covered`, so `LabelsChanged` is also held back under them | `_view.pausedDuring` alone | "a route on top is a route on top, whichever slice owns it" (`_theAccount`'s doc); one wrapper, not two |
| 5 | A throw from the push says the list's "That screen could not be opened. Try again." | say nothing, as the sync surfaces do today | every other covered push says it; the run is the list's, so the sentence is |
| 6 | The typedef lives in its own file, `mobile/lib/sync/widgets/run_covered.dart`, added to the list's `via` | declare it in `sync_status_action.dart` | both surfaces need it; neither should import the other for a type |
| 7 | No core change: a paused view still costs the core its reprojection | a `PauseView` / close-under-route | a message change (`F144` holds the slot) whose gain is `T095`'s question |
| 8 | A device step on an emulator is part of the gate | widget tests only | the drain with the real core is one minute by hand and is what a person sees |

## Held for the maintainer

Nothing.

## Files to Modify

```yaml
new:
  mobile/lib/sync/widgets/run_covered.dart:
    the typedef and its contract: runs [route] — a push over the host,
    answering when that route is left — the way the host runs a route
    over itself; the notes list pauses its view around it. It says
    nothing back: a failure is the host's to say.
change:
  mobile/lib/sync/widgets/sync_status_action.dart:
    a required `runCovered`; _open pushes through it. Class doc: the
    host runs the push.
  mobile/lib/sync/widgets/sync_banners.dart:
    a required `runCovered`, handed to the two banners that push.
  mobile/lib/sync/widgets/systemic_hold_banner.dart:
    a required `runCovered`; "See what is held" pushes through it.
  mobile/lib/sync/widgets/copy_notice_banner.dart:
    a required `runCovered`; "Review" pushes through it.
  mobile/lib/notes/list/notes_list_screen.dart:
    _runCovered (the _covered run, and the list's "could not be opened"
    sentence on false); _pushAndDrainOnReturn delegates to it; handed to
    _ListAppBar, TrashAppBar (via _trashBar) and _NotesScrollView.
  mobile/lib/notes/list/trash_view.dart:
    TrashAppBar takes and passes `runCovered`.
tests:
  mobile/test/notes/list/: the list's behaviour under each sync route
    (the claims under "Task Checklist").
  mobile/test/sync/sync_status_action_test.dart,
  mobile/test/sync/sync_banners_test.dart,
  mobile/test/sync/copy_notice_test.dart,
  mobile/test/sync/sync_running_test.dart:
    construct with a run that just runs the route; plus the surfaces'
    own claim that their push goes through the run they were handed.
  mobile/test/notes/editor/note_purged_elsewhere_test.dart:
    the one `const SyncBanners()` it mounts gets a run; nothing else.
docs:
  mobile/doc/architecture/notes-list.md:
    "The list pauses while another route is on top" and the LabelsChanged
    paragraph name the sync surfaces' routes as covered too.
  mobile/doc/architecture/sync.md:
    "Where each surface is, and who hosts it": the two surfaces are no
    longer `const` and take the list's run; remove "The notes list
    underneath is not paused while it is open".
  mobile/doc/slices/list/list.md, meta.yml (sync edge `why`, and
    run_covered.dart added to its `via`):
    the list hosts the surfaces and hands them its pause.
  mobile/doc/slices/sync/sync.md:
    the "Both are `const` … carries nothing of sync" sentence.
```

## Task Checklist

1. Baseline: run the done gate's commands before the first edit and
   keep their output.
2. Add `run_covered.dart`; thread a required `runCovered` through
   `SyncStatusAction`, `SyncBanners`, `SystemicHoldBanner`,
   `CopyNoticeBanner`; each push goes through it.
3. In the list: `_runCovered`, `_pushAndDrainOnReturn` delegating to
   it, and the run handed to both bars and the scroll view.
4. Update the sync and editor tests' constructions.
5. Prove, with widget tests over the list and its fake core:
   - under the sync screen opened from the indicator, a `ViewChanged`
     sends nothing; leaving it draws what arrived, once;
   - the same from the trash's indicator (a second host of the action);
   - the same from the systemic-hold banner;
   - the same under the copy review from the copy notice;
   - an editor opened from the sync screen: nothing is sent while it is
     up, nothing when it is left for the sync screen, and one drain
     when the sync screen is left;
   - a `LabelsChanged` heard under the sync screen is read once on
     return.
   And in the sync slice's own tests: each surface's push runs inside
   the run it was handed (the run sees the route open, and is still
   running until it is left).
6. Docs, as listed.
7. The device step (done gate).

## Boundaries

- **No change to `OpenNotesView`** — `pause`, `resume`, `pausedDuring`,
  `_drain` stay as they are. The pause mechanism is right; three pushes
  do not use it.
- **No change to `row_card.dart`'s `OpenNoteButton` or to
  `sync_screen.dart`.** The editor over the sync screen is covered by
  the pause around the sync screen's push; a second pause there would
  be a pause the sync slice cannot name the owner of. `B069` and
  `B134` also edit around the sync screen: rebase, never absorb.
- **No `RouteObserver`, no `navigatorObservers`, no change under
  `mobile/lib/*.dart` (the `app` slice).**
- **No edge `sync -> list`.** The sync slice names nothing of the
  list; the list's edge to sync gains only `run_covered.dart`.
- **No core, message or bindings change.** What a paused view costs the
  core is not this task (`T095`); `F144` holds the bindings slot.
- **`_covered`'s counting and the `LabelsChanged` deferral stay as
  they are**; the sync routes join them, they do not change them.
- **The drag's and the batch's pauses are untouched** — the list is in
  sight under those.
- **The sync surfaces decide nothing about the list.** They run the
  route they were handed a way to run; no status, no sentence of the
  list's moves into them.
- Findings outside this (see the preparation report) are not folded
  in.

## Definition of done

```sh
cd mobile && fvm dart format .           # no changes
cd mobile && fvm flutter analyze         # no issues
cd mobile && fvm flutter test            # all green
cairn arch check                         # clean
grep -L "runCovered" mobile/lib/sync/widgets/sync_status_action.dart mobile/lib/sync/widgets/sync_banners.dart mobile/lib/sync/widgets/systemic_hold_banner.dart mobile/lib/sync/widgets/copy_notice_banner.dart
                                         # returns nothing
grep -rln "runCovered" mobile/lib/notes/list/  # notes_list_screen.dart, trash_view.dart
grep -rn "not paused while it is open" mobile/doc/   # returns nothing
```

Device step (by hand, an emulator is enough; needs the core's library
in `jniLibs/` — the `cargo ndk` row of `doc/toolbox.md` — then the
debug APK installed; no backend needed):

- offline, put a picture on a note so the sync screen lists it as not
  uploaded; open the sync screen from the indicator, `Open note`, type
  a line, back, back: the note's card shows the line the moment the
  list is visible, and nothing flickers on the way.
- `adb logcat -d -s flutter:*` shows no exception from the list over
  the run.

## Risks

- **A required parameter on a `const` surface changes every host.**
  Four test files and one editor test construct the surfaces; a missed
  one is a compile error, which the gate catches.
- **A route that pushes and then replaces itself** (`pushReplacement`
  from the sync screen) would complete the outer push early and drain
  under the replacement. Nothing does that today; the claim "nothing is
  sent while the editor from the sync screen is up" is what would show
  it.
- **The copy review's `afterwards` speaks on the page beneath after its
  pop** — that snackbar and the drain now land in the same frame
  window; the review's own tests showing the sentence on the list is
  what would show a regression.
- **`_covering` now counts sync routes too**, so a `LabelsChanged`
  raised by a pass while the sync screen is open is read on return,
  not at once. That is the editor's behaviour already and invisible
  under a full-screen route; the claim in step 5 holds it.
