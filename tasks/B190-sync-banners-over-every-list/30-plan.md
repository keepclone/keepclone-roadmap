# Plan: B190 — the sync banners over every view

## Open to veto

Defaults taken under a lead, the maintainer away. Each is one row.

| # | Question | Default taken | Why | Main alternative |
|---|---|---|---|---|
| V1 | Which arms carry the banners | **Every arm**: Notes, Archive, a label, the trash, with or without cards, the spinner while a view opens, the panel for unread settings and the panel for an unread view | The banners are about the account, not the view; the old client stood them above every body its notes screen drew. "Settings could not be read" is where a hold most needs saying | Only the empty views, not the spinner and the panels (shorter, but a hold over a failed read stays hidden) |
| V2 | The trash: all three banners or some | **All three**, with notes and without | Here the trash is a destination of the one screen; the old client's trash was a screen of its own, so its "none" was never a rule about destinations. Update and hold are what say sync stopped. The copy notice already shows outside Notes (the sync screen draws it), Review opens from anywhere, Not now hides it | Update and hold only, no copy notice in the trash (one exception to keep, per destination) |
| V3 | Sliver or a fixed strip above the body | **Sliver, first in a scroll view, in every arm.** An arm with nothing to scroll becomes a scroll view: the banners, then its content filling what is left | Over cards nothing changes (they scroll away, as today). A banner sits in the same place empty or not, so a first card arriving moves nothing above it | The old client's `Column`: banners fixed above the body. Rejected: changes how they behave over cards, and on a sideways phone a fixed copy notice eats a third of the height |
| V4 | Order in the trash | Read-refused banner, then the sync banners, then the window line, then the cards | The same order as the list: what is about these notes first, then sync, then the view's own content. The window line is the trash's content | Window line above the sync banners |
| V5 | Keep | Not checked on a device; the defaults follow the old client and this shell's trash | No Keep device in this preparation | Hold the task until someone looks at Keep |
| V6 | Frames | **Yes**: frames from a throwaway widget test into `artifacts-<sha>/`, light only, upright phone; no device step | A layout lands on its default with frames; the maintainer judges the look from a picture. Nothing here needs a device | No frames; the widget tests alone |
| V7 | A trap block | The new section on `notes-list.md` carries a `trap:` binding `notes_list_screen.dart` and `trash_view.dart` | Whoever adds an arm (B233's, say) writes it without the banners unless `cairn context` tells them | A heading and prose, no trap |

## Analysis

What the person sees today, and after:

| View or state | Today | After |
|---|---|---|
| Notes, empty | "No notes yet", no banner | the banners, then "No notes yet" |
| Archive, empty | "Nothing in Archive", no banner | the banners, then the sentence |
| A label, empty | "Nothing in Work", no banner | the banners, then the sentence |
| Notes, Archive, a label with notes | read-refused (if any), banners, cards | unchanged |
| Trash, with notes or empty | read-refused (if any), window line, cards or "Nothing in Trash"; never a banner | read-refused (if any), the banners, window line, cards or "Nothing in Trash" |
| A view opening | spinner, no banner | the banners, then the spinner |
| View unread, no notes held | the sentence and Try again, no banner | the banners, then the panel |
| Settings unread | "This device's settings could not be read." and Try again, no banner | the banners, then the panel |

Where it is decided today, at `a3fd0a86`:

```yaml
mobile/lib/notes/list/notes_list_screen.dart:
  _body() 937-981: six arms; only the last, _NotesScrollView, mounts
                   SyncBanners
  _NotesScrollView 1090-1178: slivers [read-refused?, SyncBanners,
                   sections...]; takes `banner` and `runCovered`
  _runCovered 343: the list's pause, required by SyncBanners
mobile/lib/notes/list/trash_view.dart:
  TrashView 28-82: its own CustomScrollView [read-refused?, window
                   line, masonry | SliverFillRemaining("Nothing in
                   Trash")]; takes `banner`
mobile/lib/sync/widgets/sync_banners.dart:
  a SliverToBoxAdapter; draws nothing without a SyncPresenceScope
mobile/lib/shared/trouble_panel.dart: a Center(Column(...)), shared
```

The read-refused banner only shows where notes are held: with none,
`_body` returns the panel first. So it reaches only the two arms with
cards, and the arms without cards carry the sync banners alone.

## Implementation Strategy

```text
CD  who builds what, after

 _NotesListScreenState
   _heading(trouble)  -> [read-refused?, SyncBanners(_runCovered)]
   _body()            -> each arm is handed the heading
        ├─ _NotesScrollView(heading:, ...)   heading, then sections
        ├─ TrashView(heading:, ...)          heading, window line, ...
        └─ _UnderTheBanners(heading:, child:)   the spinner, the empty
                                               sentence, either panel
 _UnderTheBanners: CustomScrollView[...heading,
                     SliverFillRemaining(hasScrollBody: false, child)]
```

1. **One place decides what stands at the top**: a method on the
   screen state that builds the heading slivers — the read-refused
   banner when a trouble is set, then `SyncBanners` with
   `_runCovered`. Every arm takes it; no arm builds a banner itself.
2. **The two scroll views take the heading** in place of their
   `banner` parameter and put it first. `TrashView` puts it above the
   window line. `TrashView` then names nothing of sync.
3. **The other four arms** go through one small private widget in
   `notes_list_screen.dart`: a `CustomScrollView` of the heading and a
   `SliverFillRemaining(hasScrollBody: false)` holding the arm's own
   widget, unchanged — the spinner, the empty sentence, the
   `TroublePanel`. This is the shape "Nothing in Trash" already has.
   These arms take no `ScrollController`: nothing reads a position
   there.
4. **Docs**: a section on `notes-list.md` (below), the "none" row of
   *A failed read leaves the notes on screen*, and one line in *The
   trash is the same view under another filter*.

Rejected on the way:

- **A `Column` above the body** (the old client's): see V3.
- **A box variant of `SyncBanners`** for the arms without a scroll
  view: a second mount to keep in step, in the sync slice, for no
  gain over a scroll view of one sliver.
- **Each arm mounting `SyncBanners` itself**: six places that must
  each remember `_runCovered` and the read-refused order; the next arm
  forgets.

## Files to Modify

```yaml
mobile/lib/notes/list/notes_list_screen.dart:
  the heading method, _body's arms, _NotesScrollView's parameter, the
  private widget for the arms without cards
mobile/lib/notes/list/trash_view.dart:
  TrashView takes the heading in place of `banner`; its doc comment
mobile/test/notes/list/notes_list_under_sync_test.dart:
  the new claims (its _Account already carries a status and notices);
  _Account grows what the claims need: no cards, a refused settings
  or view read, an open held back
mobile/test/notes/list/trash_view_test.dart, notes_list_screen_test.dart:
  only if an existing test breaks on the new tree shape; a test's
  claim is never weakened to pass
mobile/doc/architecture/notes-list.md:
  a section "The sync banners stand over every view", with a `trap:`
  block (doc/architecture/traps/schema.yml); the failed-read table's
  "none" row; a line in the trash section
```

Unchanged: `mobile/lib/sync/**`, `mobile/doc/architecture/sync.md` and
`mobile/doc/slices/**` — "the first sliver of its scroll view" stays
true of every arm. If the executor finds a sentence there made false,
it fixes it and says so in the log.

## What the tests must prove

Widget tests over the list with a fake core and a `SyncPresence`, in
`notes_list_under_sync_test.dart`. Each a claim; the executor picks the
mechanism and the mutation that shows it can fail.

```yaml
- each of the three banners shows over an empty Notes, an empty
  Archive and an empty label view, above that view's empty sentence
- each shows in the trash, empty and with notes, above the window line
- each shows above the spinner while a view's open is held back
- each shows above the panel when the view could not be read and no
  notes are held, and above the panel when the settings could not be
  read
- a banner's push from an empty view pauses the list: nothing is read
  while the route covers it, and the view drains once on return
- with notes, the read-refused banner still stands above the sync
  banners (and in the trash above them and the window line)
- an empty view on a sideways phone at the largest text scale, under
  the copy notice and a panel, lays out without overflow and its Try
  again can be reached
```

"Each of the three" may be one test per banner looped over the arms;
the update-required and hold banners never show together, so each case
carries one status.

## Frames for the maintainer

```yaml
how:   a throwaway widget test, the list over a fake core with sync
       presence, phone 400x900 upright, light (nothing changes colour)
frames:
  - empty Notes under update required
  - empty Archive under a systemic hold
  - empty Trash under a copy notice
  - the trash with notes under a hold (read-refused off)
  - the settings panel under a hold
  - Notes with notes under a hold (as today, for comparison)
out:   artifacts-<sha>/   # in the task directory; sha: the commit the
                          # frames are drawn from, short
files: one png per frame and the scratch test beside them, all
       prefixed B190-
fonts: Roboto and MaterialIcons from the pinned Flutter's
       material_fonts, as B058's scratch test did
never: a golden file, a font, or the scratch test under mobile/
```

`artifacts-*/` goes in the task's `.gitignore`. A veto from a frame
becomes a follow-up task, not a reopening. No device step.

## Task Checklist

1. Check the assumptions below against the tree.
2. The heading method and the private widget; hand the heading to
   every arm in `_body()`.
3. `_NotesScrollView` and `TrashView` take the heading in place of
   `banner`.
4. The tests above, each seen failing against a mutation first.
5. The docs.
6. The frames; their path in `40-log.md`.
7. The done gate.

## Boundaries

```yaml
no core, message or binding change:
  nothing under core/, mobile/packages/keepclone_core/ or
  mobile/lib/core/ - the status and the notices are read as they are
mobile/lib/sync/**:
  untouched. Which banner shows, and when, is each banner's; the host
  decides only where. SyncBanners stays a sliver
the banners over cards:
  same place, same order, still scrolling away with the notes; the
  read-refused banner stays above them
OpenNotesView and the view's lifecycle:
  no change to when a view opens, reads, pauses or drains; _runCovered
  is handed, not changed
TroublePanel (mobile/lib/shared/):
  unchanged; it is the settings screen's too
the arms' own content:
  the empty sentences, the panel's words and Try again, the spinner -
  same text, same action; only what stands above them changes
end and side padding of the scroll views:
  not here; that is B220, which will meet one more scroll view
the trash's cards, actions and window line:
  unchanged beyond the heading above them
selection, drag, the drawer, back:
  untouched
```

## Definition of done

Product checks, from `doc/toolbox.md`:

```bash
cd mobile && fvm dart format .
cd mobile && fvm flutter analyze
cd mobile && fvm flutter test
cairn arch check
```

Assumptions about the tree, at `a3fd0a86`:

- `SyncBanners(` is constructed in one place under `lib/`,
  `_NotesScrollView`; the tests that host it build their own scroll
  view, and the sync screen draws `CopyNoticeBanner` directly.
- `TrashView` is constructed only by `notes_list_screen.dart`; no test
  builds it on its own.
- `_scroll` is used only as the controller of the two scroll views.
- `_body()` has exactly the six arms in the Analysis table.
- `notes_list_under_sync_test.dart`'s `_Account` pumps the list under a
  `SyncPresenceScope` with a status and notices it chooses.

## Risks

- **An existing test finds by tree shape** — a `Center` ancestor, a
  `CustomScrollView` count, a position against the screen's top. It
  shows as a failing test on the new tree; fix the finder, never the
  claim.
- **A centred panel moves when a banner comes or goes**: the empty
  sentence and Try again sit in the middle of what is left, so they
  shift by half a banner's height. The banners change rarely and Try
  again is not dangerous under a mistap; the frames show it.
- **Two scroll views in turn on one route**: the empty arm's scroll
  view replaces the list's as the first card arrives, so its scroll
  position starts at the top. With one card there is nothing above to
  lose. Shows as a test or a frame where the list does not start at
  the top.
- **A hold banner over the settings panel** says a sync problem while
  the panel says the settings could not be read — two sentences that
  may be one cause (B186). Both are true; neither is changed here.
