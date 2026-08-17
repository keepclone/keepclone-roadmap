# Discard an empty new note on back

# Abstract

Backing out of a new note leaves an empty one

# Context

Google Keep discards a note that was never given a title or body and says
so. Checked against Keep directly: the note **is** created and goes to the
**trash** — it is not deleted outright — and the same happens when the user
types something into a new note and deletes it again.

Keep does not treat everything as content either: adding a label, pinning or
archiving a note does not make it a note that was written in.

That settles what the discard is. It is a trashing, so it needs no mechanism
of its own: the trashed state syncs as an ordinary snapshot, every device
converges on it, and the retention window drops it seven days later
(`doc/adr/0013-deletion-via-tombstone-and-purge.md`).

# Goal

On back from a newly created note that has neither title nor body text: put
it in the trash and show a snackbar. Only for notes created in this session
— an existing note emptied by the user is an edit, not a discard.

# Acceptance Criteria

- Backing out of a note created in this session that has neither title nor
  body trashes it and shows a snackbar reading `Empty note discarded`.
- A note that existed before this session and was emptied is treated as an
  edit, not a discard.
- Labels, pin and archive are not content: a pinned, labelled note with no
  words in it is still discarded.
- The discard runs before the commit on close, so what reaches the account
  is the trashed note rather than an empty live one corrected a moment
  later.

# Evidence

- frontend/lib/notes/presentation/note_editor/note_editor_screen.dart:57-61
  - the editor disposes its session on the way out and nothing inspects
  whether the note it created was ever given content.
- Google Keep, checked by the user on 2026-08-13: an empty new note backed
  out of is created and trashed, with the same outcome for one typed into
  and emptied again.
