# B172 — Plan

Prepared at main `2c8dc2aa` under a lead; the maintainer was not asked.

## Open to veto

| # | Default taken | Why | The alternative |
|---|---|---|---|
| 1 | The count leaves out every address that is `deleted_on_account` with no bytes here: the set `deleted_not_held` answers, the one the card and the editor leave out (`B171`). No sentence of its own | Nothing the person can do brings it. ADR-0032 r2026-10-06: "A picture that can never arrive stays the tile's to say", and ADR-0014 draws no tile for it. One rule for card and count | Count it apart and say "N pictures were removed on another device": a new `Status` field, so a message and binding change, and a sentence about something the person cannot act on |
| 2 | `not_on_device` keeps its query and its two apart-reads as they are, and takes `deleted_not_held` out of the finished `missing` set, in one place | One rule covers all three read paths (the index, a note it misses, the open note). T092's `CROSS JOIN` and its measured plan stay untouched | A `NOT EXISTS` on `blobs` inside the query plus a state check in the apart loop: two places to keep in step, and a query plan to measure again |
| 3 | Every answer to a drawing's download restates the status (`calls.rs`, the `Waiting::Bytes` arm): one that learnt the deletion, and one that stored the bytes | Criterion 1 says "from the answer that learnt it". A transfer step already restates (`application/transfer.rs:209`); a drawing's answer never did, so its stored bytes also left the count stale until the next command or pass. `restate` raises nothing when nothing moved | Restate only on a deletion learnt, and leave the stored-bytes case to the next pass (up to one 5 s cadence online) |
| 4 | No shell change: `picturesNotOnDevice` keeps its words | "N pictures are not on this device yet" is truer after the change, not different | Reword it now; `F153` rewrites the whole picture line anyway |
| 5 | Open question 2 is answered by reading `fork.rs`: yes, a copy made behind the horizon can name a deleted address for good. This task fixes only the count, which is right for it once the device's full copy learns the deletion | The count follows the row's state, not how long a note names the address. What the copy shows is a different defect, in `fork.rs` (finding below) | Fix `fork.rs` here: reseal or drop such an address. That is ADR-0014 §4 ground and widens the task |
| 6 | Pictures that also never arrive but are not answered deleted stay counted: bytes that hash wrong (`refused_blobs`, held for the session only), and a picture the account never stored (a 404, among them one refused as too large on the device that attached it) | This device cannot tell those from "not yet" (ADR-0014 §6: "not yet, never gone"); `F153` owns "a picture that can never arrive" beyond a deletion | Extend the rule here, which needs a persisted mark for a mismatch and a decision on 404s |
| 7 | Tests go beside `B171`'s in `keepclone-core/tests/application_sync.rs` ("a picture the account deleted", about :1199-1400), reusing its fixture, and the per-path claim extends `T092`'s pin test in `keepclone-core/tests/attachments.rs` | The fixture and the walk-equivalence test already exist there; `B099` edits a far section of `application_sync.rs` (about :2167-2430) | A new test file, which would copy the fixture |
| 8 | Impact 3 to 4 | `F153` turns this count into the headline's gate, and the for-good path exists | Keep 3 |

## Held for the maintainer

None. The count's new meaning is what ADR-0032 r2026-10-06 already
says; no ADR changes.

## Analysis

```yaml
count (blobs.rs:663-702, not_on_device):
  1. read_apart (:704-731): the notes the index misses
     (changed_records::misses) and the notes a shell holds open, read
     apart; their addresses kept in named_apart
  2. the query: note_index_addresses CROSS JOIN sync_records (live,
     non-empty note rows), with no row in blob_contents; rows of the
     notes read apart are skipped
  3. each address in named_apart with !holds_bytes is added
  4. missing.len()
  the blobs row's state is read nowhere, so a deleted_on_account
  address with no bytes is counted
deleted_not_held (blobs.rs:307-322): state = deleted_on_account and no
  blob_contents row; read through SyncEngine::deleted_not_held
  (engine.rs:1012) by attachment standing (cards, editor)
learning a deletion: remember_deleted (blobs.rs:209-223), from a
  transfer's download or upload answered 410 (transfer.rs:678, :790)
  and from a drawing's download (the same `downloaded`, through
  SyncEngine::download_answer). A persisted row: it survives a restart
status restated:
  after every writing command (application.rs:277), a record pass step
  (record.rs:247), a transfer step (transfer.rs:209), start, lifecycle
  NOT after a parked command's answer (calls.rs:247-263, :301-345):
  deletion_learnt redraws views and the open note only
callers of the count: status.rs:121-123 only (plus tests and the
  keystroke measurement)
```

A device holding the bytes never counts the picture, before or after:
the count reads `blob_contents`. The change is only for rows without
bytes.

## Implementation Strategy

1. In `not_on_device`, read `deleted_not_held` in the same transaction
   and remove its addresses from `missing` before counting. The doc
   comment says the count is "named, not held, and not answered
   deleted": the card's rule (ADR-0014, "What a device draws").
2. In `command_arrived`'s `Waiting::Bytes` arm, extend the events with
   `self.restate()` after `deletion_learnt` (when it ran), for every
   answer. Keep the fixed event order: views, open note, then status
   (`application-api.md`, "The order is fixed").
3. Doc comments that state the count's meaning say the new one:
   `SyncEngine::attachments_not_on_device`,
   `Account::attachments_not_on_device`.
4. Docs, below.

Rejected: a filter inside the SQL (veto 2); a new `Status` field for
deleted pictures (veto 1); clearing the row or the entry on learning
the deletion — the list a card draws is not the note's list, and no
device may write a removal nobody made (`attachments.md`, "The list a
card draws is not the note's list").

## Files to Modify

```yaml
core/crates/keepclone-sync/src/blobs.rs:
  not_on_device and its doc comment. Nothing else in the file
core/crates/keepclone-sync/src/engine.rs:
  attachments_not_on_device's doc comment only (:980-985)
core/crates/keepclone-core/src/account/attachments.rs:
  attachments_not_on_device's doc comment only (:496-498)
core/crates/keepclone-core/src/application/calls.rs:
  command_arrived's Waiting::Bytes arm: restate; deletion_learnt's or
  command_arrived's doc says the status is restated
core/crates/keepclone-core/tests/application_sync.rs:
  the claims below, in the "a picture the account deleted" section
core/crates/keepclone-core/tests/attachments.rs:
  the_status_answers_what_a_walk_of_every_note_answers and its
  walked_answers reference: a deleted-not-held address on each path
core/doc/architecture/attachments.md:
  "A picture the account deleted is drawn nowhere" (:324-345): the
  count leaves it out too; the attachments_not_on_device row (:272-275)
core/doc/architecture/application-api.md:
  the trap "The count of pictures not on this device reads the open
  note from the kept copy" (:1495-1525): what the count leaves out, one
  sentence; "AttachmentBytes is a command and not an Operation"
  (:898-900): its answer restates the status
```

No other file. Nothing under `mobile/`, `core/bindings/`,
`keepclone-storage`; no `messages.rs`, no migration.

## Task Checklist

1. Check the assumptions below against the tree.
2. Write the tests' claims (below) and see each red on the base, A4
   excepted (it guards what must not change, green before and after).
3. `not_on_device`: leave `deleted_not_held` out; doc comment.
4. `calls.rs`: restate after a drawing's download answer.
5. The two doc comments in `engine.rs` and `account/attachments.rs`.
6. Docs: `attachments.md`, `application-api.md`.
7. The core gate; `cairn arch check`; `cairn adr check`.

## Claims the tests must prove

```yaml
A1 window, transfer: a device that never held the picture learns its
   deletion by a transfer's download before the edit removing it
   arrives; read in between, the count leaves it out, and that
   transfer step's events carry StatusChanged. Red on 2c8dc2aa
A2 window, drawing: the same, learnt by a drawing's AttachmentBytes
   before any transfer; its answer's events carry StatusChanged and
   the count read after it leaves the picture out
A3 restart: a device that learnt the deletion and restarts leaves the
   picture out from its first status, asking the account nothing
A4 still coming: a picture whose download answered "not stored yet"
   is still counted after that answer
A5 every path: the pin test's account names one deleted-not-held
   address from an indexed note, from the note the index misses and
   from the open note; the count equals the walk's (the walk's
   reference leaves out deleted_not_held) and the deleted address is
   in none of it. Each of the three paths, made to count it again,
   fails the test
A6 stored bytes: a drawing's download that stores the bytes raises
   StatusChanged in its answer, the count one lower
```

The executor picks how each is shown and which mutation shows it can
fail.

## Boundaries

- **The query in `not_on_device` is not reshaped**: the `CROSS JOIN`,
  its comment and `read_apart` stay as T092 measured them.
- **`deleted_not_held`, `attachments_of` and the card's rule are not
  changed** (`B171`'s). The count reads the set; it does not redefine
  it.
- **No row and no entry is written on learning a deletion**: no
  `forget`, no removal from a note, no change to `remember_deleted`.
- **`notes_with_pictures_owed` and `notes_with_pictures_too_large` keep
  their rules** (`B107`, `F135`); a deleted address is never pending.
- **`fork.rs` is not touched** (veto 5); the copy's picture is a
  separate finding.
- **`transfer.rs` is not touched**: `B149` and `B099` are editing it.
- **`note_index.rs` is not touched**: `T093` is editing it.
- **No message, binding, migration or shell change.** `Status` keeps
  its fields and `messages.rs` its text; the shell's words stay.
- **ADR-0014 and ADR-0032 are not edited.**

## Definition of done

Product checks the paths imply (`doc/toolbox.md`):

```bash
cd core && cargo fmt --check
cd core && cargo clippy --all-targets -- -D warnings
cd core && cargo test
cairn arch check
cairn adr check
```

No device run: the change is the core's count and an event, and every
claim is a host test; the shell draws the number it is given.

Assumptions about the tree, to check before the first edit:

- `not_on_device` is called only through
  `SyncEngine::attachments_not_on_device`, and that only from
  `Account::attachments_not_on_device` and tests.
- `Status.attachments_not_on_device` is set only in `status.rs:121-123`.
- A drawing's download stores bytes and remembers a deletion through
  the same `transfer.rs` `downloaded` the transfer uses.
- No path between `arrived` and the binding restates the status after
  a parked command's answer.
- `blobs.address` is the table's primary key (migration 0005), so
  `deleted_not_held` reads only rows in that state.
- The fixture `a_note_whose_third_picture_the_account_deleted` deletes
  the blob on the fake server with no edit, and `devices.device_at`
  reopens a database file.

## Risks

- **The keystroke cost grows.** The count runs after every writing
  command; `deleted_not_held` is one more read per status. It reads
  only rows in one state, but an account with many deleted markers
  pays per row. What would show it: the scale row of
  `keystroke_over_a_session` (`doc/toolbox.md`), if the executor
  judges the read worth a measure.
- **Restating after every drawing answer.** A screen of tiles parks
  many downloads; each answer now reads the status. What would show
  it: a burst of `StatusChanged` events in a test of many tiles, or
  the status read in a profile. `restate` raises an event only when
  the value moved.
- **A reader expecting the old meaning.** Only the sync screen's line
  reads the count today; `F153` will build on the new meaning.

## In-flight tasks and landing order

```yaml
T093 (in progress): note_index.rs, application_index.rs,
  keystroke_over_a_session.rs, storage.md, application-api.md (the
  cost table and the first-view sentence). Shared: application-api.md,
  another section. Either order
B099 (in progress): push.rs, transfer.rs (a comment), storage test
  support, keepclone-sync tests, application_sync.rs (the refused-
  transfer section, about :2167-2430), sync.md, application-api.md
  (about :2299-2316), attachments.md (the 507 row, about :437).
  Shared: application_sync.rs, application-api.md, attachments.md,
  each another section. Either order
B149 (ready): transfer.rs, account/attachments.rs (opened(), only if
  Downloaded gains a variant), keepclone-sync tests,
  application_transfer.rs, attachments.md (about :466-472, :595-646),
  sync.md, application-api.md (about :1368-1385), ADR-0032. Shared:
  account/attachments.rs (B172 edits one doc comment at :496-498),
  attachments.md, application-api.md, each another section. Either
  order
F153 (being prepared): reads this count for the headline and will
  list the notes holding a missing picture. B172 lands first: F153's
  rule "synced only when nothing that can still arrive is missing"
  holds only once the count leaves deleted pictures out, and F153's
  list of notes must leave out the same set (deleted_not_held)
```

## Finding to file (the lead's call)

**A copy made behind the horizon shows a picture another device
deleted, on one device only.** `reseal_shared_pictures`
(`keepclone-sync/src/fork.rs`) lets the copy take as it is every
address the arriving checkpoint does not name, on the reading "only
this device's edit named it". An address another device removed, and
whose delete the account carried out, is also not named there. Example:
B, offline and behind the horizon, owes an edit of a note with photo
P; A removes P and its delete goes through; B's fork keeps a copy
naming P. On B, which holds the bytes, the copy shows P for good and
keeps its bytes; on every other device the copy shows no P and P can
never be fetched again. Read in the code, not run.
