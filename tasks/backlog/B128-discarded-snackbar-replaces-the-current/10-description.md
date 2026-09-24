# Say Empty note discarded at once, not after the editor's last snackbar

# Abstract

Leaving an empty new note says `Empty note discarded` through a bare
`showSnackBar`. Flutter queues a snackbar behind the current one, so
when another sentence is on screen - a refused label on a note made in
a label's view is the case found - the discard waits for it to time
out and then appears on the list, late and out of context. Every other
sentence the editor and the list say removes the current snackbar
first.

# Context

Found in `F149`'s review, 2026-09-24/25.

```yaml
mobile, at 0cddf6b:
  lib/notes/editor/note_editor_screen.dart:
    188-202 _leave: discarded ->
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('Empty note discarded')))
      then Navigator.pop
    340-345 _say: removeCurrentSnackBar()..showSnackBar(...) - the
      editor's own pattern, not used here
  lib/notes/list/notes_list_screen.dart:
    340-351 _labelTheNewNote: a refused AddLabel on the note just made
      in a label's view is said before the editor is pushed ("so it
      shows over the editor"), '1 note could not be labelled. Try
      again.'
    455-462 _say: removeCurrentSnackBar, persist: false
  test/notes/list/notes_list_new_note_test.dart:300-314 and
  test/notes/editor/note_editor_screen_test.dart:394, 407: the
    discard sentence is asserted with nothing else on screen
```

The messenger is the app's, shared by the list and the editor, which
is why a sentence said in one is still current when the other speaks.

`B120` and `B121` change when `_leave` discards (a picture, and
whitespace); this changes only how it is said. Neither waits on the
other.

# Goal

The discard is said the moment the editor closes, whatever was on
screen before.

# Acceptance Criteria

- With another snackbar current, leaving an empty new note replaces it
  with `Empty note discarded` at once.
- A widget test: a refused label on a note made in a label's view,
  then back with nothing written, shows the discard sentence without
  waiting out the refusal; seen red first.
- `cd mobile && fvm flutter analyze` and `fvm flutter test` are clean.

# Evidence

- Source: `F149`'s review, 2026-09-24/25.
- `mobile/lib/notes/editor/note_editor_screen.dart:188-202, 340-345`
  (at 0cddf6b)
- `mobile/lib/notes/list/notes_list_screen.dart:340-351, 455-462`
