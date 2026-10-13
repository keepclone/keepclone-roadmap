# Show the sync banners when a view is empty, not only over its notes

# Abstract

The sync banners (app update required, sync on hold, a copy to review)
appear only above a list of notes, so an empty Notes, archive or label
view shows none, nor do the loading and error states, and the trash
never does. A new device whose app is too old to sync lands on "No notes
yet", which is false, with nothing saying it needs an update. The old
client showed its banners above every view, empty or not.

# Context

Found in `T071`'s preparation, 2026-09-27. Re-read at `a3fd0a86`:

```yaml
mobile/lib/notes/list/notes_list_screen.dart, _body() (937-981):
  settings unread    -> TroublePanel, no banners
  view unread, no cards -> TroublePanel, no banners
  view not open yet  -> Center(spinner), no banners
  the trash          -> TrashView, no banners
  no cards           -> Center(Text(emptySentence)), no banners
  otherwise          -> _NotesScrollView: CustomScrollView whose first
                        slivers are the read-refused banner (if any)
                        and SyncBanners - the only mount (1136-1137)
mobile/lib/sync/widgets/sync_banners.dart:
  one sliver of UpdateRequiredBanner, SystemicHoldBanner,
  CopyNoticeBanner; each draws nothing when it has nothing to say
mobile/lib/notes/list/trash_view.dart:
  its own CustomScrollView: read-refused banner, the window line, then
  the cards or "Nothing in Trash" (a SliverFillRemaining)
old client (frontend/, frozen):
  notes_list_screen.dart 318-334: body is Column(the banners,
  Expanded(_NotesBody)) - the banners stand above every body the
  notes screen shows, empty or not
  trash_screen.dart: a screen of its own, hosting none of them
```

**The person's story.** A second device installs a build too old for
the server. It enrols, its first pass is refused with update required,
and it has pulled nothing, so the list is empty. It shows "No notes
yet", which is false, and nothing says the app needs updating. The
same holds for a systemic hold that stops every note coming down, and
for an archive or label view that happens to be empty while a banner
has something to say. ADR-0029 names "a standing banner in the notes
list" as what tells the person the build is too old.

`T071` is done: the banners take the list's `_runCovered`, so a route
a banner pushes pauses the list. Every new mount hands the same run.

Decided (defaults taken under a lead, open to veto in `30-plan.md`):

- **Every view, every state.** The banners stand at the top of the
  body in every arm: Notes, Archive, a label, the trash, with or
  without cards, while the view opens, and over both trouble panels.
  The banners are about the account, not the view, and the old
  client's rule was "above every view the notes screen shows".
- **The trash gets all three.** Here the trash is a destination of the
  same screen, not a screen of its own as in the old client. Update
  required and a hold are what tell the person sync has stopped. The
  copy notice already shows outside Notes (the sync screen draws it),
  and its review opens from anywhere.
- **Still a sliver, first in a scroll view.** Over cards nothing
  changes: the banners scroll away with the notes. An arm with nothing
  to scroll becomes a scroll view of the banners and the arm's own
  content filling what is left, as the trash's "Nothing in Trash"
  already is. A banner then sits in the same place whether the view
  holds cards or not.
- **Keep was not checked on a device.** The defaults follow the old
  client and this shell's own trash, not Keep.

# Goal

A banner the sync status calls for is shown whatever the open view
holds, so an empty list never hides why sync is stopped.

# Acceptance Criteria

- In Notes, Archive and a label view with no notes, each of the three
  banners shows when the status or a notice calls for it, above the
  view's empty sentence.
- The trash shows each of the three banners, with notes and without,
  above its window line.
- While a view is opening, and when the settings or the view could not
  be read and no notes are held, each banner shows above the spinner or
  the sentence and Try again.
- A route a banner pushes from an empty view pauses the list, as it
  does over notes.
- A view with notes shows the banners exactly as today, and a failed
  read's banner still stands above them.
- `mobile/doc/architecture/notes-list.md` says the banners stand over
  every view and state, the trash included, and why.

# Evidence

- `T071`'s `30-plan.md` (the `runCovered` diagram, mount of
  `SyncBanners`), 2026-09-27
- `mobile/lib/notes/list/notes_list_screen.dart` `_body()` and
  `_NotesScrollView`, `mobile/lib/notes/list/trash_view.dart`,
  `mobile/lib/sync/widgets/sync_banners.dart` at `a3fd0a86`
- `frontend/lib/notes/presentation/notes_list/notes_list_screen.dart:
  318-334`, `frontend/lib/notes/presentation/trash/trash_screen.dart`
- `doc/adr/0029-api-version-negotiation.md` (the standing banner)
