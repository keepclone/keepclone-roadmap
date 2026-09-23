# Pause the list's view under the sync screen and any route pushed over it

# Abstract

`SyncStatusAction` pushes the sync screen without the list's
`pausedDuring`, so the list keeps reprojecting under it; with `F135`
an editor opened from there reprojects it per keystroke. Correct, slower.

# Context

```yaml
mobile/lib/sync/widgets/sync_status_action.dart:65-68
  _open: Navigator.push(SyncScreen) -- no pause
mobile/lib/notes/list/notes_list_screen.dart:193-205, 534-545
  editor, labels, account, settings: all under _view.pausedDuring
mobile/lib/notes/list/open_notes_view.dart:228-245
  pausedDuring: counted pause, resume in finally, drain on the last
mobile/lib/notes/list/notes_list_screen.dart:720
mobile/lib/notes/list/trash_view.dart:111
  both host const SyncStatusAction()
```

The list's own doc says why it pauses: "every keystroke in the editor
reprojects this view, and nobody can see the list while a full-screen
route is over it" (notes_list_screen.dart:195-196). The sync screen is
the one full-screen route that escapes it. `F135`'s plan records it as
a risk outside its boundaries.

Open: the port — the list hands `SyncStatusAction` a wrapper for its
push, or the sync slice asks for a pause — against `mobile/doc/slices/`.

# Goal

The list's view is paused while the sync screen, or anything pushed
over it, is on top, and drains once on return.

# Acceptance Criteria

- With the sync screen open, edits and passes reproject no list view;
  on return the list draws what arrived, once.
- Same under an editor opened from the sync screen.
- `cairn arch check` passes; the mobile gates in `CLAUDE.md` are clean.

# Evidence

- `sync_status_action.dart:66`; `F135`'s `30-plan.md`, Risks (126-128)
