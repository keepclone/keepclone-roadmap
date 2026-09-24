# Plan — B120 Keep a new note holding only a picture when its editor closes

Prepared at `0cddf6b`. Line numbers are at that commit.

## Analysis

Ranked by how much each bears on the change.

```yaml
1 the rule (the defect):
  mobile/lib/notes/editor/open_note_editor.dart:
    239-251 leave(): _left, then
    244     discarding = justCreated && _shown.isEmpty && _shownTitle.isEmpty
    246     await _closeSession()        # CloseNote, sent before the first await
    247-249 if discarding: _core.trash(noteId)
    233-238 the doc comment: "neither a title nor a body is discarded"
  nothing on the note's pictures is read; the getter is there:
    180-183 List<CardAttachment> get attachments => _note?.attachments
  mobile/lib/notes/editor/note_editor_screen.dart:
    188-202 _leave(): awaits editor.leave(), then 'Empty note discarded'
            (199) when it answered true, then pops
    141     dispose(): unawaited(_editor.leave()) - the path with no back

2 why the last draw is not enough (the race):
  open_note_editor.dart:
    1356-1383 _picture(): the edit awaited, then refresh() (1381), which
              is what puts the new picture on _note
    1265-1283 refresh(): returns without drawing once _closed (1268)
    260-266   _closeSession(): sets _closed
  -> back pressed while an attach is in flight: leave() decides from a
     _note without the picture, and the refresh that would have drawn it
     returns early because the session is closing. The note is trashed
     with its picture and the screen says it was empty.
  and a read of the note sent beside CloseNote is not ordered after the
  attach either: every dispatch is an frb call on the worker pool
  (mobile/lib/core/bridge_core_client.dart:66-71, core/bindings/flutter/
  src/actor.rs dispatch; F149's trap, mobile/doc/architecture/
  notes-list.md:699-703). Only an awaited answer orders two commands.

3 the wire already carries it (no message change):
  mobile/packages/keepclone_core/.../application/messages.dart:
    1307-1308 Note.attachments: List<CardAttachment>, "Empty rather than
              absent on a note holding no picture"
    164-186   CardAttachment.delivery - a mark on an entry, never a
              reason to leave one out (Delivery, 753-765: delivered,
              owed, tooLarge)
  mobile/lib/core/core_editor.dart:28-34 note(noteId), already typed
  core/crates/keepclone-core/src/application/editor.rs:111-134
    read_note: no session check; undelivered only marks entries
  core/crates/keepclone-core/tests/application_editor.rs:208-209
    "A note no session holds answers 0" - a read after CloseNote answers

4 the rule this restores:
  doc/adr/0034-attachments-are-a-list-on-the-note-record.md:175-180
    "a note carrying one attachment and nothing else is not empty ...
    closing the editor that created it does not discard it"
  doc/architecture/records.md:124-127, the same sentence
  frontend/lib/notes/domain/note_content.dart:16-35 holdsContent: title
    (trimmed), body text (trimmed), or hasAttachment
  frontend/lib/notes/domain/note_service.dart:792-808 _discardIfEmpty:
    "What it holds is read here rather than taken from the editor"

5 not bearing on the discard:
  B112 (6103f86): an attach commits outside undo, so a fresh note given
    a picture answers can_undo false. leave() reads neither can_undo nor
    the history, so nothing here depends on it.
  F149 (0cddf6b): the label from a view is added before the editor
    opens; leave() never read labels and still does not.
```

Keep: a note holding only a photograph is a note (the bottom bar's
image entry makes exactly that); backing out of a note with nothing in
it says "Empty note discarded". That is the rule the old client
shipped and ADR-0034 records.

## Implementation Strategy

`leave()` keeps its shape and its first synchronous run: `_left`, the
text half, `CloseNote` on the bridge before any await. What changes is
what a **new note holding no words** is asked before it is trashed:

1. The text half becomes a named getter, the words the fields show —
   `_shown` and `_shownTitle` as today, untrimmed. This is the line
   `B121` edits, and nothing else in `leave()` needs to move for it.
2. After `CloseNote`, and only for a new note holding no words, the
   editor waits for the picture operation in flight — an attach or a
   remove sent by `_picture` and not yet answered — and then reads the
   note from the core once. The read is sent after the answer it waits
   for, so it is ordered after that write whatever the worker pool does.
3. The note is kept when that read holds any attachment, whatever its
   `delivery`; trashed as today when it holds none. A read the core
   refuses (the note is gone) trashes nothing and says nothing.
4. A note with words, and a note this screen did not create, send no
   read and wait for nothing: the path they take is today's, command
   for command.

**Rejected on the way:**

| Shape | Why not |
|---|---|
| Decide from the `attachments` getter (the last draw) | Right in every case but one, and that one is the defect's own: back during an attach decides from a `_note` without the picture, and the refresh that would draw it returns early once closing (`refresh`, 1268). The picture goes to the trash with "Empty note discarded" on it. |
| Read the note beside `CloseNote`, before the first await | Keeps the dispose path trivially safe, but the read is not ordered after an attach in flight: each dispatch runs on frb's worker pool. The fake answers in order and would pass it. |
| Wait for the picture before `CloseNote` | Breaks the dispose path: `dispose()` sets `_closed` right after calling `leave()` (278-280), so a `CloseNote` behind an await is never sent (trap "A session is closed by leaving, and by nothing else"). |
| Count answered attaches in the shell | A second record of what the note holds, kept beside the core's; a remove, a refusal and an undo each have to keep it true. The read is one command on a path taken only by a textless new note. |

## Files to Modify

```yaml
mobile/lib/notes/editor/open_note_editor.dart:
  leave(): the text half named; the wait and the read for a textless
    new note; its doc comment says a picture keeps the note
  _picture(): leaves something leave() can wait on while it is in flight
mobile/test/notes/editor/open_note_editor_test.dart:
  the editor's tests over _Core/_Holding (_Core's Note read answers
  attachments; its edits put a picture on and take it off)
mobile/test/notes/editor/note_pictures_test.dart:
  the screen's tests: its _Note fake already attaches and removes; a
  pushed, justCreated pump beside _pump
mobile/doc/architecture/editor.md:
  one section, a heading stating the claim and a trap block binding
  open_note_editor.dart: what keeps a new note, and why it is read after
  the picture in flight is answered and not taken from the last draw
```

`note_editor_screen.dart` does not change: the snackbar already follows
`leave()`'s answer.

## Task Checklist

1. Baseline: the done gate at the branch's base, output kept.
2. Tests first, each seen red against `0cddf6b` before the change and
   its mutation named in the log (the reviewer repeats it):

   | Claim | Where | Red at 0cddf6b / mutation that turns it red |
   |---|---|---|
   | A new note given a picture from the gallery and no words, then backed out of, is not trashed, shows no `Empty note discarded`, and the route pops | `note_pictures_test.dart` | red today; mutation: restore line 244 as the whole rule |
   | A new note given nothing, backed out of, is trashed and says `Empty note discarded` | `note_pictures_test.dart` (pushed pump) | green today (guard); mutation: keep every new note |
   | A new note whose only picture was deleted in the viewer before back is trashed and says so | `note_pictures_test.dart` | green today (guard); mutation: keep a note that was ever given a picture |
   | A new note whose only picture is not yet delivered (`owed`, and `tooLarge`) is kept | `open_note_editor_test.dart` | red today; mutation: count only `Delivery.delivered` |
   | Back while an attach's answer is held: no `Trash`, `leave()` answers false once released | `open_note_editor_test.dart` (`_Holding` withholds the edit) | red today; mutation: decide from the `attachments` getter |
   | While an attach's answer is held, no `Note` read follows `CloseNote`; it follows the release | `open_note_editor_test.dart` | red with the read sent beside `CloseNote`; mutation: drop the wait |
   | Leaving a new note with words, and leaving a note this screen did not create, sends no `Note` read after `CloseNote` | `open_note_editor_test.dart` | green today (guard); mutation: read on every leave |
   | A refused read at leaving trashes nothing and answers false | `open_note_editor_test.dart` | red today (today trashes); mutation: treat a refusal as "no pictures" |
   | `CloseNote` is still sent once, before `leave()`'s first await, on the dispose path with an attach in flight | `open_note_editor_test.dart` | green today (guard); mutation: move the wait above `_closeSession()` |

3. The change in `open_note_editor.dart` (strategy above).
4. The existing discard tests (`open_note_editor_test.dart:1012-1036`,
   `note_editor_screen_test.dart:386-409`, "leaving twice closes it
   once and discards once" at 437-448) stay green unedited.
5. `mobile/doc/architecture/editor.md`: the section and its trap.
6. `fvm dart format .`, then the done gate.
7. Emulator walk (below); frames under the screenshots directory.

## Boundaries

- **`CloseNote` stays on the bridge before `leave()`'s first await.**
  `dispose()` (278-285) depends on it; the trap "A session is closed by
  leaving, and by nothing else" binds this file.
- **The text half keeps today's reading** — `_shown.isEmpty &&
  _shownTitle.isEmpty`, no trim, no checklist special case. That is
  `B121`'s, and B120 only gives it a name.
- **No core, binding or message change.** `Note.attachments` is on the
  wire; `packages/keepclone_core/` is generated and not edited.
- **No change to `refresh()`'s closed gate** (1268) or to `_picture`'s
  refusal handling (1356-1390): the wait observes the operation in
  flight, it does not change what the operation does.
- **A note with words, or one this screen did not create, takes today's
  path command for command** — no read, no wait. Existing tests that
  count commands must not need editing.
- **`note_editor_screen.dart` is untouched**: the snackbar's sentence
  and its queueing (a filed finding, F149 review) are not this task's.
- **Labels, pin, archive and colour stay not-content** (`F006`).
- **Back during a multi-picture pick, and `CloseNote` overtaking an
  attach on an existing note, stay as they are** — findings, not scope.
- `frontend/` is read, not edited.

## Definition of done

```sh
cd mobile && fvm dart format .                        # no changes after the pass
cd mobile && fvm flutter analyze                      # No issues found!
cd mobile && fvm flutter test                         # All tests passed!
cd mobile && fvm flutter test test/notes/editor/note_pictures_test.dart test/notes/editor/open_note_editor_test.dart   # the new tests named in the output, green
git diff --stat 0cddf6b -- core/ mobile/packages/ mobile/lib/notes/editor/note_editor_screen.dart frontend/   # empty
grep -n "_shown.isEmpty && _shownTitle.isEmpty" mobile/lib/notes/editor/open_note_editor.dart   # one hit, inside the named text-half getter
```

Plus, not mechanical:

- each test in the checklist's table recorded red (or its mutation
  red) in `40-log.md`, with the mutation;
- the emulator walk: `+` for a new note, then the editor's Add → Add
  image → a picture from the emulator's gallery, no words, back: the list shows the note with its
  picture, and no `Empty note discarded` was shown. And the guard: a
  new note, back at once: `Empty note discarded`, no card. No Rust
  change, so the core library in the APK is main's. No phone step:
  nothing here differs on a real device, and the race is proven by the
  held-answer test, not by a hand.

## Risks

- **The pop waits for the picture in flight.** Back during an attach
  holds the route until the attach and one read answer — the same kind
  of wait as today's `CloseNote` await. Shown by the held-answer test;
  a hung core holds the pop, as it already does on `CloseNote`.
- **`CloseNote` can overtake the attach itself** (worker pool): the
  attach is then refused, the read holds no picture, the note is
  discarded as empty — consistent with what the core holds, but the
  picture never went on and nothing says so. The same race exists on
  any note; it is filed, not fixed here.
- **The read after `CloseNote`** answers view 0 and a history with no
  session (editor.rs doc comment says "asked of an open note"). Only
  `attachments` is read from it; shown by the core's own
  `application_editor.rs:208-209` and by nothing in the shell's fake,
  which answers any read. If the core ever refuses it, the refusal path
  keeps the note — the safe side.
- **`B121` lands second** and edits only the named text half; if it
  lands first, this task rebases onto its getter and adds the picture
  half after it.

## Open to veto (defaults taken)

| # | Question | Default | Alternative |
|---|---|---|---|
| V1 | What the picture half reads | A read of the note after the picture operation in flight has answered | The `attachments` getter (last draw): simpler, but back mid-attach trashes the picture as "empty" |
| V2 | Which pictures count | Any entry of `Note.attachments`, whatever its `delivery` (owed and tooLarge included) | Delivered only: a picture waiting to go out would discard its note |
| V3 | A read the core refuses at leaving (note gone) | Trash nothing, say nothing | Trash anyway (refused too, harmlessly) and show the sentence |
| V4 | Who pays the read | Only a new note with no words; every other leave is today's, command for command | Every leave reads (simpler branch, one more round trip per close) |
| V5 | Where the screen tests go | `note_pictures_test.dart`, whose fake attaches and removes; `note_editor_screen_test.dart`'s fake has no pictures | Teach `note_editor_screen_test.dart`'s `_Note` pictures |
| V6 | The doc | One section with a trap in `mobile/doc/architecture/editor.md` | Only the `leave()` doc comment |

## Seams with B121

`B121` (whitespace is not content) changes only the named text-half
getter this task introduces: `trim()` both halves, and whatever the
checklist rows need. It does not touch the wait, the read or the
picture half. Its criterion "B120's rule still holds" wants one test of
its own: a new note of spaces with a picture is kept.
