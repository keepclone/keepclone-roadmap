# Say on the sync screen which notes hold a too-large picture

# Abstract

`mobile/`'s sync screen says nothing of a note holding a picture the
server refused as too large, though `ADR-0032` names it as one of the
three places that refusal is said.

# Context

`ADR-0032` (revision 2026-09-14) keeps a too-large picture off the
health axis and says it on the picture, in its viewer and on the sync
screen. `F116` draws the first two from `F125`'s `Delivery`; `F115`
drew the sync screen (summary, then held and quarantined rows) before
any wire named these notes. `F125` adds
`Status.notes_with_pictures_too_large`, note ids, empty while there
are none; the words stay the shell's (`U012`). The old client listed
a card per note after its held records
(`frontend/lib/sync/presentation/sync_screen.dart:360-369`,
`_TooLargeCard` at `:450-489`): the note's title, "1 picture is too
large for this server. Delete it from its note." and "Open note"
(`record_attention_text.dart:170-178`). It opened the note rather than
deleting from the card: the tile shows which picture, and its viewer
asks before deleting.

Open: `mobile/`'s sync screen opens no note today, so whether the sync
slice may reach the editor through its port (`mobile/doc/slices/`) is
checked in preparation. A veto on `F125`'s V7 moves the field here.

# Goal

The sync screen lists each note holding a refused picture, says how
many, and opens the note so the picture can be found and deleted.

# Acceptance Criteria

- One card per id in `Status.notesWithPicturesTooLarge`, after the held
  and quarantined rows, naming the note and its count in the old
  client's wording; each opens its note.
- Deleting the picture drops the card on the next status, without
  reopening the screen. "Nothing is set aside" shows only when both
  lists are empty. Health, badge and summary do not move (`ADR-0032`).
- A widget test over a fake status holding one such note asserts the
  card, its sentence and the open; `mobile/` is analyzer-clean and green.

# Evidence

- `ADR-0032` r2026-09-14; `F125` "Decided here" and plan V7
- `frontend/lib/sync/presentation/sync_screen.dart:360-369`, `:450-489`;
  `record_attention_text.dart:170-178`
- `mobile/lib/sync/sync_screen.dart:64-86`: summary and set-aside rows only
