# Say what became of the pictures of a pick that back left unattached

# Abstract

A person picks five pictures from the gallery and presses back while
the second is going on. The pictures of a pick are attached one after
another; the ones not yet sent then reach an editor that has closed,
which throws. Each is logged as a severe fault and none of them is on
the note, and the person is told nothing, because the sentence is
said on a screen that has gone.

# Context

Found during `B120`'s preparation and execution, 2026-09-25.

## The path, at f39b230

```yaml
mobile/lib/notes/editor/note_pictures.dart:
  156-165 addPictures: attachPictures(pictures, editor.attachPicture)
  165 the sentence is said only if context.mounted
mobile/lib/notes/pictures/attach_pictures.dart:
  34-44 attachPictures: one picture after another, each awaited
  47-58 _attachOne: `on Object` -> _logger.severe('could not attach a
    picture', ...) and PictureRefusal.couldNotAttach
mobile/lib/notes/editor/open_note_editor.dart:
  1390-1392 attachPicture's doc: "Throws [StateError] on a note that
    takes no edits or has been left — trashed, or closed, while the
    picker was open"
  1418-1421 _picture: `if (!acceptsEdits || _closed) throw
    StateError('the note takes no edits')`
  _closed is set by leave() and dispose (259-275, 321-328, 340-343)
```

The doc names the picker being open; a pick part-way through its
attaches is the same state reached later, and the loop does not stop
at the first throw. Being mid-pick when the person leaves is an
expected moment, not a fault, so the severe log misreports it too.

`B131` is the neighbouring race: a picture already *sent* when back is
pressed. This one is about pictures not sent yet. They may want one
answer (a leave that waits for the whole pick answers both), which is
why they are placed together. After `B130` (2026-09-25), `B131`'s race
is closed by the client's order, and what is left of it is a refusal
said over nothing. Whether it folds into this task is open on `B131`.

## Open questions

- What does the person see?
  (a) the pick finishes onto the note after the screen is gone — the
      leave waits for the pick, or the rest is sent before the close;
  (b) the rest is dropped and the screen underneath says how many
      pictures did not go on;
  (c) back is held while a pick is attaching.
  Google Keep's behaviour here is not verified.
- If (a): a camera photo taken as the last of a pick is the only copy,
  which argues for it.
- The severe log goes either way: a closed editor is not an error.

# Goal

Leaving part-way through a pick never loses pictures without a word,
and nothing expected is logged as severe.

# Acceptance Criteria

- The choice above is made with the maintainer and written in
  `mobile/doc/architecture/editor.md` beside `B120`'s section on the
  way out.
- A widget test picks several pictures, holds the first attach's
  answer, presses back, and asserts the chosen outcome: the pictures
  on the note, or the count said over the screen underneath.
- A picture not sent because the editor closed is not logged severe.
- The mobile gate is clean.

# Evidence

- Source: `B120`'s preparation and execution, 2026-09-25.
- `mobile/lib/notes/editor/note_pictures.dart:125-166` (at f39b230)
- `mobile/lib/notes/pictures/attach_pictures.dart:34-58`
- `mobile/lib/notes/editor/open_note_editor.dart:1390-1392,
  1418-1421`
- `B131`: the same moment for a picture already sent
