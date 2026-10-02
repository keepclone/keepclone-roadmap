# Result — B120

## Commit

```text
fix(editor): keep a new note that holds only a picture when it closes

The discard on leaving asked only whether the title and body were
empty, so a new note given a picture and no words was trashed as
"Empty note discarded" - against ADR-0034, the old client and Keep.
A wordless new note now waits for the picture operation in flight,
reads what the core holds while its session is still open, and only
then closes; it is kept when that read holds any entry. The last
draw is not enough (back mid-attach decides before the picture is
drawn), and a read after CloseNote is refused by the core.

Closes B120
```

## Summary

Branch `fix/B120-a-picture-alone-is-content`, one commit, tip `f39b230`,
base `3716f4d` (rebased from `0cddf6b`).

`OpenNoteEditor.leave()`:

- **A note with words, or one this screen did not make:** today's path,
  command for command — `CloseNote`, nothing else.
- **A new note with no words:** the screen is marked as finishing
  (`_closed`, synchronously: no new picture is sent, nothing is drawn),
  the picture operations `_picture` has in flight are waited for, the
  note is read **with the session still open**, then `CloseNote` is
  sent, and the note is trashed only when the read held no attachment.
  Any entry counts, whatever its delivery.
- **`CloseNote` is sent exactly once, whatever `dispose` sets**: it has
  its own flag (`_sessionClosed`), which only `_closeSession` sets, so
  `dispose`'s `_closed = true` during the wait cannot suppress it.
- **A read that brings no note keeps it**: a refusal silently (V3); any
  other failure logged SEVERE through `Logger('OpenNoteEditor')` by its
  case, not thrown — thrown, it would stall the pop and skip `CloseNote`.

**Plan revised in review (the lead's call).** The plan read the note
after `CloseNote`, on the premise that the core answers such a read. It
does not: `Command::Note` for a note no session holds is refused
`NoteNotOpen` (editor.rs `read_note` → `absorb_unseen`), so round 1
kept every empty new note in the app while the fakes, which answered
any read, stayed green. The boundary "CloseNote stays on the bridge
before leave()'s first await" became "CloseNote is sent by leave()
exactly once, whatever dispose sets". The log's "Round 2" has the
evidence, the misread line (`application_editor.rs:208-209` is the
`current_view` helper folding a refusal into 0), and the false Risks
sentence.

Where to look: `leave()`, `_holdsNoWords`, `_holdsNoPicture()`,
`_closeSession()` and the lines added to `_picture` in
`open_note_editor.dart`.

## Changes

```yaml
mobile/lib/notes/editor/open_note_editor.dart:
  _picturesInFlight: one future per picture operation not yet answered,
    completed by its answer (refused, thrown or not)
  _sessionClosed: whether CloseNote was sent; only _closeSession sets it
  leave(): today's path for a note with words or not made here; for a
    wordless new note: finishing, wait, read, CloseNote, trash if no
    attachment
  _holdsNoWords: the text half, today's untrimmed reading (B121's line)
  _holdsNoPicture(): waits, reads; CoreRefused -> keep; anything else ->
    keep, logged
  _closeSession(): sets _closed; sends CloseNote once by _sessionClosed
  _logger: Logger('OpenNoteEditor')
mobile/test/notes/editor/open_note_editor_test.dart:
  _Core: refuses Note with NoteNotOpen while no session holds the note,
    as the core does; attachments on the read, attach/remove edit them
    with a chosen delivery; a refusal for Note reads; a reply no read
    can have. Group "a picture keeps a new note on the way out": owed,
    tooLarge, back while held, nothing sent by leave while held then
    read before CloseNote, only CloseNote for a note with words or not
    made here, refused read keeps, read answered otherwise keeps and
    logs, CloseNote once whatever dispose sets
mobile/test/notes/editor/note_pictures_test.dart:
  _Note: refuses Note with NoteNotOpen while no session holds the note.
    _pumpMade (pushed, justCreated) and group "backing out of a note
    this screen made": picture kept silently and popped; nothing
    discarded with the snackbar; only picture deleted in the viewer
    discarded with the snackbar
mobile/lib/notes/editor/note_editor_screen.dart:
  the dispose comment only: leave ends the session with one CloseNote,
    for a wordless new note after its read
mobile/doc/architecture/editor.md:
  "A session is closed by leaving": CloseNote is sent once, whatever
    dispose sets; the session flag is not the screen's
  new section "A new note's pictures are read before it is closed,
    after the one in flight answers", trap bound to open_note_editor.dart
```

## Tests

Every test of the plan's table seen red, at 0cddf6b or under its named
mutation (round 1), and the round-2 shape proven against the round-1
editor with core-like fakes and under five more mutations; the lines are
quoted in `40-log.md`.

```text
On the final tree, rebased onto `3716f4d`:

```text
cd mobile && fvm dart format .      Formatted 214 files (0 changed)
cd mobile && fvm flutter analyze    No issues found!
cd mobile && fvm flutter test       01:02 +1481: All tests passed!
cd mobile && fvm flutter test test/notes/editor/note_pictures_test.dart
  test/notes/editor/open_note_editor_test.dart   All tests passed!
  (the 12 new tests named in the output; list in 40-log.md)
git diff --stat 3716f4d -- core/ mobile/packages/ frontend/   (empty)
git diff --stat 3716f4d -- mobile/lib/notes/editor/note_editor_screen.dart
  1 file, the dispose comment's hunk only
grep -n "_shown.isEmpty && _shownTitle.isEmpty" open_note_editor.dart
  279:  bool get _holdsNoWords => _shown.isEmpty && _shownTitle.isEmpty;
```

Against `0cddf6b`, the core/packages line now shows B107's 11 files,
which landed on `main` between the two bases; none is this branch's.

The existing discard tests (`open_note_editor_test.dart` "an empty note
this screen made is discarded", "a note that was written to is kept",
"leaving twice closes it once and discards once";
`note_editor_screen_test.dart` "backing out of a note this screen made")
pass unedited — the first three now against a `_Core` that refuses a
read after `CloseNote`. `note_editor_screen_test.dart`'s own `_Note`
still answers any read, which does not change its discard tests' outcome
(a new note with no attachments is discarded either way).

**Emulator walk — run on 2026-09-25, see Device check** (no core library in
this worktree; the core in the APK is main's, nothing Rust changed).
This is the first check against the real core's refusal rule, so the
guard step matters as much as the fix:

1. `+` for a new note, then the editor's Add → Add image → a picture
   from the emulator's gallery, no words, back: the list shows the note
   with its picture, and no `Empty note discarded` was shown.
2. Guard: a new note, back at once: `Empty note discarded`, no card.

Phone steps: none — nothing here differs on a real device, and the race
is proven by the held-answer tests.

## Documentation

`mobile/doc/architecture/editor.md`: the new section and its trap, and
the "A session is closed by leaving" trap reworded to the revised rule
(`cairn context` on `open_note_editor.dart` lists both). ADR-0034 and
`doc/architecture/records.md` already state the rule and are unchanged.
`note_editor_screen.dart`'s dispose comment now says what is true: `leave`
ends the session with exactly one `CloseNote`, for a new note with no
words after it has read the note. **Boundary revised (the lead's
ruling):** "note_editor_screen.dart untouched" was about the screen's
behaviour; a comment this change made false falls under "keep docs true
in the same pass". The comment is the only change in that file.

## Follow-up

### Findings to file

- **The editor fakes answered `Note` for a closed note while the core
  refuses it** — the gap that let round 1 through. Fixed in this task's
  two files; `note_editor_screen_test.dart`'s `_Note`,
  `test/support/fake_core_client.dart` and the other screens' fakes
  still answer any read.
- **`current_view` in `core/crates/keepclone-core/tests/
  application_editor.rs:208-219` folds a refusal into 0**, and its
  comment ("A note no session holds answers 0") reads as if a closed
  note answers a read.
- **A second back during the wait pops at once**: `leave()` answers
  false to the second call (`_left`), so the route pops while the first
  leave is still reading; it then trashes an empty note unmounted,
  without the snackbar.
- **CloseNote can overtake an attach** (worker pool) on a note with
  words or one not made here, where `CloseNote` is still sent at once:
  the attach is refused because the session closed first, the picture
  never goes on and nothing says so.
- **Back during a multi-picture pick**: pictures picked but not yet sent
  when the editor leaves are thrown at a finishing editor (`_picture`
  throws `StateError` once `_closed`); what the person sees for them is
  not decided.
- **"The bridge answers in the order it was asked"** — the comment on
  `_answeredCaret` in `open_note_editor.dart` claims an ordering frb's
  worker pool does not give (F149's trap).
- **`notes_list_screen_test.dart`'s fake answers `Note` with `Done`**:
  the editor it opens draws trouble instead of a note, and its new note
  is now kept on the way out (and logged) rather than trashed; none of
  those tests asserts either.
- **B121** (whitespace is not content) edits `_holdsNoWords` only; its
  own test "a new note of spaces with a picture is kept" guards this
  rule.

## Device check

```yaml
date:    2026-09-25
by:      the lead's agent
build:   a debug build of main at 26eabe0, APK sha256
         461aac5d51116b3d16fdd98ba1a854e723551fb84fd4b0cfcb24a382c685bcdd
device:  emulator-5554
frames:  {keepclone}/screenshots/26eabe0
```

The emulator's photo picker was empty, so the test picture was pushed
to `/sdcard/Pictures/` first.

- **Step 1, a picture and no words, back: PASS.** The card stays in
  Notes with its picture, and no "Empty note discarded".
  Frames: `B120-picture-only-attached.png`,
  `B120-picture-only-kept.mp4`, `B120-picture-only-kept.png`.
- **Step 2, guard, back at once: PASS.** "Empty note discarded", no
  card. Frames: `B120-guard-back-at-once.mp4`,
  `B120-guard-empty-note-discarded.png`.
