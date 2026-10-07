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
mobile, at e0c09c62 (F149 landed):
  lib/notes/list/notes_list_screen.dart:
    325-346: _writeANewNote - await createNote(); in a label's view
             await _labelTheNewNote (AddLabel); if (!mounted) return;
             await _pushAndDrainOnReturn(NoteEditorScreen(...,
             justCreated: true)). No flag checked or set.
    815:     onPressed: _writeANewNote - the + button
    131, 552-566: _labelling - `if (_labelling) return;` set before
             the await, cleared in finally (_labelSelection)
    89, 675-689:  _storingLayout - the same shape (_toggleLayout)
```

Still real at e0c09c62: nothing between the tap and the push stops a
second tap. The window is the `CreateNote` round trip, plus the
`AddLabel` one in a label's view. It likely also covers the editor's
push animation: until the new route covers the corner where `+`
sits, a tap there can still reach it. That part is read from how
Flutter routes take taps, not seen on a device.

What a person would see if it happens: two editors stacked; closing
the first leaves the second, and each is a new empty note that the
discard (`F006`, `B120`, `B121`) takes back on close - so the harm is
mostly a confusing extra back press and a second "Empty note
discarded", and a stray note when either one is written in.

Decided in preparation (2026-10-07, under the v2.1 lead; defaults
open to veto in `30-plan.md`):

- The guard holds from the tap until the editor's route returns, and
  is released in `finally` on every way out: a refusal, a throw, a
  screen gone before the push, a push that could not open, the
  editor closed. Holding it only until the push starts would leave
  the push animation open, and while the editor is up `+` is covered
  anyway, so the longer hold costs nothing.
- A tap inside the window is ignored: no message, nothing queued,
  `+` not greyed. This is how `_labelling` and `_storingLayout`
  already treat a second tap.
- Whether Keep's `+` shows the same race was not checked, and is not
  needed: two notes from one tap intent is wrong either way.

# Goal

However quickly `+` is tapped, one new note is created and one editor
is pushed until that path has finished.

# Acceptance Criteria

- `+` tapped twice while `CreateNote` has not answered makes one
  `CreateNote` and pushes one editor.
- The same in a label's view while `AddLabel` has not answered: one
  `CreateNote`, one `AddLabel`, one editor.
- Every way the path ends releases the guard: after a `CreateNote`
  that is refused, one that throws, and an editor left with back,
  the next tap makes a note and opens its editor.
- `mobile/doc/architecture/notes-list.md` says a second tap on `+`
  is ignored while a new note is being made and its editor is open.
- The mobile gate is clean: `fvm dart format .`,
  `fvm flutter analyze`, `fvm flutter test`, `cairn arch check`.

# Evidence

- `mobile/lib/notes/list/notes_list_screen.dart:325-346,815`
  (at e0c09c62); the guards at `:89,131,552-566,675-689`
- `F149`'s `30-plan.md` - the rewritten function and the boundary
  that leaves the guard out
- Source: `F149`'s preparation, 2026-09-24; by reading, not reproduced
