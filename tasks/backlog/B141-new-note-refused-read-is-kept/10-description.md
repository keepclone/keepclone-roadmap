# Discard a new note left empty whose first read was refused

# Abstract

A person taps + on the list, and the core refuses the new note's first
read, so the editor shows why it could not open. The person presses
back. Keep would discard a new note that nobody wrote in, and so does
this app on every other path, but here the empty note is kept and
appears as a blank card in the list.

# Context

## At 4c15ab2

```yaml
mobile/lib/notes/editor/open_note_editor.dart:
  272-289 open: a refusal goes to _readRefused -> the lock; the note is
    never drawn, so the fields never took a character
  304-321 leave: justCreated && _holdsNoWords -> _holdsNoPicture();
    `if (!empty) return false;` - kept
  343-357 _holdsNoPicture: the core's read of the note; `on CoreRefused
    { return false; }` - "A refusal - the note purged elsewhere, or its
    session dropped by a restart - says nothing more"
mobile/lib/notes/editor/note_editor_screen.dart:493-494, :546-547:
  _couldNotOpen draws _CouldNotOpen for a refused first read
```

`B120` added the picture read so that a new note holding only a
picture is kept (ADR-0034: a picture is content). A refused read answers
"keep", which is right when a picture might be there. But a new note
that was never drawn cannot hold one this screen put there: nothing was
attached, and the fields took no input. The code at 26eabe0 does the
same.

This is low impact. It needs a new note together with a read the core
refuses, which means a storage fault or the account closing at that
moment. It leaves one empty card behind.

## Open questions

- Whether a new note that was never drawn is discarded without asking
  the core anything first. That is the default: nothing on this device
  could have put content into it.
- What happens when the discard's trash is refused as well, which is
  likely when the account has closed. The default is to say nothing more,
  as `leave` does for a refused trash today (`_asked`), since the lock
  has already said why.

# Goal

Back from a new note that never opened leaves no empty note behind,
wherever the core allows the discard.

# Acceptance Criteria

- A new note whose first read is refused (`Internal`), then back: the
  note is sent to the trash and "Empty note discarded" is said, as for
  any empty new note. A widget or unit test through the fake core, red
  at the base.
- A new note holding a picture is still kept (the `B120` test stays
  green).
- A discard the core refuses as well ends quietly and the screen still
  pops. Tested.
- `cd mobile && fvm flutter analyze` is clean and `fvm flutter test` is
  green.

# Evidence

- Found in `B133`'s review (2026-09-25); already there at 26eabe0.
- `mobile/lib/notes/editor/open_note_editor.dart:272-289, :304-321,
  :343-357`
- `B120` (the picture read), `B121` (a new note holding only
  whitespace), ADR-0034.
