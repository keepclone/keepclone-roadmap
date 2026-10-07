# Discard an empty new note that failed to open

# Abstract

A person taps + on the list, but the app's core refuses to open the new
note, so the editor shows why it could not open. When the person presses
back, the empty note is kept and appears as a blank card in the list.
Everywhere else an empty new note is discarded, as Keep does.

# Context

## At 688e613c (re-read in preparation; unchanged since 4c15ab2)

```yaml
mobile/lib/notes/editor/open_note_editor.dart:
  375-392 open: a refusal goes to _readRefused -> the lock; the note is
    never drawn (isOpen false), so the fields never took a character
  444-466 leave: justCreated && _holdsNoWords -> _readHoldsNothing();
    `if (!empty) return false;` - kept. After a trash it answers true
    whether the core took the trash or refused it (_asked's answer is
    dropped), so a refused discard still says "Empty note discarded"
  508-525 _readHoldsNothing: the core's read of the note;
    `on CoreRefused { return false; }`
  412-420 holdLeaveFor: no pick starts while the note takes no edits,
    so a note never drawn holds no picture this screen put there
mobile/lib/notes/editor/note_editor_screen.dart:
  545-548 _couldNotOpen draws "This note could not be opened." for a
    first read that failed or was refused
  218-234 _leave: says "Empty note discarded" when leave answers true
```

`B120` added the picture read so that a new note holding only a
picture is kept (ADR-0034: a picture is content). A refused read
answers "keep", which is right when a picture might be there. But a new
note that was never drawn cannot hold one this screen put there: nothing
was attached, and the fields took no input. The list makes a new note
empty, with at most the label of the view it was made in, and a label
is not content (`notes_list_screen.dart:322-325`).

A read refused while a trash is still taken is what the real core can
do: its `Note` read also reads the note's history, the pictures'
standing and the label names (`core/.../application/editor.rs`
`read_note`), none of which `Trash` reads (`application/notes.rs`
`trash`, one meta write).

This is low impact. It needs a new note together with a read the core
refuses, which means a storage fault or the account closing at that
moment. It leaves one empty card behind.

Decided in preparation, by default (open to veto, `30-plan.md`):

- Decided: a new note that was never drawn is discarded without asking
  the core anything first: nothing on this device could have put
  content into it.
- Decided: when the discard's trash is refused as well, which is
  likely when the account has closed, the screen pops and says nothing
  more; the lock or "This note could not be opened." has already said
  why.
- Decided: "Empty note discarded" is said only when the core took the
  trash. This applies to every new note, not only one that never
  opened (a fold-in: the same line of `leave`).
- Folded in from `B140` (recommended for deprecation): Delete on a note
  that could not open says the lock's sentence and trashes nothing.
  That is already the code's behaviour since `B142`; a test pins it.

A core that does not answer at all (the core stopped) is `B153`'s:
until it lands, `CloseNote` meeting a stopped core still throws out of
`leave`.

# Goal

Back from a new note that never opened leaves no empty note behind,
wherever the core allows the discard, and "Empty note discarded" is
said only for a discard that happened.

# Acceptance Criteria

- A new note whose first read is refused (`Internal`), then back: the
  note is sent to the trash, no `Note` read is sent on the way out, and
  "Empty note discarded" is said, as for any empty new note. Tested,
  red at the base.
- A new note holding a picture is still kept (the `B120` tests stay
  green).
- A discard the core refuses as well ends quietly: the screen pops and
  "Empty note discarded" is not said. Tested, for a note that never
  opened and for one that did.
- Delete in the More sheet of a note that could not open says the
  lock's sentence and sends no `Trash`. Tested.
- `mobile/doc/architecture/editor.md` says that a new note never drawn
  is discarded without a read, and that the discard is said only when
  the trash was taken.
- `cd mobile && fvm flutter analyze` is clean and `fvm flutter test` is
  green.

# Evidence

- Found in `B133`'s review (2026-09-25); already there at 26eabe0.
- Re-read at 688e613c in preparation (the lines above); not seen on a
  device.
- `B120` (the picture read), `B121` (a new note holding only
  whitespace), ADR-0034.
