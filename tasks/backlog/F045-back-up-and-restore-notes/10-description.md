# Back up notes to a file, and restore them

# Abstract

There is no copy of an account a user can hold

# Context

Every copy of an account today lives somewhere the user does not control the
durability of: the server's database, and devices that treat the server's log
as the truth about what still exists. That second half is not a defect — it is
what makes a deletion converge (`doc/adr/0013-deletion-via-tombstone-and-purge.md`)
— but it means a device cannot be used as a backup:

- A **new server mints a new account id**, so enrolling into one wipes the
  device rather than re-uploading to it (`AuthService._reconcileLocalData`).
  There is no migration path, and reaching for one destroys the local copy.
- A **server restored from an older backup** is missing records the device
  has. A device rejoining it reads that absence as deletion and drops them
  (`F012`).

Neither is worth changing. Both readings are what the sync model needs to be
right, and defending against a server that lost rows would mean teaching the
client to tell "deleted" from "missing" — which is exactly what a tombstone
exists to say and exactly what a purge removes.

So the answer is a copy that is **outside the wire protocol and owes it
nothing**: a file the user exports, holds, and can read back into any account
on any server. It is also the honest answer for a self-hosted app — "your
notes are yours" should not mean "as long as your Postgres volume survives".

**The reading half is shared work.** `E12` builds an importer for Google
Takeout; reading keepclone's own export is the same writing path with a
different source format, and so is reading whatever other tools people come
from. That is why this task sits in the import epic rather than beside sync.

**It is client-side by construction.** The server cannot produce a backup of
readable notes — it never sees plaintext (`doc/adr/0001`, `doc/encryption.md`)
— so an export is something the app writes, and a restore is something the app
pushes as ordinary records.

**It carries what the product shows, not what the sync model stores.** A
backup is immutable and never merged, and CRDT metadata exists only to
support concurrent merge during sync, so none of it has a function in a
file. An export therefore does not serialise the document: it writes state,
and if it writes history it writes the full state of a note per entry rather
than the operations behind it. That settles what would otherwise be a
question about `B038`'s stable per-account peer ids leaking into the file and
into whatever account it is restored to — with no operations in the file,
they never appear in it.

# Goal

Let a user write every note, label and attachment they have to a file they
keep, and read such a file back into any account on any server — including one
that has never seen them.

# Acceptance Criteria

- Export writes the account's notes, their content, labels, timestamps, trash
  state and colour where those exist, to a single file the user chooses the
  location of.
- What the export cannot carry is named in it rather than dropped silently —
  the same honesty `F019`'s import report owes.
- Restore reads that file into the signed-in account, as ordinary records, so
  the notes reach every other device by normal sync.
- A restore into an account that already holds some of those notes is
  decided rather than assumed: this is the question `U004` answers for Keep
  and it has to be answered here too.
- Export and restore work on every platform the app targets, including the
  file-picking part, which is where the platforms differ.
- The wire protocol, the server, and the sync guarantees are untouched.
- `doc/recovery.md`'s "What if I lose the server?" section stops saying this
  is unbuilt, and says how to use it instead.

# Open Questions

- **The file format.** A single archive of JSON records is the obvious
  candidate and would round-trip losslessly, but a format people can read in
  something else (Markdown per note, plus a sidecar for what Markdown cannot
  hold) is a different product promise. Both, with the archive as the
  canonical one, is a third answer. Not decided.
- **Encrypted or plaintext?** An export is a plaintext copy of the account by
  definition of being useful, which makes it the one artefact of this system
  that is not end-to-end encrypted. Whether the app should offer to seal it
  with the recovery code, and what it should say to the user either way, is a
  security decision (`doc/security.md`) rather than a file-format one.
- **Whether history belongs in the export at all.** The app has no history
  view: ADR-0040 says Keep has none and this one owes it nothing, and the
  ninety-day horizon is internal machinery rather than a feature. An export
  carrying a version per note would therefore give the file a capability the
  app itself does not offer. That may well be wanted as a safety net, but it
  is a product decision to take deliberately, not a by-product of whichever
  format wins.
- **How a restore lands in a record that can still merge.** Reading a
  state-shaped export means creating fresh records whose documents are
  *seeded* with the imported state, written by the importing device — never
  reconstructing operations. The core already has that shape: `Labels::replay`
  and `Devices::replay` (`B037`) write a held value back through the record's
  own view. The importer follows that precedent rather than inventing one,
  and this applies to `F020`'s Takeout path just as much.
- **When.** The export half is the answer to losing a server and stands alone;
  the restore half is best built on `F020`'s writing path. Placing the whole
  task in v3 accepts that the safety net arrives with the Keep importer. If
  that is too late, the export half is separable.

# Evidence

- `doc/recovery.md` — "What if I lose the server?", added 2026-08-12, which
  names this task as the missing answer.
- `F012` `50-result.md` — the follow-up recording that a device drops records
  a re-read does not deliver, and why that is correct and unsafe at once.
- `AuthService._reconcileLocalData` — enrolment into a different account wipes
  the device.
- `E12` (`U004`, `F019`, `F020`) — the mapping ADR, the import report and the
  importer this shares its reading half with.
- `B038` — the stable per-account peer id, which a state-shaped export keeps
  out of the file by construction.
- `doc/adr/0040-notes-sync-as-encrypted-deltas-and-checkpoints.md` — "Keep has
  no history view; this one owes nothing to it", and the ninety-day horizon as
  internal machinery.
- `Labels::replay`, `Devices::replay` (`core/crates/keepclone-document/src/account/`)
  — writing a held value back through a record's own view, the shape a restore
  follows.
