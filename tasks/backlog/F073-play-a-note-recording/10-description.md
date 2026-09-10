# Play a note's audio attachment

# Abstract

Keep exports voice memos, and an import that cannot play them lost them

# Context

Keep records voice memos and Takeout exports them as `.3gp` or `.m4a`
files. v3 claims a Takeout import loses no user information; a note that
arrives holding an audio file this app cannot play has lost the recording
in every sense that matters to its owner.

**Playback is separated from recording deliberately.** They were one item
in `F015`; the maintainer split them on 2026-09-10 so that the import claim
does not wait on a recorder, mic permission and a capture UI - none of
which an import needs. `F075` is the recording half and sits later.

Split out of `F015` on 2026-09-10.

# Goal

Make an audio attachment something a user can hear, so a note imported from
Keep holding a voice memo is whole.

# Acceptance Criteria

- A note holding an audio attachment shows it, and playing it works.
- Playback works offline once the blob is on the device, and shows the
  attachment resolving when it is not.
- A format this build cannot decode says so on the attachment rather than
  failing silently or appearing to be an empty note.
- Leaving the editor or the app stops playback rather than leaving it
  running.
- Every icon-only control this adds carries a `semanticLabel`.

# Open Questions

- **Which formats Keep actually exports**, confirmed against a real Takeout
  archive rather than assumed - this bounds what the player must decode.
- **The player dependency**, and what it costs on each of the three
  targets.
- **Whether this needs `U004`**, the ADR deciding what a lossless Keep
  import means. It is v3's first task and may bind what "not lost" requires
  of an audio file.

# Evidence

- `doc/prototype.md` - what the product claims about Keep parity
- `U004` - the import ADR, which may bind this
- `F020` - the importer that consumes it
- `F015` - the preparation session this was split out of
