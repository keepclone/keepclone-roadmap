# Result — B121

Branch `fix/B121-whitespace-is-not-content`, tip `84cda22`, on `main`
at `63f37ef`. Committed on the branch; not pushed.

## Commit

```text
5befe9b test(editor): let the checklist fake refuse a read of a closed note
84cda22 fix(editor): discard a new note holding only spaces or newlines
        ... Closes B121
```

## Summary

Leaving a new note judged its words with `isEmpty`, so a note of
spaces, newlines or empty checklist rows was kept as a blank card.
`_holdsNoWords` now trims both halves with Dart's `trim()` (Unicode
White_Space plus BOM), as the old client's `holdsContent` did and as
Keep judges it. Everything after the predicate is B120's path
unchanged: the wait for the picture in flight, the read before
`CloseNote`, `CloseNote` once, trash only when no picture. A note this
screen did not make is never judged; the stored text is never trimmed.

## Changes

```yaml
mobile/lib/notes/editor/open_note_editor.dart:
  _holdsNoWords: trimmed title and body, with why
  leave(), justCreated: doc comments say whitespace counts as nothing
mobile/doc/architecture/editor.md:
  the discard rule's paragraph: whitespace is no word, rows included; a
  marker is text; the text is judged, never trimmed
mobile/test/notes/editor/open_note_editor_test.dart:
  group "whitespace is no word on the way out": body of spaces,
  newlines, tab, no-break space; title of spaces; one visible character
  in the title or the body (only CloseNote); a marker alone kept; a note
  not made here kept (only CloseNote); whitespace with a picture kept
mobile/test/notes/editor/checklist_editor_test.dart:
  _Core refuses a Note read while no session holds the note (a T083
  row, done here); a new checklist of empty and spaces rows, one
  ticked, is discarded
mobile/test/notes/editor/note_pictures_test.dart:
  "backing out of a note this screen made": spaces and a newline typed
  are discarded with "Empty note discarded"; spaces and a picture kept,
  nothing said
```

## Tests

- Red at `63f37ef`: the four claims the plan marks red failed (log).
- Mutation: the getter reverted fails those four; trimming the body
  only fails the title case.
- Gate: format 0 changed, analyze clean, `+1534: All tests passed!`
  (baseline 1524); the grep for the old predicate and the boundary
  diff-stat both empty.
- Not run: the emulator step below (no core library in a worktree).

## Documentation

`mobile/doc/architecture/editor.md` carries the rule. No ADR: the
decision follows ADR-0034 and ADR-0039 as they stand.

## Deviations

None from the plan. The optional marker deviation was not taken (see
Findings).

## Findings

- **The marker stays a word.** `Line` has no marker attribute; which
  leading text is a marker is the core's rule (`document.md` D4), and
  `OpenNoteEditor` is documented as never deciding it. A new note of
  `• ` alone is kept, where the old client discarded an empty bullet
  node. Treating it as empty would take either the marker grammar
  copied into the shell or a core answer (a marker span or an
  "is blank" field); neither is a few lines. Recorded by the test "a
  list marker alone is a character, and keeps a new note".
- **T083 narrows**: `checklist_editor_test.dart`'s `_Core` now refuses
  a closed read, and none of its existing tests read after
  `CloseNote`. T083's remaining fakes are `note_editor_screen_test`'s
  `_Note`, `FakeCoreClient` and the list screens'.

## Follow-up: the emulator step (next APK batch)

```text
1  new note from +, type spaces and a newline, back:
   "Empty note discarded", no card in the list
2  guard: new note, an "a" among spaces, back:
   a card, nothing said
```
