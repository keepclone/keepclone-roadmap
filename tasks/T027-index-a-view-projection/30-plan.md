# Plan — T027

Re-read on 2026-09-26 at b4eb290 (main after B117, B118, T086, T084),
nothing run; every file and line below is b4eb290's. B144 and B143
land before this task (the maintainer's order: B144, D022, B143, T027,
F150); "Seams" says where they touch this plan, and the executor
rebases onto them before the baseline. The figures are B109's and
B117's.

The maintainer's decisions of 2026-09-26 (the description, "Decided by
the maintainer") hold over anything here: option A, everything V1 (no
format stamp, no golden form), T040 folded in, the tables in the same
file as `sync_records`, ADR-0016 r5 reworded with no Revisions entry.

## Analysis

### Every reader that decodes every closed note

A note row is decoded by `NoteRowDecodes::note` (engine.rs:175-182),
the one counted call of `LoroDocument::from_local` in the sync crate;
`note_rows_decoded()` (engine.rs:668) reads the count, and
`Application::note_rows_decoded` (application.rs:452) hands it to a
test. `Account::notes()` (account/notes.rs:272-279) takes the ids from
`record_ids` (engine.rs:547-556, which SELECTs every column,
`document` included) and reads each again through `note()` (:282-287):
a session's `Note` for an open note, otherwise `stored_note` → a
counted decode.

| reader | where (b4eb290) | runs | reaches the rows through | needs of a note |
| --- | --- | --- | --- | --- |
| R1 projection | application.rs:548-597 `project` (`notes()` :553) | per open view: every write command (`write_and_follow` :220-249, `reproject` :329-356), every pass (:290), `pulled` (sync.rs:317), a transfer only when delivery moved (sync.rs:419-421), `OpenView` (:499-513) | `Account::notes` | title, lines (preview), meta (pinned, archived, trashed_at, rank, colour, created_at, show_checkboxes, forked_from), labels, attachments, updated_at |
| R2 picture count | blobs.rs:580-593 `not_on_device` over `notes_naming` (:458-476); engine.rs:859, attachments.rs:303, status.rs:121 | every `restate` (sync.rs:436-454) | `records_of_type` + decode; the open note from the kept copy | addresses |
| R3 owed list (B107) | attachments.rs:278-291 | every `restate` while `owes_uploads` | `Account::notes` | attachments' hashes |
| R4 refused list | attachments.rs:253-266 | every `restate` while a refused row exists | `Account::notes` | attachments' hashes, trashed_at |
| R5 transfer walk (B117's one walk) | blobs.rs:390-410 `free_unnamed` → `notes_naming`; transfer.rs:160; the uploads (:161) and `download_missing` (:315-322, `by_note_recency` blobs.rs:436-451) answer from its `Freed` | every transfer pass | `records_of_type` + decode; the open note from the kept copy | addresses, updated_at |
| R6 CreateNote's rank | account/notes.rs:900-913 (from `create_note` :261) | every `CreateNote` | `record_ids` + `note()` | rank |
| R7 a move onto a tie | account/notes.rs:755-770 `manual_order` | a `MoveNote` whose neighbours do not ascend | `record_ids` + `rank_of` | rank |
| R8 a picture removed | engine.rs:780 in `write_note_removing_blob` (:760-787) | per `RemoveAttachment` | `addresses_notes_name` (blobs.rs:484-498), which decodes the open row too | addresses |
| R9 a copy kept | engine.rs:824 in `write_copy_onto_note` (:801-832) | per `KeepCopyContent` | `addresses_notes_name`, the open row decoded too | addresses |
| R10 a note deleted | blobs.rs:535-570 `queue_deletes_of_note` → `addresses_other_notes_name`; from engine.rs:716 and apply.rs:151 | a local delete forever, a tombstone pulled | `records_of_type` + decode | addresses |
| R11 a fork's copy | fork.rs:300-314 `rank_above_every_note` (from `keep_as_copy` :190) | per copy a fork keeps, inside the pull's transaction | `records_of_type` + decode; `Device` (fork.rs:137-141) knows no open ids | rank |
| R12 trash warning | application/settings.rs:180-207 `trash_due_under` | per `TrashDueUnder` | `Account::notes` | trashed_at |

**Not readers.** These do not walk every note, or must decode what
they edit:

- The label strips, `purge_label` (account/labels.rs:131-145) and
  `strip_purged_after_pull` (:180-202). They edit each note they read.
- Compaction (`compact.rs:21-46`). It rewrites the rows that owe it.
- `announce_labels`, `raise_notices`: the labels record and the notices.
- `notes_waiting_for_room` (status.rs:180-194) → `note_ids`
  (account.rs:416): ids only, while the account is full.
- Single-note reads: `Account::note`, `Account::note_meta` (T086,
  notes.rs:303-312, the trash check before every write), `rank_of`,
  `Command::Note`, `addresses_of_note` (blobs.rs:515-531). Each decodes
  one note.
- The refresh (notes.rs:472-548): B117's `nothing_reached` skips the
  open note the kept copy still describes.

A steady keystroke runs R1 once per open view and R2, plus R3 and R4
while they apply: 2N to 4N decodes. A tick runs R1 and R2 after the
pass, R5 and R2 after the transfer: 4N; the keystroke after it 2N more
(application-api.md:1180-1194 records 6N). B117's
`a_transfer_that_moves_no_picture_decodes_each_note_for_its_walk_and_count`
(application_sync.rs:2154-2166) pins R5 + R2 as `2 * 2`.

### Every writer of a note row

Every write of `sync_records` goes through `keepclone-sync/src/store.rs`:
`save_record` (:221-267, one upsert, `ON CONFLICT (record_id) DO UPDATE`,
`document` among the columns it sets), `forget_record` (:271-286, a
`DELETE`) and `mark_cut_due` (:186-192, `cut_due` only). No other SQL
outside tests touches the table; `clear_account_data` drops every table
and runs the steps again (keepclone-storage lib.rs:102-110). So a
trigger on `sync_records` sees every writer, present and future:

| writer | path (b4eb290) | the row write | what the triggers do |
| --- | --- | --- | --- |
| W1 a list command on a closed note | `apply_to_note` stored arm (notes.rs:889-893) → `write_note` → `merge_edit` (engine.rs:1155-1204, save :1201) | upsert, document changed | update removes the entry |
| W2 a keystroke on an open note | session → `write_note` → `merge_edit` | upsert | update removes it (never filled while open; a miss once closed) |
| W3 a new note | `create_note` (notes.rs:256-268) → `write_note` | insert | insert removes any |
| W4 a picture attached, removed | `write_note_with_blob` (engine.rs:727-750), `write_note_removing_blob` (:760-787) | upsert | update |
| W5 a copy's content kept | `write_copy_onto_note` (:801-832) | two upserts | update, both |
| W6 a pull, a fetch, a quarantine release | `import` → apply.rs:348 (the fetch of a fork's reset reaches it through `fetch_records`, fetch.rs:73-102) | upsert, or insert for a new record | update or insert |
| W7 a tombstone pulled | `apply_tombstone` apply.rs:132-154, `forget_record` :152 | `DELETE` | delete removes the entry |
| W8 a local delete forever | `delete_record` engine.rs:709-722: `forget_record`, then the tombstoned row saved | `DELETE`, then insert (same bytes, `tombstoned = 1`) | delete, then insert; a walk never lists a tombstoned row |
| W9 a tombstone sent | pass.rs:231 `forget_record` | `DELETE` | delete |
| W10 a fork's reset | fork.rs:89 | upsert, document changed | update |
| W11 a fork's copy | fork.rs:201 | insert | insert |
| W12 compaction | compact.rs:42 | upsert: other bytes, same state | update; one later decode (V3) |
| W13 a rebuild on a cut | rebuild.rs:56 (account records) | upsert | update; no note entry exists |
| W14 a seal | seal.rs:285 (a cut rewrites an account record's document) | upsert | update where the bytes changed, else nothing |
| W15 flags only: `bring_due_forward` (engine.rs:1141), a retire (apply.rs:394), the refetch mark (fetch.rs:63), `mark_cut_due` | upsert with the same document, or `UPDATE … SET cut_due` | nothing: the update trigger fires only on a changed document |
| W16 a label strip | `write_records` / `write_records_removing_a_name` from account/labels.rs | upsert | update |
| W17 an account record's merge on adoption | account_records.rs:198, :207 | `DELETE`, insert | delete, insert; no note entry exists |
| W18 sign-out, a new account | `clear_account_data` | every table dropped, the steps run again | the index and its triggers are rebuilt empty |

**Fork and fetch are covered by the triggers, verified at b4eb290**:
`behind_horizon` saves the reset note through `save_record` (fork.rs:89),
`keep_as_copy` inserts the copy (:201), `deleted_elsewhere` ends in
`apply_tombstone`'s `forget_record`, `refetch_reset_notes` applies the
fetched rows through `apply_pulled` → `import` → `save_record` and then
flips `refetch_due` with the document unchanged (fetch.rs:59-67). None
writes a note row any other way.

## Implementation Strategy

### The index

Migration step **0007** in `keepclone-storage/src/migrations.rs` (B143
takes 0006) adds two tables and three triggers, in the same database
file as `sync_records`. `keepclone-sync` gives the columns their
meaning in a new module, `note_index.rs`.

```sql
-- 0007, the shape (names final, formatting the executor's)
CREATE TABLE note_index (
    record_id TEXT PRIMARY KEY,
    updated_at INTEGER,          -- the Note's; NULL before the first edit
    note TEXT NOT NULL           -- the Note as JSON (serde)
);
CREATE TABLE note_index_addresses (
    record_id TEXT NOT NULL,
    position INTEGER NOT NULL,   -- the note's attachment order
    address TEXT NOT NULL,       -- filtered as addresses_named_by filters
    PRIMARY KEY (record_id, position)
);
CREATE TRIGGER note_index_forget_inserted AFTER INSERT ON sync_records
BEGIN
    DELETE FROM note_index WHERE record_id = new.record_id;
    DELETE FROM note_index_addresses WHERE record_id = new.record_id;
END;
CREATE TRIGGER note_index_forget_rewritten
    AFTER UPDATE OF document ON sync_records
    WHEN old.document IS NOT new.document
BEGIN
    DELETE FROM note_index WHERE record_id = old.record_id;
    DELETE FROM note_index_addresses WHERE record_id = old.record_id;
END;
CREATE TRIGGER note_index_forget_deleted AFTER DELETE ON sync_records
BEGIN
    DELETE FROM note_index WHERE record_id = old.record_id;
    DELETE FROM note_index_addresses WHERE record_id = old.record_id;
END;
```

**Why each trigger exists.** Insert, update and delete each remove the
entry, so an entry cannot outlive a change to its row's bytes whatever
path wrote them. The update trigger's `WHEN` spares a write that
changes flags only (W15). The insert trigger covers an insert that
meets an entry left behind; an upsert's `DO UPDATE` fires the update
trigger instead. The delete trigger takes the plaintext away with its
row, under the same `secure_delete` and checkpoint window (storage.md,
"A freed page is given back zeroed"). `position` keeps the download
order R5 has today within a note (`by_note_recency` keeps first-met
order), and lets a note name one address twice without a key clash.

**What fills it.** Only a reader, only on a miss, only from the row's
own bytes, inside the transaction that read them: decode the row
(counted), build its `Note`, write the entry and its addresses
together, so a miss by any walk fills both tables. An entry whose JSON
does not parse is a miss and is overwritten. A row that fails to decode
fails its reader exactly as today, and nothing is written. A fill that
fails to write fails its reader with the storage error it already has
(V4).

**The open note is never read from the index or written into it.** The
kept copy exists only for an open record (`Kept::keep` returns unless
`open`), so the kept copy never fills an entry either.

- The account answers an open note from its session, as `note()` does.
- The engine's walks read it from the kept copy while the copy
  describes the row (`KeptDocuments::note_describing`), or decode it
  without filling.
- "Open" is the engine's `open_records`. R11 runs inside the pull with
  a `fork::Device` that has no open ids: it is given them (a field on
  `Device`, filled where `Reader::device()` builds it).

A keystroke rewrites the open note's row, which removes its entry;
filling it would cost a decode and a `Note` build every keystroke and
buy nothing.

**One walk, three shapes of answer**, all in `note_index.rs`, each
filling misses first and each inside the caller's transaction. The
walk lists `sync_records` (`type = 'note'`, `tombstoned = 0`, non-empty
`document`, id order) left-joined to the index; a hit reads no
`document` column.

- **Every held note, in id order.** A closed note with its `Note`; an
  open note as its id alone. `Account::notes()` becomes this, with each
  open id answered by its session (an open id with no session reads as
  `note()` does today).
- **The addresses every note names**, and "every note but `note_id`"
  for R10. Closed notes from `note_index_addresses`; the open note from
  the kept copy or an unfilled decode. R2, R8, R9, R10 use it.
- **`NotesNaming`, kept as its type**: per note `(updated_at, addresses)`
  in walk order, for `free_unnamed`, the uploads and `by_note_recency`.
  `Freed` and `NotesNaming`'s methods keep their signatures, so B144's
  loops over them are untouched. `free_unnamed` still reads inside its
  own transaction (attachments.md, "The free reads the notes inside the
  transaction that forgets the rows").

R3, R4, R6, R7, R11 and R12 read the first shape and keep their own
filters. R6 and R7 stop going through `record_ids`. `record_ids`
SELECTs the id column only; its callers left are the label strips,
`notes_among` and `note_ids`.

**No format stamp** (the maintainer: everything stays V1). Where
`Note`'s shape changes before release, that change adds a migration
step that empties `note_index` and `note_index_addresses`, and one full
walk refills them. The trap in storage.md says so, because serde reads
a missing `Option` field as `None` and would not notice.

**The same file.** 0007 creates the tables beside `sync_records`, so
SQLCipher covers them when it is built (`doc/security.md`, "On the
device"). The entry holds the note's current state and no history, so
ADR-0040 r6's horizon (deleted text does not outlive a checkpoint here)
is not undercut. `storage.md` says both beside the trap.

**Serde** (derive) goes into `keepclone-document` for `Note` and every
type it reaches: `Line`, `RichText`, `Span`, `Marks`, `Mark`, `Heading`,
`MetaKey` (a map key: a unit variant serialises as a string),
`MetaValue`, `AttachmentRef` (`Key` is `u64`, exact in serde_json).
`serde` is already a workspace dependency with `derive`
(core/Cargo.toml:33), used by sync, core and crypto. The document
crate's behaviour does not change; its slice page lists the derives
(V2).

### The startup cost

An empty index (0007 on an existing file, a sign-in, `clear_account_data`)
is a miss for every note: the first reader decodes each note once and
fills its entry — in practice the shell's first `OpenView` after
`Start`, whose `restate` then hits. The maintainer accepted a one-time
full walk. By B117's 0.12 ms a decode that is about 0.15 s at 1,000 and
1.5 s at 10,000 on the host, plus the inserts. A start over a filled
index decodes nothing; a pass that pulls k notes costs k decodes at the
next projection. Measured, recorded, no target; over a second at 10,000
on the host is a finding to file (a fill in pages), not folded in.

### Compaction

W12 rewrites a note's bytes with the same state; the update trigger
removes its entry and the next reader decodes it once. Compaction runs
only on an idle, closed note after a checkpoint of it was stored, so
that is one decode per note per checkpoint (V3).

### Why this candidate (the maintainer chose (i))

| | (i) a table invalidated by triggers, filled by readers | (i') a table every writer maintains | (ii) an in-memory cache in `Application` or `Account` | (iii) a second column on `sync_records` |
| --- | --- | --- | --- | --- |
| what keeps it honest | the database, in the writing transaction, for every writer present and future | 18 Rust call sites, each remembering | no signal from the sync crate's writers reaches the core (compaction, a fork copy, a fetch say nothing) | every `save_record` caller |
| cost of a write | one later decode of that note | a `Note` build where only bytes are held: a decode per write, the open note's keystrokes included | none | as (i') |
| cost of a start | a full walk once, while empty | none | N decodes every start | none |
| what a lie costs | a missing trigger, which a test catches | a stale card until the next write | the same | the same |

**T040's question dissolves into (i).** B117 measured restate at 95%
the `not_on_device` walk; after this task it reads address rows. The
measurement below takes T040's cells.

**Also rejected:** the entry as the card's fields only (the preview
policy lives above the sync crate, and "equal to a decode" becomes
untestable); writers pre-filling the entry from the document they hold
(a writer could again write something wrong); an incremental projection
(filed if the 10,000 figure asks for it).

## Defaults, open to veto

```yaml
V1 migration:      step 0007, after B143's 0006
                   alt: fold into an earlier step; migrations.rs refuses
                   editing a committed step, and a file at 6 never gets it
V2 serialisation:  serde derives on the document crate's model types
                   alt: a mirror type in note_index.rs, no derive in the
                   document crate, ten types copied and kept in step
V3 compaction:     invalidates like any write; one decode later
                   alt: compaction refills from the document it holds,
                   a Rust writer knowing the index
V4 a failed fill:  fails its reader with the storage error it has
                   alt: answer the decode, skip the write, log it
V5 trigger scope:  every record type (a no-op DELETE for account records)
                   alt: WHEN new.type = 'note' on each trigger
```

## Seams with the tasks landing first

```yaml
B143 (before; migration 0006):
  - 0006 creates sync_waiting and DROPS sync_records.pending_import;
    this task is 0007, and check.mjs's SCHEMA_VERSION goes 6 -> 7
  - RecordRow loses pending_import; store.rs's records_to_compact and
    seal.rs's frozen read sync_waiting. Nothing here reads either; a
    walk that names a waiting import names sync_waiting, never
    pending_import
  - a waiting row is re-imported into its record's document through
    save_record, so the triggers cover it; a record of which nothing
    applied has no sync_records row, so the walk lists no blank note
  - an entry is a function of sync_records.document alone; sync_waiting
    holds nothing a decode reads, so it gets no trigger
B144 (before; no schema):
  - transfer.rs: the budget bounds upload_owed and download_missing,
    which read freed.notes. This task changes where notes_naming reads
    from (blobs.rs) and keeps Freed / NotesNaming's signatures, so
    transfer.rs should not change; if it must, rebase onto B144's loops
  - http/native.rs: untouched here
F150 (after): a fill is a write inside the reader's own transaction, so
  "every guarantee stands on one transaction" (the design note of
  2026-09-26) holds for the index too
```

## Files to Modify

```yaml
core/crates/keepclone-storage/src/migrations.rs:  step 0007, both tables
  and the three triggers; its comment says keepclone-sync gives the
  columns their meaning and why the database, not a writer, invalidates
core/crates/keepclone-storage/tests/storage.rs:   the trigger claims
  (X1) and a cleared file with the tables and triggers working
core/bindings/wasm/check/check.mjs:  SCHEMA_VERSION 6 -> 7, nothing else
core/crates/keepclone-document/Cargo.toml, src/model.rs:  serde derives
core/doc/slices/document/document.md:  model.rs's line names the derives
core/crates/keepclone-sync/src/note_index.rs (new):  the entry, the
  fill, the walk and its three answers
core/crates/keepclone-sync/src/lib.rs:     the module; what the engine
  exposes
core/crates/keepclone-sync/src/store.rs:   the table list in the module
  comment; record_ids' query (id only) if it lives here
core/crates/keepclone-sync/src/blobs.rs:   notes_naming, not_on_device,
  addresses_notes_name, addresses_other_notes_name over note_index
core/crates/keepclone-sync/src/fork.rs:    rank_above_every_note over
  the listing walk; Device carries the open ids
core/crates/keepclone-sync/src/apply.rs:   only where Reader::device()
  builds Device
core/crates/keepclone-sync/src/engine.rs:  the listing for the account;
  record_ids selecting ids only
core/crates/keepclone-core/src/account/notes.rs:  notes() over the
  engine's listing, sessions for open ids; R6, R7 over it
core/crates/keepclone-core/src/application.rs:  project's doc comment
  (":548 ... an index is where it stops being acceptable") only
core/crates/keepclone-core/tests/ (application_view.rs,
  application_sync.rs, account_sync.rs, or a new index test file):
  the claims below; application_sync.rs:2154-2166 rewritten (X9)
core/crates/keepclone-core/tests/application_account.rs:870:  "T040
  counts what each writing command costs" -> the figure's page
core/crates/keepclone-sync/tests/ (notes.rs, attachments.rs): the
  writers only the engine reaches (fork, compaction, rebuild, fetch);
  attachments.rs:676-709 per X9
core/crates/keepclone-core/tests/keystroke_over_a_session.rs: the arms
core/doc/architecture/storage.md:  0007 in "The schema grows through
  one list"; a section with the trap "A derived table is invalidated by
  the database, never by its writers", binding migrations.rs and
  note_index.rs: the triggers, who fills, the open note, the same file,
  a Note shape change empties it
core/doc/architecture/sync.md:  "The tables": note_index and its
  addresses; the kept copy's section: the walks read the index
core/doc/architecture/application-api.md:  "What a reprojection costs"
  (:517-529) rewritten to what is built, with the figures; the status
  section's figure and method (T040's; :1022-1027 names T040 today);
  :1091 and :1180-1194, where 2N and 6N closed-note decodes are left to
  T040 and T027, to what is built
core/doc/architecture/attachments.md:  the free's walk reads the index
  inside its transaction (one line in :373's section)
doc/toolbox.md:  the measurement row (:303), if its command changes
doc/adr/0016-snapshot-cadence-and-retention.md:  r5's claim only (below)
```

### ADR-0016 r5, verbatim

Line 43 today reads "Triggers cannot be trusted for correctness,
because a killed". The claim becomes:

```yaml
  - id: r5
    kind: logical
    claim: >-
      App-lifecycle triggers cannot be trusted for correctness, because a
      killed process fires none of them. The schedule is written down in
      the same transaction as the change it describes, so whatever
      survives in the dirty set is what the last process owed and never
      delivered.
```

No Revisions entry and no new date in `revised:` (the maintainer:
removing an ambiguity is not a change of decision). Nothing else in the
record changes, the dated Revisions prose included ("fires no trigger",
"no trigger has to be trusted"), which reads unambiguously in context.

## Task Checklist

1. Rebase onto main after B144 and B143. Baseline: the core gate's
   three lines, with the counts, in `40-log.md`.
2. The measurement arms (below), run in release before anything else
   changes; figures in `40-log.md`.
3. Write C1 and C2 first; they fail at the base with the decode counts
   the Analysis predicts.
4. Step 0007 with X1; `check.mjs` to 7. A migrated file and a cleared
   one both have the tables and the triggers.
5. The serde derives.
6. `note_index.rs`: the fill and the walk, with X4, X6, X7.
7. The readers, in this order: R1 and R12 (through `notes()`), R3 and
   R4, R2, R5, R8 to R10, R6, R7, R11. The tests stay green after each,
   but X9's; C1 and C2 turn green.
8. The writer claims (X8); run each mutation named and record the
   result.
9. Measure again, record against the targets; decide B107's V2 fold
   from the owed walk's share and say which in the log.
10. ADR-0016 r5; the docs; the browser check; the gate.

## The measurement

B109's harness, `keystroke_over_a_session.rs`, with B117's tick arm
(`tick_arm`, :672-713). Ignored tests, release, `--test-threads=1`;
before and after on the same base; five samples where a cell is one
command.

```yaml
per keystroke:  N = 1, 20, 100 closed notes; the notes list open; one
                200-line note open; Edit + Note read; median of
                keystrokes 50-100; decodes per keystroke
per tick:       the same, B117's tick (SyncPass, TransferPass, the
                first Edit after); the checkpoint reported apart;
                decodes per tick
at scale:       N = 1,000 and 10,000, built below the facade (CreateNote
                walks every note for its rank, so a facade-built 10,000
                is quadratic at the base): a steady Edit; one SetPinned
                on a closed note (reproject + restate); Command::Status
                apart; each with nothing owed and with one picture owed,
                so the owed walk's share is its own number (T040)
cold start:     N = 1,000 and 10,000: the first OpenView over an empty
                index (the fill) and the one after it; recorded only
fragmented:     one closed note merged from many remote deltas (B118's
                follow-up): its miss decode, and that its hit costs what
                any hit costs
```

**Targets** (host, release, read with ±30%):

- decodes: 0 per steady keystroke and 0 per tick that moves nothing,
  once filled (C1, C2 count them in `cargo test`)
- a steady Edit at N = 100: at most 2× the N = 1 figure of the same run
- a steady Edit at N = 1,000: under 16.7 ms
- a tick at N = 100, the checkpoint left out: under 16.7 ms
- N = 10,000 and the cold start: recorded; over a frame (a second for
  the cold start), a finding to file

## Tests

Claims; the test design is the executor's. Each names the mutation that
must turn it red. "Counted" is `note_rows_decoded` across the commands.

```yaml
C1  a steady keystroke decodes no note row: N >= 3 closed notes (one with
    a picture owed, so R3 runs), the notes list and a label's view open,
    one note open and typed into. Red at the base (4N or more).
    Mutations, each red alone: the projection reading closed notes by
    read_note; the count decoding closed rows; the owed list by decode
C2  a sync pass and a transfer pass that move nothing, after one tick
    filled the index, decode no note row. Red at the base. Mutation: the
    transfer's walk decoding closed rows
C3  RemoveAttachment and KeepCopyContent on an open note, index filled,
    decode no row: the open note from the kept copy, the closed ones
    from the index. Mutation: R8's walk decoding the open row
X1  storage: an entry is gone after its row is inserted over a leftover,
    after its document changes, and after its row is deleted; it stays
    after a write that changes flags only; the real save_record and
    forget_record. Mutations: each trigger dropped (its case red); the
    WHEN dropped (the flags-only case red)
X2  a pass that lands another device's edit of a closed note shows it in
    the next window (title, colour) and in the picture count (a picture
    it adds). Mutation: the update trigger dropped
X3  every entry equals what a decode of its row answers: an oracle the
    writer tests call at their end, reading the tables directly
X4  a Note using every field (title, marks, headings, a checklist with
    ticked and nested items, every register, labels, attachments with
    and without dimensions and one that is not an address, one address
    named twice, a note never edited) comes back from the index equal to
    its decode, its card equal in every filter and sort, its addresses
    in the note's order. Mutation: the fill dropping a field
X6  an entry whose JSON does not parse is answered by a decode and
    rewritten; no reader errs. Mutation: the parse error propagated
X7  an empty index (a file migrated from B143's step 6, and one after
    clear_account_data) answers the same cards, and the second projection
    decodes nothing. Mutation: the fill not writing
X8  the writers, each through its real path, then X3's oracle and the
    visible effect in the next window, count or order:
      W1 SetPinned and SetColour from the list on a closed note
      W2 a note typed into, then closed: the list shows the new title
      W3 CreateNote: the card appears, first under the manual order
      W4 a picture attached to a closed note, then removed
      W5 KeepCopyContent: both cards
      W6 X2; and a fork's refetch landing rows into the reset note
      W7 a tombstone pulled: the card leaves; no entry names the id;
         its pictures leave the count
      W8 DeleteForever: the same
      W10 a fork's reset of a closed note: the checkpoint's state
      W11 a fork's copy: its card appears, ranked first
      W12 a compaction: the same card; the entry equals the compacted
          row's decode
      W16 a label purged: the chip leaves the card
    Mutations: the update trigger dropped (W1, W2, W4, W5, W6, W10, W12
    or W16 red); the insert and delete triggers dropped together (W3,
    W7, W8 or W11 red); the delete trigger alone (W7 and W8's "no entry
    names the id" red)
X9  F107's application tests pass unchanged. B117's counted tests pass
    unchanged but three, whose asserted count is the decode this task
    removes: application_sync.rs:2154-2166 (a transfer that moves no
    picture decodes 2 * 2) becomes 0 once the index is filled, renamed
    after what it then proves; keepclone-sync attachments.rs:676-690 and
    :695-709 keep their count on a cold index (the walk's fill) and gain
    a second transfer that decodes nothing
```

## Boundaries

- **No message changes.** `Card`, `Counted`, `ViewChanged`, `origin`,
  `Status` and `Failure` stay as they are; `messages.rs` and the
  bindings' sources are untouched. `check.mjs` changes its schema
  number only.
- **No Rust writer knows about the index.** `merge_edit`, `apply.rs`'s
  import and tombstone, fork.rs's writes, `compact.rs`, `rebuild.rs`,
  `seal.rs`, `store::save_record`, `store::forget_record` do not change
  to maintain it; the database does. The label strips and compaction
  keep decoding what they edit.
- **An entry comes only from its own row's bytes**, in the transaction
  that read them. Never from a session (it may hold a reset the row does
  not) and never from the kept copy (it exists only for an open note).
- **The open note is never read from the index or written into it.**
  The kept copy stays in its slot and is read in place, as B109 and B117
  left it; B117's refresh skip (`nothing_reached`) is untouched.
- **`free_unnamed`'s property stays inexpressible.** It reads inside its
  own transaction and is never handed a set; `Freed` and `NotesNaming`
  keep their signatures.
- **Single-note reads keep decoding**: `Account::note`, `note_meta`,
  `read_note`, `rank_of`, `Command::Note`, `addresses_of_note`.
- **`project`, `card_of`, `preview_of`, `order_key`, `admits`,
  `moved_range` and `View` do not change**, bar `project`'s doc comment.
  The `Note` they are handed comes from another place.
- **ADR-0016 changes in r5's claim alone**, as written above.
- **Not here:** the checkpoint (T055); a reopened session (B118, done);
  an incremental projection or a paged cold fill (filed if the figures
  ask); narrowing the label strips by the index; B107's V2 fold unless
  the owed walk's share asks; `mobile/`, `frontend/`,
  `core/bindings/flutter`, `core/bindings/wasm/src`.

## Definition of done

`<base>` is the commit the branch is cut from, after B144 and B143.

```sh
cd core && cargo fmt --check                             # clean
cd core && cargo clippy --all-targets -- -D warnings     # clean
cd core && cargo test                                    # all green; C1-C3,
                                                         # X1-X8 new
cd core && cargo test --release -p keepclone-core \
    --test keystroke_over_a_session -- --ignored --nocapture \
    --test-threads=1                                     # ran before and after;
                                                         # figures in 40-log.md
cd core && wasm-pack build bindings/wasm --release --target web
node core/bindings/wasm/check/check.mjs --browser chromium   # every field
                                                         # passed; migration at 7
grep -n "note_index" core/crates/keepclone-storage/src/migrations.rs
                                  # step 0007: both tables, three triggers
grep -n "record_ids(RecordType::Note)" \
    core/crates/keepclone-core/src/account/notes.rs      # returns nothing
grep -n "App-lifecycle triggers cannot be trusted" \
    doc/adr/0016-snapshot-cadence-and-retention.md       # one line, r5
git diff -U0 <base> -- doc/adr/0016-snapshot-cadence-and-retention.md \
    | grep -c "^@@"                                      # 1: r5's claim only
git diff --stat <base> -- \
    core/crates/keepclone-core/src/application/messages.rs \
    core/bindings/flutter core/bindings/wasm/src mobile frontend  # empty
cairn context core/crates/keepclone-storage/src/migrations.rs   # lists the
                                                         # new index trap
grep -rn "T040" core/doc core/crates                     # returns nothing
```

The targets are read from the measurement. If one is missed, the log
names the term that stands in the way.

## Risks

- **A trigger that does not fire where it is thought to.** An upsert's
  `DO UPDATE` fires update triggers, not `AFTER INSERT`; `INSERT OR
  REPLACE` fires no delete trigger unless recursive triggers are on. The
  insert trigger closes that gap; X1 proves each case against the real
  `save_record`.
- **`clear_account_data` drops tables in `sqlite_master` order**, so
  `note_index` may go before `sync_records` while the triggers naming it
  still exist. A `DROP TABLE` fires no delete trigger, so nothing runs
  against the missing table; X7's cleared file shows it.
- **An entry of an old shape read as the new one.** Serde reads a
  missing `Option` field as `None`. Accepted (everything V1): a change
  to `Note`'s shape adds a step emptying the index; the trap says so.
- **The per-note constant only moves.** A hit costs a row and a JSON
  parse where a miss cost a Loro decode. If parsing dominates at 1,000,
  the entry's shape is the lever, not the design; the 1,000 target makes
  it a failure rather than a note.
- **Reads now write.** A projection or a restate that misses writes in
  its transaction; a filled index writes nothing. A disk that refuses
  the write fails the reader (V4).
- **wasm.** The triggers run in the OPFS build's SQLite too; the browser
  check shows the migration reached 7 there. A `sqlite-wasm-rs` built
  without triggers would fail there, not in `cargo test`.
- **The base moves.** B144 and B143 land first; B143's 0006 and its
  `RecordRow` change are what this plan's numbering and queries assume.

## Findings to file (not folded in)

- If the 10,000 figure is over a frame: an incremental projection that
  rebuilds only the cards whose entries were removed since the last one;
  the emptied entries are already the change set.
- If the cold start at 10,000 is over a second on the host: a fill in
  pages across commands.
- `SyncEngine::record_ids` loads every document to answer ids; this task
  narrows it, so it needs no task. Recorded because the status's
  `notes_waiting_for_room` depends on it while the account is full.
