# Give a projection an index so a view does not decode every note

# Abstract

Every keystroke decodes every closed note at least twice: once for each
open view's reprojection and once for the status's count of pictures not
on the device, and a third time while a picture waits to go up. A sync
tick does it four times, even after `B117`. Measured on the host in
release: a steady keystroke costs 1.2-1.4 ms with one note, 5.6-6.7 ms
with 20 and 24-27 ms with 100, and the difference is that decode, about
0.12 ms a note a walk. A device-local index of what each note says,
derived from the plaintext the device already holds, invalidated by the
database and filled by whoever reads, takes it away.

# Context

## The finding

`B109` found the constant ("every keystroke decodes every note twice",
with 20 other notes). `B117`'s preparation split the tick by stage at
N = 1, 20 and 100 (its `40-log.md`, "2026-09-25 — measurement"):

```yaml
host, release, ms          N = 1     N = 20    N = 100
steady Edit                1.2-1.6   5.6-6.7   24-27    (2N decodes)
tick after B117, of which
  closed-note decodes      0         ~9        ~40      (4N decodes)
first Edit after a tick    4.9-5.0   9.5-10.6  28
```

Every figure that grows with N is `LoroDocument::from_local` over a
closed note's row, whose cost follows the changes the row holds and not
its bytes. Nothing a projection or a count reads of a note changes
between two keystrokes in another one.

## The readers

Every path that decodes every held note to learn a few fields of it.
The plan's Analysis has each with its file and line at b4eb290
(re-read 2026-09-26, after B117, B118, T086 and T084 landed); in
short:

```yaml
per keystroke:  every open view's projection (card fields); the picture
                count (addresses); the owed and the refused lists while
                a picture waits or was refused (addresses, trashed_at)
per tick:       the same, and the transfer's walk (addresses,
                updated_at; one walk after B117)
per command:    CreateNote's rank above every note (rank); a move onto a
                tied rank (rank); removing a picture, keeping a copy and
                deleting a note (addresses); the trash window's warning
                (trashed_at); a fork's copy (rank)
```

The label strips and compaction are not readers: they are writers that
must decode what they edit. The notice and label passes read no note.

**Two per-command readers also decode the open note.** `B117`'s
execution (2026-09-25, `50-result.md`, Findings) left
`write_note_removing_blob` and `write_copy_onto_note` walking every
note with `blobs::addresses_notes_name`, which decodes the open row
as well (`keepclone-sync/src/engine.rs:760-787, 801-832` at b4eb290;
the walks at :780 and :824).
They are the plan's R8 and R9. They are rare commands and not part of
a tick, but the plan's walk ("the open note from the kept copy or a
decode") should read the kept copy for them too, as `not_on_device`
already does.

## Decided by the maintainer, 2026-09-26

The veto below was put to the maintainer and answered; where this list
and the one below differ, this list holds.

```yaml
option:      A - the table invalidated by SQLite triggers on
             sync_records, filled by readers (the plan's candidate (i))
versioning:  everything stays V1. No migration versioning of the index
             and no format stamp for an entry: nothing has shipped, and
             where an entry's shape changes, emptying the index and
             letting one full walk refill it is acceptable. The plan's
             format stamp, its golden form (X5) and X6's "entry of
             another format" half go
T040:        folded in. Its measurement is this task's (restate at
             N = 1,000 and 10,000, nothing owed and one picture owed);
             its acceptance criteria that still matter are copied below.
             T040's own record says so
same_file:   the index tables live in the SAME database file as
             sync_records, as a step of keepclone-storage's migrations,
             never a side file, so SQLCipher covers them when it is
             built. The local database is plaintext today and SQLCipher
             is intended, not built (doc/security.md, "On the device");
             the index is derived plaintext and must not outlive or
             escape that cover
ADR-0016:    r5's claim is rephrased to "App-lifecycle triggers cannot be
             trusted ...", so it cannot be read against a SQLite trigger.
             NO Revisions entry: the reasoning does not change, only the
             word that made it ambiguous (the maintainer's rule)
```

## Settled in preparation (the maintainer's veto stands)

- **The index is a device-local table the database invalidates.**
  Triggers on `sync_records`, in the same migration step, remove a
  note's entry when its row is inserted, when its `document` changes
  and when it is deleted — inside the writing transaction. A reader
  that finds no entry decodes the row once and writes it. No Rust
  writer maintains the index, so a writer forgetting to is impossible
  rather than tested against, and what any write costs is one later
  decode: the stance the engine's kept copy already takes (`sync.md`,
  "An open record's document is kept decoded between keystrokes").
  Rejected: writers maintaining it, an in-memory cache, a second column
  on `sync_records` (the plan says why).
- **An entry holds the whole `Note` the document answers, and the
  addresses it names.** The projection keeps building cards from a
  `Note` exactly as today; the sync crate's walks read address rows and
  no JSON. An entry is a pure function of its row's bytes. (A format
  stamp and a golden form were proposed here; the maintainer's
  "everything stays V1" above drops them.)
- **A note a shell holds open is never read from the index or written
  into it**: its session answers the account and the kept copy the
  engine, as today.
- **No message changes.** `Card`, `Counted`, `ViewChanged` and `origin`
  stay as they are; the index sits below `Account::notes()`, where
  `application-api.md` ("What a reprojection costs") placed it.
- **No ADR revision.** ADR-0016 decides cadence and durability, and an
  index is neither an edit nor a schedule; its r5 ("triggers cannot be
  trusted") is about lifecycle triggers a killed process never fires,
  while a SQLite trigger runs inside the transaction that writes the
  row and is lost only together with it. The rule goes to
  `core/doc/architecture/storage.md` as a trap. The claim's wording is
  made unambiguous without a revision (above).
- **T040 is answered here**, merged by the maintainer on 2026-09-26:
  its measurement (restate at 1,000 and 10,000 notes, nothing owed and
  a picture owed) is taken by this task's harness and written on the
  status section. What T040 carried that still matters: the figure and
  its method on the page the status is specified on, the owed walk's
  share as its own number, and `B107`'s V2 fold (the owed walk folded
  into `attachments_not_on_device`'s walk, halving the walks while a
  picture is owed) made only if the figure after this index asks for
  it.

## Why v2, before F117

The phone shell drives this at typing speed. A keystroke that costs
25 ms at 100 notes is a limit the shipped app has now, and the
maintainer's rule is that a known production limit is fixed in the
work.

## Where the neighbours stop

```yaml
B117  done (26eabe0): the open note's decodes in a tick, one transfer
      walk (blobs::notes_naming inside the free), note_rows_decoded
B118  done (2b7ba28): a reopened note's session, for_editing
T086  done (1856b1a): the trash check reads one register
      (Account::note_meta) and builds no Note
T084  done (22b9660): from_local decodes its change store once; this
      task lowers the number of from_locals, not their cost
B144  lands before (the maintainer's order): request timeouts and a
      transfer budget in transfer.rs and http/native.rs; no schema
B143  lands before: migration 0006 (sync_waiting) and pending_import
      dropped; this task's step is therefore 0007
T055  the checkpoint and the first write after it
T040  restate's cost: folded in here (2026-09-26), cancelled
B136  a write that changes nothing dropping the open note's kept copy
F150  after this task: parks the transfer pass at the network
```

Added 2026-09-25, from `B118`'s execution (`50-result.md`, Follow-up):
a row a pass merged from another device's deltas is fragmented, one
body piece per imported delta, for every reader that decodes it (the
projection, the status walks), not only for the reopened session that
`B118` fixed. An index miss decodes such a row once, so that cost lands
here; include a row merged from many remote deltas in the measurement.

# Goal

A steady keystroke and a tick that moves nothing decode no closed note,
and a view answers the same cards, in the same order, with the same
events, and the status the same figures.

# Acceptance Criteria

- A steady keystroke into an open note, with closed notes, the notes
  list and a label's view open and one picture owed, decodes no note row
  — counted by `B117`'s `note_rows_decoded` in the ordinary `cargo test`
  run, and failing at the base.
- A sync pass and a transfer pass that move nothing decode no note row
  once the index is filled; counted, and failing at the base.
- `RemoveAttachment` and `KeepCopyContent` on an open note decode
  neither the open row (they read the kept copy) nor the closed notes
  (they read the index), once the index is filled. This is counted.
- A sync pass that lands a remote edit of a closed note is reflected in
  the next window and in the picture count, with a test that fails if
  the index is only maintained by local commands.
- After every writer the plan lists (local edit, create, picture attach
  and remove, copy kept, pull, tombstone, local delete, fork reset, fork
  copy, compaction, label strip), every entry equals what a decode of
  its row answers — a test per writer, and a dropped trigger turns one
  red.
- An empty index answers the same cards and fills itself: the second
  projection decodes nothing. So does an entry that does not parse.
- A deleted note leaves no entry behind: its plaintext goes with its
  row, under the same `secure_delete` and checkpoint window.
- The index tables are created by a step of
  `keepclone-storage/src/migrations.rs` in the same database file as
  `sync_records`, and `storage.md` says why (SQLCipher, when built,
  covers the file and so the index; `doc/security.md`, "On the device").
- ADR-0016 r5's claim reads "App-lifecycle triggers cannot be trusted
  ..." with the rest of the sentence as it is, and the record gains no
  Revisions entry.
- `F107`'s application tests pass unchanged: the same orders,
  tie-breaks, `ViewChanged` ranges and `origin`.
- Measured in release, before and after on the same base: a steady
  keystroke and a tick at N = 1, 20 and 100; a reprojection and a
  restate at N = 1,000 and 10,000, with nothing owed and with one
  picture owed. Targets: a steady keystroke at N = 100 at most twice the
  N = 1 figure of the same run, and at N = 1,000 under a frame
  (16.7 ms); a tick at N = 100, the checkpoint left out, under a frame.
  The 10,000 figure is written down; over a frame, the log files the
  finding and does not fold in a fix.
- From T040: the restate figure at 1,000 and 10,000 gives the owed
  walk's share as its own number, and the figure with its method is
  written on the page the status is specified on, so the next person
  compares rather than re-measures. `B107`'s V2 fold is made only if
  that figure asks for it, and the log says which.
- `core/doc/architecture/storage.md` says what the index holds, who
  invalidates it and who fills it, with a `trap:`; `application-api.md`
  carries the figures ("What a reprojection costs", and the status
  section).
- No message change; the core gate in `core/CLAUDE.md` is clean, and
  the browser check still reaches the schema's version.

# Evidence

- `B109`'s `40-log.md` ("The constant is T040's, and it is large here")
  and `50-result.md`
- `B117`'s `40-log.md`, the stage split at N = 1, 20, 100, and its plan
  ("Rejected on the way": a card cache is T027's)
- `core/crates/keepclone-core/src/application.rs` `project`,
  `account/notes.rs` `notes`, `keepclone-sync/src/blobs.rs` (every
  walk), `keepclone-sync/src/store.rs` `save_record` and
  `forget_record` — the two functions every note row write goes through
- `core/doc/architecture/application-api.md`, "What a reprojection
  costs" and the kept copy's count trap
- The `names_of` finding from `F107`'s review was fixed by 43350c6
  (`resolve_all`, one read of the labels record per projection); it is
  not this task's.
- The maintainer's decisions of 2026-09-26 (option A, everything V1,
  T040 folded in, the same file, ADR-0016's wording without a
  revision; the order B144, D022, B143, then this task, then F150), with
  the design note `doc/design-notes/2026-09-26-sync-off-the-command-path.md`
  ("Settled with the maintainer, 2026-09-26")
- `T040`'s `10-description.md` (the criteria copied above);
  `doc/security.md`, "On the device"; ADR-0016 r5
