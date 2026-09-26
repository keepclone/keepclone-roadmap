# Plan — B132

## Analysis

At e185e52 a pick is two phases with no link to the editor's way out:

```text
SD  today: back during a pick of three, note with words

person  screen     addPictures          OpenNoteEditor         core
  | Add image ──▶ picker.pickFromGallery()
  |   (system picker; picker closes; image_picker still resizing)
  | back ──▶ _leave ─────────────────▶ leave(): _closeSession
  |                                    _closed = true ── CloseNote ──▶
  |          ◀── pop ─────────────────
  |               ◀── [p1, p2, p3]
  |                   attach p1 ──────▶ _picture: _closed
  |                                     throw StateError  (x3)
  |                   severe x3; `context.mounted` false: nothing said
```

Back between two attaches is the same with `p1` on the note and `p2`,
`p3` thrown. For a wordless new note, `leave()` waits only for the one
picture in flight (`_picturesInFlight`), then reads, so the discard can
see `p1` and never `p2`, `p3`. File:line list in `10-description.md`.

What is already true and is kept: `_closeSession` sends `CloseNote`
once (`_sessionClosed`); `BridgeCoreClient` hands the core one command
at a time (B130), so a `CloseNote` sent after an attach reaches the core
after it; the screen's pop already waits for `leave()`.

## Implementation Strategy

The pick becomes something the editor's way out waits for, as the old
client's `settleBehind` made its settle wait for the whole pick.

```text
SD  decided: back during a pick of three (defaults open to veto)

person  screen     addPictures          OpenNoteEditor         core
  | Add image ──▶ holdLeaveFor(pick) ─▶ picks = {pick}; bar shows
  |              messenger taken
  |   (system picker; back there cancels: [] and the hold ends)
  |               ◀── [p1, p2, p3]
  |                   attach p1 ──────▶ _picture ── Edit ─────────▶
  | back ──▶ _leave ─────────────────▶ leave(): finishing (no draw,
  |                                    no keystroke), waits for picks
  |                   attach p2, p3 ──▶ sent: the pick is held ────▶
  |                   sentence, if any refused, via the messenger
  |                   hold ends ───────▶ [new, no words: read]
  |                                    CloseNote ─────────────────▶
  |          ◀── pop                   bar gone; three on the note
```

Rejected on the way:

- **Drop the rest and say "N pictures were not added"** (the task's
  (b)). The person chose them; a camera photo is the only copy; neither
  Keep nor the old client loses them.
- **Pop at once and finish behind the list** (the old client's shape).
  Kept as the veto alternative: the editor would have to outlive its
  `dispose` for the length of a pick, the pop would stop waiting for
  `leave()` on one path only, and a pick queued in Dart dies with the
  isolate if back at the root finishes the activity (B130's trade).
  Holding the route keeps the one way out this editor already has.
- **Block back outright while a pick is out.** Same wait as the chosen
  shape, but the gesture does nothing; the chosen shape takes the
  gesture and finishes it.
- **Leave waits only for the attaches** (register after the picker
  answers). Misses the first window, the resize after the system picker
  closes, where back is most likely because nothing is on screen yet.

## Files to Modify

```yaml
mobile/lib/notes/pictures/attach_pictures.dart:
  a type for "the note does not take this picture" that the attach
    callback may throw (e.g. NoteTakesNoPictures); _attachOne answers
    it as not said and not severe; attachPictures' doc names it as the
    callback's one expected throw. whatDidNotGoOn unchanged
mobile/lib/notes/editor/open_note_editor.dart:
  holdLeaveFor(Future<void> pick) -> bool: false once the way out has
    begun or the note takes no edits; while any pick is held, a getter
    the screen draws the bar from (notifies on change)
  _picture: throws the new type instead of StateError, and only where a
    picture cannot go on: the note takes no edits, CloseNote was sent,
    or the screen is finishing with no pick held
  leave(): with a pick held and the note not gone, marks the screen as
    finishing, waits for every held pick and picture operation, then
    takes today's path (wordless new note: read, close, discard rule;
    otherwise CloseNote). With no pick held: unchanged
  a picture answered while finishing asks no read for a draw
  attachPicture's doc: what it throws now, and when
mobile/lib/notes/editor/note_pictures.dart:
  addPictures: takes the ScaffoldMessenger before its first await;
    holds the editor's leave for the whole pick (ask, decode, attach,
    sentence) and releases it in `finally`; does not ask the picker
    when the hold is refused; says every sentence through that
    messenger, mounted or not; _say takes the messenger
mobile/lib/notes/editor/note_editor_screen.dart:
  AppBar.bottom: a LinearProgressIndicator while the editor holds a
    pick, colours from the scheme
mobile/test/notes/pictures/attach_pictures_test.dart:
  the new type: not counted, not logged severe, the next picture still
    tried
mobile/test/notes/editor/open_note_editor_test.dart:
  leave with a held pick (see Tests)
mobile/test/notes/editor/note_pictures_test.dart:
  _Picker can hold its answer; _Note can hold an attach's answer and
    answers in send order; an Edit after CloseNote is refused
    NoteNotOpen, as the core refuses it; the groups below
mobile/doc/architecture/editor.md:
  new section beside B120's: "Back waits for the pick the person
    made", trap binding open_note_editor.dart and note_pictures.dart;
    B120's section says the read waits for the pick, not the one
    picture in flight (heading and body)
mobile/doc/architecture/pictures.md:
  "Bringing a picture in": the bar, the hold, the sentence said over
    whatever screen is up, the not-taken outcome
```

## Task Checklist

1. Baseline: `fvm flutter test` green at the base; note the count.
2. Fakes first: the picker and the note fake in `note_pictures_test`
   can hold an answer; the note fake answers in send order and refuses
   an `Edit` or `Note` once `CloseNote` was answered. Existing tests
   stay green on the new fakes.
3. Write the tests of the table below; see the "fails at base" ones
   red at e185e52.
4. `attach_pictures.dart`: the not-taken type and its handling.
5. `open_note_editor.dart`: the hold, the gate, `leave()`.
6. `note_pictures.dart`: the hold around the whole pick, the messenger.
7. `note_editor_screen.dart`: the bar.
8. Docs: `editor.md` (new section, B120's section), `pictures.md`.
9. `grep` the diff for leftovers: `StateError('the note takes no
   edits')`, "while the picker was open", `context.mounted) _say`.
10. Gate; emulator step; `50-result.md`.

### Tests (claims; the mechanism is the executor's)

```yaml
note_pictures_test (widget):
  back with the first of three attaches held:          # fails at base
    the route is still up until the third answers; then popped, the
    note holds three pictures, CloseNote after the third Edit, no
    snackbar, nothing logged severe
  back while the picker has not answered:              # fails at base
    once it answers with three, all three go on, then CloseNote, then
    the pop
  back, then the second refused too large:             # fails at base
    "That picture is too large to attach." is shown after the pop
  a new note with no words, three picked, back mid-pick: # fails at base
    kept with three pictures, no "Empty note discarded"
  the same with all three refused:
    discarded, and "Empty note discarded" is said
  the bar: shown while a pick is out, gone after its last answer
  trashed elsewhere while a pick is out:
    the rest are not sent, nothing about the pictures replaces the
    trash sentence, nothing logged severe
  every existing group ("bringing a picture in", "backing out of a
    note this screen made", "what goes to the log") unchanged
open_note_editor_test (unit, its _Core):
  leave with a pick held sends no CloseNote until the pick completes;
    pictures of that pick sent after leave began reach the core
  holdLeaveFor answers false once leave began; a picture after
    CloseNote throws the not-taken type, never StateError
  leave with no pick held: the commands of today, for both paths
attach_pictures_test:
  the not-taken throw is neither counted nor logged severe; the
    pictures after it are still tried
```

## Boundaries

- **No core change**, none needed: every picture is an `AttachPicture`
  over a session that is still open, and the order is B130's client's.
  `git diff e185e52 -- core/ mobile/packages/` stays empty.
- `mobile/lib/core/bridge_core_client.dart` untouched.
- `leave()` with **no pick held** sends exactly today's commands on both
  paths (B120's tests pass unedited).
- `_closeSession`'s once-only `_sessionClosed` flag unchanged (T082).
- `leave()`'s answer to a second call (`_left` -> false, so a second
  back pops at once) unchanged: the pick then finishes behind the pop
  and its sentence still reaches the messenger. Filed as a finding, not
  fixed here.
- The gone path (`_closeOnceGone`, `leave()` on `_gone`) closes at once
  and waits for no pick.
- The "Empty note discarded" snackbar's bare `showSnackBar`: B128's.
- `whatDidNotGoOn` and the one-sentence rules: unchanged.
- `device_picture_picker.dart` untouched: the decode stays before the
  pick answers.
- `frontend/` is read, never edited. No new dependency.

## Definition of done

```sh
cd mobile && fvm dart format .      # 0 changed
cd mobile && fvm flutter analyze    # No issues found!
cd mobile && fvm flutter test       # all green, the new tests named
grep -n "StateError('the note takes no edits')" mobile/lib/notes/editor/open_note_editor.dart   # nothing
grep -n "context.mounted) _say(context, refusal)" mobile/lib/notes/editor/note_pictures.dart    # nothing
git diff --stat e185e52 -- core/ mobile/packages/ frontend/ mobile/lib/core/                     # empty
cairn arch check                    # no new edge (editor -> attach_pictures.dart is declared)
```

**Emulator** (the APK's core is main's; nothing Rust changes), with
three pictures in the emulator's gallery:

1. A note with words, Add image, pick three, back as soon as the picker
   closes: the bar shows, the route pops once they are on, the card
   shows three pictures, nothing said; `logcat` has no SEVERE
   `could not attach a picture`.
2. `+` for a new note, no words, the same: the card is kept with three
   pictures, no "Empty note discarded".
3. Guard: a new note, back at once: "Empty note discarded".

## Risks

- **A picker that never answers holds the way out for good.** Only a
  platform fault would do it; a second back still pops, and the session
  stays open until the pick answers. Shown by a held-forever picker in
  a test that presses back twice.
- **The hold can be seconds on a slow phone** (the resize runs before
  the pick answers). The bar is what keeps it from reading as frozen;
  the emulator step is where it is seen.
- **A sentence said over the list can replace the list's own
  snackbar.** Only a refused picture is said, and only once; the
  not-taken outcome is what keeps it off the trash and gone sentences.
- **A camera photo on a note trashed elsewhere mid-pick is lost
  unsaid** (the default above); the veto alternative says it at the
  cost of the trash sentence.
