# Plan — F116

Prepared without the maintainer. Every fork below is **closed with a
default**; none is left for the executor. The defaults are marked open
to veto, and a veto on D1, D2, D5, D10 or D13 moves an acceptance
criterion.

---

## Open to veto

**Edited 2026-09-22.** `F125` is now placed before this unit and carries
both the per-picture delivery state and the arrival event, so D5 and D7
are the shape that assumes it and the criterion D5 had removed is back
in `10-description.md`.

**Edited 2026-09-23** against what `F125` delivered (branch at
`5381ba7`). The core supplies a typed `Delivery` and no words, so D5
now names the old client's strings. D7 takes one event per pass and
needs no edit under `mobile/lib/core/`. D13 (waiting for space) and D14
(the mark in an editor whose keyboard is composing) are new, and `B070`
is a dependency because of D14.

**Edited 2026-09-23 (evening)**, after `F125` landed (`e9f2ba1`) and
`B070` landed (`cfd1ad4`). Re-checked on `main` at `cfd1ad4`; nothing
in the defaults moves:

```yaml
the words:        the core supplies none. Delivery has three variants
                  (Delivered, Owed, TooLarge) and no text; this unit
                  writes "Not uploaded yet", "Not uploaded yet, waiting
                  for space" and "Too large to upload" (D5)
the event:        CoreEvent::AttachmentsArrived { hashes } landed as
                  re-read at 5381ba7; BridgeCoreClient.events already
                  streams it, so no mobile/lib/core change (D7)
waiting for room: Delivery.owed joined with Status.accountState == full
                  (D13). Status.notesWaitingForRoom is the sync screen's
                  list and is not read here
mid-typing:       a transfer pass now raises NoteChanged { Remote } on
                  an open note right after a photo is attached (the
                  upload moves it from Owed to Delivered), often while
                  the person is still typing. D14 says how the editor
                  takes it; the names it relies on are on main:
                  OpenNoteEditor._reconcileWhenReady waits only for
                  _inFlight == 0, _reconcileNow drops a read that
                  _generation says typing overtook, and _showBody /
                  _writeRow write a field only when its text or caret
                  differs. A delivery-only change moves neither, so no
                  field is written, the composing region is untouched
                  and the grid redraws on _notify
T048:             re-scoped: a too-large refusal is permanent and no
                  retry exists; the core will refuse against the
                  server's published limit. D5's caption ("Delete it
                  from the note.") already fits
```

| # | Choice | Default | Why |
|---|---|---|---|
| D1 | Where the picture code lives | A **new `pictures` slice**, `mobile/lib/notes/pictures/`, reaching `core` and nothing else. `F112`'s `attachment_box_plan.dart` **moves into it** from `mobile/lib/notes/list/layout/`; `list` and `editor` both gain an edge to `pictures` | The editor's collage and the card's are the same packing, so the plan cannot stay inside `list` without `pictures → list → pictures`, which is a cycle. `mobile/doc/slices/editor/editor.md` already says the picture grid "is its own slice". The move is import lines only: the arithmetic, the numbers and `note_card_metrics_test.dart`'s exact height assertions do not change |
| D2 | The picker | `image_picker: ^1.2.1` behind a `PicturePicker` port in the slice, one implementation naming the package. Gallery **and camera**, bounded copy at `maxWidth: 2560, maxHeight: 2560, imageQuality: 88` — `frontend`'s proven numbers | Android 13+'s Photo Picker needs no storage permission and the camera goes through the camera app's own intent, so **no `<uses-permission>` is added**. The bound has a second effect that is load-bearing: it re-encodes, which turns a gallery HEIC into something the core will sniff and bakes the camera's rotation into the pixels. A port, because `fvm flutter test` must pass with no platform channel answering |
| D3 | The measurement | `ui.ImageDescriptor.encoded` over `ui.ImmutableBuffer.fromUint8List`, header only, both disposed in a `finally`. **No Dart-side sniffing**: the declared `mime` is `XFile.mimeType` as the picker gave it | The header read is what `frontend` shipped and it decodes no frame, so a picture never costs a bitmap on the way in. The core sniffs the type from the bytes and writes its own; the declared string is quoted back in a refusal and nowhere else, so re-implementing the magic-byte table here would be the rule written twice |
| D4 | What a picture the decoder cannot read does | Refused before any command is sent, with *"That picture is in a format this app cannot show."* The core is never asked | `ImageDescriptor.encoded` throwing is the only thing this shell can know before the bridge. It is not a rule about what the account accepts — it is the decoder saying it has no frame |
| D5 | The "not uploaded yet" / "too large" mark | **Drawn, per tile, from `CardAttachment.delivery`, in the old client's words, which this unit owns.** `delivered`: nothing. `owed`: a `Colors.black54` circle with `Icons.cloud_upload_outlined`, labelled *"Not uploaded yet"* (*"Not uploaded yet, waiting for space"* under D13). `tooLarge`: a `colorScheme.error` circle with `Icons.priority_high`, labelled *"Too large to upload"*; it wins over a full account. The viewer captions `tooLarge` *"Too large for this server. Delete it from the note."* and the waiting case *"Waiting for space on your account."*; `owed` alone gets no caption. The badge is 24 dp with a 16 dp glyph, 4 dp in from its corner, and not drawn on a tile smaller than 32 dp. The words live in one file of the slice | `F125` supplies the state and deliberately no sentence (`application-api.md`: wording is the shell's), so the strings are this unit's to own. They are `frontend`'s, `upload_badge.dart:24-35, :100-180` and `attachment_viewer.dart:273-296`, which `F125`'s "Decided here" took as `ADR-0032`'s answer. Marking the individual picture is what Keep does and what `frontend/` shipped (`F077`). Known and accepted from `F125`: a 410 moves the card to `delivered` but marks no open note, so an open editor keeps the mark until the removing edit arrives |
| D6 | What a tile shows while the bytes are not here | The reserved box, flat `colorScheme.surfaceContainerHighest`, **never a spinner**. `blobNotYetStored`, `pictureUnreadable` and any offline refusal keep it; `blobDeleted` and `blobAddressMismatch` draw `Icons.broken_image_outlined`, labelled *"This image cannot be displayed"*, logged severe | `frontend/doc/architecture/attachment-grid.md`'s table, unchanged. The box is the same size either way, which is what makes a card as tall before the bytes as after. A spinner would also make `pumpAndSettle` time out |
| D7 | How a tile learns bytes arrived | **`CoreEvent.attachmentsArrived(hashes:)`, one per transfer pass that downloaded something.** `PictureArrivals` listens on `CoreClient.events`, and each tile whose hash is among `hashes` evicts its provider key and resolves again; a tile whose hash is not named does nothing. **The arrival event never moves a mark**: an upload or a 413 lands no bytes here and arrives as `ViewChanged` (the card, re-read through its window) and `NoteChanged { Remote }` (the open note, through the editor's reconcile, D14) | A pass names what it landed, so the shell is told rather than inferring it from `Status.attachmentsNotOnDevice` moving, which redrew every picture on screen whenever any one arrived. `BridgeCoreClient.events` already streams every `CoreEvent`, so **nothing under `mobile/lib/core/` changes**; a test raises the variant with `FakeCoreClient.raise`. No timer here: `F115` sends the pass |
| D8 | The decode | `BlobImage extends ImageProvider<String>`, key = the ciphertext hash, loading through `CoreEditor.attachmentBytes`. Flutter's own `ImageCache` then gives one decode per address across card, editor and viewer. **Evict before reloading** — the trap below | `frontend`'s design, and its reason is unchanged: the hash is over sealed bytes under a per-blob random key, so the key is safe, and there is no cache of this feature's own to keep correct |
| D9 | How a widget reaches the core and the arrivals | `PictureSource`, an `InheritedWidget` in the slice carrying the `CoreClient`, one `PictureArrivals` and the `SyncPresence` of D13 (nullable), mounted by `NotesListScreen` and by `NoteEditorScreen` | `note_card.dart`'s constructor then does not change, which keeps `F112`'s card and its metrics untouched. `provider` is still not a dependency of this tree, and this is the same shape `F115` took for its status |
| D10 | The viewer | Black `Scaffold`, `PageView` over the note's collage order at the tapped index, one `InteractiveViewer` per page (zoom; pan only above scale 1), an app-bar Delete that asks *"Delete this image?"* with Cancel/Delete, and it pops itself when the note has nothing left to look at. No share, no save | Keep's viewer swipes and zooms, so `frontend`'s "look and delete, and nothing else" is one behaviour short. `InteractiveViewer` is in the framework, so the zoom costs no dependency. Share and save are nobody's unit yet |
| D11 | A multi-pick | One `Operation.AttachPicture` per picture, each judged on its own inside its own `try`, and **one** sentence for the whole pick — the reason named only when every refusal was the same one | `frontend/lib/notes/presentation/note_editor/attach_pictures.dart`, which is 65 lines and has no Flutter in it. There is no batch attach in the core, and one refusal must not cost the others |
| D12 | The editor's collage is full-bleed | The scroll view's `horizontal: 16` padding moves onto its other children, and the grid is drawn edge to edge above the title | That is where Keep draws it. Leaving the padding on the scroll view would inset the collage and make the editor and the card disagree about the same note |
| D13 | "Waiting for space" | `Delivery.owed` **and** `SyncPresence.status?.accountState == AccountState.full`, joined in the tile and the viewer and nowhere else. The presence is the one `SyncRunning` publishes, read through `PictureSource`. The list mounts it from `SyncPresenceScope.maybeOf(context)`. **A pushed route is not under that scope**, because `SyncRunning` sits inside `MaterialApp.home` (`main.dart:196`). So the presence is handed across every push, as `SyncStatusAction` hands `SyncScreen` its own (`:65-67`): the list passes it to the `NoteEditorScreen` it pushes (from the list and from the trash), and the editor to the viewer. A null presence (a widget test with no account open) reads as not full | `F125`'s V3 puts no fourth variant on the wire and documents this join as the shell's (`application-api.md`), the way a card's marker slot joins account-level facts. So it is a composition of two core answers and not a rule re-derived. Reading the presence rather than calling `status()` per tile keeps one copy of the status on screen. Rejected: `SyncPresenceScope.maybeOf` from inside the editor or viewer, which answers null there and would silently never say "waiting". A veto drops the waiting label and caption and leaves `owed` alone |
| D14 | The mark in an open editor, while the person types | **Lands after `B070`, and adds nothing to the reconcile.** An upload that finishes while the editor is open arrives as `NoteChanged { Remote }` with the text unchanged, often right after a photo was attached and the person went on typing. With `B070` the reconcile no longer waits for the composition to end: it still waits for every sent operation to be answered (`_inFlight == 0`) and discards a read the typing overtook (the generation), then `_show` takes the note, writes no field because neither text nor caret differs, and notifies, so the grid redraws in the first gap between keystrokes. On `main` without `B070`, `_reconcileWhenReady` returns while any field composes, and SwiftKey keeps the last word composing until the caret moves: the mark and a second device's picture would wait for a tap | The mark rides the note, and the note is what the reconcile draws, so there is nothing of this unit's to add. That is also why `OpenNoteEditor`'s reconcile stays untouched below. `B070` is on `main` (`cfd1ad4`): it writes around an open composing region, carrying it where its characters still stand, and a write that changes neither text nor caret is skipped, so the keyboard's word is never restarted by a delivery-only change |

---

## Boundaries

Named files and symbols that must not move:

- **`mobile/lib/core/**` is not edited.** Every message this unit
  sends already exists typed: `CoreEditor.edit`,
  `CoreEditor.attachmentBytes`, `CoreSync.transferPass`,
  `CoreSync.status`. `BridgeCoreClient.events` already streams
  `CoreEvent.attachmentsArrived`, and the seam's export already carries
  `Delivery`. If a surface seems to need a further message, that is a
  finding for the lead and a core task of its own, not a line added
  here.
- **`core/`, `core/bindings/flutter/src/api.rs`, the generated halves
  under `mobile/packages/keepclone_core/`,
  `core/crates/keepclone-core/fixtures/golden-path.json` and
  `mobile/test/support/golden_path.dart` are not touched.** `F125`
  landed and regenerated all of it; this unit adds no message.
- **`mobile/test/support/fake_core_client.dart` is not edited.** Its
  `answering:` closure already answers `Reply.bytes` and
  `Reply.refused`, and `raise(CoreEvent)` already raises
  `CoreEvent.attachmentsArrived` and `NoteChanged`. A test writes its
  own. Every `CardAttachment` a test builds passes `delivery:`, which
  is `required` since `F125`. That includes `note_fixture.dart`'s new
  `attachments:` and any helper beside it; a helper may default it to
  `Delivery.delivered`, but only in the test tree.
- **`Status.notesWithPicturesTooLarge` is not read here.** It is the
  sync screen's list, and its card is `F135`'s.
- **`frontend/` is read-only.** Read it for how something was solved;
  import nothing, edit nothing.
- **Nothing in Dart sniffs a media type, computes an address, or names a
  byte or pixel cap, and nothing derives a delivery.**
  `CardAttachment.isImage` is the answer to "is this drawable", and
  `CardAttachment.delivery` to "does the account hold it"; the two caps
  are `Failure.pictureTooLarge` and `Failure.pictureTooManyPixels`
  arriving. The one local refusal is D4, which is the decoder speaking
  about these bytes and not about the account. The one join is D13's,
  which the core documents as the shell's.
- **`AttachmentBoxPlan` changes by its import lines and by nothing
  else** when it moves. `AttachmentBoxGeometry.maxPerRow`, `gap`,
  `_newestFirst`, `_rowOf`'s remainder rule and `_stacked` stay
  character for character, and `note_card_metrics_test.dart`'s exact
  height assertions stay green untouched.
- **`note_card.dart`'s constructor, `NoteCardGeometry`'s numbers and
  `NoteCardMetrics` do not change.** The only edit in that file is
  `ReservedAttachmentBoxes`' fill: the `ColoredBox` becomes the tile,
  inside the same `SizedBox.fromSize`, and its doc comment naming this
  task goes with it.
- **`OpenNoteEditor`'s keystroke path is not touched** — `_bodyReported`,
  `_sendEdit`, `_holdCaret`, the reconcile, `_MineToo` and the
  generation counter all stay as they are, in the shape `B070` left
  them. Attach and remove get a method beside `_operation`, not a
  change to it. A `NoteChanged { Remote }` that moves only a delivery
  is drawn by the reconcile as it stands (D14).
- **A picture refusal must not be routed into `_afterRefusal`.**
  `pictureTooLarge`, `pictureTooManyPixels` and `pictureUnreadable` mean
  nothing was written, so a reconcile would be a round trip that changes
  nothing and can rewrite the field. `noteNotOpen` and `viewOutOfDate`
  still reconcile, as they do everywhere else.
- **No timer, and no `Command.transferPass`, anywhere in this slice.**
  `F115` owns both.
- **No new dependency but `image_picker`.** Not `provider`, not
  `flutter_bloc`, not `photo_view`, not `permission_handler`, not
  `image`.
- **No `<uses-permission>` and no `<uses-feature>` in
  `mobile/android/`.** Adding one is what turns the camera intent into a
  runtime permission dialog nobody needs.
- **A cubit may exist; it may not hold a rule** (`F100`, `ADR-0038` r4).
  Nothing here decides what a note holds, what may be attached, or what
  the account has.

---

## Definition of done

Mechanical, and each line narrow enough that only this change can move
it. Establish the baseline before the first edit.

```sh
cd mobile && fvm dart format .          # rewrites nothing on a second run
cd mobile && fvm flutter analyze        # no issues
cd mobile && fvm flutter test           # all green, no core library present
cairn arch check                        # exit 0, and no finding the
                                        # baseline did not already have

# the one file that may name the generated package, still one
grep -rn "^import 'package:keepclone_core" mobile/lib | wc -l      # 1

# the picker plugin is named in exactly one file, which is the port's
# implementation
grep -rln "package:image_picker" mobile/lib | wc -l                # 1

# no cap, no magic-byte table and no address arithmetic in Dart
grep -rniE "maxPixels|maxPlaintextBytes|0x89, 0x50|sha256" mobile/lib
                                        # returns nothing

# the slot F112 left is filled, and its comment goes with it
grep -rn "The slot \`F116\` fills" mobile/lib                      # nothing

# the two picture rows of the add sheet do something now, so the
# comment holding the slot ("The pictures belong to F116") has gone
grep -n "F116" \
  mobile/lib/notes/editor/widgets/editor_bottom_bar.dart           # nothing

# the schedule is F115's, not this slice's
grep -rn "Timer\|transferPass" mobile/lib/notes/pictures/          # nothing

# the seam is untouched, and the sync screen's list is F135's
git diff --stat main -- mobile/lib/core                           # nothing
grep -rn "notesWithPicturesTooLarge" mobile/lib/notes             # nothing
```

`cargo test`, `cd mobile && fvm flutter test tool/measure` and the
binding package's own suite are **not** in this gate: this task changes
nothing under `core/`, under `mobile/lib/core/` or in the generated
half, and the skill's rule is that a gate names only what the task's
scope can affect.

What has to be **proven by test** rather than by hand, because a device
cannot produce it once the picker bounds the copy: both cap refusals
(`pictureTooLarge`, `pictureTooManyPixels`), a picture the decoder
cannot read, `blobNotYetStored` holding the placeholder, `blobDeleted`
drawing the glyph, the three marks over `F125`'s delivery states in
their words (and too large winning over a full account), the viewer's
two captions, the waiting mark on a route pushed from the list (D13's
hand-over), a `ViewChanged` moving a card's mark, a
`NoteChanged { Remote }` that moves only a delivery redrawing the
editor's mark while the body holds a composing region, without writing
the field (D14), and an arrival event naming two hashes making those two
placeholder tiles ask again while the tile beside them does not.

By hand, on a device against a stack of the branch, with `F115` on
`main` so a transfer pass actually runs (`doc/toolbox.md`'s rows for the
running stack and the second device):

| # | What must be shown |
|---|---|
| 1 | A gallery pick lands in the editor's grid, and the card behind it draws the same collage at the same size — the card does not jump when the bytes arrive |
| 2 | A camera photo does the same, with no permission dialog |
| 3 | The picture reaches a second device, and a picture the second device adds arrives into this device's open grid without leaving the screen |
| 4 | A tap opens the viewer; swiping moves between two pictures and pinching zooms one; Delete asks, and after it the tile is gone from the editor and from the card |
| 5 | Four pictures added in order draw as `[[4], [3, 2, 1]]` on both surfaces |
| 6 | With the stack stopped, attach a picture: its tile says *"Not uploaded yet"*. Start the stack and keep typing a word without a space (SwiftKey): the mark goes at the next pass without the caret moving, and the card behind agrees |

The emulator runs as the second device against `http://10.0.2.2:8080`; a
physical phone reaches the same stack through
`adb reverse tcp:8080 tcp:8080`.

---

## Analysis

What exists at `5acb828` plus `F112`, `F125` and `B070`:

```text
mobile/lib/core/core_editor.dart      attachmentBytes(hash) and
                                      edit(noteId:, operation:, view:),
                                      both written, both uncalled for
                                      pictures
mobile/lib/core/core_sync.dart        transferPass(), status()
notes/list/layout/attachment_box_plan.dart
                                      the whole collage packing, with
                                      Keep's row rule and the remainder
                                      fit. F112's, and correct
notes/list/widgets/note_card.dart     ReservedAttachmentBoxes draws the
                                      rows as ColoredBoxes — the slot
notes/list/layout/note_card_metrics.dart
                                      attachmentsFor(card) at maxRows: 2
notes/editor/note_editor_screen.dart  SingleChildScrollView padded 16,
                                      title then body; nothing above
notes/editor/widgets/editor_bottom_bar.dart
                                      the add sheet: five rows, all
                                      answering sayItIsNotBuiltYet
notes/editor/open_note_editor.dart    _operation/_changed/refresh — the
                                      shape an attach follows
test/notes/editor/note_fixture.dart   noteSaying(...) with
                                      attachments: const []
F125 (no mobile/lib change)           CardAttachment.delivery,
                                      CoreEvent.attachmentsArrived,
                                      Status.notesWithPicturesTooLarge
B070                                  the reconcile runs while a field
                                      composes, carrying the region
sync/sync_running.dart                SyncPresenceScope, under home and
                                      so under no pushed route
```

What is missing is everything between `CardAttachment` and a pixel: no
provider, no tile, no grid widget, no viewer, no picker, no attach path.

Keep's behaviour this is measured against: the collage sits at the top
of a note and of its card, at most three to a row, newest first, nothing
cropped; a tap in the editor opens a full-screen pager that zooms;
delete asks once and has no undo; the camera and the gallery are two
rows of the same add sheet.

---

## Implementation Strategy

One new slice, three surfaces, and one move.

```text
CD  the slice, and what it draws for

 pictures ──────────────────────────────── core (mobile/lib/core/**)
   picking/  PicturePicker (port) ─┐
             DevicePicturePicker ──┴─ image_picker, one bounded copy
   PickedPicture{bytes,width,height,mime}
   attachPictures(...)  the loop, and the one sentence
   AttachmentBoxPlan    moved from list/layout/, unchanged
   BlobImage            ImageProvider<String>, key = the hash
   PictureArrivals      AttachmentsArrived{hashes}, one per pass
   PictureSource        InheritedWidget: the client, the arrivals,
                        the sync presence (handed across a push)
   DeliveryMark         the badge and the caption, and their words
   AttachmentGrid       a Column of Rows over a plan
   AttachmentTile       one SizedBox: picture | placeholder | glyph
   AttachmentViewer     full screen, pager, zoom, delete

        │ SyncPresence (the type, D13) ──────── sync
        ▲                              ▲
        │                              │
     editor                          list
  the grid above the title,      the tile inside the boxes
  the add sheet's two rows,      F112 already reserved
  the attach and remove calls
```

Shapes rejected on the way:

- **Leaving the plan in `list` and having `pictures` reach it.** A
  cycle, since `list` must reach `pictures` for the tile.
- **A second copy of the packing for the editor.** Two collages that
  disagree by a rounding is the defect hardest to see, and `F112`'s
  remainder rule exists precisely because of it.
- **A `FutureBuilder` per tile over `attachmentBytes`.** It decodes the
  same picture on the card, in the editor and in the viewer, and it
  re-fetches on every rebuild. The `ImageProvider` is what makes
  Flutter's own cache do that work.
- **Watching `Status.attachmentsNotOnDevice` for arrivals.** One count
  for the whole account: it cannot say which tile it is about, so every
  picture on screen redraws when any one lands, and the shell is
  inferring a fact the core holds. `F125` raises the event instead.
- **Redrawing the mark on the arrival event.** An upload lands no bytes
  on this device, so the event would never name the picture whose mark
  moved; the card and the note that come back are what carry it.
- **Reading `SyncPresenceScope` from the editor or the viewer.** Both
  are pushed routes, outside the scope: the lookup answers null and the
  waiting label would never show, with no test failing unless one
  pushes the route the way the app does.
- **A `retry` control on a refused picture.** No command exists; see the
  report's findings.

---

## Files to Modify

New, `mobile/lib/notes/pictures/`:

| File | Why |
|---|---|
| `attachment_box_plan.dart` | moved from `notes/list/layout/`, contents unchanged |
| `blob_image.dart` | `BlobImage`, the `ImageProvider<String>`; and the predicate that says which refusal keeps the placeholder |
| `picture_arrivals.dart` | the notifier over `F125`'s arrival event, and the widget that evicts and re-keys the tile whose hash arrived |
| `picture_source.dart` | the `InheritedWidget` carrying the client, the arrivals and the presence (D13) |
| `delivery_mark.dart` | the tile's badge and the viewer's caption over `Delivery` and D13's join, and the five strings, the old client's |
| `attachment_grid.dart` | the `Column` of `Row`s over a plan; measures nothing |
| `attachment_tile.dart` | one box, its three states, its semantics |
| `attachment_viewer.dart` | the full-screen pager, the zoom, the delete |
| `attach_pictures.dart` | the loop over a pick and the one sentence; no Flutter |
| `picking/picked_picture.dart` | bytes, width, height, mime — the port's value |
| `picking/picture_picker.dart` | the port, and its two refusals (declined, unreadable) |
| `picking/device_picture_picker.dart` | the only file naming `image_picker` |

Changed:

| File | Why |
|---|---|
| `mobile/pubspec.yaml` | `image_picker` added with `fvm flutter pub add`, with the comment every dependency there carries |
| `mobile/lib/notes/list/layout/attachment_box_plan.dart` | deleted by the move |
| `mobile/lib/notes/list/layout/note_card_metrics.dart` | its import of the plan |
| `mobile/lib/notes/list/widgets/note_card.dart` | its import, and `ReservedAttachmentBoxes`' fill becomes the tile |
| `mobile/lib/notes/list/notes_list_screen.dart` | mounts `PictureSource` with the presence from `SyncPresenceScope.maybeOf`, and hands the presence to the `NoteEditorScreen` it pushes — from the notes and from the trash alike, which is `TrashView` drawn inside this screen and pushes through the same `_tapped` |
| `mobile/lib/notes/editor/note_editor_screen.dart` | takes the presence (nullable) and mounts `PictureSource` with it; the grid above the title; the padding moves off the scroll view (D12); the add sheet's two picture rows are wired; the viewer is pushed on a tap |
| `mobile/lib/notes/editor/widgets/editor_bottom_bar.dart` | *Take photo* and *Add image* call back instead of `sayItIsNotBuiltYet` |
| `mobile/lib/notes/editor/open_note_editor.dart` | `attachPicture` and `removeAttachment`, beside `_operation`, returning the `Failure` rather than reconciling on it |
| `mobile/test/notes/editor/note_fixture.dart` | an `attachments:` parameter |

Docs:

| File | Why |
|---|---|
| `mobile/doc/slices/pictures/meta.yml`, `pictures.md` | the new slice |
| `mobile/doc/slices/editor/meta.yml`, `list/meta.yml` | the edge to `pictures`, and each page's "what it does not own" paragraph; `editor` and `pictures` reach `sync` only for the `SyncPresence` type (`sync_presence.dart`), and `list` adds `sync_running.dart` (`SyncPresenceScope`) to its sync ports |
| `mobile/doc/slices/README.md` | the table gains a row |
| `mobile/doc/architecture/pictures.md` | the surface: the picker and its bound, the measurement, the plan, the provider and the cache, the tile's states, the arrivals, the viewer — and the two traps below |
| `mobile/doc/architecture.md` | the index gains a row, and the closing paragraph stops saying the picture grid is still to come |
| `mobile/doc/architecture/editor.md` | one line: where the collage sits and who owns it |

Three traps belong on `mobile/doc/architecture/pictures.md`, each a
heading stating the claim, a `trap:` block naming the code, then the
prose:

- **A failed image load stays in the cache's pending map for the life of
  the process.** Flutter's `ImageCache` listens for a first frame and
  has no error listener, so a tile that hears bytes arrived must evict
  the key and re-key the `Image` before it loads again; otherwise the
  picture never appears without a restart. Binds
  `mobile/lib/notes/pictures/blob_image.dart` and
  `picture_arrivals.dart`.
- **The picker's bound is what makes the header measurement true.**
  `ImageDescriptor` reads the header and does not apply the EXIF
  orientation tag; asking `image_picker` for a bounded copy re-encodes
  on Android, which bakes the rotation into the pixels and converts a
  HEIC the core would refuse. Dropping the bound silently gives a
  rotated camera photo a transposed `width`/`height`, and every device
  lays the note out wrong. Binds
  `mobile/lib/notes/pictures/picking/device_picture_picker.dart`.
- **A pushed route is not under `SyncRunning`.** It sits inside
  `MaterialApp.home`, so `SyncPresenceScope.maybeOf` answers null in the
  editor and the viewer, and a picture waiting for space would read as
  merely owed. The presence is handed across each push. Binds
  `picture_source.dart`, `delivery_mark.dart` and
  `notes/editor/note_editor_screen.dart`.

Tests, `mobile/test/notes/pictures/` (plus the two list tests' import
lines): the packing after the move, the tile's three states, the grid
over a plan, the viewer's pager and its delete dialog, the attach loop's
sentences, both cap refusals, the delivery marks and captions (D5, D13),
the mark moved by `ViewChanged` and by a `NoteChanged { Remote }`
under a composing region (D14), and an arrival event making the named
placeholders ask again and their neighbours not. All against `FakeCoreClient` and a fake `PicturePicker`.

---

## Task Checklist

1. Start from a `main` that has `F112`, `F125` and `B070` merged. Establish the
   gate's baseline before the first edit.
2. `fvm flutter pub add image_picker`; write the comment beside it.
3. Create the `pictures` slice directory, its `meta.yml` and its page;
   add the row to `mobile/doc/slices/README.md`. Move
   `attachment_box_plan.dart` into it and fix the three import lines.
   `cairn arch check` and `fvm flutter test` are green at this point and
   nothing has changed behaviour.
4. `PickedPicture`, the `PicturePicker` port and its two refusals;
   `DevicePicturePicker` over `image_picker` with the bound; the
   measurement through `ImageDescriptor`.
5. `attachPictures(...)`: the loop, the per-picture `try`, the one
   sentence. No Flutter in the file.
6. `BlobImage`, `PictureArrivals` over `AttachmentsArrived { hashes }`,
   `PictureSource` with the presence.
7. `DeliveryMark` and its words, `AttachmentTile`, and `AttachmentGrid`.
8. Fill `ReservedAttachmentBoxes` in `note_card.dart` and mount
   `PictureSource` in `NotesListScreen`; hand the presence to the
   editor it pushes, from the notes and from the trash alike. The card's metrics test must
   still pass untouched.
9. `AttachmentViewer`, its caption, and the presence handed to it.
10. The editor: `attachPicture`/`removeAttachment` on `OpenNoteEditor`,
    the grid above the title with the padding moved, the add sheet's two
    rows, the tap that opens the viewer.
11. The tests listed above.
12. The docs and the two traps; re-read `mobile/doc/architecture.md`'s
    closing paragraph.
13. Run the whole gate, then the six by-hand checks.

---

## Risks

| Risk | What would show it |
|---|---|
| `F112` is still at review and its files move under this branch | The move in step 3 conflicts. Nothing starts before `F112` is on `main` |
| `InteractiveViewer` and `PageView` fight over the horizontal drag | A zoomed picture cannot be panned, or a swipe changes page mid-pan. Check 4 on a device is what catches it; the fallback is panning only above scale 1 |
| Decoded frames outgrow Flutter's `ImageCache` on a list of picture notes | A masonry scroll that re-decodes on every pass, and memory that climbs. The card's provider taking a `cacheWidth` would answer it, at the cost of a second decode per address — a follow-up, not this task |
| The bound copy makes both cap refusals unreachable on a device | Already accepted: they are proven by widget test, and the gate says so |
| An attach sent while the editor is reconciling | The `Edit` names a stale `view` and comes back `viewOutOfDate`. It reconciles like any other, and the picture is re-attached by the person, not silently retried |
| `F125` and `B070` landed (`e9f2ba1`, `cfd1ad4`) | Checked on 2026-09-23: `Delivery`, `CardAttachment.delivery` and `AttachmentsArrived` match the `5381ba7` re-read, and the reconcile names D14 relies on are on `main`. Re-check the line numbers at launch |
| A remote insert at the caret while the person types (`B094`) | The caret can land after text another device inserted at it. Not this unit's: a delivery-only `NoteChanged` inserts no text |
| A picture uploaded and then answered deleted (410) | The card drops the mark and the open editor keeps it until the next pass brings the removing edit. `F125`'s accepted gap, stated on `attachments.md`; not this unit's to close |
