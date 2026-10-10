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

## Review round 1 — reviewer (2026-10-10)

A fresh reviewer under the lead, in the slot
`{keepclone}/agent2` at the tip `17c27e0b`, base
`7d715283` (`git merge-base main HEAD`). Exit: **accept, with one
signal**. Nothing was committed; the slot was left clean.

### Criteria

```yaml
1 the cards say what the phone was told; a test pins both:
  shown. sync_words.dart changes only the two constants, word for word
  plan row 1. sync_words_test pins both and "Not downloaded yet.";
  sync_screen_test pins both on the real SyncScreen. The four frames:
  both sentences wrap without clipping at font scale 1 and 2 (measured
  2.0x from the glyph widths), light and dark. The trashed card keeps
  "restore it and delete the picture, or delete the note forever"
2 opening such a note asks again and draws the bytes; the note leaves
  the list:
  shown. Both pins re-run under my own mutations (below), each red
3 docs and doc comments say what the line claims and that the way to
  Delete asks again; no sentence states the other device's upload as
  a fact:
  shown. git grep -i "device that added" at the tip: 6 hits, each a
  condition ("if ... is gone") or the trap saying such a sentence is
  false, or application_transfer.rs:1293 describing its own test.
  Added lines grepped for "used to|no longer|anymore|previously": none.
  The trap's facts checked against the tree: FIRST_WAIT_MILLIS 2 s,
  LONGEST_WAIT_MILLIS 4 min (transfer.rs:53,57), want_download reads
  only stall_put_off, ADR-0014 §8 "behind anything being uploaded",
  pictures.md's cache trap. cairn context sync_words.dart and
  engine.rs both list the new trap
4 gates: shown, my own runs below
```

### Gates, run at the tip

```yaml
cargo fmt --check: clean
cargo clippy --all-targets -- -D warnings: 0 warnings
cargo test --no-fail-fast: 1778 passed, 0 failed, 59 ignored
flutter_rust_bridge_codegen generate, twice: md5 of the 9 generated
  files equal across the runs; git status clean after both (0 lines)
fvm dart format .: 248 files, 0 changed
fvm flutter analyze: no issues
fvm flutter test: 2140 passed
cairn arch check: no findings
```

### Mutations, each reverted with git checkout

```yaml
A, a 404 wait holds back a drawing (want_download answers NotYetStored
  while the wanted wait stands):
  C1 red at application_transfer.rs:1642, "the drawing was answered at
  once: Now(Refused { failure: BlobNotYetStored ... })"
B, a drawing held behind an upload (take_call hands out no drawing's
  call while sync.transfer is Some):
  C1 red at application_transfer.rs:1573, take_call().unwrap() on None
C, the tile without ResizeImage (_imageOf returns a bare BlobImage):
  S1 red, "Expected: <2> Actual: <1>"
```

### S1 after the count changed

S1 still proves the plan's claim. `bytesOnServer` is set only after
backing out, so the ask that the editor makes on route pop is refused
like the first, and the RawImage can only come from an ask the second
opening makes. Under mutation C the pop makes no ask either, and the
reopen makes none: red. The extra ask on pop is the same sequence a
person goes through, so the test covers it instead of hiding it.

### Boundaries

`git diff --stat 7d715283 HEAD`: no `transfer.rs`, nothing under
`keepclone-sync/src` or `keepclone-core/src` but two doc comments, no
Status field or binding signature (messages.dart: doc only). On screen
only the two constants change.

### Signal (for the maintainer's look at row 1)

Every other line on the sync screen says "this device" (the heading
"Pictures not on this device yet", the summary, "Never synced on this
device", 10 string lines in sync_words.dart); the two new sentences say
"this phone", one line under that heading (frames). Row 1 chose the
words, so this is the maintainer's to keep or change, not a finding.

### Noticed

- The new trap binds `engine.rs` and `sync_words.dart`, as the plan
  said. Its second half ("the way out asks again first") rests on
  `transfer.rs` `want_download` and `attachment_tile.dart`, which do
  not list it in `cairn context`; C1 and S1 still go red on a change
  there.
- "So a picture now stored is drawn instead" (sync_words.dart doc,
  sync.md, attachments.md) holds when the ask reaches the server.
  Offline the tile's ask fails and the viewer's Delete is offered as
  before; the headline then says offline (plan, Risks).
- 2026-10-10 lead: review round 1 at 17c27e0b, exit accept with 1 signal (row 1 says "this phone" where the sync screen says "this device" in 10 other lines) and 2 noticed. No RFC: the screen's own vocabulary is the obvious default, so the lead changes row 1 to "this device", open to veto; one more executor round and a re-check. The reviewer ran every gate, the three mutations and its own probes in slot agent2.
- 2026-10-10 executor: review round 1 answered at f3f7fec1 (one commit on 17c27e0b, no footer; `Closes B225` stays on 17c27e0b). Both sentences say "this device"; the two words tests (and their names), the sync_words.dart and pictures_missing_section.dart docs, attachments.md (card paragraph and trap), application-api.md and mobile sync.md follow, and plan row 1 and its Risks line carry the new words. No Rust doc comment changed, so no regeneration and no core gate was run (the core diff is two .md files). dart format 0 changed, analyze clean, flutter test 2140 passed, cairn arch check no findings. Frames redrawn at f3f7fec1 into artifacts-f3f7fec1/; artifacts-17c27e0b/ removed. The reviewer's two noticed items were not in the brief and are left as they are.
- 2026-10-10 reviewer, review round 2 at f3f7fec1: exit **accept**. `git diff 17c27e0b f3f7fec1` touches 7 files, 21 lines each way, and no `.rs` file, so no Rust doc comment changed and the binding needs no regeneration. Both sentences say "this device" in sync_words.dart, in both tests and in the five docs; plan row 1 carries the same words. No changed Dart line is over 80 characters. `git grep -i "this phone"` finds none left in the sync screen's words or docs; the four hits are on other screens. fvm flutter test: 2140 passed. cairn arch check: no findings. The frames in artifacts-f3f7fec1/ at font scale 2, light and dark: both sentences wrap with no clipping. Slot left clean; nothing committed.
- 2026-10-10 lead: review round 2 at f3f7fec1, exit accept, 0 findings. No RFC. The frames for the maintainer are under artifacts-f3f7fec1/ in this directory, open to veto on row 1's words.
