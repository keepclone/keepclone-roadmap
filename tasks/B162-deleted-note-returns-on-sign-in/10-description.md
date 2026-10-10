# Stop a deleted note coming back when a device signs in again

# Abstract

When a device signs back in, it forgets the notes the account deleted
while it was away, but only those it knows the server stored. A note
whose upload the server stored, but whose answer never reached the
device before it was signed out, looks never sent, so the device
uploads it again and the deleted note comes back on every device,
under its old id and with no word. It is rare (a lost answer, a
sign-out before the next sync, a delete forever elsewhere and the
server's record of the deletion cleaned up) but permanent, and the old
client had the same gap.

# Context

Found in `B158`'s preparation, 2026-09-26 (its `30-plan.md`, Risks).
`B158` landed: a rejoin marks every note with `delivered_version` set
(the version the server is known to have stored), the re-read clears
the mark of every note it names, and the pull that drains ends each
note still marked as its tombstone would.

## The sequence, reproduced at 061fb618

A probe test against the fake server (written, run, deleted) showed it:

```yaml
1 laptop:  creates note N; its pass pushes N's first row; the server
           stores it; the answer is lost (the fake answers 503 after
           storing). N's outbox row stays queued, delivered_version
           stays empty.
2 server:  signs the laptop out (revoked, or 90 days without contact,
           ADR-0003) before any later pass of the laptop reaches it;
           the laptop's cursor is dropped.
3 phone:   pulls N, deletes it forever; the server drops N's rows and
           writes a tombstone; maintenance collects the tombstone,
           since no cursor holds it. The server now holds nothing of N,
           the row's client_change_id included.
4 laptop:  enrols again. The rejoin does not mark N (no
           delivered_version); the re-read drains without naming N and
           keeps it; the push sends N's row with the same
           client_change_id; the server finds neither that id nor a
           tombstone and stores it as a new record. The phone's next
           pull imports N: back on both devices, under its old id,
           with no notice.
```

The server's replay check (`SyncService.kt`, the unique
`(account_id, client_change_id)` on `sync_snapshots`) lives on the
stored row, so a purge takes it away: nothing on the server can tell a
replay from a first push once the tombstone is collected.

## Google Keep

In Keep a note deleted forever never comes back on any device. This
task does not reach that. After a collected purge only a record the
server kept for good could tell "stored, answer lost" from "never
stored", and ADR-0013 rejected that trade by name ("A tombstone that
is never collected ... a permanent trail of every deletion"). Guessing
"stored" and forgetting the note would lose a note nobody else ever
saw whenever the push in fact never arrived, which ADR-0013 r4 (a
preference of the maintainer) forbids: neither silently discard an
edit nor silently undo a delete.

Decided: the device notes, before a push goes out, that each of its
records may now be stored, and clears that once an answer says either
way. A rejoin marks such a note too. If the re-read never names it, it
ends as B158 ends any note the account deleted with an edit owed: kept
as a note of its own under a new id, with the `deleted_elsewhere`
notice. The deleted note can come back, but never silently and never
under the id the account deleted, which is what ADR-0013 r4 asks. Core
only; the wire and the server do not change.

Decided: a push that made no connection at all (no route, refused,
TLS failed) cannot have been read, so it does not count as "may be
stored". Without that, a phone offline for months would turn every
note it tried to send into a copy with a notice after it signs in
again. The HTTP port learns to say so.

## The same root, not this task

Without any sign-out the same lost answer has a sibling, also seen in
the probe: the phone deletes N forever while its tombstone still lives,
the laptop's next pull brings the tombstone, and the owed row makes a
copy with the notice. N comes back as a copy on every device. Telling
those apart would need the tombstone to carry the change ids it ended:
a wire and server change. Reported to the lead, not filed here.

## Milestone

v2.1. The old client had the same gap, so version 1 loses nothing it
had.

# Goal

After a rejoin, a note the account deleted while this device was away
is never stored again under its old id because this device never heard
whether its last push was stored. What this device holds of it comes
back only as a note of its own, with the notice that says why.

# Acceptance Criteria

- The sequence above, against the fake server, ends with no row stored
  under N's id after the rejoin, and with the laptop holding a copy of
  N with the `deleted_elsewhere` notice instead of N. It fails at
  061fb618.
- A note made here whose push never connected, or was never tried,
  still pushes under its own id after a rejoin, with no notice.
- A note made here whose push the server answered (stored or refused)
  is judged after a rejoin as it is today.
- A push whose process ended before its answer arrived counts as
  "may be stored".
- `core/doc/architecture/sync.md` (the rejoin trap),
  `core/doc/architecture/account.md`, `doc/architecture/deletion.md`
  and ADR-0013 say which notes a rejoin judges and why a note sent
  without an answer is one of them.
- The core gates are clean.

# Evidence

- `B158`'s `30-plan.md`, Risks, first item; its result's Follow-up.
- The probe at 061fb618: the rejoin case (N stored again under its id,
  the phone holding it again, no notice) and the sibling (N back as a
  copy with one notice).
- `backend/.../sync/SyncService.kt` (replay found by
  `findSeq(accountId, clientChangeId)`) and `V1__init.sql` (the unique
  constraint on the stored row).
