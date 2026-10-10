# Show "Empty note discarded" at once, not after the previous message

# Abstract

Leaving an empty new note shows "Empty note discarded", but if another
message is on screen it waits until that one times out. By then the
person is back on the list and the message arrives late and out of
context, for example after a label could not be added to a note made in
a label's view. One more message in the editor waits the same way: the
label sheet's "could not be read" sentence. Every other message in the
editor and the list replaces the one on screen, as Keep's do.

# Context

Found in `F149`'s review, 2026-09-24/25. Re-read at main 7a590648.

```yaml
mobile, at 7a590648:
  lib/notes/editor/note_editor_screen.dart:
    267-290 _leave: discarded ->
      messenger.showSnackBar(
        const SnackBar(content: Text('Empty note discarded')))
      over a messenger taken before the wait (B154), then the pop
    593-618 _openLabels: a failed label read ->
      ScaffoldMessenger.of(context).showSnackBar(...) - the same gap
    574-579 _say: removeCurrentSnackBar()..showSnackBar(...) - the
      editor's own pattern, used by every other sentence there
  lib/notes/list/notes_list_screen.dart:
    421-429 _labelTheNewNote: a refused AddLabel on the note just made
      in a label's view is said before the editor is pushed ("so it
      shows over the editor"), '1 note could not be labelled. Try
      again.'
    532-539 _say: removeCurrentSnackBar, persist: false
```

The messenger is the app's, shared by the list and the editor, which
is why a sentence said in one is still current when the other speaks.

Keep's messages are Android snackbars: showing a new one dismisses the
one on screen at once.

Decided (open to the lead's veto, `30-plan.md`): when a pick leaves a
new note empty and back was pressed during it, the pick's refusal is
said and the discard replaces it at once, as "Note moved to trash"
already replaces the pick's sentence on the more sheet's Delete
(`mobile/doc/architecture/editor.md`, "Back waits for the pick the
person made"). `B154`'s plan foresaw this order.

`B120` and `B121` (done) changed when `_leave` discards; this changes
only how it is said.

# Goal

The discard, and a failed label read in the editor, are said the moment
they happen, whatever was on screen before.

# Acceptance Criteria

- With another snackbar current, leaving an empty new note replaces it
  with `Empty note discarded` at once.
- A widget test: a refused label on a note made in a label's view,
  then back with nothing written, shows the discard sentence without
  waiting out the refusal; seen red first.
- With another snackbar current in the editor, a label read that fails
  replaces it with its sentence at once; tested, seen red first.
- A pick that leaves a new note empty, back pressed during it: the
  discard no longer waits out the pick's sentence, and
  `mobile/doc/architecture/editor.md` says so.
- `cd mobile && fvm flutter analyze` and `fvm flutter test` are clean.

# Evidence

- Source: `F149`'s review, 2026-09-24/25.
- `mobile/lib/notes/editor/note_editor_screen.dart:276-280, 611-613`
  (at 7a590648)
- `mobile/lib/notes/list/notes_list_screen.dart:421-429, 532-539`
