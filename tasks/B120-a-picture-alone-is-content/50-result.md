# Result — B120

## Commit

```text
fix(editor): keep a new note that holds only a picture when it closes

The discard on leaving asked only whether the title and body were
empty, so a new note given a picture and no words was trashed as
"Empty note discarded" - against ADR-0034, the old client and Keep.
A wordless new note now reads what the core holds once the picture
operation in flight has answered, and is kept when that holds any
entry. The last draw is not enough: back mid-attach decides before
the refresh that would draw the picture, which is skipped once
closing.

Closes B120
```

## Summary

`OpenNoteEditor.leave()` keeps its first synchronous run (`_left`, the
text half, `CloseNote` on the bridge before any await). After
`CloseNote`, and only for a note this screen made that shows no words,
it waits for the picture operations `_picture` has in flight, then reads
the note once and discards only when `Note.attachments` is empty. Any
entry counts whatever its delivery. A read that brings no note keeps
it: a refusal says nothing (V3); any other failure is kept as the
editor's `trouble` rather than thrown out of the `leave()` the pop
awaits — V3 extended, see the log's "Deviation". Every other leave
sends exactly today's commands. The screen, the core and the bindings
are untouched.

Where to look: `leave()`, `_holdsNoWords`, `_holdsNoPicture()` and the
three lines added to `_picture` in `open_note_editor.dart`.

## Changes

```yaml
mobile/lib/notes/editor/open_note_editor.dart:
  _picturesInFlight: one future per picture operation not yet answered,
    completed by its answer (refused, thrown or not)
  leave(): the text half named, then the wait and the read for a
    wordless new note; doc comment says a picture keeps the note
  _holdsNoWords: the text half, today's untrimmed reading (B121's line)
  _holdsNoPicture(): waits, reads; CoreRefused -> keep, any other
    failure -> keep and set trouble
mobile/test/notes/editor/open_note_editor_test.dart:
  _Core: attachments on the read, attach/remove edit them with a chosen
    delivery; a refusal for Note reads; a reply no read can have. Group
    "a picture keeps a new note on the way out": owed, tooLarge, back
    while held, no read beside CloseNote while held, no read for a note
    with words or one not made here, refused read keeps, read answered
    otherwise keeps (trouble), dispose mid-attach closes once
mobile/test/notes/editor/note_pictures_test.dart:
  _pumpMade (pushed, justCreated) and group "backing out of a note this
    screen made": picture kept silently and popped; nothing discarded
    with the snackbar; only picture deleted in the viewer discarded
    with the snackbar
mobile/doc/architecture/editor.md:
  section "A new note's pictures are read after the one in flight
    answers", trap bound to open_note_editor.dart
```

## Tests

Every test of the plan's table seen red, at 0cddf6b or under its named
mutation; the lines are quoted in `40-log.md`.

```text
cd mobile && fvm dart format .      Formatted 212 files (0 changed)
cd mobile && fvm flutter analyze    No issues found!
cd mobile && fvm flutter test       01:17 +1470: All tests passed!
cd mobile && fvm flutter test test/notes/editor/note_pictures_test.dart
  test/notes/editor/open_note_editor_test.dart   All tests passed!
  (the 12 new tests named in the output; list in 40-log.md)
git diff --stat 0cddf6b -- core/ mobile/packages/
  mobile/lib/notes/editor/note_editor_screen.dart frontend/   (empty)
grep -n "_shown.isEmpty && _shownTitle.isEmpty" open_note_editor.dart
  263:  bool get _holdsNoWords => _shown.isEmpty && _shownTitle.isEmpty;
```

The existing discard tests (`open_note_editor_test.dart` "an empty note
this screen made is discarded", "a note that was written to is kept",
"leaving twice closes it once and discards once";
`note_editor_screen_test.dart` "backing out of a note this screen made")
pass unedited.

**Emulator walk — to run in the next APK batch** (no core library in
this worktree; the core in the APK is main's, nothing Rust changed):

1. `+` for a new note, then the editor's Add → Add image → a picture
   from the emulator's gallery, no words, back: the list shows the note
   with its picture, and no `Empty note discarded` was shown.
2. Guard: a new note, back at once: `Empty note discarded`, no card.

Phone steps: none — nothing here differs on a real device, and the race
is proven by the held-answer tests.

## Documentation

`mobile/doc/architecture/editor.md` gained the section and its trap
(`cairn context` on `open_note_editor.dart` lists it). ADR-0034 and
`doc/architecture/records.md` already state the rule and are unchanged;
the shell now agrees with them.

## Follow-up

### Findings to file

- **CloseNote can overtake an attach** (worker pool): on any note, an
  attach sent just before back can be refused because the session closed
  first; the picture never goes on and nothing says so. For a new note
  the read then holds no picture and the note is discarded as empty.
- **Back during a multi-picture pick**: pictures picked but not yet sent
  when the editor leaves are thrown at a closed editor (`_picture`
  throws `StateError` once `_closed`); what the person sees for them is
  not decided.
- **"The bridge answers in the order it was asked"** — the comment on
  `_answeredCaret` in `open_note_editor.dart` claims an ordering frb's
  worker pool does not give (F149's trap).
- **`notes_list_screen_test.dart`'s fake answers `Note` with `Done`**:
  the editor it opens draws trouble instead of a note, and its new note
  is now kept on the way out rather than trashed; none of those tests
  asserts either, so the fake silently tests a broken editor.
- **B121** (whitespace is not content) edits `_holdsNoWords` only; its
  own test "a new note of spaces with a picture is kept" guards this
  rule.
