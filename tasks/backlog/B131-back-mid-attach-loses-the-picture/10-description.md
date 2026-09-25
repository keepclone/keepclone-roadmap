# Keep a picture whose attach was sent when back closes the note before it lands

# Abstract

A person picks a picture, and presses back before it is on the note.
For any note except a new one holding no words, leaving sends
`CloseNote` straight away while the `AttachPicture` is still out. The
two are separate dispatches with no order between them, so the close
can reach the core first; the attach is then refused, and the sentence
that would say so is dropped because the editor is gone. The picture
never lands and nothing says it did not.

# Context

Found during `B120`'s preparation and execution, 2026-09-25. `B120`
(landed at f39b230) closed the same race for a new note with no words,
where losing the picture also discarded the note; it did so by waiting
for picture operations before reading the note. Every other note still
closes without waiting.

## The path, at f39b230

```yaml
mobile/lib/notes/editor/note_pictures.dart:
  125-166 addPictures: awaits attachPictures(...), which awaits each
    editor.attachPicture in turn
  165 if (refusal != null && context.mounted) _say(context, refusal);
    — unmounted after back, so nothing is said
mobile/lib/notes/editor/open_note_editor.dart:
  259-275 leave(): `if (!justCreated || !_holdsNoWords)` closes the
    session at once, without awaiting _picturesInFlight
  321-328 _closeSession sends CloseNote
  1418-1449 _picture: sends the Edit; a NoteNotOpen refusal is not
    _wroteNothing (1451-1456), so it falls to _afterRefusal and the
    Failure is returned to attachPictures
mobile/lib/notes/pictures/attach_pictures.dart:
  60-65 refusalFor: NoteNotOpen -> couldNotAttach, a sentence that is
    then dropped by the unmounted check above
```

Whether `CloseNote` can overtake the attach is `B130`'s question: each
dispatch is its own frb call on the worker pool, and `F149`'s trap
(`mobile/doc/architecture/notes-list.md:685-709`) and `B120`'s section
in `mobile/doc/architecture/editor.md:400-405` both say two dispatches
are not ordered. If `B130` proves they are, the attach lands before
the close and this task closes as moot; if `B130` serialises them in
the shell or the bindings, it may close it too. So it waits on `B130`.

## What is lost

The picture's bytes live only in the pick's memory. A gallery pick is
still in the gallery; a photo taken from the camera is not saved
anywhere else, so it is gone. `ADR-0034` treats a picture as content,
and a note losing content without a word is what `B120` was about.

## Open questions

- Wait for picture operations on every leave (the pop already runs
  `leave()` unawaited from `dispose`, `note_editor_screen.dart:142`,
  and awaited from the back path, `:193`), or keep the close
  immediate and let the attach reopen? Waiting delays nothing the
  person sees, since the route is already going.
- If the attach is refused anyway, where is it said — over the
  screen underneath, as `B119` says a purged note?
- What Google Keep does on back mid-upload is not verified.
- `B132` is the same moment for pictures of a pick not yet sent; the
  two may want one answer.

# Goal

A picture whose attach was sent before the person left the note is on
the note afterwards, or the person is told it is not.

# Acceptance Criteria

- Unless `B130` shows the race cannot happen (then this closes with
  that evidence): back pressed while an attach is out, on a note with
  words and on a note not made here, leaves the picture on the note.
- A widget test over a fake that holds the attach's answer back and
  answers in arrival order proves it, and fails when the leave does
  not wait.
- An attach that is refused after the screen is gone is said over the
  screen underneath, never dropped.
- The mobile gate is clean.

# Evidence

- Source: `B120`'s preparation and execution, 2026-09-25.
- `mobile/lib/notes/editor/open_note_editor.dart:259-275, 321-328,
  1418-1456` (at f39b230)
- `mobile/lib/notes/editor/note_pictures.dart:125-166`
- `mobile/lib/notes/pictures/attach_pictures.dart:34-65`
- `mobile/lib/notes/editor/note_editor_screen.dart:142, 193`
- `mobile/doc/architecture/editor.md:400-405`,
  `mobile/doc/architecture/notes-list.md:685-709`
- `ADR-0034`: a picture is content
