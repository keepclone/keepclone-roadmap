# Open one new note when the list's + is tapped twice in quick succession

# Abstract

Tapping + twice quickly on the notes list can create two new notes and
open two editors stacked on each other, because nothing stops the second
tap while the first note is still being made; in a label's view the
window is wider, since a new note there is also given the label first.
Closing the first editor leaves the second, and a note written in either
is a stray extra. Found by reading the code, not seen on a device.

# Context

Found during `F149`'s preparation on 2026-09-24.

```yaml
mobile, at 1e2fb38:
  lib/notes/list/notes_list_screen.dart:
    307-327: _writeANewNote - await createNote(); if (!mounted) return;
             await _pushAndDrainOnReturn(NoteEditorScreen(...,
             justCreated: true)). No flag checked or set.
    771:     onPressed: _writeANewNote - the + button
    130, 512-526: _labelling - `if (_labelling) return;` set before
             the await, cleared in finally (_labelSelection)
    88, 631-645:  _storingLayout - the same shape (_toggleLayout)
F149 (ready): in a label's view, awaits addLabel(noteId, labelId)
  between createNote and the push - a second round trip to the core
  inside the same unguarded window. Its plan's boundaries say "No
  guard against a double tap on `+` ... it is not this task's".
```

What a person would see if it happens: two editors stacked; closing
the first leaves the second, and each is a new empty note that the
discard (`F006`, `B120`, `B121`) takes back on close - so the harm is
mostly a confusing extra back press, and a stray note when either one
is written in.

`F149` rewrites `_writeANewNote`, so this lands after it rather than
into a function about to change.

## Open questions

- How long the flag holds: until the push starts (enough to stop the
  second `createNote`), or until the editor returns (the route covers
  `+` by then anyway). Preparation picks; the existing guards release
  in `finally`.
- Whether Keep's `+` shows the same race: not checked, and not
  needed - two notes from one intent is wrong either way.

# Goal

However quickly `+` is tapped, one new note is created and one editor
is pushed until that path has finished.

# Acceptance Criteria

- A widget test taps `+` twice while the fake core holds the
  `CreateNote` reply, then releases it: the core saw one `CreateNote`
  and one `NoteEditorScreen` is on the stack.
- The same in a label's view, holding `AddLabel` instead (after
  `F149`): one `CreateNote`, one `AddLabel`, one editor.
- A `createNote` that is refused or throws releases the flag: the next
  tap creates a note.
- `cd mobile && fvm flutter analyze` and `fvm flutter test` are clean.

# Evidence

- `mobile/lib/notes/list/notes_list_screen.dart:307-327,771`
  (at 1e2fb38); the guards at `:88,130,512-526,631-645`
- `F149`'s `30-plan.md` - the rewritten function and the boundary
  that leaves the guard out
- Source: `F149`'s preparation, 2026-09-24; by reading, not reproduced
