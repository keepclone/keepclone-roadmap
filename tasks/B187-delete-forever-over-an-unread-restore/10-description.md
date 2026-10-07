# Stop Delete forever wiping out a restore this device cannot read yet

# Abstract

If another device restored a note in a form this device cannot open yet
(for example under a newer key), the note still shows in this device's
trash, and a Delete forever tapped there wipes the restore from the
server with no copy anywhere. Once B182 is built, the server refuses
that delete and nothing is lost; what stays here is that Delete forever
refuses on this device, and says why, while it holds that unread change.

# Context

Found in `F126`'s review, 2026-09-27 (its `40-log.md`, Findings to
file, first: "`DeleteForever` has D1's shape (a DELETE over a record
this device holds a quarantined row of), user-initiated rather than
unattended; the record-delete stage has no gate like the push's").

`F126`'s D1 was the sweep's version: the reviewer's throwaway test
(phone trashes a note and syncs; a device with a newer key epoch
restores it and pushes; the phone pulls and holds the row; clock + 7
days; the phone syncs twice) left the server with one tombstone and
the restoring device with nothing, red 20 of 20. Round 2 closed it for
the sweep alone: `CheckedWrite::is_quarantined` (over
`store::is_quarantined`), and the sweep leaves out every note with a
held row (`a_restore_this_device_holds_in_the_quarantine_is_not_swept`).

```yaml
read at eb105d44:
  core/crates/keepclone-core/src/account/notes.rs:766 delete_forever -
    tombstones the note; no quarantine read
  core/crates/keepclone-sync/src/pass.rs:453-476 start_record_deletes /
    next_record_delete - every tombstoned record, DELETE each; no
    quarantine read
  core/crates/keepclone-sync/src/seal.rs:453 - the push's gate: a
    record with a held row is not sealed outbound (ADR-0024, "frozen
    outbound")
  core/crates/keepclone-sync/src/compact.rs:31 - compaction skips a
    held record for the same reason
the server:
  DELETE /sync/records/{id} drops every row and writes a tombstone
  (doc/architecture/deletion.md)
```

```text
SD  the purge (the sweep's variant is F126's D1)

 phone (older key epoch)            server              laptop
   | trash milk, sync ------------->| milk trashed       |
   |                                |<-- restore milk ---| newer epoch,
   |                                |    (+ edits)       | pushed
   | pull: the row will not open    |                    |
   |   -> quarantine; milk still    |                    |
   |   reads trashed here           |                    |
   | person: Delete forever on milk |                    |
   | next pass, step 3: DELETE ---->| drops every row    |
   |                                |-- tombstone ------>| milk gone,
   |                                |                    | no copy
```

**Why its own task, not `B182`'s.** `B182` is a race: the restore has
not reached this device when its owed `DELETE` goes, and its answer is
a delete that waits for the pull (or a delete the server refuses over a
newer row). Here there is no race: the restore was pulled and is held,
the device knows the account has something newer, and it deletes
anyway. `B182`'s "a pulled row that restores the record cancels the
delete" does not catch it, because a held row cannot be read to tell
that it is a restore. The answer is a gate on what the device already
knows, the one the push and the sweep have; if `B182` lands as the
server-side conditional delete, that also refuses this `DELETE`, and
this task then reduces to what the person sees.

**Against Keep.** Keep never purges a note someone has restored; its
trash is emptied by the service holding the one copy.

## Decided, 2026-09-29: the questions as filed, each answered

- **Where the gate sits** — answered 2026-09-29: *`DeleteForever`
  refuses over a held row*, before anything is deleted. As filed: the
  default: the record-delete stage skips a
  record with a held row and keeps the tombstone owed, so the `DELETE`
  goes once the row applies (after an update) — and then the delete
  meets the restore, which is `B182`'s question of who wins.
  The alternative: `DeleteForever` itself refuses over a held row,
  before anything is tombstoned.
- **What the person sees** — answered with the gate: a Delete forever
  that says the note cannot be deleted on this device yet, and why
  (the note leaves nothing and stays in the trash). The sentence's
  wording is preparation's; the sync screen already names held rows.
- **Whether a held row whose record type is unknown** counts. F126's
  round 2 found every held row names its record id, so the per-record
  exclusion is total.

## Changed, 2026-09-29: `B182` closes the purge

`B182` was decided as the conditional delete, and its `DELETE` names
the newest seq of the record this device has *applied* — a row held in
the quarantine is one it has not read. The server therefore refuses
this `DELETE` too, the restore survives, and the device fetches the
note back; nothing is purged. The impact drops accordingly (a data
loss becomes a local behaviour), and this task now waits on `B182`.

What stays open is the local half, and it has sharpened: a fetch-back
brings rows this device still cannot apply, so a refused Delete
forever over a held row would take the note off this device and leave
it in the quarantine until an update. That favours the alternative
above — `DeleteForever` refusing over a held row before anything is
deleted — and the maintainer picked it the same day.

# Goal

A Delete forever never sends a `DELETE` over a record this device
holds a newer row of.

# Acceptance Criteria

- A two-device test (the core's `two_devices` support, F126's D1
  probe with Delete forever in place of the clock): the restore
  survives on the server and on the restoring device, and this
  device sends no `DELETE` for the note while the row is held.
- A Delete forever on a note with no held row still purges it at the
  next pass, as now; the existing delete-forever tests stay green.
- What this device shows after the tap, pinned by a core test and a
  shell test: the note stays in the trash as this device last read it,
  nothing is written, and the person is told it was not deleted
  because another device changed it in a way this device cannot read
  yet — for one card, and for the notes `Empty trash` could not delete
  for that reason.
- The page that describes Delete forever's refusals
  (`core/doc/architecture/application-api.md`) says why a held row
  refuses it, as a heading stating the claim; `ADR-0024` says its
  outbound freeze covers a Delete forever.

(Sharpened 2026-10-07 in preparation: the gate the maintainer picked
sits on Delete forever, not on the record-delete stage, so the page is
the one describing Delete forever; "what this device shows" is the
answer the maintainer gave with the gate.)

# Evidence

- `F126`'s `40-log.md`, review D1 and Findings to file, first;
  round 2 (`CheckedWrite::is_quarantined`), 2026-09-27
- `core/crates/keepclone-sync/src/pass.rs:453-476`, `seal.rs:453`,
  `compact.rs:31`; `core/crates/keepclone-core/src/account/notes.rs:766`
  at eb105d44; `delete_forever` at `account/notes.rs:794` on
  `32f04583`, still with no quarantine read
- `B182`'s `deletes.rs`
  `a_delete_over_a_row_held_in_the_quarantine_is_refused`: the server
  refuses the purge; the rows the fetch brings back are held again
- `ADR-0024` — a record that cannot be applied is held and frozen
  outbound; `ADR-0013` — a delete is never silently undone, and a
  Delete forever is the purge's act
