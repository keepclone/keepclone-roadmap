# Show the sync banners when a view is empty, not only over its notes

# Abstract

The sync banners (app update required, sync on hold, a copy to review)
appear only above a list of notes, so an empty Notes, archive or label
view shows none, nor do the loading and error states, and the trash
never does. A new device whose app is too old to sync lands on "No notes
yet", which is false, with nothing saying it needs an update. The old
client showed its banners above every view, empty or not.

# Context

Found in `T071`'s preparation, 2026-09-27 (its `30-plan.md`, the
diagram of who carries `runCovered`: `_ListAppBar`, `TrashAppBar`,
`_NotesScrollView`, and `SyncBanners` mounted once, in the last).

```yaml
read at 4f4693cf:
mobile/lib/notes/list/notes_list_screen.dart:
  871-874  trouble -> _Trouble, no banners
  875-877  not open -> a spinner, no banners
  878-888  the trash -> TrashView, no banners
  889-891  no cards -> Center(Text(emptySentence)), no banners
  892-900  otherwise _NotesScrollView
  1066-1068 _NotesScrollView: CustomScrollView, first sliver
           `const SyncBanners()` - the only place the list mounts them
mobile/lib/sync/widgets/sync_banners.dart:
  a SliverToBoxAdapter of UpdateRequiredBanner, SystemicHoldBanner,
  CopyNoticeBanner; "a sliver, because the slot it fills is the first
  one of the list's own scroll view - so a banner scrolls away with
  the notes"
mobile/lib/notes/list/notes_destination.dart:57-58
  emptySentence: "No notes yet" | "Nothing in <title>"
old client (reference, frontend/ frozen):
  frontend/lib/notes/presentation/notes_list/notes_list_screen.dart:
    318-334 body: Column(UpdateRequiredBanner, KeysMissingBanner,
    SystemicHoldBanner, RecoveryKitBanner, Expanded(_NotesBody)) - the
    banners stand above the body in every view the screen shows, empty
    or not
  frontend/lib/notes/presentation/trash/trash_screen.dart: a screen of
    its own, hosting none of them
```

**The person's story.** A second device installs a build too old for
the server. It enrols, its first pass is refused with update required,
and it has pulled nothing, so the list is empty. It shows "No notes
yet", which is false, and nothing says the app needs updating. The
same holds for a systemic hold that stops every note coming down, and
for an archive or label view that happens to be empty while a banner
has something to say.

**`T071` is a neighbour, not a dependency.** It gives `SyncBanners` a
`runCovered` that the two pushing banners take (the list's pause under
a pushed route). Whatever host this task gives the banners hands that
run on; if this lands second it carries the parameter to the new
mount.

## Open questions

- **The trash.** The old client's trash was its own screen with no
  banners; here it is a destination of the same list. Update required
  and a systemic hold say nothing about what the trash holds, but they
  are the only place the person learns sync is stopped.
- **Sliver or above the body.** An empty view has nothing to scroll;
  the banner can stand above the empty sentence (as the old client's
  Column did), or the empty sentence can become a sliver under the
  banners so one scroll view serves both.
- **Loading and trouble.** Whether a banner shows over the spinner
  and over a view that failed to open, or only once a view is open.
- **Against Keep.** How Keep's Android app shows a sync problem over
  an empty list (and over Trash) was not checked; look on a device
  before the trash and loading answers are taken.

# Goal

A banner the sync status calls for is shown whatever the open view
holds, so an empty list never hides why sync is stopped.

# Acceptance Criteria

- With the status at update required, an empty Notes view shows the
  update-required banner and its empty sentence (widget test with a
  fake core).
- The same for a systemic hold, over an empty archive and an empty
  label view.
- A view with cards shows the banners exactly as today (the existing
  list tests hold).
- The trash, loading and trouble states follow the answers to the open
  questions, each pinned by a widget test.
- `mobile/doc/architecture/` (the notes list's page) says where the
  banners are hosted and why an empty view keeps them.
- `cd mobile && fvm dart format .`, `fvm flutter analyze` and
  `fvm flutter test` clean.

# Evidence

- `T071`'s `30-plan.md` (the `runCovered` diagram, mount of
  `SyncBanners`), 2026-09-27
- `mobile/lib/notes/list/notes_list_screen.dart:871-900, 1066-1068`,
  `mobile/lib/sync/widgets/sync_banners.dart` at `4f4693cf`
- `frontend/lib/notes/presentation/notes_list/notes_list_screen.dart:
  318-334`, `frontend/lib/notes/presentation/trash/trash_screen.dart`
