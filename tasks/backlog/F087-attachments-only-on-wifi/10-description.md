# Download attachments only on Wi-Fi, when asked to

# Abstract

A per-device setting that keeps the full copy off mobile data

# Context

`F086` makes every device download all of the account's attachments. On a
first sync of a large account that happens over whatever network is up,
mobile data included. The 2026-09-13 design session
(`doc/design-notes/2026-09-13-attachments-simplified.md`) left this out on
purpose and recorded the basic idea here.

The idea: a setting on the device, off by default. When it is on, the
attachment loop's **downloads** wait for an unmetered connection. Uploads
and deletes do not wait: an upload is the only copy of a picture this
device took, and a delete frees space. Notes are never affected.

It needs a way to ask the platform whether the connection is metered,
which means a new dependency whose benefit and cost preparation has to
state.

# Goal

Let a user keep the full copy of their attachments from spending mobile
data.

# Acceptance Criteria

- With the setting on and the device on a metered connection, no
  attachment is downloaded. Uploads and deletes still run, and notes
  still sync.
- Switching to an unmetered connection resumes the downloads without the
  user doing anything.
- With the setting off, which is the default, nothing changes from `F086`.

# Open Questions

- Which platforms can report "metered" at all, and what the setting does
  on one that cannot.
- Where the setting lives: the settings screen, or next to the storage
  figures on the sync screen.

# Evidence

- `F086` - the full copy this bounds
- `doc/adr/0014-attachments-as-content-addressed-blobs.md` - the full copy
  and its cost
