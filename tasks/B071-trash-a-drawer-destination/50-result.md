# Result

## Commit

```text
fix(notes): make the trash a place the drawer goes, like the archive

Choosing Trash pushed a screen over the list with a back arrow, while
Archive and each label replace what the list shows and the drawer marks
them. Keep treats Trash as one more destination.

The trash is now the list's own view under the Trash filter: its bar
keeps the menu button and offers Empty trash, the drawer marks it, and
there is no plus and no selection. What it sends moved unchanged into
an object the list holds only while the trash shows.

Closes B071
```

## Summary

Every acceptance criterion holds, and each load-bearing test was seen
red against a mutation (`40-log.md` has the table). The plan's
defaults were taken as written.

Where to look:

- `notes_list_screen.dart` `_show` — makes a `TrashActions` on entering
  the trash and disposes it on leaving; `_body`, `_bar` and the FAB
  branch on it.
- `trash_actions.dart` — F120's window read, one-tap guard, restore,
  delete forever and Empty trash, with the pause and its `finally`, the
  after-the-answer re-read and B068's refusal mapping unchanged.
- trash_view_test "a destination chosen during the run is left open and
  unpaused" — the pause an Empty trash run takes outlives the trash,
  since the next destination opens on the same view.

## Changes

```yaml
lib/notes/list/:
  notes_destination.dart   NotesDestination.trash and isTrash
  trash_view.dart          (renamed from trash_screen.dart) TrashView:
                           window line, one packed masonry, Nothing in
                           Trash; TrashAppBar: Trash, Empty trash in
                           the overflow, sync indicator
  trash_actions.dart       new: what the trash sends and its guard;
                           silent once disposed
  notes_list_screen.dart   the trash as a destination: bar, body, no
                           FAB, the read-only editor on a tap, the two
                           questions; onTrash and the push are gone
  widgets/notes_drawer.dart  Trash is a _DestinationTile; onTrash gone
test/notes/list/:
  trash_view_test.dart     (renamed from trash_screen_test.dart) every
                           claim driven through the drawer, plus back,
                           no lift, and a destination chosen mid-run
  notes_list_screen_test.dart  the push test replaced by two
                           destination tests
  notes_drawer_test.dart   Trash shows the trash, is marked while it
                           shows; screen tiles checked over the trash
test/auth/no_secret_is_rendered_test.dart  the walk leaves the trash
                           by choosing Notes, not by a back button
                           (outside the plan's Boundaries; see the log)
docs:
  mobile/doc/architecture/notes-list.md  destinations, what is
                           reserved, the drag's scope, the trash
                           section; the packed-row trap binds
                           trash_view.dart
  mobile/doc/slices/list/list.md  the file table
```

Nothing under `core/`, `frontend/`, `mobile/lib/core/`,
`mobile/packages/`, the editor, labels or settings is touched;
`_readLabels` / `_renamed` and the drawer's label section are as on
main.

## Tests

```yaml
fvm dart format --set-exit-if-changed .: 0 changed
fvm flutter analyze:                      No issues found
fvm flutter test:                         All tests passed (1068, on e9f2ba1)
grep onTrash|TrashScreen in lib, test:    nothing
grep -c NotesDestination.trash drawer:    1
cairn arch check:                         as on main (10 unused notices)
```

Not run on a device.

## Documentation

`notes-list.md` and `slices/list/list.md` as above. The trap on the
packed action row keeps its text; only its bind moved.

## Follow-up

- Keep's trash selects on a long press (Restore / Delete forever over
  many); this one does not, as F120 and the old client did not.
- Under the trash a long press ends as a tap and opens the note: no
  recognizer claims it.
