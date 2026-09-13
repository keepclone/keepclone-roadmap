# Find the notes that take the most space, and delete their history

# Abstract

What each note costs, and a way to give back its history

# Context

Once an account can be full (ADR-0035), the user needs to see what is
using the space. The maintainer's picture from the 2026-09-13 design
session (`doc/design-notes/2026-09-13-attachments-simplified.md`):

```text
a note, sorted among the biggest
  current version   5 KB
  history           3 MiB
  attachments       12 MiB
  [delete note and history]  [show history]
     show history -> each version with a delete, and "delete all history,
                     keep the latest version"
  every delete here asks first: permanent, skips the trash
```

What already exists and what does not:

```yaml
server_already_has:
  - per-record figures (versions and their bytes) on records:fetch
  - POST /sync/snapshots:purge, which deletes chosen versions and refuses
    to delete a record's newest one
client_already_has:
  - each attachment's size, and after F083 an attachment belongs to one
    note, so a note's attachments add up exactly
missing:
  - any screen showing a size per note, or sorting by it
  - any way for a user to delete a version
```

With one note per attachment (F083), a note's current version, its history
and its attachments add up to what the note costs. Summed over all notes,
that equals the account's `total_bytes`, give or take tombstones, which
count nothing.

Neighbours: `F041` (storage figures on the labels list), `F028` (browsing
and restoring history, and the retention policy). This task is what lets a
user act on the size; F028 is about seeing and restoring versions.

# Goal

Let a user find the notes that use the most of their account, and free
space by deleting a note or only its history.

# Acceptance Criteria

- The user can see the notes ordered by what each costs, with its current
  version, history and attachments shown apart.
- Deleting one version, or all versions except the newest, removes them
  from the server after a confirmation saying it is permanent, and the
  account's `total_bytes` shrinks by their size.
- Deleting a note and its history from here deletes it forever, with its
  attachments, after the same confirmation.
- No figure on this screen needs the server to read a note or to know
  which attachment is on which note.

# Open Questions

- Where it lives: a screen of its own reached from the storage figures,
  or a sort order and a size on the notes list behind a setting. The
  maintainer named both.
- How it relates to F028's history browser. Shared, or one of them first.
- What a sibling device holding an edit based on a deleted version does.
  The fork rule compares against the head, not history, so it is likely
  harmless; preparation confirms it.

# Evidence

- `backend/doc/architecture/api.md` - `snapshots:purge`, and the
  per-record figures on `records:fetch`
- `doc/adr/0016-snapshot-cadence-and-retention.md` - retention, and the
  figures
- `F028`, `F041` - the neighbours
