# Document and test that a trashed note's text can still be selected

# Abstract

A person opens a trashed note, or a note the app locked because it
could not read or store it, and wants to copy some of its text out.
Today that works: the text can be selected and copied, though nothing
can be typed. But no test checks it and the editor's page does not say
it is meant, so a later change to the editor could take the selection
away with nothing failing.

# Context

Found in `F117`'s execution (its `50-result.md`, Findings to file, 4).
The behaviour is shipped; the gap is the page and the test.

**Keep differs on purpose.** In Google Keep a trashed note cannot be
edited and its text cannot be selected. This app keeps the text
selectable, because it can have a kept copy (a note the sync made when
two devices' edits could not be joined, ADR-0027) whose text is worth
rescuing, and Keep never has one.

"Frozen" in the differences page means the editor's other locks: the
note could not be read again, or a write was refused (editor.md's
`readRefusal` and `writeRefusal`).

```yaml
read at: 9436ff80 (main)
the code - selection works today:
  mobile/lib/notes/editor/note_editor_screen.dart:
    386     _editable = acceptsEdits && !finishing
    751     readOnly = !_editable, passed to every field (777-817)
    840-857 _takingTaps: on a trashed or unreadable note a Listener,
            "not a gesture: it never enters the arena, so selecting
            and scrolling a locked note still work"
  the three fields are plain TextFields with readOnly and no
  enableInteractiveSelection, so Flutter's default (selection on)
  holds:
    note_body_field.dart:37, note_title_field.dart:79,
    widgets/checklist_row.dart:217 (a checklist row's text)
the pages:
  doc/differences-from-keep.md:103-110 "A trashed or frozen note's text
    can be selected" - links editor.md with no anchor, so it lands on
    the page's top; "The current client" is wording left from the
    transition
  mobile/doc/architecture/editor.md:
    755-816 "A note in the trash is locked by the read that says so"
            - says readOnly, says nothing on selection
    943     the read lock: "a locked note still allows selection"
    1011    the write lock: the fields stay "selectable"
the tests: mobile/test/notes/editor/note_editor_screen_test.dart:141-195
  check a trashed note's fields are readOnly and a tap answers; no
  test selects text on a locked note
```

Tasks around it:

- `F124` (done, 9436ff80) puts a line under a kept copy's title in the
  editor, live on a locked note too, and keeps a tap on it from the
  lock's `Listener`. It does not touch selection. It makes the reason
  concrete: a trashed kept copy now says in the editor that it is one.
- `B202` (backlog) keeps the read and write locks from being undone by a
  late reload. It guards the text that is selected, not the selection,
  and works in `open_note_editor.dart` and another section of
  `editor.md`. Either order works.

# Goal

The editor's page says a locked note's fields stay selectable, and
why, where the differences page's link lands; and a widget test fails
if a trashed note's text stops being selectable.

# Acceptance Criteria

- `mobile/doc/architecture/editor.md`, at the trash lock, says the
  fields turn read-only but stay selectable, with the reason, and
  `doc/differences-from-keep.md`'s link lands on that place.
- In a trashed note the body text, the title and a checklist row's text
  can be selected and copied by a person's gesture, and nothing can be
  typed; a widget test shows it and fails when the selection is taken
  away.
- The mobile gate in `CLAUDE.md` is clean.

# Evidence

- `F117`'s `50-result.md`, Findings to file, 4
- `doc/differences-from-keep.md:103-110` at 9436ff80
- `mobile/doc/architecture/editor.md:755-816, 943, 1011` at 9436ff80
- `mobile/lib/notes/editor/note_editor_screen.dart:751, 840-857` at
  9436ff80
