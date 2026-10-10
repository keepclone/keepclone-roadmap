# B225 log

## Execution (2026-10-10, under a lead)

Worked in the slot `{keepclone}/agent2`, branch
`fix/B225-sync-screen-says-a-stored-picture-was-never-uploaded` cut
from `7d715283` (main). The plan was prepared at `6f0ea8a6`; what
landed since (U011, T055) touched `attachments.md` and
`keepclone-sync/tests/attachments.rs` in other sections only. The
lead took over the status changes and the commit; no `roady task`
command was run.

### The plan's assumptions, checked against `7d715283`

```yaml
download_start consults only stall_put_off:
  held. transfer.rs want_download: is_address, then stall_put_off,
  then the wanted entry with or_insert; no 404 wait is read
a drawing's answer restates the status:
  held. C1 sees StatusChanged last among the events of the drawing's
  arrival, and the status read after lists no note
the tile loads through ResizeImage(BlobImage), and a failed load
leaves nothing in the cache a new tile is handed:
  held. attachment_tile.dart _imageOf; S1 goes red when _imageOf
  returns a bare BlobImage
"Open note" opens the note's editor:
  held. row_card.dart OpenNoteButton pushes NoteEditorScreen with the
  presence
the two sentences are read only through pictureMissingSentenceFor and
pinned only in sync_words_test.dart and sync_screen_test.dart:
  held (grep of mobile/lib and mobile/test)
B165 adds tests to application_transfer.rs:
  B165 is now `ready`, not `backlog`; it has not landed, so nothing to
  rebase on
```

### The pins, at the base and under mutation

Both pins were written before any other change and were green with
the base code. Each was then seen red under a mutation of its premise,
and each mutation was reverted:

```yaml
C1 a_drawing_asks_again_for_a_picture_told_not_stored_and_lands_it:
  base: green
  mutation 1: want_download answers NotYetStored while the 404 wait
    stands -> red ("the drawing was answered at once: ...
    BlobNotYetStored")
  mutation 2: take_call hands out no drawing's call while a transfer
    call is out -> red (no call to take)
  random ids: 20 runs, 20 green
S1 "opening a note listed as not stored asks for its picture again":
  base: green
  mutation: _imageOf returns BlobImage without ResizeImage, so a
    failed load stays in the image cache -> red (asks 1, expected 2)
```

S1's first draft counted two asks in all and failed at the base with
three. The editor's tile re-asks once more while the route is popped
(the failed load was evicted, and the leaving tile rebuilds). The test
now counts the asks the second opening makes, against the count after
backing out.

### Small things done beside the plan

- `keepclone-sync/tests/attachments.rs:1727`, named in the plan as doc
  only, was reworded too: "The device that added it uploads it after
  all" became "The picture reaches the account after the 'not
  stored'".
- `pictures.md`'s RFC008 paragraph did not repeat the claim; one
  sentence was added saying the tile asks again when the note opens,
  since that is the half S1 pins.
- `keepclone-sync/src/blobs.rs:300` says a picture not yet uploaded and
  one never uploaded "answer alike". That is no claim about one
  picture, and the path is outside the Boundaries; left as is.

### Frames

Drawn at the tip `17c27e0b` by a throwaway widget test over the real
`SyncScreen` on the fake core: `AppTheme` light and dark, Roboto and
Material Icons from the pinned SDK's cache, 412 logical wide at 2x.
The test was deleted and never committed. The frames are in
`artifacts-17c27e0b/`, ignored by this directory's new `.gitignore`,
as F153's were.
