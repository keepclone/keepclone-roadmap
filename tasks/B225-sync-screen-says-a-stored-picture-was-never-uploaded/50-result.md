# B225 result

## Commit

Committed by the executor on the task branch, with the lead's
permission (the lead took over the commit, the status changes and
`roady task review`):

```text
branch: fix/B225-sync-screen-says-a-stored-picture-was-never-uploaded
tip:    f3f7fec1, on 7d715283, two commits

17c27e0b fix(sync): say only what the server answered of a picture not stored
  (body: why the old words were false, what the card now says, the two
  pins, the docs and the regenerated binding)
  Closes B225
f3f7fec1 fix(sync): say "this device" in the not-stored card, as the
  screen does
  (review round 1; names B225 in the body, no footer)
```

## Summary

The sync screen's card for a note whose picture the server answered
"not stored" now says what this device was told, and nothing about what
the other device did:

```yaml
untrashed: "Not on the server when this device last asked. If the device
            that added it is gone, delete the picture in the note."
trashed:   "Not on the server when this device last asked. The note is in
            the trash: restore it and delete the picture, or delete the
            note forever."
```

These are plan row 1's words, a lead default open to the maintainer's
veto; they replace words the maintainer picked from F153's frames.
"This device", not "this phone", after review round 1: every other line
of the sync screen says "this device". No core code changed (row 5). Two new tests pin that the way to Delete
asks the server again first (row 2). The docs and the `Status` field's
doc say the list is the last answer; the binding was regenerated for
that doc.

## Acceptance Criteria

```yaml
1 the cards say what the phone was told, and when; a test pins both:
  pass. sync_words_test "a note whose picture the server did not hold
  when this device last asked says that ..." pins both sentences and
  "Not downloaded yet."; sync_screen_test's two not-stored tests pin
  both on the real SyncScreen. Against the base words they fail (the
  constants they compare differ). Frames below
2 opening such a note asks again, after a failed load, inside the 404
  wait, whatever this phone uploads; bytes there are drawn and the note
  leaves the list:
  pass. Core: application_transfer.rs
  a_drawing_asks_again_for_a_picture_told_not_stored_and_lands_it.
  Shell: note_pictures_test.dart "opening a note listed as not stored
  asks for its picture again, though a load of it failed, and draws the
  bytes that came". Both green at the base (pins, as the plan
  expected) and red under a mutation of their premise (40-log.md,
  "The pins"); the core one 20 of 20 green
3 the docs say what the line claims and that the way to Delete asks
  again; no sentence states the other device's upload as a fact:
  pass. attachments.md has a new trap heading "The not-stored list is
  the last answer, not what the account holds now" binding engine.rs
  and sync_words.dart (cairn context sync_words.dart lists it);
  application-api.md, the Status field doc and mobile sync.md updated.
  `git grep -i -e "not uploaded by" -e "has not uploaded it" -e "who
  has it"` over core, mobile/lib, mobile/doc and doc: 9 hits at
  7d715283, 2 at the tip. The two left: blobs.rs:300 ("a picture whose
  device has not uploaded it yet and one whose device never will answer
  alike", no claim about one picture, outside the Boundaries) and
  attachments.md:482, which says such a sentence is false. The base's
  line-wrapped claim in messages.rs (and its generated Dart) is gone
  too (see the binding diff)
4 clippy and analyze clean, tests pass, regenerating changes nothing:
  pass. Counts under Tests
```

## Changes

```yaml
mobile/lib/sync/sync_words.dart: the two sentences and their doc,
  which says why the words claim only the answer
mobile/lib/sync/widgets/pictures_missing_section.dart: class doc
core/crates/keepclone-core/src/application/messages.rs: the doc of
  notes_with_pictures_not_stored
mobile/packages/keepclone_core/lib/src/rust/.../messages.dart: the
  same doc, regenerated
core/crates/keepclone-core/src/account/attachments.rs: doc of not_stored
core/crates/keepclone-sync/tests/attachments.rs: two test docs
core/crates/keepclone-core/tests/application_transfer.rs: C1
mobile/test/notes/editor/note_pictures_test.dart: S1; the fake note
  can answer bytes once they "reach the server", and counts asks
mobile/test/sync/sync_words_test.dart, sync_screen_test.dart: W1
core/doc/architecture/attachments.md: the card's words; new trap
  section
core/doc/architecture/application-api.md: the field's entry
mobile/doc/architecture/sync.md: the not_stored row and the paragraph,
  heading included
mobile/doc/architecture/pictures.md: one sentence, the tile asks again
  when the note opens
```

## Tests

```yaml
at 17c27e0b (the change):
core:
  cargo fmt --check: clean
  cargo clippy --all-targets -- -D warnings: clean
  cargo test --no-fail-fast: 1778 passed, 0 failed, 59 ignored
  C1 alone, 20 runs: 20 green
binding:
  flutter_rust_bridge_codegen generate, three runs; md5 of the
  generated files equal after the second and after the third. Only
  messages.dart's doc moved; mobile/.fvmrc untouched
mobile:
  fvm dart format .: 0 changed
  fvm flutter analyze: no issues
  fvm flutter test: 2140 passed
cairn arch check: no findings
at f3f7fec1 (review round 1, words and docs only):
  fvm dart format .: 0 changed
  fvm flutter analyze: no issues
  fvm flutter test: 2140 passed
  cairn arch check: no findings
  no Rust source or doc comment changed (the core diff is two .md
  files), so no core gate and no regeneration was run again
not run (plan): backend suite, wasm build, tool/measure, a device
```

## Frames for the maintainer

Drawn at the tip `f3f7fec1` by a throwaway widget test over the real
`SyncScreen` on the fake core, `AppTheme` light and dark, Roboto and
Material Icons from the pinned SDK's cache, 412 logical wide at 2x;
the test was deleted and never committed. One untrashed not-stored
card, one plain missing card, one trashed not-stored card.

```yaml
light:              {keepclone}/roadmap/tasks/B225-sync-screen-says-a-stored-picture-was-never-uploaded/artifacts-f3f7fec1/not-stored-light.png
dark:               {keepclone}/roadmap/tasks/B225-sync-screen-says-a-stored-picture-was-never-uploaded/artifacts-f3f7fec1/not-stored-dark.png
light, font scale 2: {keepclone}/roadmap/tasks/B225-sync-screen-says-a-stored-picture-was-never-uploaded/artifacts-f3f7fec1/not-stored-light-font-2x.png
dark, font scale 2:  {keepclone}/roadmap/tasks/B225-sync-screen-says-a-stored-picture-was-never-uploaded/artifacts-f3f7fec1/not-stored-dark-font-2x.png
```

The folder is ignored by this directory's new `.gitignore`
(`artifacts-*/`), as F153's frames were.

## Documentation

Updated as listed under Changes. Left alone: `blobs.rs:300` (outside
the Boundaries, and no claim about one picture); the scenario
comment in `application_transfer.rs:1293` ("once the device that added
it uploads it"), which is true of the test it describes.

## Follow-up

None filed. The plan's Risks stand: no age on the line, and a refusal
other than 404 (a proxy's 403) still reads as "not on the server".

## Noticed

- The editor's tile asks the core once more while its route is popped,
  after a failed load: the evicted load is resolved again by the
  leaving tile. Harmless (one extra ask), seen while writing S1.
