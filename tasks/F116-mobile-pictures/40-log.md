# Log — F116

Branch `feat/F116-mobile-pictures`, cut from `main` at `19db648`.
Status in `00-meta.yml` left as it was: the lead runs this execution and
does the store's transitions; nothing under the store is committed here.

## Baseline, before the first edit

```yaml
fvm dart format .:      178 files, 0 changed
fvm flutter analyze:    no issues
fvm flutter test:       1207 passed
cairn arch check:       exit 0; 10 notices, all core/ "unused edge"
keepclone_core imports in lib:    1
image_picker files in lib:        0
caps / magic bytes / sha256:      nothing
"The slot `F116` fills":          note_card.dart:330
"the pictures to F116":           nothing — see drift below
notesWithPicturesTooLarge in lib/notes: nothing
```

## Drift against the plan, checked at 19db648

- `main.dart:196` is now `:199` (`SyncRunning` inside `_open`), and
  `sync_status_action.dart:65-67` is `:64-67`. Same seam; D13 holds.
- **There is no `mobile/lib/notes/list/trash_screen.dart`.** The trash is
  `TrashView`, a destination drawn inside `NotesListScreen`, and a
  trashed card's tap goes through the same `_tapped` that pushes the
  editor. The hand-over D13 asks of "the list and the trash" is one edit
  in `notes_list_screen.dart`; the Files-to-Modify row for
  `trash_screen.dart` has nothing to change.
- **The gate line `grep -n "the pictures to F116" editor_bottom_bar.dart`
  cannot fail**: the comment reads "The pictures belong to F116", so the
  line returns nothing at baseline. Judged instead by
  `grep -n F116 editor_bottom_bar.dart` returning nothing after.
- F140: the editor takes no `readOnly`; it exposes `trashed` and
  `acceptsEdits`. The picture controls (the add sheet's two rows, the
  viewer's Delete) follow `acceptsEdits`, as every other control does.
- B070 (`cfd1ad4`): the names D14 relies on are there —
  `_reconcileWhenReady` waits only for `_inFlight`, `_reconcileNow`
  drops a read the generation overtook, `_showBody` writes only when
  text or caret moved. D14 holds with no edit to the reconcile.
- F139: `Note.trashedAt` is what `_show` reads for the lock. No effect.
- B079 (`mobile/lib/sync`): `SyncPresence` and `SyncPresenceScope` are
  unchanged in shape. No effect.
- `image_picker` resolved to `^1.2.3` (the plan named `^1.2.1`).
- F132 runs beside this on the checklist body and row files: none of
  them is touched here. `note_editor_screen.dart` wraps
  `NoteChecklistBody` in the padding D12 moves, from the outside.

## Phases

1. The dependency, the slice, the move of `attachment_box_plan.dart`.
2. Picking: the port, the device picker, the measurement, the loop.
3. The drawing: `BlobImage`, arrivals, `PictureSource`, the mark, the
   tile, the grid.
4. The card and the list's mount and hand-over.
5. The viewer, and the editor: attach and remove, the grid, the sheet.
6. Tests.
7. Docs and the slice registry.

## What happened, phase by phase

Phases 1–5 went in as planned and the suite stayed at 1207 green with
the padding moved (D12): no editor test depended on the scroll view's
own padding. Phase 6 added 59 tests (1266 green); phase 7 the docs and the registry.

### Deviations from the plan's letter, and why

- **`measure_picture.dart` is a file of its own** under `picking/`,
  and the port answers a sealed `Picked` — `PickedPicture` or
  `UnreadablePicture` — rather than throwing for an unreadable one. A
  multi-pick holding one unreadable picture must still attach the
  others (D11), so the decoder's refusal has to travel per picture into
  the loop, not abort the pick. It also makes D4 testable with a real
  PNG and no plugin.
- **The editor's picture glue is `lib/notes/editor/note_pictures.dart`**
  (the collage widget, the viewer push, the pick-and-attach flow), not
  inline in `note_editor_screen.dart`, which was already 614 lines.
- **`_openPicture` builds the viewer's `PictureSource` from what the
  screen holds**, not from `PictureSource.maybeOf(context)`: the
  screen's own context is above the source it mounts, so the lookup
  answered null and the tap did nothing. Caught by the editor test
  before it was ever green.
- **A session refusal during an attach runs the reconcile afterwards.**
  `_afterRefusal` asks for it while the picture operation is still
  counted in flight, so it was left waiting for the next keystroke.
  `_picture` calls `_reconcileWhenReady()` once `_inFlight` is back
  down. `_operation` (marks, headings) has the same latent gap; not
  touched — boundary — and reported as a finding.
- **Logging is `dart:developer`'s `log` at level 1000.** The tree has
  no `package:logging` and the plan allows no dependency but
  `image_picker`.
- **The broken glyph is its own semantics node.** Merged into the
  tile's `Image` node, its label read as part of the tile's name and
  `bySemanticsLabel` could not find it.

### Defaults taken where the plan was silent

- A trashed note's tile still opens the viewer — to look, with no
  Delete. The trash's `Listener` skips pointer-ups on the collage, so
  the tap does not also say "cannot be edited".
- The editor's gap between collage and title is 12 dp, `frontend/`'s.
- Both caps are said as "too large to attach"; the core's
  `pictureUnreadable` as "in a format this app cannot show", the
  decoder's sentence. A session refusal is "could not be attached".
- A delete the core refuses says "That picture could not be deleted."
- The viewer's pager holds still while a page is zoomed
  (`NeverScrollableScrollPhysics`), pans only above scale 1, zooms to
  5x; its title is "Image n of m".
- The list mounts `PictureSource` through a small `_Pictures` widget,
  so a presence notification rebuilds that widget and not the list.

### Tests that failed first against a deliberately broken rule

Each rule below was broken on its own, the named test file run, and the
rule put back (a scratch script, not committed):

```yaml
presence not handed across the push:   the waiting mark reaches the editor the list pushes
picture refusal routed to _afterRefusal: a picture over the byte cap is said, and the note is not read again for it
no eviction before loading again:       an arrival makes the tiles it names ask again, and only them
arrival not filtered by hash:           the same
reconcile waiting for a composition:    a delivery that moves while the keyboard holds a word open redraws the mark and writes no field
decoder refusal sent to the core:       a picture the decoder could not read is refused before the core is asked
blobDeleted kept as a placeholder:      a picture deleted on the account draws the broken glyph
a full account winning over too large:  too large wins over a full account (delivery_mark_test)
session refusal left unreconciled:      a session refusal while attaching reads the note again
```

The first run of "a full account wins" passed the widget test: the mark
builder never reads the presence for a picture that is not owed, so the
rule holds twice. The unit test on `markOf` is what pins the join.
