# Plan — T077

Direction B (`10-description.md`): `editor` and `pictures` stop
reaching `sync`; `sync -> editor` stays. Two placements are defaults,
**open to veto**, marked below.

## Analysis

```yaml
editor -> sync:
  note_editor_screen.dart:   field `SyncPresence? presence`, handed on
                             to PictureSource and openPictureViewer
  note_pictures.dart:        openPictureViewer(presence: SyncPresence?)
  widgets/editor_bottom_bar.dart: relativeTime(...) for Edited/Deleted
pictures -> sync:
  picture_source.dart:       field `SyncPresence? presence`
  delivery_mark.dart:        reads `presence.status?.accountState`
                             through PictureSource, and listens to it
sync -> editor:
  widgets/set_aside_card.dart: PicturesTooLargeCard pushes
                             NoteEditorScreen(core, noteId, presence)
sync internal:
  sync_words.dart:           relativeTime(...) three times
list (unchanged, one way):   notes_list_screen.dart hands its
                             SyncPresence? to NoteEditorScreen
```

What the editor and the pictures use of `SyncPresence`: `status` and
`addListener`/`removeListener`. Nothing else — not `notices`, `core`,
`passNow`, `acknowledge`.

`lib/core/` already imports Flutter (`secure_store_adapter.dart`
imports `package:flutter/services.dart`), so a Flutter type there
breaks no rule; it is not needed under the default.

## Implementation Strategy

1. **The port is a named interface in `mobile/lib/core/` (default,
   open to veto; the lead's flip on 2026-09-24).** One new file,
   `StatusPresence` or a name of that shape: `Listenable` plus
   `Status? get status`, which `SyncPresence` implements. The editor,
   `note_pictures.dart` and `PictureSource` type their `presence` as
   that interface; `delivery_mark.dart` keeps reading `.status`. The
   parameter keeps its name `presence`: it is the same object handed
   across the same pushes, and every test passes it by that name. A row
   on `core`'s page names the port.
   - Why not `ValueListenable<Status?>`: the presence also notifies when
     notices move, which `ValueListenable` does not promise, so a reader
     of the type would be misled about what wakes the listener; the
     named interface states the contract exactly for one file's cost.
   - Veto alternative: `SyncPresence implements ValueListenable<Status?>`
     with `value` answering `status`; no new file.
2. **`relative_time.dart` moves to
   `mobile/lib/notes/editor/relative_time.dart` (default, open to
   veto)**, its test to `mobile/test/notes/editor/`. `sync_words.dart`
   imports it over the `sync -> editor` edge, which gains that `via`.
   - Veto alternative: `mobile/lib/core/relative_time.dart`.
3. The registry follows the imports, then the pages follow the
   registry.

Rejected on the way:

```yaml
A_callback_down_the_sync_screen: >
  four lib files and two sync tests, SyncStatusAction no longer const,
  and the list's push pauses the view where the sync screen's push does
  not; leaves the wide presence type in the editor, which is the
  dependency the maintainer asked to narrow
ValueListenable<bool>_accountFull: >
  narrower still, but someone has to derive the bool — the list (which
  "reads nothing on it") or sync — and markOf is documented as the one
  place the owed-plus-full join is made
a_new_slice_for_the_port: one file does not earn a meta.yml and a page
duplicating_relativeTime: >
  two wordings that drift is what the one function exists to prevent
```

## Files to Modify

```yaml
mobile/lib/core/status_presence.dart: new; the port, `Listenable` plus `Status? get status`
mobile/lib/sync/sync_presence.dart: implements StatusPresence; `status` gains @override
mobile/lib/notes/editor/note_editor_screen.dart: presence type; drop the sync import
mobile/lib/notes/editor/note_pictures.dart: presence type; drop the sync import
mobile/lib/notes/editor/widgets/editor_bottom_bar.dart: import the moved file
mobile/lib/notes/pictures/picture_source.dart: presence type; drop the sync import
mobile/lib/sync/relative_time.dart: moves to mobile/lib/notes/editor/relative_time.dart
mobile/lib/sync/sync_words.dart: import the moved file
mobile/test/sync/relative_time_test.dart: moves to mobile/test/notes/editor/; import only
mobile/doc/slices/editor/meta.yml: drop the sync edge; the core edge's `why` names the port
mobile/doc/slices/pictures/meta.yml: drop the sync edge; the core edge's `why` names the port
mobile/doc/slices/core/core.md: a row names the port
mobile/doc/slices/sync/meta.yml: editor edge gains relative_time.dart; `why` rewritten
mobile/doc/slices/editor/editor.md: tree gains relative_time.dart; edges paragraph
mobile/doc/slices/pictures/pictures.md: PictureSource row; edges paragraph
mobile/doc/slices/sync/sync.md: tree loses relative_time.dart; "reach each other" goes
mobile/doc/architecture/pictures.md: >
  the CD's `SyncPresence (the type) ── sync` line; the "waiting for
  space" join; the pushed-route trap's prose names the port
mobile/doc/architecture/editor.md: where relativeTime lives
mobile/doc/architecture/sync.md: the set-aside section, where it names the edge
```

`notes_list_screen.dart`, `set_aside_card.dart`, `list/meta.yml` and
every other test file need no change: a `SyncPresence` is still what
they hand in, and it is a `StatusPresence`. `delivery_mark.dart`
needs no change either: it reads `.status` off `PictureSource`.

## Task Checklist

1. Baseline: `cairn arch check` and the mobile gate, recorded.
2. The port in `lib/core/`; `SyncPresence` implements it.
3. The editor, `note_pictures.dart`, `PictureSource` and
   `delivery_mark.dart` take and read the port; their sync imports go.
4. `relative_time.dart` and its test move; the two importers follow.
5. `editor/meta.yml` and `pictures/meta.yml` lose `sync`;
   `sync/meta.yml`'s editor edge gains the moved file and a `why` that
   says what the remaining edge carries and that nothing reaches back.
6. The pages in Files to Modify say where the port and the words live.
7. The done gate.

## Boundaries

- **No behaviour change.** No widget, sentence, mark or push moves.
  The editor pushed from the set-aside card still gets this screen's
  presence (the identical object — `sync_screen_test.dart` checks it),
  and the list is still not paused under it.
- **No test changes except the moved `relative_time_test.dart`'s
  import line.** A test needing any other edit means the port changed
  a contract — stop and say so.
- **`markOf` stays the one place** "owed" is joined with "account
  full"; nothing upstream derives a bool for it.
- **`SyncPresence` keeps its whole surface** (`status`, `notices`,
  `hide`, `acknowledge`, `read*`); the port adds nothing to it and removes
  nothing.
- **`notes_list_screen.dart`'s `_presence`** stays a non-depending
  lookup (`getInheritedWidgetOfExactType`); the rebuild test in
  `notes_list_pictures_test.dart` pins it.
- **The pushed-route trap** in `mobile/doc/architecture/pictures.md`
  stays true and keeps its `binds:`; only its prose names the type.
- No new slice, no `approved_exceptions` entry, no change to
  `doc/architecture/slices/schema.yml` or to `cairn` (a cycle rule is
  the retro's question).
- `frontend/` untouched.

## Tests that pin the features

```yaml
waiting_for_space:
  - test/notes/pictures/attachment_tile_test.dart    # 'the mark says what the account holds'
  - test/notes/pictures/attachment_viewer_test.dart  # 'the caption says what the mark cannot'
  - test/notes/editor/note_pictures_test.dart        # 'the mark in an open note'
  - test/notes/list/notes_list_pictures_test.dart    # the mark reaching the pushed editor;
                                                     # the list not rebuilt by a status
edited_deleted:
  - test/notes/editor/note_editor_screen_test.dart   # the more sheet's heading tests
  - test/sync/relative_time_test.dart                # moves to test/notes/editor/
open_note:
  - test/sync/sync_screen_test.dart                  # 'Open note opens the editor on that
                                                     # card's note, under this screen's presence'
sync_words:
  - test/sync/                                       # "Last synced …", "Not synced since …"
```

## Definition of done

```sh
cairn arch check                                   # no error
grep -rln "^import .*sync/" mobile/lib/notes/editor mobile/lib/notes/pictures   # nothing
test ! -e mobile/lib/sync/relative_time.dart       # exits 0
grep -n "slice: sync" mobile/doc/slices/editor/meta.yml mobile/doc/slices/pictures/meta.yml   # nothing
grep -n "each other" mobile/doc/slices/sync/sync.md   # nothing
git diff --stat -- mobile/test                     # only relative_time_test.dart's move
cd mobile && fvm dart format --set-exit-if-changed .
cd mobile && fvm flutter analyze                   # no issues
cd mobile && fvm flutter test                      # all green
```

Plus the Acceptance Criteria in `10-description.md`, read against the
pages.

## Risks

- **What a notification promises.** The presence also notifies when
  notices move, so a listener can be woken with `status` unchanged; the
  port's doc says so. `delivery_mark.dart`'s `ListenableBuilder` already
  rebuilds on those today; nothing new.
- **A page still naming `lib/sync/relative_time.dart`, or the presence
  as sync's type in the editor's or the pictures' pages.**
  `grep -rn "relative_time\|sync_presence" mobile/doc` after the edit
  shows it; each hit must be one of the registry's true edges.
