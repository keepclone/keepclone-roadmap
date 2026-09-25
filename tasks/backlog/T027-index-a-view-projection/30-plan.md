# Plan — T027

The base is main after `B117` lands (its `note_rows_decoded`, its one
transfer walk, its skip of the refresh). Read at f39b230, nothing run;
line numbers are f39b230's and move with B117. The figures are B109's
and B117's.

The maintainer's decisions of 2026-09-26 (the description, "Decided by
the maintainer") hold over this plan where they differ: no format stamp
and no golden form (X5 and X6's format half are dropped below); the
tables in the same file as `sync_records`; ADR-0016 r5's wording made
"App-lifecycle triggers" with no Revisions entry; T040's measurement
and criteria are this task's.

## Analysis

### Every reader that decodes every closed note

A note row is decoded by `LoroDocument::from_local`, directly in the
sync crate or through `SyncEngine::read_note` (engine.rs:449, `read`
:946-963). `Account::notes()` (account/notes.rs:272-279) takes the ids
from `record_ids` (engine.rs:461-470, which SELECTs every column,
`document` included) and then reads each row again through `note()`: a
closed note's bytes are read twice and decoded once per call.

| reader | where | runs | reaches the rows through | needs of a note |
| --- | --- | --- | --- | --- |
| R1 projection | application.rs:540-591 `project` (`notes()` :545) | per open view: every write command (`write_and_follow` :220, `reproject` :329), every pass (:295), every transfer (sync.rs:389; B117 makes it conditional), `OpenView` (:491) | `Account::notes` | title, lines (preview), meta: pinned, archived, trashed_at, rank, colour, created_at, show_checkboxes; labels; attachments (hash, mime, width, height); updated_at |
| R2 picture count | blobs.rs:524-558 `not_on_device` via engine.rs:750, attachments.rs:303, status.rs:121 | every `restate` (sync.rs:405): every write command, every pass, every transfer | `records_of_type` + `from_local` (open note: kept copy) | addresses |
| R3 owed list (B107) | attachments.rs:278-294 | every `restate` while `owes_uploads` | `Account::notes` | addresses |
| R4 refused list | attachments.rs:253-270 | every `restate` while a refused row exists | `Account::notes` | addresses, trashed_at |
| R5 transfer walks | blobs.rs:380-395 `free_unnamed`, :398-411 `addresses_notes_name`, :433-460 `addresses_by_note_recency`; transfer.rs:153, :156, :320 | every transfer pass; B117 makes them one walk inside the free's transaction | `records_of_type` + `from_local` | addresses, updated_at |
| R6 CreateNote's rank | account/notes.rs:827-845 `rank_above_every_note` (from `create_note` :256) | every `CreateNote` | `record_ids` + `note()` | rank |
| R7 a move onto a tie | account/notes.rs:682-697 `manual_order` | a `MoveNote` whose neighbours do not ascend | `record_ids` + `rank_of` | rank |
| R8 a picture removed | engine.rs:674 (`write_note_removing_blob`) | per `RemoveAttachment` | `addresses_notes_name` | addresses |
| R9 a copy kept | engine.rs:715 (`write_copy_onto_note`) | per `KeepCopyContent` | `addresses_notes_name` | addresses |
| R10 a note deleted | blobs.rs:481-515 `queue_deletes_of_note` → `addresses_other_notes_name` (engine.rs:614, apply.rs:140) | a local delete forever, a tombstone pulled | `records_of_type` + `from_local` | addresses |
| R11 a fork's copy | fork.rs:292-306 `rank_above_every_note` (from :182) | per copy a fork keeps | `records_of_type` + `from_local` | rank |
| R12 trash warning | settings.rs:180-205 `trash_due_under` | per `TrashDueUnder` | `Account::notes` | trashed_at |

**Not readers.** These do not walk every note, or they must decode
what they edit:

- The label strips, `purge_label` (labels.rs:131-150) and
  `strip_purged_after_pull` (:180-207). They edit each note they read.
- Compaction (`compact.rs`). It rewrites the rows that owe it.
- `announce_labels` and `raise_notices`. They read the labels record and
  the notices table.
- `notes_waiting_for_room` (status.rs:180-194). It reads ids only,
  while the account is full.
- Single-note reads (`Account::note`, the trash check before a write,
  `rank_of`, `Command::Note`). Each decodes one note.

A steady keystroke runs R1 once per open view and R2, plus R3 and R4
while they apply: 2N to 4N decodes. A tick after B117 runs R1 and R2
after the pass, then R5 and R2 after the transfer: 4N.

### Every writer of a note row

Every write of `sync_records` goes through two functions in
`keepclone-sync/src/store.rs`: `save_record` (:221, one upsert,
`ON CONFLICT DO UPDATE`) and `forget_record` (:271, a `DELETE`).
`mark_cut_due` (:173) sets one flag. No other SQL in the workspace
touches the table outside tests, and `clear_account_data` drops every
table (keepclone-storage lib.rs:101).

That makes a single choke point, and it lives in SQL, not in Rust.
Rust would not be a good place for it: `save_record` holds bytes, not
a document, so an index written there would need an extra decode on
every write, the open note's keystrokes included. In SQL a trigger
catches every write:

| writer | path | the row write | what the triggers do |
| --- | --- | --- | --- |
| W1 a list command on a closed note (pin, archive, colour, label, trash, restore, rank) | `apply_to_note` stored arm (notes.rs:805) → `write_note` → `merge_edit` | `save_record`, document changed | update removes the entry |
| W2 a keystroke on an open note | session → `write_note` → `merge_edit` (engine.rs:1049) | `save_record` | update removes it (the open note is never filled; after close it is a miss) |
| W3 a new note | `create_note` → `write_note` | `save_record`, new row | insert removes any |
| W4 a picture attached, a picture removed | `write_note_with_blob` (:625), `write_note_removing_blob` (:656) | `save_record` | update |
| W5 a copy's content kept | `write_copy_onto_note` (:694) | two `save_record` | update, both |
| W6 a pull | apply.rs:336 | `save_record` | update, or insert for a new record |
| W7 a tombstone pulled | apply.rs:141 `forget_record` | `DELETE` | delete removes the entry |
| W8 a local delete forever | engine.rs:608-620: `forget_record`, then `save_record` of the tombstone | `DELETE`, then insert | delete, then insert; the tombstoned row is never read |
| W9 a tombstone sent | pass.rs:230 `forget_record` | `DELETE` | delete |
| W10 a fork's reset | fork.rs:89 | `save_record` | update |
| W11 a fork's copy | fork.rs:193 | `save_record`, new row | insert |
| W12 compaction | compact.rs:45 | `save_record`: other bytes, same state | update; one later decode |
| W13 a rebuild on a cut | rebuild.rs:55 | `save_record` | update |
| W14 a cutting seal | seal.rs:266 (account records) | `save_record` | update; no note entry exists |
| W15 flags only (seal, retire, refetch, reset of versions) | seal.rs:269, apply.rs:382, fetch.rs:63 | `save_record`, same document | nothing: the update trigger fires only on a changed document |
| W16 a label strip | `write_records` from labels.rs | `save_record` | update |
| W17 sign-out | `clear_account_data` | `DROP TABLE` of everything; the steps run again | the index is dropped and rebuilt empty, with its triggers |

## Implementation Strategy

### The index

Migration step 0006 in `keepclone-storage/src/migrations.rs` adds two
tables and three triggers. The SQL lives there, like every other step's.
`keepclone-sync` gives the columns their meaning, in a new module.

```yaml
note_index:            record_id PRIMARY KEY,
                       updated_at INTEGER (the Note's; NULL before the
                       first edit), note TEXT NOT NULL (the Note as JSON)
note_index_addresses:  record_id, address; PRIMARY KEY (record_id,
                       address): the content addresses the note names,
                       filtered as addresses_named_by filters them
triggers on sync_records, each removing the record's rows from both:
  AFTER INSERT
  AFTER UPDATE OF document WHEN old.document IS NOT new.document
  AFTER DELETE
```

**Why each trigger exists.** Insert, update and delete each remove the
entry. An entry therefore cannot outlive any change to its row's
bytes, whatever path wrote them. The update trigger's `WHEN` clause
spares a write that changes flags only: a seal, a retire or a refetch
flip. The insert trigger covers a plain insert that meets an entry left
behind; an upsert's `DO UPDATE` fires the update trigger instead. The
delete trigger takes the plaintext away with its row, which is the
privacy half of the design.

**What fills it.** Only a reader, only on a miss, and only from the
row's own bytes, inside the transaction that read them:

- decode the row, take its `Note`, and write the entry;
- or, in the engine, derive the addresses from the kept copy while the
  copy describes the row byte for byte (B109's rule).

An entry whose JSON does not parse counts as a miss and is
overwritten. A row that fails to decode
fails its reader exactly as it does today, and no entry is written.

**The open note.** A record in the engine's `open_records` is never
read from the index or written into it:

- the account answers it from its session, as `note()` does;
- the engine's address walks read it from the kept copy, or decode it
  without filling.

A keystroke rewrites the open note's row, which removes its entry. So
filling it would cost a `Note` build every keystroke and buy nothing.

**One walk, three shapes of answer.** All three live in the new
sync-crate module. Each fills misses first, and each runs inside the
caller's transaction:

- **Every held note, in id order.** A closed note comes with its
  `Note` from the index; an open note comes as its id alone. This is
  what `Account::notes()` becomes: the account puts each session's
  `Note` in place of an open id.
- **The addresses every note names.** Closed notes come from
  `note_index_addresses`; the open note from the kept copy or a decode.
  An "every note but `note_id`" form serves R10. R2, R5, R8 and R9 use
  this walk. `free_unnamed` keeps reading inside the transaction that
  forgets the rows, so `attachments.md`'s trap holds unchanged.
- **Addresses by note recency.** Closed notes are ordered by the
  indexed `updated_at`; R5's download order uses it.

R3, R4, R6, R7, R11 and R12 read the first shape (R11 inside fork's
transaction) and keep their own filters. R6 and R7 stop going through
`record_ids`. A hit reads no `document` column.

**No format stamp** (the maintainer, 2026-09-26: everything stays V1).
Nothing has shipped; where `Note`'s shape changes before release, the
change empties the index and one full walk refills it. The table has
no `format` column.

**The same file.** Step 0006 creates the tables in the database file
`sync_records` lives in, so SQLCipher covers them when it is built
(`doc/security.md`, "On the device"). `storage.md` says so beside the
trap.

**A dependency.** `serde` (derive) goes into `keepclone-document` for
`Note` and the types inside it: `Line`, `RichText` and its spans and
marks, `Heading`, `MetaKey`, `MetaValue`, `AttachmentRef`.

- Why: an exact round trip of the model. The equality test can then
  compare an entry with a decode field by field.
- Why it costs nothing new: `serde` is already a workspace dependency
  and in the lockfile, used by `keepclone-sync`, `keepclone-core` and
  `keepclone-crypto`.

Nothing in the document crate's behaviour changes.

**`record_ids`** SELECTs the id column only. Its remaining callers are
the label strips, `notes_among` and `note_ids`.

### Why this candidate

| | (i) a table invalidated by triggers, filled by readers | (i') a table every writer maintains | (ii) an in-memory cache in `Application` or `Account` | (iii) a second column on `sync_records`, written with the row |
| --- | --- | --- | --- | --- |
| what keeps it honest | the database, in the writing transaction, for every writer present and future | 17 Rust call sites, each remembering | no signal from the sync crate's writers reaches the core: compaction, a fork copy and a fetch say nothing; received and reset sets cover pulls only | every `save_record` caller supplies it |
| cost of a write | one later decode of that note | a `Note` build at the choke point, which holds bytes: an extra decode per write, the open note's keystrokes included | none | the same as (i') |
| cost of a start | none; entries persist | none | N decodes before the first list, 1.2-1.5 s at 10,000 on the host | none |
| what a lie costs | impossible short of a missing trigger, which a test catches | a stale card until that note is next written | the same | the same |
| schema | two tables, three triggers | two tables | none | a column; every `records_of_type` then loads it |

**T040's question dissolves into (i).** B117 measured restate at 95%
the `not_on_device` walk. After this task that walk reads address rows.
The harness below measures restate at 1,000 and 10,000, with nothing
owed and with a picture owed, which are T040's own acceptance cells.

**Also rejected:**

- **The entry as the card's fields only** (a preview for each bound, no
  body). The preview's policy lives in the core, above the sync crate,
  which fills the entry. A truncated body would also make "equal to a
  decode" untestable.
- **Writers pre-filling the entry from the document they hold.** It
  saves one decode per write. The price is that a writer could once
  again write something wrong.
- **An incremental projection**, where a view rebuilds only the cards
  whose notes changed. After this task a projection still reads every
  entry, about 5-10 µs a note by estimate. The measurement at 10,000
  says whether that matters. If it does, it is filed, not folded in.

## Files to Modify

```yaml
core/crates/keepclone-storage/src/migrations.rs:  step 0006, the tables
  and the three triggers; its comment says whose meaning they carry
core/crates/keepclone-storage/tests/storage.rs:   clearing the account
  data leaves the index empty with its triggers working
core/crates/keepclone-document/Cargo.toml, src/model.rs:  serde derives
  on Note and the types inside it
core/crates/keepclone-sync/src/<the index module> (new):  the entry,
  the fill, the three walks
core/crates/keepclone-sync/src/lib.rs:     the module; what the engine
  exposes of it
core/crates/keepclone-sync/src/blobs.rs:   R2, R5 (B117's one walk), R10
  and the name check of R8/R9 over the address walk
core/crates/keepclone-sync/src/fork.rs:    R11 over the listing walk
core/crates/keepclone-sync/src/engine.rs:  the listing for the account;
  record_ids selecting ids only
core/crates/keepclone-sync/src/transfer.rs: only if B117's walk moved
  there
core/crates/keepclone-core/src/account/notes.rs:  notes() over the
  engine's listing, sessions for open ids; R6, R7 over it
core/crates/keepclone-core/src/account/attachments.rs: unchanged in
  shape; R3, R4 follow notes()
core/crates/keepclone-core/tests/ (application_view.rs,
  application_sync.rs, account_sync.rs, or a new index test file): the
  claims below
core/crates/keepclone-sync/tests/ (notes.rs, attachments.rs): the
  writer paths the engine alone reaches (fork, compaction, rebuild)
core/crates/keepclone-core/tests/keystroke_over_a_session.rs: the
  measurement arms
core/doc/architecture/storage.md:   the schema's step 0006; a section
  with the trap: "A derived table is invalidated by the database, never
  by its writers", binding migrations.rs and the index module
core/doc/architecture/sync.md:      the tables list; the kept copy's
  readers
core/doc/architecture/application-api.md: "What a reprojection costs"
  rewritten to what is built, with the figures; the status section's
  figure (T040's); the kept copy count trap's last paragraph
core/doc/architecture/attachments.md: the free's walk reads the index
  inside its transaction (one line)
doc/toolbox.md: the measurement row, if the command changes
doc/adr/0016-snapshot-cadence-and-retention.md: r5's claim begins
  "App-lifecycle triggers cannot be trusted"; no Revisions entry
```

## Task Checklist

1. Baseline on the base commit: the core gate's three lines, with the
   counts, in `40-log.md`.
2. The measurement arms (below). Run them in release before anything
   else changes, and record them in `40-log.md`.
3. Write the counted claims C1 and C2 first. They fail at the base,
   with the decode counts the Analysis predicts.
4. Migration step 0006, with the storage claims (X1). A migrated file
   and a cleared one both have the tables and the triggers.
5. The serde derives.
6. The index module: the fill and the three walks, with X4, X6 and X7.
7. The readers, in this order: R1 and R12 (through `notes()`), R3 and
   R4, R2, R5, R8 to R10, R6, R7, R11. The tests stay green after each.
   C1 and C2 turn green.
8. The writer claims (X8). Run each mutation below and record the
   result.
9. Measure again, and record the figures against the targets.
10. The docs, the browser check, then the gate.

## The measurement

Use B109's harness, `keystroke_over_a_session.rs`, with B117's tick arm.
All arms are ignored tests, run in release with `--test-threads=1`.
Before and after are taken on the same base commit.

```yaml
per keystroke:  N = 1, 20, 100 closed notes; the notes list open; one
                200-line note open; Edit + Note read; median of
                keystrokes 50-100 and decodes per keystroke
per tick:       the same, B117's tick (SyncPass, TransferPass, the
                first Edit after); checkpoint reported apart
at scale:       N = 1,000 and 10,000, built below the facade (CreateNote
                walks every note for its rank, and its restate walks
                them again, so a facade-built 10,000 is quadratic before
                this task): one reprojection (a SetPinned on a closed
                note: reproject + restate), and Command::Status apart,
                each with nothing owed and with one picture owed; five
                samples each
```

**Targets** (host, release, read with ±30%):

- a steady Edit at N = 100: at most 2× the N = 1 figure of the same run
- a steady Edit at N = 1,000: under 16.7 ms
- a tick at N = 100 with the checkpoint left out: under 16.7 ms
- N = 10,000: recorded only; over a frame, it is a finding to file

## Tests

These are claims; the test design is the executor's. Each claim names
the mutation that must turn it red. "Counted" means B117's
`note_rows_decoded` taken across the commands.

```yaml
C1  a steady keystroke decodes no note row: N >= 3 closed notes (one with
    a picture owed, so R3 runs), the notes list and a label's view open,
    one note open and typed into once. Red at the base (4N or more).
    Mutations, each red on its own: the projection reading closed notes
    by read_note; the count decoding closed rows; the owed list walking
    by decode
C2  a sync pass and a transfer pass that move nothing, after one tick
    filled the index, decode no note row. Red at the base. Mutation: the
    transfer's walk decoding closed rows
X1  storage: an entry is gone after its row is inserted over a leftover,
    after its document changes, and after its row is deleted; it stays
    after a write that changes flags only. Mutations: drop each trigger
    (its case red); drop the WHEN clause (the flags-only case red)
X2  a pass that lands another device's edit of a closed note shows it
    in the next window (title and colour) and in the picture count (a
    picture it adds). Mutation: the update trigger dropped (the window
    stays stale)
X3  every entry equals what a decode of its row answers: an oracle the
    writer tests call at their end, reading the tables directly
X4  a Note built to use every field (a title, marks, headings, a
    checklist with ticked and nested items, every register, labels,
    attachments with and without dimensions and one that is not an
    address, and a note never edited) comes back from the index equal
    to its decode, and its card is equal in every filter and sort.
    Mutation: the fill dropping a field (red)
X5  dropped (2026-09-26: no format stamp, no golden form)
X6  an entry whose JSON does not parse is answered by a decode and
    rewritten; no reader errs. Mutation: the parse failure propagated
    instead of treated as a miss (red)
X7  an empty index (a file migrated from step 5, and one after
    clear_account_data) answers the same cards as a decode would, and
    the second projection decodes nothing. Mutation: the fill not
    writing (the second projection decodes N)
X8  the writers, each through its real path, then X3's oracle and the
    visible effect in the next window, count or order:
      W1 SetPinned and SetColour from the list on a closed note
      W2 a note typed into (its title), then closed: the list shows the
         new title from the index
      W3 CreateNote: the card appears, first under the manual order
      W4 a picture attached to a note, which is closed; then removed:
         the card's attachments and the count follow
      W5 KeepCopyContent: both cards
      W6 X2
      W7 a tombstone pulled: the card leaves; no entry names the id;
         its pictures leave the count
      W8 DeleteForever: the same
      W10 a fork's reset of a closed note: its card shows the
         checkpoint's state
      W11 a fork's copy: its card appears
      W12 a compaction: the same card; the entry equals the compacted
         row's decode
      W16 a label purged: the chip leaves the card
    Mutations: the update trigger dropped (W1, W2, W4, W5, W6, W10,
    W12 or W16 red); the insert and the delete triggers dropped
    together (W3, W7, W8 or W11 red: the entry outlives or precedes
    its row); the delete trigger alone (W7 and W8's "no entry names
    the id" red)
X9  F107's application tests and B117's counted tests pass unchanged
```

## Boundaries

- **No message changes.** `Card`, `Counted`, `ViewChanged`, `origin`,
  `Status` and `Failure` stay as they are. `messages.rs` and the
  bindings are untouched. A fill that fails to write fails its reader
  through the storage error it already has.
- **No Rust writer knows about the index.** Nobody touches `merge_edit`,
  `apply.rs`, `fork.rs`'s writes, `compact.rs`, `rebuild.rs`,
  `seal.rs` or `store::save_record` and `store::forget_record` to
  maintain it. The database does that. A writer that edits a note also
  keeps decoding what it edits: the label strips and compaction stay
  as they are.
- **An entry comes only from its own row's bytes** in the transaction
  that read them, or from the kept copy while the copy describes those
  bytes. It never comes from a session, which may hold a reset the row
  does not.
- **The open note is never read from the index or written into it.**
  The kept copy stays in its slot: the walks read it in place, as
  `not_on_device` does (B109, B117).
- **`free_unnamed`'s property stays inexpressible.** It reads the
  addresses inside its own transaction and is never handed a set.
- **Single-note reads keep decoding**: `Account::note`, `read_note`,
  the trash check, `rank_of`, `Command::Note`.
- **`project`, `card_of`, `preview_of`, `order_key`, `admits`,
  `moved_range` and `View` do not change.** The `Note` they are handed
  comes from another place. That is the whole of the change above
  `Account::notes()`.
- **Not here:**
  - the checkpoint (T055)
  - a reopened session (B118)
  - an incremental projection (filed if the 10,000 figure asks for it)
  - the trash check building the open note's whole `Note` on each
    keystroke (a finding)
  - narrowing the label strips by the index
  - `mobile/`, `frontend/`, `core/bindings/`

## Definition of done

`<base>` is the commit the branch is cut from, after B117.

```sh
cd core && cargo fmt --check                             # clean
cd core && cargo clippy --all-targets -- -D warnings     # clean
cd core && cargo test                                    # all green; C1, C2,
                                                         # X1-X8 new
cd core && cargo test --release -p keepclone-core \
    --test keystroke_over_a_session -- --ignored --nocapture \
    --test-threads=1                                     # ran before and after;
                                                         # figures in 40-log.md
cd core && wasm-pack build bindings/wasm --release --target web
node core/bindings/wasm/check/check.mjs --browser chromium   # every field
                                                         # passed; migration at
                                                         # the new version
grep -n "note_index" core/crates/keepclone-storage/src/migrations.rs
                                  # the step, both tables, three triggers
grep -n "record_ids(RecordType::Note)" \
    core/crates/keepclone-core/src/account/notes.rs      # returns nothing
git diff --stat <base> -- \
    core/crates/keepclone-core/src/application/messages.rs \
    core/bindings mobile frontend                        # empty
cairn context core/crates/keepclone-storage/src/migrations.rs   # lists the
                                                         # new index trap
```

The targets are read from the measurement (above). If one is missed,
the log names the term that stands in the way.

## Risks

- **A trigger that does not fire where it is thought to.** An upsert's
  `DO UPDATE` fires update triggers and not insert ones. `INSERT OR
  REPLACE` fires no delete trigger unless recursive triggers are on.
  The insert trigger closes that gap, and X1 is what proves each case,
  against the real `save_record`.
- **An entry of an old shape read as the new one.** Serde reads a
  missing `Option` field as `None`. Accepted by the maintainer
  (2026-09-26, everything V1): before release a change to `Note`'s shape
  empties the index, and one full walk refills it.
- **The per-note constant only moves.** A hit costs a small SELECT and a
  JSON parse, where a miss cost a Loro decode. If JSON parsing
  dominates at 1,000, the entry's shape is the lever, not the design.
  The measurement at 1,000 decides that, and the target at 1,000 is
  what makes it a failure rather than a note.
- **wasm.** The triggers run in the OPFS build's SQLite too. The
  browser check shows the migration reached its version there. A
  build of `sqlite-wasm-rs` compiled without triggers would fail
  there, not in `cargo test`.
- **The base moves.** B117 rewrites the transfer's walks and counts
  decodes, and B118 may land in between. R5 is written against
  whichever walk B117 leaves.

## Findings to file (not folded in)

- The trash check before every write into a note (`application/notes.rs`
  `stands_in_the_trash`) builds the open note's whole `Note` on every
  keystroke to read one register. It costs about 200 µs on a 200-line
  note (B109's "Note read"), and it is an open-note term, not an
  N-term.
- `SyncEngine::record_ids` loads every document to answer ids. This
  task narrows it, so it needs no task. It is recorded here because the
  status's `notes_waiting_for_room` depends on it while the account is
  full.
- If the 10,000 figure is over a frame: an incremental projection that
  rebuilds only the cards whose entries were removed since the last
  projection. The emptied entries are already the change set.
