# Never let a delete from one device wipe out a restore made on another

# Abstract

When a device deletes a note forever, or its trash empties itself, the
delete reaches the server only at its next sync, which on a phone can be
much later; a restore another device pushed in between is wiped with it,
and the person who restored the note loses it with no copy, which Keep
never does. Decided 2026-09-29: the server refuses a delete when the
note has a newer change than the deleting device saw, and that device
then fetches the note back.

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

Answered by the maintainer on 2026-09-29. The
options as they were put stay here, since they are why the answer is
what it is.

- **Where the fix goes** — answered: *the conditional delete*. The two
  shapes as filed:
  - *a delete stage after the pull*: a Sync pass sends its record
    deletes once the pull has drained, and a pulled row that restores
    a record this device has tombstoned but not yet sent cancels the
    delete. Core only.
  - *a conditional delete*: `DELETE` names the last sequence this
    device saw for the record, and the server refuses it over a newer
    row. The server compares sequence numbers, never content
    (ADR-0001 holds), but it is a wire change on both sides.

  The first only narrows the gap: it runs from the pull that drained
  to the moment the `DELETE` lands, and on a phone that is unbounded.
  Tying each send to a fresh pull would make the send depend on the
  pass's order, which the constraint below forbids, and still leaves
  the send's own flight. Only the server, deciding as the `DELETE`
  arrives, closes it; and a delete, unlike every other write here,
  does not merge but destroys.
- **What a cancelled delete does locally** — answered: *the device
  deletes the note's data and pictures at once and fetches the note
  back if the delete is refused*, never keeping them until the server
  answers. `records:fetch` returns a record's current rows
  (`doc/architecture/wire-contract.md`).
- **Whether `DeleteForever` and the sweep behave the same** — yes, the
  same states and the same refusal.
- **What the person who deleted sees when the note comes back** —
  answered: *nothing but the note*, back where the account has it,
  with no notice. Weighed against a notice always, and one only after
  a tapped Delete forever: a notice for one cause and not the other
  is behaviour a person cannot predict; one for every cause is noise;
  either adds code for a rare case that changes no data, only its
  explanation, which the docs can carry. And the intent it would
  explain is inconsistent to begin with — someone deleted and someone
  restored — so an imperfect reading of it is acceptable.

## Decided, 2026-09-29

```yaml
the wire:
  DELETE /sync/records/{recordId} names the newest seq of the record
  this device has applied - not one it holds in the quarantine, which
  it has not read; the server refuses (a code of its own) when the
  record has a row above it, and compares seq only (ADR-0001)
  a retried DELETE the server answers as already deleted: done
  no data migration: nothing has shipped
ADR-0018: its revision says why a delete is the exception to
  "server-side optimistic concurrency stays rejected": every other
  write merges, a delete destroys
```

```text
SC  a note's way out (each arrow one short local transaction; a
    network call goes between two, never inside one)

 [in trash] --Delete forever, or the sweep-->  [deleted here]
                                                 data and pictures gone
                                                 from the device (a
                                                 picture another live
                                                 note shows stays); the
                                                 DELETE owed, naming the
                                                 newest applied seq
 [deleted here] --DELETE answered-->
      accepted, or already deleted --> [gone] + the note's picture
                                               deletes owed to the
                                               server
      refused: a newer row          --> [fetch owed]
 [fetch owed] --records:fetch has the note--> the note as the
                                              account has it
 [fetch owed] --the account has deleted it--> [gone]
```

**The constraint (the maintainer's, 2026-09-29).** No step may hold
the database while it waits on the network, and none may depend on
the pass's order to be right: the app can be killed between any two
arrows, and editing a note must never wait on a delete. So every box
is stored per note, a restart resumes from it, and an answer is
applied in a transaction of its own that reads the note's state
first. The pass is already a step machine that does its I/O between
steps (`pass.rs` `answered`); what is new is that the conditions live
in the stored state, not in the step order.

**What folds in, found in the same session:**

```yaml
pictures:     pass.rs first_step sends blob deletes before record
              deletes; a refused record delete would bring the note
              back without its pictures. A note's picture deletes wait
              for its record delete's acceptance
a row pulled for a note [deleted here]:
              not refused as a known deletion; the DELETE's answer
              decides (a refusal fetches, and what was pulled may
              already be enough)
fork.rs deleted_elsewhere:
              its doc comment argues a device's own delete "owes
              nothing by construction" because the pass sends deletes
              before it pulls and forgets on the answer; the new
              [deleted here] state is what that argument must now
              account for - re-derived, not assumed
a fetch that finds the note deleted:
              another device's DELETE landed first; with every device
              on these rules that is a later act the account agreed
              to - done, no retry, nothing said
a restore made on a device offline against a DELETE accepted
meanwhile:    not this task's gap - the existing deleted-elsewhere
              copy keeps it (fork.rs, sync-loop.md), save a picture
              that device never downloaded (an existing, documented
              cost)
```

**`B187`.** Naming the newest *applied* seq makes the server refuse a
Delete forever over a restore this device holds in the quarantine as
well, so `B187`'s purge is closed here; what `B187` keeps is what the
device does and says locally.

# Goal

A record delete never purges a note that has a row on the server this
device has not applied; the note comes back instead, on every device,
with its pictures.

(As filed: "A note another device restored is never purged by a
delete this device owed from before it saw the restore." Widened on
2026-09-29 to any newer row, since the server cannot tell a restore
from an edit and does not need to.)

# Acceptance Criteria

- A two-device test (the core's `two_devices` support): device A owes
  a record delete for a note (by `DeleteForever`, and by the sweep)
  and does not run a pass; device B restores the note and pushes; A's
  next pass is refused, fetches the note, and the note is on the
  account and on both devices, restored, with its pictures.
- The same with A's delete owed from before an exit flush.
- On A the note comes back where the account has it, with no notice:
  nothing distinguishes it from a restore arriving by sync.
- A Delete forever over a note whose newer row A holds in the
  quarantine is refused by the server (`B187`'s purge).
- A delete nobody raced still purges the note at A's next pass, as
  now; the existing delete-forever and sweep tests stay green.
- A retried `DELETE` answered as already deleted, and a fetch that
  finds the note deleted, each end the note as gone, with no retry
  and no error.
- A test stops the core in each state of the SC above and restarts
  it: the note resumes from that state and ends as the uninterrupted
  run does.
- The backend: `DELETE` without a newer row deletes as now; with one,
  it is refused with its code and nothing is dropped; integration
  tests over Postgres.
- Docs: `doc/architecture/wire-contract.md` and
  `doc/architecture/deletion.md` state the conditional delete;
  `core/doc/architecture/` says, as a heading stating the claim on
  the page that describes the pass, why a note's delete is stored
  state and not a step of the pass, and why its pictures wait;
  `ADR-0018` gains the revision above, and `ADR-0013` (the `DELETE`
  no longer always drops every row) and `ADR-0014` §5 (a note deleted
  here owes its pictures' deletes once its delete is accepted) gain
  theirs, as `00-RULES.md` asks of a change one record's reasoning
  rests on.

# Evidence

- `F126`'s `30-plan.md` (Open to veto V2, the SD, and Risks, first),
  2026-09-27
- `core/crates/keepclone-sync/src/pass.rs:294` (`first_step`), `:453`
  (`start_record_deletes`), at ff4cfbc8
- `doc/architecture/deletion.md`, "Purging happens when a client
  observes the window has elapsed" — `DELETE` drops every row
- `ADR-0013`'s 2026-08-13 revision: a Delete forever is "the same act"
  as the purge
- `ADR-0018`, "Why uniform append-only": server-side optimistic
  concurrency rejected, the reason the revision has to answer;
  `ADR-0027`'s 2026-08-21 and 2026-09-17 revisions: a push once named
  the `seq` it superseded, removed when every row came to merge
- `core/crates/keepclone-sync/src/fork.rs:95` (`deleted_elsewhere`),
  `pass.rs:310` (blob deletes first), `pass.rs:321` (`answered`)
- the maintainer's decision session, 2026-09-29
