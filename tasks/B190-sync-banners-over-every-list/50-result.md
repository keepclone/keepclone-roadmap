# Result — B190

## Commit

Committed under the lead's permission, as the brief said (it took over
the commit and the status changes; no `roady task` command was run
here). Tip `42590a20` on `fix/B190-sync-banners-over-every-list`, one
commit over `2c0296f1`:

```text
fix(notes): show the sync banners over an empty view too

The banners stood only above a list of notes. An empty Notes, archive
or label view, a view still opening, both trouble panels and the trash
showed none, so a device too old to sync sat on "No notes yet" with
nothing saying why. One method now builds the heading every arm of the
list stands under, the trash included; over notes nothing moves.

Closes B190
```

## Summary

`_NotesListScreenState._heading(trouble)` builds the slivers that stand
first in the body: the read-refused banner when a trouble is set, then
`SyncBanners(runCovered: _runCovered)`. Every arm of `_body()` is handed
it. `_NotesScrollView` and `TrashView` put it first in their scroll
view, in place of their old `banner` parameter (the trash: above the
window line). The arms without notes — the spinner, the empty sentence,
both `TroublePanel`s — go through `_UnderTheHeading`, a
`CustomScrollView` of the heading and a
`SliverFillRemaining(hasScrollBody: false)` holding the arm's widget
unchanged. Nothing under `lib/sync/`, `lib/core/`, `core/` or
`TroublePanel` changed. All seven defaults (V1–V7) taken as the plan
wrote them.

Where to look: `notes_list_screen.dart` `_body`, `_heading`,
`_UnderTheHeading`; `trash_view.dart` `TrashView.heading`.

## Acceptance Criteria

Tests are in `mobile/test/notes/list/notes_list_under_sync_test.dart`
(30 new, one group per banner looped over the arms). Base check: the
new test file run against `2c0296f1`'s `notes_list_screen.dart` and
`trash_view.dart` fails 27 of the 30 new tests; the three that pass on
the base are the "as today" claims and the sideways layout guard.

| Criterion | Evidence | Fails without the change |
|---|---|---|
| Notes, Archive, a label view, empty: each banner above the empty sentence | `<banner> stands over every view and state: an empty Notes / an empty Archive / an empty label view` × 3 banners | yes, 9 fail on the base |
| The trash, with and without notes: each banner above the window line | `… the trash without notes / the trash with notes, above the window line` × 3 | yes, 6 fail on the base; 6 fail under mutation M3 |
| Opening, settings unread, view unread with no notes: each banner above the spinner or the panel | `… a view opening, above the spinner` (OpenView held by `WithholdingCore`), `… a view that could not be read …`, `… settings that could not be read …` × 3 | yes, 9 fail on the base |
| A banner's route from an empty view pauses the list | `a banner's route from an empty view pauses the list` — the hold's sync screen and the copy notice's review: no view read while covered, two on return, the new cards drawn | yes, both fail on the base and under M4 |
| With notes, banners as today; a failed read's banner above them | `over notes`: the banners above the first card; read-refused above the hold banner, in the list and in the trash (and above the window line); the existing T071 tests unchanged and green | order: M2 fails both; the trash one also fails on the base |
| Sideways phone, largest text, copy notice over a panel: lays out, Try again reached | `an empty view on a sideways phone …` at 800×360, text scale 2: no exception, `ensureVisible` + tap sends a second `Settings` | M1 fails it ("A RenderFlex overflowed by 58 pixels") |
| `notes-list.md` says the banners stand over every view and state, the trash included, and why | new section *The sync banners stand over every view and every state* with a `trap:` binding both files; `cairn context mobile/lib/notes/list/trash_view.dart` now lists it | the section and trap are new in the diff |

Mutations, each run then reverted with `git checkout HEAD -- <file>`:

```yaml
M1: SliverFillRemaining(hasScrollBody: false) -> SliverFillRemaining()
    in _UnderTheHeading -> the sideways test fails, overflow by 58 px
M2: _heading puts SyncBanners before the read-refused banner
    -> both "a failed read's banner stands above" tests fail
M3: TrashView puts the heading under the window line
    -> 6 trash tests here + trash_view_test's read-refused test fail
M4: _heading hands SyncBanners (route) => route() instead of
    _runCovered -> the 2 new pause tests and the 2 T071 banner pause
    tests fail
```

## Changes

```yaml
mobile/lib/notes/list/notes_list_screen.dart:
  _body hands every arm the heading; _troublePanel and _trashView split
  out of it; _heading builds the heading; _NotesScrollView takes
  `heading` in place of `runCovered` and `banner`; _UnderTheHeading is
  the scroll view for the arms without notes
mobile/lib/notes/list/trash_view.dart:
  TrashView takes the required `heading` in place of `banner`, first
  in its scroll view, above the window line
mobile/test/notes/list/notes_list_under_sync_test.dart:
  the 30 new claims; _Account gains labels, a refused Settings,
  OpenView or ViewCount, OpenViews held back, a settings-read count
  and a phone size
mobile/doc/architecture/notes-list.md:
  the new section with its trap; the failed-read table's "none" row;
  the read-refused paragraph's trash sentence; the trash section's
  window-line row
```

## Tests

```yaml
fvm dart format .:      0 changed
fvm flutter analyze:    No issues found
fvm flutter test:       2363 passed, 0 failed
cairn arch check:       no findings
device:                 none (plan: no device step)
```

## Frames

Light, upright phone (1080×2400 at 2.625, top inset 63), drawn from
`42590a20`, in
`{keepclone}/roadmap/tasks/B190-sync-banners-over-every-list/artifacts-42590a20`:

- `.../artifacts-42590a20/B190-1-empty-notes-update-required.png`
- `.../artifacts-42590a20/B190-2-empty-archive-hold.png`
- `.../artifacts-42590a20/B190-3-empty-trash-copy-notice.png`
- `.../artifacts-42590a20/B190-4-trash-with-notes-hold.png`
- `.../artifacts-42590a20/B190-5-settings-panel-hold.png`
- `.../artifacts-42590a20/B190-6-notes-with-notes-hold.png`
- the scratch test: `.../artifacts-42590a20/B190-frames_test.dart`

`artifacts-*/` is kept out of the store by the task's new `.gitignore`.

## Documentation

Updated: `mobile/doc/architecture/notes-list.md` as above. Left alone,
still true: `mobile/doc/architecture/sync.md` ("first sliver
SyncBanners") and `mobile/doc/slices/**` ("the banners as the first
sliver of its scroll view").

## Follow-up

None filed. The new scroll view pads by nothing at its end, as the
list's and the trash's do; that is B220's.

Noticed: in the frames the plus button has a thick dark ring, which
looks like Flutter's keyboard-focus highlight in a widget test, not the
app.
