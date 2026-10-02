# Result — B121

The branch is `fix/B121-whitespace-is-not-content`. Its tip is
`737b551`, on `main` at `2b5d1bd`. It is committed on the branch and
not pushed.

## Commit

```text
d8f2e5a test(editor): let the checklist fake refuse a read of a closed note
737b551 fix(editor): discard a new note holding only spaces or newlines
        ... Closes B121
```

## Summary

Before, leaving a new note judged its words with `isEmpty`. A note of
spaces, newlines or empty checklist rows was therefore kept as a blank
card. `_holdsNoWords` now trims both the title and the body with
Dart's `trim()`, which covers Unicode White_Space and the BOM. This is
how the old client's `holdsContent` judged a note, and how Keep does.

After that check, the path is B120's:

- wait for the picture in flight;
- read the note before `CloseNote`;
- send `CloseNote` once.

The read now decides on the words as well as the pictures. The note
is trashed only when it holds no picture and its title and body trim
to nothing. This is needed because the fields can show whitespace
while the core still holds a character: after a refused delete whose
reconcile the leave stopped, or before another device's text is
drawn. A note this screen did not make is never judged, and the
stored text is never trimmed.

## Changes

```yaml
mobile/lib/notes/editor/open_note_editor.dart:
  _holdsNoWords: trims the title and the body, and says why
  _readHoldsNothing (was _holdsNoPicture): the read decides on no
    picture and no word, trimmed; the wait and the refusal branch
    (B141's) are unchanged
  leave(), justCreated: doc comments say whitespace counts as nothing
mobile/doc/architecture/editor.md:
  the discard rule: whitespace is no word, checklist rows included;
  a marker is text; the text is judged, never trimmed; the read asks
  the words again, and why
mobile/test/notes/editor/open_note_editor_test.dart:
  group "whitespace is no word on the way out":
    - a body of spaces, newlines, a tab and a no-break space is
      discarded
    - a title of spaces is discarded
    - one visible character in the title or the body keeps the note,
      and only CloseNote is sent
    - a marker alone keeps the note
    - a note not made here is kept, and only CloseNote is sent
    - fields of whitespace while the core holds a character, in the
      body or in the title: kept
    - whitespace with a picture: kept
mobile/test/notes/editor/checklist_editor_test.dart:
  _Core refuses a Note read while no session holds the note (one of
  T083's rows, done here); a new checklist of empty and spaces-only
  rows, one ticked, is discarded
mobile/test/notes/editor/note_pictures_test.dart:
  in "backing out of a note this screen made": typing spaces and a
  newline discards the note and shows "Empty note discarded"; spaces
  and a picture keep it, and nothing is said
```

## Tests

- **Red at `63f37ef`:** the four claims the plan marks red failed.
  The failing lines are in the log.
- **Mutations:**
  - Reverting `_holdsNoWords` fails those same four.
  - Trimming the body only fails the title case.
  - Leaving out the read's word check fails both "core holds a
    character" cases.
- **Gate at the rebased tip `737b551`:**
  - `fvm dart format .`: 0 changed
  - `fvm flutter analyze`: no issues
  - `fvm flutter test`: `+1539: All tests passed!`
  - the grep for the old predicate: nothing
  - the boundary diff-stat against `2b5d1bd`: empty
- **Not run here:** the emulator step below, because a worktree has no
  core library. It ran on the dcb097b batch: *Device check* below.

## Documentation

`mobile/doc/architecture/editor.md` states the rule, including why the
read asks for the words again. There is no ADR: the rule follows
ADR-0034 and ADR-0039 as they stand.

## Deviations

- By the lead's review instruction, the method that read the pictures
  (`_holdsNoPicture`) was renamed `_readHoldsNothing` and now also
  checks the read's words. Its wait and its refusal branch are
  unchanged.
- The optional marker deviation was not taken (see Findings).

## Findings

- **The marker stays a word.** `Line` has no marker attribute. Which
  leading text counts as a marker is the core's rule (`document.md`
  D4), and `OpenNoteEditor` is documented as never deciding it. So a
  new note holding only `• ` is kept, where the old client discarded
  an empty bullet node. To treat it as empty, the shell would need a
  copy of the marker grammar, or the core would need a new answer (a
  marker span, or an "is blank" field). Neither fits in a few lines.
  The test "a list marker alone is a character, and keeps a new note"
  records the current behaviour.
- **T083 is smaller now.** The `_Core` in `checklist_editor_test.dart`
  refuses a read of a closed note, and none of that file's existing
  tests read after `CloseNote`. T083 still has the `_Note` in
  `note_editor_screen_test`, `FakeCoreClient`, and the list screens'
  fakes.

## Follow-up: the emulator step (next APK batch)

```text
1  new note from +, type spaces and a newline, back:
   "Empty note discarded", no card in the list
2  guard: new note, an "a" among spaces, back:
   a card, nothing said
```

## Device check

```yaml
date:    2026-09-27
by:      the lead's agent
build:   a debug build of main at dcb097b, APK sha256
         49ddb8285e58a70e77deacd39daff07c54d334b9d2cbab5806b97138aeb924b1
device:  emulator-5554
frames:  {keepclone}/screenshots/dcb097b
```

- **Step 1, spaces and a newline, back: PASS.** "Empty note discarded",
  and no card in the list.
  Frames: `B121-1-typed.png`, `B121-1-discarded.png`.
- **Step 2, an "a" among spaces, back: PASS.** A card holding "A" (the
  keyboard capitalised it), and nothing said.
  Frame: `B121-2-kept.png`.
