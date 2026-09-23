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

## Review, 2026-09-23

Branch `review/F116`: the executor's `a310ce4` rebased onto `314f82c`
(clean; T056 touches nothing here), the review's changes amended into
the one commit (`d2dc6ee`), then rebased onto `3aaf64e`. Final sha
`76ed6dd` (see "Second rebase" below).

### Seams re-derived

```yaml
pick flow:          holds. One UnreadablePicture in a multi-pick is
                    refused per picture and the rest attach (D11);
                    measured before the call; the three picture
                    refusals return without a reconcile
_picture reconcile: DEFECT (fixed). Only the refusal path ran the
                    reconcile; another device's edit landing while an
                    attach was in flight waited for the next keystroke
collage order:      holds. [[4],[3,2,1]] on card and editor, and the
                    viewer swipes picturesInCollageOrder
viewer source:      holds. Built from what the editor screen holds
delete:             holds. Asks first; the card agrees through the
                    view; a trashed note opens the viewer with no
                    Delete, re-read on every rebuild (F140)
D14:                holds against open_note_editor.dart as it is:
                    _showBody writes only when text or caret moved, and
                    F140's _putBack runs only on a trashed note
waiting for room:   holds. markOf is the one join
list _Pictures:     DEFECT (fixed). The wrapper was right, but the
                    list's _presence getter used SyncPresenceScope.maybeOf
                    from the State's context: after the first card tap
                    the whole list depended on the presence and rebuilt
                    on every status it published
_operation gap:     DEFECT the shipped app shows (fixed). A mark or
                    heading refused viewOutOfDate, or a remote edit
                    landing while one was in flight, left the field
                    stale until the next keystroke. Checklist
                    operations were already covered by _checklist
cacheWidth:         DEFECT (fixed). Tiles decode through ResizeImage at
                    the box's width in device pixels
viewer zoom:        DEFECT (found in review, fixed). Deleting a zoomed
                    picture left the pager on NeverScrollable physics;
                    the page after it could not be swiped away
orientation trap:   WRONG DOC (fixed). image_picker_android's resizer
                    turns no pixel, it copies the EXIF tag
                    (ImageResizer.copyExif); the measurement is right
                    because ImageDescriptor applies the tag: a 6x2 JPEG
                    tagged rotate-90 measures 2x6 on the host engine
```

### Gate

```yaml
fvm dart format .:   200 files, 0 changed
fvm flutter analyze: No issues found!
fvm flutter test:    1274 passed (executor: 1266)
cairn arch check:    exit 0, the baseline's 10 core notices
greps:               as the plan says: one keepclone_core import, one
                     image_picker file, no caps, no F116 in lib, no
                     Timer/transferPass in the slice; lib/core, core/,
                     frontend/, android/, test/support untouched;
                     notesWithPicturesTooLarge read nowhere
```

### Mutations (each applied alone, the named test file run, restored)

```yaml
M1 presence not handed across the push:     killed
M2 picture refusal routed to _afterRefusal: killed
M3 no eviction before loading again:        killed, only by the new
   viewer test: a tile's ResizeImage evicts its own key on error, so
   the tile test no longer sees it
M4 arrival not filtered by hash:            killed
M5 reconcile waiting for a composition:     killed
M5b _showBody writes unconditionally:       survived; equivalent (an
   equal value on a TextEditingController notifies nobody, nothing
   reaches the platform)
M6 decoder refusal sent to the core:        killed
M7 blobDeleted kept as a placeholder:       killed
M8 full account winning over too large:     killed
M9 session refusal left unreconciled:       killed
P1 pixel cap not read as too large:         killed
P2 blobNotYetStored draws the glyph:        killed
P3 the owed word changed:                   killed
P4 the waiting caption dropped:             killed
P5 a tile ignores the card's delivery:      killed
P6 measurement throws on garbage:           killed
P7 one refusal stops the pick:              killed
P8 delete does not ask:                     killed
P9 a trashed note offers Delete:            killed
P10 collage order is the record order:      killed
R1 list depends on the presence:            killed (new test)
R2 mark/heading leaves reconcile waiting:   killed (two new tests)
R3 an attach that went on leaves it waiting: killed (new test)
R4 pager held after a zoomed page went:     killed (new test)
R5 tile decodes at the picture's size:      killed (new test)
```

### Changes

- `notes_list_screen.dart`: `_presence` reads the scope with
  `getInheritedWidgetOfExactType`, registering no dependency.
- `open_note_editor.dart`: `_styled` (mark, clear, heading) runs the
  reconcile after its operation and repaint; `_picture` runs it on both
  paths. `_operation` itself is unchanged: putting it there made
  `_checklist` read twice, which two checklist tests caught.
- `attachment_tile.dart`: `ResizeImage` at `decodedWidthOf(box, dpr)`.
- `attachment_viewer.dart`: the pager unzooms when the page on screen
  is a different picture.
- Docs and comments: the orientation trap rewritten to what the
  platform does and pinned by a test over a rotate-tagged JPEG
  (`sidewaysJpeg`); the decode paragraph; the eviction trap notes
  `ResizeImage`'s own eviction and binds the viewer; `editor.md` says
  whatever answers an operation asks for the reconcile again;
  `attachment_box_plan.dart` loses its "`F116` fills it"; the pubspec
  comment.
- `30-plan.md`: the gate line is `grep -n F116 editor_bottom_bar.dart`,
  and the `trash_screen.dart` row is folded into the
  `notes_list_screen.dart` row (the trash is `TrashView` in that screen).

### Second rebase, onto `3aaf64e`

B076 (`fcc6aa4`), B092, B093 (core only) and F132 (`5fa5788`) landed
between `314f82c` and `3aaf64e`.

```yaml
conflict:  one, note_editor_screen.dart's _note: B076 changed the
           picker's onPick to _pick(label, hashtag) in the block this
           task moved under the 16 dp padding. Resolved by keeping the
           moved block with B076's _pick; B076's _label, _takeOff,
           _pickerRefused and _say auto-merged
auto:      open_note_editor.dart (B076's addLabel/_changed returning
           Failure? beside _styled and _picture), editor.md (B076's
           picker section, F132's checklist section, this task's
           paragraphs)
editor.md: the review's "whatever answers an operation asks for it
           again" paragraph had landed between the view paragraph and
           its "So every operation names the view"; moved after the
           marks paragraph, where _styled is
```

Seams, on paper:

```yaml
F132 held drop:  not released early. The drop goes through _checklist,
                 which this task does not change. _styled and _picture
                 add only _reconcileWhenReady, which returns while
                 _inFlight > 0, so no reconcile draws a note while the
                 drop's send is out; the drop lets go on a note other
                 than the one current when its send completes, and a
                 reconcile can only draw one after that. The refresh()
                 in _styled and _picture was there before (toggleMark,
                 the executor's _picture) and is not gated on _inFlight;
                 a refresh read taken before a drop reached the core and
                 answered after it could let the drop go on a stale
                 note. Not reachable from the UI (the strip and the
                 picker are not up during a drag); recorded, not fixed
B076 create:     no double read. _label -> createLabel -> addLabel ->
                 _changed -> refresh, and on refusal _afterRefusal's one
                 reconcile; none of it passes through _styled or
                 _picture. A _picture finishing during the create runs
                 only a reconcile already owed, and _reconcileNow's
                 _reconciling guard keeps it to one
```

Gate on `3aaf64e`:

```yaml
fvm dart format .:   201 files, 0 changed
fvm flutter analyze: No issues found!
fvm flutter test:    1307 passed
cairn arch check:    exit 0, the baseline's 10 core notices
```

Mutations re-run on the rebased tree, all killed:

```yaml
M9 session refusal left unreconciled:         killed
R1 list depends on the presence:              killed
R2 mark/heading leaves the reconcile waiting: killed
R3 an attach that went on leaves it waiting:  killed
R4 pager held after a zoomed page went:       killed
R5 tile decodes at the picture's size:        killed
B1 B076's lock guard removed:                 killed (a create answered
   after another device trashed the note puts no label on it)
F1 F132 drop never lets go (_noteWhenSent null): killed (four
   held-drop tests)
F2 F132 drop let go at once:                  killed (three held-drop
   tests)
```
