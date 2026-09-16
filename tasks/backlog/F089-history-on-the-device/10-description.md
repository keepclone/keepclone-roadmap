# Keep a note's history on the device

# Abstract

The versions the server holds, kept locally, fetched after everything else

# Context

> **Shape changed by ADR-0040 (2026-09-16), not yet re-scoped.** Once a
> note is a CRDT document (ADR-0039) its history lives inside the document
> to a compaction horizon, on every device including the browser, and the
> server keeps checkpoints to a depth rather than every version. What
> this task would fetch in the background is the retained checkpoints
> past the horizon, and "matches the versions the server holds" needs
> restating against that. Re-score when F098 is prepared.


A first sync already walks every version the server holds, and the device
keeps only the newest. So a note's history exists only on the server. That
matters for two things the maintainer named in the 2026-09-13 design
session (`doc/design-notes/2026-09-13-attachments-simplified.md`):

- **Offline-first.** Browsing history (F028) should not need the server.
- **Protection against the server losing data.** A local copy of history
  is what a backup or a restore (F045) can start from.

The priority was settled: history comes last. Recent pulls and pushes come
first, then attachments (F086), then the full history in the background.
The web client is expected to keep history on the server only, for the
reason it does not keep a full copy of attachments.

This is kept apart from the attachment work on purpose. Storing versions
locally is a table of its own, and it raises questions that belong to
F028 and F045: how conflict review reads it, what "delete history" (F088)
removes locally, and how a purge reaches it.

# Goal

Keep every version of every note the account holds available on the
device, fetched in the background, without slowing down the sync of
notes.

# Acceptance Criteria

- After the background fetch has caught up, a note's history on this
  device matches the versions the server holds for it.
- A version deleted on the server (F088, a retention rule, a purge) is
  gone from the device after the next sync.
- Pulls, pushes and attachment transfers are not delayed by the history
  fetch.

# Open Questions

- Whether this lands before, with, or after F028's history browser.
- What storage bound applies on a phone, and whether "only recent
  history" is a setting.
- Whether a local version table changes how the rejoin reconciliation or
  the fork rule reads versions.

# Evidence

- `doc/architecture/sync-loop.md` - the pull walks the log
- `F028` - history browsing and retention
- `F045` - back up and restore
- `F088` - deleting history
