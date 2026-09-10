# Record audio into a note

# Abstract

The last of the add-to-note sheet's four placeholders

# Context

`showAddToNoteSheet` offers **Recording** and it opens the
not-yet-implemented dialog. `F073` makes an audio attachment playable,
which is what v3's import needs; this is the capture half, which an import
does not need and which sits later for that reason.

One thing to settle before this is scoped: **Keep transcribes what it
records** and puts the transcript into the note's text alongside the audio.
That is a speech-to-text engine, and on this app's terms it would have to
run on the device - the server never reads note content (ADR-0001), so
sending audio away to be transcribed is not available. Whether this app
makes that claim at all is undecided, and it is the difference between a
recorder and a much larger task.

Split out of `F015` on 2026-09-10.

# Goal

Let a user record a voice memo into a note, so the sheet's fourth entry
does what it says.

# Acceptance Criteria

- Choosing **Recording** records audio and attaches it to the note.
- The recording is playable through `F073` without a second implementation.
- Declining the microphone permission leaves the note unchanged and says
  what happened.
- The entry is greyed on a read-only note, absent where the platform has no
  microphone, and no longer opens the not-yet-implemented dialog.
- Every icon-only control this adds carries a `semanticLabel`.

# Open Questions

- **Whether transcription is in scope at all**, per the Context above. It
  is the one thing here that could change this from a feature into a
  milestone.
- **The recorder dependency and the format it writes** - which should be
  something `F073` already plays.
- **Linux desktop and web**, neither of which has a microphone on the terms
  Android does.
- **How long a recording may be**, against `F068`'s per-blob cap.

# Evidence

- `frontend/lib/notes/presentation/note_editor/widgets/add_to_note_sheet.dart`
  - the entry, and the `F015` reference in its doc comment
- `doc/adr/0001-server-never-reads-note-content.md` - why transcription
  cannot be a server call
- `F073` - the playback half
- `F015` - the preparation session this was split out of
