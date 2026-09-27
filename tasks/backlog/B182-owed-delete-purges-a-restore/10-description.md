# Keep a delete owed across a background from purging a restore another device pushed meanwhile

# Abstract

A record delete this device owes is sent at the start of the next
Sync pass, before that pass pulls; when the app went to the background
between the delete being owed and that pass, a restore another device
pushed meanwhile is purged on the server, and that device loses the
note it restored without a copy.

# Context

Found in `F126`'s preparation, 2026-09-27 (its plan, Open to veto V2
and Risks, first). It is not new with `F126`: `DeleteForever` has had
the gap all along. `F126`'s sweep, which tombstones at the end of a
completed pass, makes it one pass wide on every device, every time a
note's window runs out.

```yaml
the send, at ff4cfbc8:
  core/crates/keepclone-sync/src/pass.rs
    first_step (294):  RecordPass::Sync -> retry_quarantine, then
                       start_blob_deletes -> ... -> start_record_deletes
                       (step 3), and only then pull_next_page
    start_record_deletes (453): every tombstoned record, read once;
                       DELETE /sync/records/{id} each
    record_delete_answered: answered or refused -> forget_record
  RecordPass::ExitFlush: seal/push or pull; no delete stage at all
the server:
  DELETE /sync/records/{recordId} drops every row and writes a
  tombstone (doc/architecture/deletion.md) - a restore pushed after
  this device last pulled is among the rows dropped
```

```text
SD  the gap (F126's plan draws the sweep-first variant it rejected)

 phone (trash: milk)                  server               laptop
   | pass N ends Completed:             |                     |
   |   milk tombstoned (sweep, or a     |                     |
   |   Delete forever tapped)           |                     |
   | background                         |                     |
   |                                    |<-- Restore milk ----| made offline
   |                                    |    (pushed)         | before the
   | foreground: pass N+1               |                     | boundary
   |   step 3: DELETE milk ------------>| drops every row,    |
   |                                    | the restore too     |
   |   pull: the restore is gone        |-- tombstone ------->| milk gone,
   |                                    |                     | no copy
```

What makes it narrow: the restore has to reach the server between this
device's last pull and its next pass's step 3, which in the foreground
is 5 s. What widens it: a background between the two, of any length.
For the sweep, the restore also has to be one made before the window
ran out (a restore after it clears `trashed_at` on a device that has
not swept); for `DeleteForever` it is any restore of a note this device
deleted for good while the other device still showed it in its trash.

**Against Keep.** Keep never loses a note someone restored: its trash
is emptied by the service, which holds the one copy, so a restore that
landed first simply wins. Here the other device acted in good faith on
an acknowledged restore, and ADR-0013's promise that a delete is never
silently undone has a mirror: a restore should not be either.

## Open questions

- **Where the fix goes.** Two shapes, each with a cost:
  - *a delete stage after the pull*: a Sync pass sends its record
    deletes once the pull has drained, and a pulled row that restores
    a record this device has tombstoned but not yet sent cancels the
    delete (the restore wins, as the other device's is the newer act).
    A pass-shape change in `keepclone-sync`, and the exit flush still
    sends none.
  - *a conditional delete*: `DELETE` names the last sequence this
    device saw for the record, and the server refuses it over a newer
    row. The server compares sequence numbers, never content
    (ADR-0001 holds), but it is a wire change on both sides, and the
    refused delete still needs the client's answer above.
- **What a cancelled delete does locally.** The tombstone has already
  forgotten the note on this device; taking the restore means applying
  the pulled row as a fresh note. Whether the person who tapped Delete
  forever is told is a wording question for then.
- **Whether `DeleteForever` and the sweep behave the same.** The sweep
  is garbage collection and may simply wait; a Delete forever is a
  person's act, and the other device's restore is also one. The
  default is that the later act on the server wins in both.

# Goal

A note another device restored is never purged by a delete this device
owed from before it saw the restore.

# Acceptance Criteria

- A two-device test (the core's `two_devices` support): device A owes a
  record delete for a note (by `DeleteForever`, and by `F126`'s sweep),
  does not run a pass; device B restores the note and pushes; A's next
  pass leaves the note on the account, on both devices, restored.
- The same with A's owed delete from before an exit flush.
- A delete owed for a note nobody restored still purges it at A's next
  pass, as now; the existing delete-forever and sweep tests stay green.
- `core/doc/architecture/` says where in a pass a record delete goes
  and why (a heading stating the claim, on the page that describes the
  pass); `doc/architecture/deletion.md` and the wire contract say the
  same if the wire changes.

# Evidence

- `F126`'s `30-plan.md` (Open to veto V2, the SD, and Risks, first),
  2026-09-27
- `core/crates/keepclone-sync/src/pass.rs:294` (`first_step`), `:453`
  (`start_record_deletes`), at ff4cfbc8
- `doc/architecture/deletion.md`, "Purging happens when a client
  observes the window has elapsed" — `DELETE` drops every row
- `ADR-0013`'s 2026-08-13 revision: a Delete forever is "the same act"
  as the purge
