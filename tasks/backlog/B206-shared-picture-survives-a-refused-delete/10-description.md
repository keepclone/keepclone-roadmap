# Keep a picture on a note that comes back after Delete forever, when another deleted note showed it too

# Abstract

A picture can be lost when two notes on a phone show the same stored
picture, the person deletes both forever, and the server refuses the
first delete because another device restored or changed that note: the
note comes back, but the second delete has already removed the picture
from the account, so every other device shows it as deleted. Two notes
show one stored picture only for a while, on a phone that has received
half of another device's "Keep the copy" from the copy review (the note
with the picture, not yet the copy without it), so this is rare. It
belongs in v2.1, whose closed scope still takes a found task that loses
data, and it needs `B182`'s waiting picture deletes, which is where the
fix goes.

# Context

Raised in `B182`'s result (Follow-up, "Not filed, for the lead to
weigh"): "a picture's delete waits on one note (`blob_deletes` keys on
the address). If two notes ever named one address — ADR-0014 §4
re-seals a copy's pictures so that they do not — and both were deleted
here, with only the first refused back, the second's accepted delete
would owe the address and take the picture the returned note shows.
Only reachable where §4 already failed."

Terms: a picture's *address* is the hash of its sealed bytes, the key
it is stored under on the server (ADR-0014 §2). A delete *waits* when
the device keeps a picture's delete unsent until the server takes the
delete of the note that named it (`B182`).

## The loss, on `B182`'s branch

```yaml
blobs.rs:
  queue_deletes_of_note: >-
    a note deleted here queues the delete of each address it names,
    waiting on that note, unless another note this device holds names
    the address
  queue_delete_waiting_on: >-
    INSERT ... (address, waits_on) ON CONFLICT (address) DO NOTHING -
    one row per address, waiting on one note
  drop_deletes_waiting_on: a refused delete fetched back drops the rows
    waiting on that note
store.rs delete_here: the note's row keeps no document, so it names
  nothing from then on
the_sequence (N1 and N2 both name address X):
  1. Delete forever N1: N2 names X, so no delete of X is queued.
  2. Delete forever N2: N1 names nothing now, so X's delete waits on N2.
  3. The server refuses N1's delete (a newer row: restored or edited
     elsewhere) and takes N2's: X's delete is owed and sent.
  4. N1 is fetched back naming X, but the account holds only a marker
     at X: every other device shows the picture as deleted, and the
     bytes this device may still hold are the only copy left.
other_ways_in: the trash's seven-day sweep deletes both the same way
  (sweep_trash, delete_record per note); the order of 1 and 2 decides
  which note's refusal loses the picture.
```

## Whether two notes can name one address today

Not on the device that writes them; yes, for a while, on another.

```yaml
one_device (main a9ad5609):
  attach: seal_blob draws a fresh content key per picture, so each
    attach is a new address (keepclone-crypto blob_envelope.rs:103,
    keepclone-core account/attachments.rs attach_picture)
  horizon copy: fork.rs reseal_shared_pictures seals again every address
    the account's checkpoint names; the rest only this device's unsent
    edit named, and the reset note drops them
  deleted-elsewhere copy: every picture sealed again (fork.rs
    deleted_elsewhere)
  Keep the copy: account/copies.rs keep_copy_content moves the copy's
    pictures onto the note and takes them off the copy in one
    transaction (attachments.md, "The review that keeps the copy's
    content moves its pictures")
another_device:
  why: >-
    Keep the copy writes two records, the note (gains the pictures) and
    the copy (loses them, trashed). They travel as two rows: a push
    refuses per record (push.rs, `ack.rejected`; ACCOUNT_FULL keeps one
    waiting while the other is stored), and a pull applies page by page,
    each page committed (pass.rs step 4). A device that applies the
    note's row before the copy's holds two notes naming one address
    until the copy's row arrives - one pass, or as long as the account
    stays full on the device that kept.
  not_reproduced: no test drives two devices through this window
```

So `B182`'s "only reachable where §4 already failed" holds per device,
but §4's "no address is ever named by both" is a property of one
device's write, not of what another device holds in between.

## Open questions

- **Where the fix goes.** Options seen, none argued: (a) a delete
  waits on every deleted-here note that named the address, owed only
  when the server has taken all of them (a waits_on set, not one
  column); (b) when a refused delete brings a note back, any owed or
  sent delete of an address it names is dropped or answered by
  re-uploading bytes still held here; (c) the copy review's keep writes
  the copy's half first, so no device ever holds both naming the
  address. (c) closes only this way in; (a) closes the queue whatever
  makes the address shared.
- **Whether the window needs its own test** with two devices, or a
  core test seeding two notes with one address is enough evidence.

# Goal

A note fetched back after its delete was refused shows every picture
it had, whatever other note deleted on this device named the same
address.

# Acceptance Criteria

- A core test: two notes naming one address, both deleted forever, the
  server refusing the first and taking the second; after the pass the
  first note is back and the account still holds the picture's bytes
  (no DELETE of the address sent). Red on `B182`'s tip, in both delete
  orders.
- The same with the trash's sweep deleting both.
- The waiting-delete paragraph in `core/doc/architecture/sync.md` ("A
  note's delete is stored state, not a step of the pass", from `B182`)
  and `blobs.rs`'s module doc say what a delete waits on when two
  notes name the address.
- `cd core && cargo clippy --all-targets -- -D warnings` and `cargo
  test` are clean.

# Evidence

- `B182`'s `50-result.md`, Follow-up; its branch
  `fix/B182-a-delete-never-wipes-a-restore`, `core/crates/keepclone-sync/src/blobs.rs`
  (`queue_delete_waiting_on`, `queue_deletes_of_note`,
  `drop_deletes_waiting_on`), `store.rs` (`delete_here`), `checked.rs`
  (`tombstone`).
- Main `a9ad5609`: `keepclone-sync/src/fork.rs`, `checked.rs`
  (`copy_onto_note`), `push.rs` (per-record `rejected`), `pass.rs`
  (pull page by page); `keepclone-core/src/account/copies.rs`;
  `core/doc/architecture/attachments.md`, "A horizon copy's pictures
  are sealed again".
- ADR-0014 §4 and §5.
