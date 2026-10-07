# Keep a picture on a note that comes back after Delete forever, when another deleted note showed it too

# Abstract

A picture can be lost when two notes on a phone show the same stored
picture, the person deletes both forever, and the server refuses the
first-deleted one because another device changed or restored it: that
note comes back, but the second note's delete was taken and has
already removed the picture from the account, so no device that lacks
its bytes can ever show it again. Two notes show one stored picture
only for a while, on a phone that holds the note's half of another
device's "Keep the copy" (the copy review) while the copy's half has
not reached the account, so this is rare. It belongs in v2.1, whose
closed scope still takes a found task that loses data, and the fix goes
into `B182`'s waiting picture deletes.

# Context

Raised in `B182`'s result (Follow-up, "Not filed, for the lead to
weigh"). Terms: a picture's *address* is the hash of its sealed bytes,
the key the server stores it under (ADR-0014 §2). A delete *waits*
when the device keeps a picture's delete unsent until the server takes
the delete of the note that named it (`B182`).

## The loss, at main 88afcfd0 (read, not run)

```yaml
blobs.rs:
  queue_deletes_of_note: >-
    a note deleted here queues the delete of each address it names,
    waiting on that note, unless another note this device holds names
    the address; then it records nothing at all
  queue_delete_waiting_on: one row per address (blob_deletes, address
    primary key), waiting on one note
store.rs delete_here: the note's row keeps no document, so it names
  nothing from then on
the_sequence (N1 and N2 both name address X):
  1. Delete forever N1: N2 names X, so nothing is recorded for X.
  2. Delete forever N2: N1 names nothing now, so X's delete waits on N2.
  3. Step 3 of the next pass: the server refuses N1's delete (a newer
     row) and takes N2's. X's delete is owed, and the second blob-delete
     stage sends it in the same pass (pass.rs record_delete_answered,
     transfer.rs start_blob_deletes).
  4. Step 5 fetches N1 back, naming X. The account holds a marker at X,
     and an upload to a marker is refused 410 (ADR-0014 §5).
the_bytes: >-
  The fetch-back restores the reference, not the account's bytes. This
  device keeps its own bytes (its row stays confirmed, so it never
  uploads them again) unless a transfer pass's free ran between steps 3
  and 5, when no note named X. A device holding the bytes still draws
  the picture; every other device, and every new one, gets 410 and
  draws nothing.
other_ways_in: >-
  the sweep and Empty trash delete both in one write, the same way; and
  with N1 deleted here, N2 leaving another way — a pulled tombstone or
  an edit that removes the picture — owes X at once while N1 may still
  come back.
```

## How two notes come to name one address

Not on the device that writes them (ADR-0014 §4: every attach seals a
new address; a fork's copy seals again; the keep moves the copy's
pictures onto the note and off the copy in one transaction). On another
device, for a while:

```text
SD  the keep's two records reaching a second device B

 A: keep the copy   one transaction: N gains X, C loses X and is trashed
 A: push            two rows; refusals are per record (push.rs Refusals:
                    account_full, a checkpoint behind, a held row), so
                    N's row can be stored while C's waits on A
 B: pull            page by page, each page committed (pass.rs step 4)
 B now holds        N naming X, and C's older rows naming X
```

B's pull stopping between two pages is not enough on its own: C's newer
row is then on the account, C's delete is refused, and C comes back
naming nothing. The loss needs C's newer row off the account, and the
first-deleted of N and C refused while the other is taken.

## Decided in preparation (under the lead, open to veto in `30-plan.md`)

- **Where the fix goes**: a note deleted here holds every address it
  named until the server answers its own delete, whether or not another
  note names the address, and no delete of a held address is sent.
  Re-uploading is impossible (the marker), and reordering the keep's
  rows does not survive a per-record refusal.
- **The evidence**: one test through the keep's real window across
  devices, and the rest at the sync engine's level, seeding two notes
  naming one address.

# Goal

A note fetched back after its delete was refused shows every picture
it had, whatever other note on this device named the same address and
however that note left.

# Acceptance Criteria

- Through the copy review's keep on one device and a second device
  holding both halves of it: the note and the copy deleted forever
  there, the first-deleted refused and the other taken, the first comes
  back on both devices with every picture it names stored on the
  account, and no DELETE of those addresses was sent.
- With two notes naming one address on one device, in each delete
  order: the refused note comes back with the picture on the account;
  both taken, the address's delete is sent once, after the second.
- The same when both are deleted in one write, as the sweep and Empty
  trash delete them.
- The same when the other note leaves by a pulled tombstone or by an
  edit removing the picture while the first one's delete is unanswered.
- A file at schema step 9 keeps every owed delete owed and every
  waiting one waiting.
- `core/doc/architecture/sync.md` ("A note's delete is stored state,
  not a step of the pass"), `attachments.md`, `storage.md`,
  `blobs.rs`'s module doc and ADR-0014's revisions say what a picture's
  delete waits on when two notes deleted here name it.

# Evidence

- `B182`'s `50-result.md`, Follow-up; at main 88afcfd0:
  `core/crates/keepclone-sync/src/blobs.rs` (`queue_deletes_of_note`,
  `queue_delete_waiting_on`, `owe_deletes_waiting_on`,
  `drop_deletes_waiting_on`, `kept_deletes`), `store.rs`
  (`delete_here`), `checked.rs` (`tombstone`, `copy_onto_note`),
  `pass.rs` (`record_delete_answered`), `fetch.rs` (`fetched`),
  `apply.rs` (`apply_tombstone`, `row_applied`), `transfer.rs`
  (`blob_delete_answered`), `push.rs` (`Refusals::of`);
  `keepclone-core/src/account/copies.rs` (`Keeping::write`).
- ADR-0014 §4, §5 and its 2026-10-07 revision.
