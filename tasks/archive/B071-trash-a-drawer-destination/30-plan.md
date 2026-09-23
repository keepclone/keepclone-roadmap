# B071 — plan

## Analysis (main 72033c8)
- `notes_list_screen.dart:449-457` `onTrash` pushes `TrashScreen` under
  `_pushAndDrainOnReturn`; `_show` (`:709`) swaps destinations with
  `OpenNotesView.showAnother`. `PopScope(canPop: !selecting)` (`:725`):
  back from Archive or a label leaves the app, as the old client's did.
- `trash_screen.dart` is a whole route: its own `OpenNotesView`, window
  read, `_busy` guard, restore / delete forever / `_emptyTrash`, the
  read-only editor push, `_TrashMasonry` (the packed action-row trap).
- `notes_drawer.dart:157-161` Trash is a `_ScreenTile` (never marked).
- F119 (review) gates its drag to `NotesDestination.notes` and moves
  `_MasonrySection` to `masonry_section.dart`: no drag under Trash.
  F121 (review) adds `onSettings` beside `onTrash`; keep its lines.

## Strategy — open to veto

| Fork | Default | Alternative |
| --- | --- | --- |
| Where the trash lives | `NotesDestination.trash` on the list's one screen and one `OpenNotesView` (F118 V9) | Keep `TrashScreen` whole as a nested Scaffold body: two bars, two views, the snackbar split |
| Its state and commands | out of the widget into a `TrashActions` object the list holds while Trash shows; the bar's `Empty trash` and the body both read it; F120's logic moves unchanged | A GlobalKey from the bar into a body state |
| The bar under Trash | menu button, `Trash`, overflow `Empty trash` (only with cards, not busy), sync indicator; no sort, no column toggle (F120's bar) | The list's bar with Empty trash added |
| Plus / selection | none: no FAB, a long press selects nothing (F120, the old client) | Keep's trash selection (Restore / Delete forever over many): a task of its own |
| Back from Trash | as from Archive: leaves the app (the old client; one rule for every destination) | Keep, as Gmail does, returns to Notes on back from any other destination: `canPop` also needs `_showing == notes`; covers Archive and labels too |

## SC — the drawer B072, B073 and this task leave (F121's Settings in)

```text
+--------------------------------+
| keepclone                      |
|#[bulb]  Notes #################|  marked while showing
|--------------------------------|
|  Labels                   Edit |  B072: heading; Edit -> LabelsScreen.edit
|  [tag]  Work                   |  destination; trashed or gone while
|  [tag]  Home                   |    showing -> the list goes to Notes (B073)
|  [+]    Create new label       |  pushes LabelsScreen.create
|--------------------------------|
|  [box]  Archive                |  destination
|  [bin]  Trash                  |  destination (B071), marked while showing
|  [gear] Settings               |  F121: pushes settings
|  [?]    Help & feedback        |  not built yet
|  [user] Account                |
+--------------------------------+
```

## Checklist and files

1. `NotesDestination.trash` (`ViewFilter.trash()`, `Trash`, `isTrash`).
2. `trash_screen.dart` becomes `trash_view.dart` (the body: window line,
   `_TrashMasonry`, the empty state) and `trash_actions.dart` (window
   read, busy, restore, delete forever, Empty trash — sending and
   guarding; the questions stay in widgets). No `Scaffold`, no view of
   its own: it is given the list's.
3. `notes_list_screen.dart`: under Trash the bar, the body, no FAB, no
   selection, a tap pushes the editor `readOnly: true` through
   `_pushAndDrainOnReturn`; `TrashActions` made on entering Trash and
   disposed on leaving; `onTrash` and the push go.
4. Drawer: Trash a `_DestinationTile`; `onTrash` goes; class comment.
5. Tests re-hosted (below), then docs: `notes-list.md` ("One screen,
   several destinations", "What is reserved", the trash section and
   its trap's `binds`), `slices/list/list.md` file table.

## Load-bearing tests (each seen red first; the mutation to repeat)

- list: Trash shows in place, under the menu button, title `Trash`,
  view re-opened under `ViewFilter.trash()` — restore the push.
- drawer: Trash marked while showing — Trash back to `_ScreenTile`.
- list: Trash then Notes re-opens the notes with the plus back; no plus
  and no selection under Trash — drop the `isTrash` gate on the FAB.
- list: a destination chosen during an Empty trash run leaves that view
  open and unpaused — drop the run's `finally` resume.
- every `trash_screen_test.dart` claim (33) keeps a named test in
  `trash_view_test.dart`, driven through the drawer; the packed-cell
  trap test unchanged in what it measures.

## Boundaries

- `mobile/lib/notes/list/**`, its tests, the docs named; nothing in the
  editor (`readOnly` exists), labels, settings, core, `frontend/`.
- F120's trash behaviour does not change: the window line, one masonry
  with no Pinned header, `TrashCardActions.height` packing, the one-tap
  guard, `NoteNotInTrash` silence in Empty trash.
- `_readLabels` / `_renamed` untouched (B073's).

## Definition of done

```sh
cd mobile && fvm dart format .      # no changes
cd mobile && fvm flutter analyze    # no issues
cd mobile && fvm flutter test       # all green
grep -rn "onTrash\|TrashScreen" mobile/lib mobile/test   # nothing
grep -c "NotesDestination.trash" mobile/lib/notes/list/widgets/notes_drawer.dart   # 1
```

## Risks

- Lands last (after B072, B073, F119): its hunks sit where F119 rewrote
  `_body`. A pause left standing by Empty trash across a destination
  switch freezes the next view; the test above is what shows it.
