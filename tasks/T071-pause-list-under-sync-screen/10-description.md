# Pause the list's view under the sync screen and any route pushed over it

# Abstract

The two sync surfaces the notes list hosts push their routes themselves,
without the list's pause: the indicator and the systemic-hold banner
push the sync screen, the copy notice pushes the copy review. The list
therefore answers every `ViewChanged` under them with a `ViewCount` and
a `ViewWindow` and redraws a list nobody can see — per keystroke once
an editor is opened from the sync screen (`F135`). Correct, only slower.

# Context

Read at `4f4693cf`.

```yaml
pushes that escape the pause:
  mobile/lib/sync/widgets/sync_status_action.dart:65-68
    _open: Navigator.push(SyncScreen)
  mobile/lib/sync/widgets/systemic_hold_banner.dart:49-53
    "See what is held": Navigator.push(SyncScreen)
  mobile/lib/sync/widgets/copy_notice_banner.dart:48-53
    "Review": Navigator.push(CopyReviewScreen)
pushed over the sync screen (covered once the sync screen is):
  mobile/lib/sync/widgets/row_card.dart:65-73
    OpenNoteButton: Navigator.push(NoteEditorScreen)
the list's pause, which every other route goes through:
  mobile/lib/notes/list/notes_list_screen.dart:265-297
    _pushAndDrainOnReturn -> _covered -> OpenNotesView.pausedDuring,
    and LabelsChanged held back while a route covers the list
  mobile/lib/notes/list/notes_list_screen.dart:728-739
    account and settings: callbacks run under _covered
  mobile/lib/notes/list/open_notes_view.dart:247-264
    pausedDuring: counted pause, resume in a finally, drain on the last
where the list hosts the sync surfaces:
  mobile/lib/notes/list/notes_list_screen.dart:987   const SyncStatusAction()
  mobile/lib/notes/list/trash_view.dart:111          const SyncStatusAction()
  mobile/lib/notes/list/notes_list_screen.dart:1068  const SyncBanners()
```

The list's own doc says why it pauses: "every keystroke in the editor
reprojects this view, and nobody can see the list while a full-screen
route is over it", and that "every push and the account route" go
through `pausedDuring` (`mobile/doc/architecture/notes-list.md`, "The
list pauses while another route is on top"). The three sync pushes make
that false; `mobile/doc/architecture/sync.md` records it for the editor
opened from the sync screen ("The notes list underneath is not paused
while it is open").

**What the pause saves is the shell's.** The core reprojects every open
view on every command and pass whether or not the shell is paused
(`core/doc/architecture/application-api.md`, "What a reprojection
costs"); the pause saves the list's reads and redraws. Making a paused
view cost the core less is not this task (`T095` is the core's side of
reprojection cost).

The old client (`frontend/`) kept its list stream alive under every
route and so was current on return; the person saw a fresh list on
coming back, which the drain on return keeps.

# Goal

The list's view is paused, and a `LabelsChanged` held back, while any
route a sync surface it hosts pushes — or anything pushed over that —
is on top; both drain once on return, as they do for every other route
the list pushes.

# Acceptance Criteria

- With the sync screen on top — opened from the indicator in Notes, the
  archive, a label's view or the trash, or from the systemic-hold
  banner — a `ViewChanged` for the list's view sends the core nothing;
  on leaving the sync screen the list draws what arrived, once.
- The same with an editor opened from the sync screen on top: nothing
  is asked while the editor or the sync screen covers the list.
- The same with the copy review opened from the copy notice on top.
- A `LabelsChanged` heard under any of those is read once the list is
  uncovered, as under the editor.
- `mobile/doc/architecture/notes-list.md`, `mobile/doc/architecture/sync.md`
  and the `list` and `sync` slice pages say the sync surfaces run their
  routes under the list's pause; nothing says the list is unpaused
  under the sync screen.
- `cairn arch check` passes; the mobile gates in `CLAUDE.md` are clean.

# Evidence

- `sync_status_action.dart:66`, `systemic_hold_banner.dart:49`,
  `copy_notice_banner.dart:48` push with no pause.
- `F135`'s `30-plan.md`, Risks: "The list is not paused under the sync
  screen, so an editor opened from it reprojects the list's view per
  keystroke".
- `mobile/doc/architecture/sync.md`: "The notes list underneath is not
  paused while it is open".
