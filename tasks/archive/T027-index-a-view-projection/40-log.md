# Log — T027

## 2026-09-26 — baseline at 114b560

Branch `refactor/T027-index-a-view-projection`, cut from 114b560 (main,
B143 landed; B144 not yet: the lead rebases this onto it). The plan's
"rebase onto B144 and B143" is therefore half done at the base; B138
(8c3fac5, mobile/ and one core test) landed on main meanwhile.

```yaml
cargo fmt --check:                       clean
cargo clippy --all-targets -D warnings:  clean
cargo test:                              1226 passed, 0 failed, 46 ignored
                                         (79 binaries)
grep note_index migrations.rs:           nothing (expected: nothing yet)
grep record_ids(RecordType::Note) notes.rs: 274, 760, 904 (R1, R7, R6)
grep "App-lifecycle triggers" ADR-0016:  nothing
grep T040 core/doc core/crates:          application-api.md:1027, :1091,
                                         application_account.rs:870
cairn context migrations.rs, traps:      the sqlite-wasm-rs clang one only
```

## 2026-09-26 — rebased onto B144 (e185e52) before the measurement

The lead named B144's landing (e185e52) while the first release run
was going at 114b560. The harness commit and the work in progress were
rebased onto e185e52 and the BEFORE run taken again there, at the
harness commit alone (7977178), so before and after share one base.
The 114b560 run is discarded (same shape, a busier host).

`check.mjs` said `SCHEMA_VERSION = 5` at 114b560 and at e185e52, while
`LATEST_VERSION` was 6 after B143's step: the browser check at main
would report `migratedToLatest: false`. The plan said "6 -> 7"; it goes
5 -> 7 here. A finding for B143 (its 0006 did not move the check).

## 2026-09-26 — the measurement, BEFORE (7977178: e185e52 + harness)

Host, release, `--test-threads=1`, the toolbox line. The harness gained
three ignored tests (the harness commit): the tick arm at N = 1, 20,
100 with decodes per steady keystroke; `what_a_view_costs_at_scale`
(notes built below the facade: 20 through the account, the rest copies
of one row by SQL, so CreateNote's walk does not make 10,000 quadratic;
a Notes view opened twice, then 5 Status, 5 SetPinned on a closed
note, 5 steady Edits of another note opened after; medians, decodes of
the last sample); and a note merged from 300 pulled rows.

```yaml
per keystroke and tick, ms median (ticks 1-5 | 44-48):
  N = 1:    steady Edit 1.1 | 1.2    SyncPass 8.9 | 8.7
            TransferPass 0.4 | 0.4   first Edit after 4.7 | 4.6
            decodes: steady keystroke 2, tick + first Edit 6
  N = 20:   steady Edit 5.1 | 10.2   SyncPass 13.4 | 23.9
            TransferPass 3.5 | 9.4   first Edit after 8.6 | 14.8
            decodes: steady keystroke 40, tick + first Edit 120
  N = 100:  steady Edit 25.7 | 21.2  SyncPass 69.1 | 44.9
            TransferPass 19.7 | 16.0 first Edit after 35.4 | 29.8
            decodes: steady keystroke 200, tick + first Edit 600
at scale, ms median of 5 (decodes):
  N = 1,000, nothing owed:
    first OpenView 121.2 (1000)   second OpenView 119.5 (1000)
    Status 80.2 (1000)            SetPinned 334.9 (3003)
    steady Edit 324.8 (2997)
  N = 1,000, one picture owed:
    first OpenView 119.4 (1000)   second OpenView 119.1 (1000)
    Status 199.7 (2000)           SetPinned 449.0 (4003)
    steady Edit 453.6 (3996)
  N = 10,000, nothing owed:
    first OpenView 1208.7 (10000) second OpenView 1226.2 (10000)
    Status 833.2 (10000)          SetPinned 3433.4 (30003)
    steady Edit 3468.3 (29997)
  N = 10,000, one picture owed:
    first OpenView 1302.7 (10000) second OpenView 1260.6 (10000)
    Status 2168.2 (20000)         SetPinned 4731.1 (40003)
    steady Edit 4947.3 (39996)
  the owed walk's share of Status: 1,000: 119.5 of 199.7 ms (60%);
    10,000: 1335 of 2168 ms (62%)
fragmented (the one note, 300 keystrokes of text):
  typed here:           first OpenView 0.60 (1)  second 0.46 (1)
  merged from 300 rows: first OpenView 0.40 (1)  second 0.28 (1)
```

## 2026-09-26 — the implementation, and what the plan did not foresee

- **X1 lives in the sync crate's unit tests** (`note_index.rs`), not in
  `keepclone-storage/tests/storage.rs`: the claim is "against the real
  `save_record` and `forget_record`", which are `pub(crate)` in
  keepclone-sync and unreachable from the storage crate. storage.rs
  holds the file-shaped claims instead: a file at step 6 gains the
  tables and triggers and keeps its rows, and a cleared file has them
  working again.
- **KeepCopyContent on an open note decodes 5 rows, all of the copy**,
  whatever the number of closed notes beside it (asserted at 0 and 3).
  The copy is closed and is read as a single note is: the command's
  trash check (`refused_as_unwritable`), `content_to_keep`,
  `write_either`'s session, the merge — and the walk once more, since
  that merge took the copy's entry away. The plan's "decode no row"
  holds for every row the command does not write; the log records the
  reading. RemoveAttachment on an open note decodes 0.
- **A note closed after typing has no entry until the next reader**:
  its last keystroke took the entry away and the projections while it
  was open read the session. The writer tests W2/W4 open a fresh view
  before the oracle; the card is shown right in both the old view and
  the fresh one.
- **`SyncError::IndexEntry`** is new (serialising a `Note` to JSON
  cannot fail in practice, and the crate denies `unwrap`); it maps to
  `AccountError::Record` through the existing catch-all. No message
  changes.
- **The walk lists rows with a non-empty document**, as the blob walks
  did; `Account::notes()` used to list every non-tombstoned id. B143
  says a record of which nothing applied has no row, so no blank note
  row is known to exist.
- `NoteRowDecodes::count` became `pub(crate)` for the unit tests.
- transfer.rs changes in one place only: `free_unnamed` takes a
  `Walker` (the open ids are the one thing it did not have). `Freed`
  and `NotesNaming` keep their signatures.

First full run on the change (before the last, unbuilt edits below):
`cargo test` 1268 passed, 0 failed, 49 ignored (81 binaries);
`cargo clippy --all-targets -- -D warnings` clean; application_index
17 passed.

## 2026-09-26 — HAND-OFF: stopped, the host's disk is full

Stopped at plan step 7/8's boundary. The disk holding every target is
full (`df /`: 913G, 867G used, 48-169M free; agent2's target alone is
77G, 21G of it `debug/incremental`). A debug build of the base worktree
for the red-at-base run failed with `No space left on device`; freeing
the incremental cache was refused by the permission guard, and after
that a plain `cargo fmt --check` on agent2's target was refused too
("Modify Shared Resources"). No build or check can run until space is
freed by someone allowed to.

Committed on `refactor/T027-index-a-view-projection`, over 7977178:

```yaml
7977178  test(notes): the harness arms (the BEFORE figures above)
062dcd1  refactor(notes): the index, migration 0007, the readers, the
         tests (C1-C3, X1-X8, X9's three rewritten counts)
cd319d8  doc(sync): storage.md's trap and list, sync.md, attachments.md,
         the two slice pages
1276fe2  doc(adr): ADR-0016 r5's claim, one hunk
```

Green as of the last run: everything in 062dcd1 **except** the edits
made after it, which were never compiled: the oracle in
application_index.rs renamed `checked_index`, one match arm wrapped,
a `decoded()` helper and one wrapped line in note_index.rs's tests
(all for the 80-column rule). `cargo fmt --check` has not run on the
change at all.

Checked without a build: the greps (triggers in migrations.rs; no
`record_ids(RecordType::Note)` in notes.rs; the r5 line; 1 hunk in
ADR-0016; empty diff over messages.rs, the bindings' sources, mobile/,
frontend/); no SQL writes `note_index*` outside note_index.rs and the
migration; `cairn context migrations.rs` lists "A derived table is
invalidated by the database, never by its writers"; `cairn arch check`
10 notices (unused), as at the base; `cairn adr check` no findings.

What is left, in order:

1. `cargo fmt` and the three core gate lines on 1276fe2.
2. Red at the base: a worktree at 7977178 sits at
   `<scratchpad>/T027-base` with application_index.rs copied in and its
   oracle stubbed (the base has no index and no serde on `Note`); run
   `cargo test -p keepclone-core --test application_index` there and
   log C1, C2, C3 (both), X2 failing with their counts. Then remove
   that worktree.
3. The mutations: drop each trigger in turn (X1's case, and a writer
   test per trigger), drop the `WHEN` (the flags-only case), skip
   `write_entry` in `fill` (X7 and the second-walk counts).
4. The AFTER release run (same toolbox line), the figures against the
   targets, and B107's V2 decision from the owed walk's share.
5. application-api.md: "What a reprojection costs" rewritten to what
   is built with the figures; the status section's figure and method
   and the two T040 pointers (:1029, :1093) and :1186-1196 (6N) to
   what is built. The harness's module doc ("five measurements") and
   doc/toolbox.md's row for it.
6. wasm-pack build and `check.mjs --browser chromium` (schema 7).
7. 50-result.md and the final commit with `Closes T027`.

## 2026-09-26 — resumed after the disk was freed

A correction to the hand-off: the 80-column edits it called "never
compiled" were in 062dcd1 already (they were made before `git add`).
`cargo fmt` changed three files (the harness, engine.rs,
note_index.rs); committed on its own as cf1df27.

Gate on the final tree: `cargo fmt --check` clean; `cargo clippy
--all-targets -- -D warnings` clean; `cargo test --no-fail-fast` 1268
passed, 0 failed, 49 ignored (81 binaries). One plain `cargo test` run
before it failed `a_tick_costs_the_same_late_in_a_session` (6.16 ->
23.73 ms, 3.86x) with the host at load 21; run alone three times
it passed (5.79 -> 4.14, 5.44 -> 3.67, 4.02 -> 4.48 ms), and the
suite after it was green. The guard reads the account in memory with
the one note alone, which this change does not reach.

### Red at the base

application_index.rs at 7977178, its oracle stubbed (the base has no
table and no serde on `Note`): 2 passed, 15 failed. The counted ones,
with what they decode there:

```yaml
C1 a steady keystroke decodes no note row:          24 (want 0)
C2 a tick that moves nothing, once filled:          18 (want 0)
C3 removing a picture from the open note:           13 (want 0)
C3 keeping a copy onto the open note, 0 beside it:   8 (want 5)
X6, X7 (the entry, the emptied index): "no such table: note_index"
the writer tests: red on the stubbed oracle, which is the point of it
passing at the base: W3 (CreateNote) and X2 (a pulled edit)
```

### The mutations

Each applied alone, then the sync crate's note_index tests, all of
keepclone-storage, and application_index, application, application_view,
application_sync, application_copies and application_purge, with
`--no-fail-fast`. A first round without it stopped at the first failing
binary and under-reported; the counts below are from the second round.

```yaml
insert trigger off (WHEN 0):   1 red: X1's inserted-over-a-leftover case
rewrite trigger off:          37 red: X1's rewrite case; storage's step
                              6 -> 7 file; 20 in application.rs; 15 in
                              application_index (every W but W3, X2)
delete trigger off:            3 red: X1's forgotten case; storage's
                              cleared file; W7 (deleted elsewhere)
insert and delete off:         6 red: the two X1 cases, the cleared file,
                              W7 and W8
the WHEN dropped:              1 red: X1's flags-only case
the fill not writing:         22 red: 6 X1/X4/X6 unit cases, 15 in
                              application_index (C1-C3, X6, X7, W*), and
                              application_sync's transfer that moves no
                              picture (X9)
```

Two things the plan expected that did not happen, both explained by
where the rows go rather than by a gap:

- **No writer test turns red on the insert trigger alone.** An insert
  over a leftover entry needs an entry that outlived its row, which only
  a missing delete trigger leaves. X1 is its one test.
- **W8 (DeleteForever here) is not red on the delete trigger alone.**
  A local delete-forever rewrites the row to its tombstone (the rewrite
  trigger) and the row goes later; W7, a tombstone pulled, is the delete.
  With both insert and delete off, W8 is red.

The WHEN dropped is a cost, not a correctness, change: an entry emptied
by a flags-only write is refilled by the next reader, so only the unit
case sees it.

### AFTER (cf1df27 + the doc edits; same host, release, toolbox line)

```yaml
per keystroke and tick, ms median (ticks 1-5 | 44-48):
  N = 1:    steady Edit 0.8 | 0.9    SyncPass 10.0 | 12.3
            TransferPass 0.2 | 0.2   first Edit after 4.5 | 4.4
  N = 20:   steady Edit 0.9 | 1.1    SyncPass 9.3 | 10.3
            TransferPass 0.3 | 0.3   first Edit after 4.3 | 4.6
  N = 100:  steady Edit 1.2 | 1.3    SyncPass 11.2 | 11.7
            TransferPass 0.4 | 0.4   first Edit after 4.9 | 4.9
  decodes: a tick + first Edit 0 at every N; a steady keystroke 0 (the
    first of the window 1: the note just closed before it is refilled)
at scale, ms median of 5 (decodes):
  N = 1,000, nothing owed:
    first OpenView 151.5 (1000)   second OpenView 4.0 (0)
    Status 0.86 (0)               SetPinned 10.6 (4)
    steady Edit 9.0 (0)
  N = 1,000, one picture owed:
    first OpenView 140.3 (1000)   second OpenView 3.3 (0)
    Status 3.4 (0)                SetPinned 10.9 (4)
    steady Edit 10.5 (0)
  N = 10,000, nothing owed:
    first OpenView 1505.9 (10000) second OpenView 48.0 (0)
    Status 15.3 (0)               SetPinned 114.6 (4)
    steady Edit 114.2 (0)
  N = 10,000, one picture owed:
    first OpenView 1616.9 (10000) second OpenView 44.0 (0)
    Status 55.3 (0)               SetPinned 156.6 (4)
    steady Edit 151.1 (0)
fragmented (the one note, 300 keystrokes of text):
  typed here:           first OpenView 3.84 (1)  second 0.10 (0)
  merged from 300 rows: first OpenView 3.81 (1)  second 0.10 (0)
```

Against the targets:

```yaml
decodes 0 a steady keystroke, 0 a tick:    met (C1, C2 in cargo test)
steady Edit N = 100 <= 2x N = 1:           met, 1.2 / 0.8 = 1.5x
steady Edit N = 1,000 < 16.7 ms:           met, 9.0 and 10.5
tick N = 100 < 16.7 ms (no checkpoint):    met, SyncPass 11.2 with it
N = 10,000 steady Edit, a frame:           MISSED, 114-151 ms: a finding
cold start under a second at 10,000:       MISSED, 1.5-1.6 s: a finding
```

What stands in the way at 10,000 is no longer a decode: each open view
reads and parses 10,000 JSON entries and projects them (the second
OpenView, 44-48 ms a view, two views), and the owed list parses them
once more (below). That is the plan's "per-note constant only moves"
risk at 10,000, not at 1,000; the levers are an incremental projection
and a fill in pages, both named as not-here.

The fragmented note: its first view costs what the note typed here
costs, and its second is a hit like any other (0.10 ms, no decode). The
first view is 3.8 ms against 0.4-0.6 before: it is now a read that
writes, and the fill's transaction commits on a file. Not measured
apart; the cost is per fill, not per note (1,000 notes fill in 140-152
ms against 119-121 before).

### B107's V2: not folded

The owed walk's share of Status: 1,000: 3.4 - 0.9 = 2.6 ms; 10,000:
55.3 - 15.3 = 40 ms, which is also what one picture owed adds to a
keystroke there (151 - 114 = 37 ms). Before, the walk was 60% of a
200 ms status at 1,000; now it is 2.6 ms of a 10.5 ms keystroke, within
the 1,000 target. At 10,000 it is a third of a keystroke that misses the
frame by 7x for the reprojection's sake, and it is the same per-note
JSON parse, so it goes with that finding rather than into this task.
Folding it into `not_on_device` would now be a query over
`note_index_addresses` rather than a second parse; the finding names it.

### check.mjs

`SCHEMA_VERSION` 5 -> 7 (B143 never moved it to 6; filed as T091).
`wasm-pack build bindings/wasm --release --target web` built;
`check.mjs --browser chromium` passed: `migratedTo: 7`,
`migratedToLatest: true`, every vector file passed.

## 2026-09-26 — rebased onto B115 (74b466f)

Clean rebase; application-api.md took both (B115's tie paragraphs and
trap, this task's cost sections). On 54c2b35, sources touched first:
fmt clean, clippy clean, `cargo test --no-fail-fast` 1283 passed, 0
failed, 49 ignored (81 binaries). `cairn arch check` 10 notices as at
the base, `cairn adr check` no findings, no T040 left, ADR-0016 one
hunk, the diff over messages.rs, the bindings' sources, mobile/ and
frontend/ empty. The measurement was not taken again: B115 changes the
editor's tie rule, not a walk.

## 2026-09-26 — review round 1: accepted after fixes

Rebased onto d172a3a (B050) and then ebeff18 (B151) before handing
back; both clean, application-api.md and sync.md keeping both sides.

**Corrections to the entries above.**

- The mutation counts above came from a narrower binary set (the sync
  crate's note_index unit tests, keepclone-storage, and six
  keepclone-core application binaries), not the whole suite; the
  reviewer counted 45/3/1/24 over a wider one. "Insert and delete off"
  is 5 red, not 6: the two X1 cases, the cleared file, W7 and W8.
- The timing guard that failed once at load 21 is T088's
  (`a_tick_costs_the_same_late_in_a_session`).
- The tick figures application-api.md keeps, per N, ticks 1-5 -> 44-48,
  ms, on a file, from the AFTER run above:

```yaml
N = 1:    SyncPass 10.0 -> 12.3  TransferPass 0.2 -> 0.2
          the stall (passes + first-Edit excess) 13.9 -> 16.0
          first Edit / steady Edit 5.6 -> 4.9
N = 20:   SyncPass  9.3 -> 10.3  TransferPass 0.3 -> 0.3
          the stall 13.0 -> 14.1  first / steady 5.0 -> 4.3
N = 100:  SyncPass 11.2 -> 11.7  TransferPass 0.4 -> 0.4
          the stall 15.3 -> 15.7  first / steady 4.1 -> 3.8
```

**1. The open note stays out of the index.** Nothing tested it: a walk
writing the open note's entry from the kept copy failed only a timing
guard. `a_note_held_open_through_a_pull_stays_out_of_the_index` (on a
file): the note open and typed into, then checked not indexed; another
device's edit pulled, so its row is rewritten under a kept copy that
no longer describes it; two ticks; not indexed; closed, its card shows
"oat milk" and the oracle holds. The check right after typing is what
catches the kept-copy mutation: a copy that describes the row is only
met while typing, and the pull's rewrite takes such an entry away again
before the ticks.

**2. V4 flipped: a refused fill fails no read.** Two layers, because a
full disk refuses in two places:

- a statement: `fill` writes the entry inside `SAVEPOINT
  note_index_fill` and rolls back to it when refused, so no half entry
  (a note_index row without its addresses) stays; the decode answers;
- the commit: in WAL mode the pages go to the log at the commit, which
  is where a full disk usually says `SQLITE_FULL`, and a savepoint
  cannot reach it. `note_index::walked` runs a walk that only reads —
  `held_notes` (the listing), `attachments_not_on_device` (the count)
  and the transfer's `free_unnamed` — and, when its transaction fails
  with a storage error, runs it once more with `Walker::fills` false.
  The retry repeats the free, whose first attempt rolled back whole.

Walks inside a writer's transaction (a keep-copy, a delete, a pull, a
fork) fill through the same savepoint; a commit refused there fails the
writer, whose own write is what the disk refused. Pinned in the sync
crate's unit tests: a refused addresses insert (a TEMP trigger that
raises "database or disk is full") answered by the listing and by the
naming walk with no entry left; a real `SQLITE_FULL` from
`max_page_count` held at the file's size, answered by `walked` with no
entry; and a walk whose transaction fails answered on the second try
without filling.

**3.** model.rs's comment says a shape change needs a step that empties
the index; the trap binds model.rs (`cairn context` lists it there) and
says an added `Option` or defaulted field is the dangerous case.

**4.** application-api.md's owed-list bullet carries the Status figure
(0.86 / 3.4 ms at 1,000, 15.3 / 55.3 ms at 10,000, nothing owed / one
owed) and how it is taken (`what_a_view_costs_at_scale`, the toolbox
row). storage.md's orphan "0006 is" line is reflowed.

### Mutations, round 2 (the same narrower set, on the round-2 tree)

```yaml
insert trigger off:     1   rewrite trigger off:   38
delete trigger off:     3   insert and delete off:  5
WHEN dropped:           1   the fill not writing:  23
kept copy writes the open note's entry when it describes the row:
                        1: a_note_held_open_through_a_pull_stays_out
the open note filled from its row:
                        7: the unit case, the new test, C1, C2, C3
                        (both), application_sync's open-note tick
no savepoint (a refused write fails the fill):
                        2: the two refused-entry unit cases
no retry in walked:     2: the full file, the failing commit
```

With no savepoint, the full-file case still passes: `SQLITE_FULL` there
fails the transaction, and `walked`'s retry answers it; with no retry it
fails. So the real disk-full error goes through the retry, and the
savepoint covers the refusals SQLite leaves the transaction open for.

Gate on ff70a82 (over ebeff18, sources touched first): fmt clean,
clippy clean, `cargo test --no-fail-fast` 1293 passed, 0 failed, 49
ignored (81 binaries); wasm-pack built and `check.mjs --browser
chromium` passed (migratedTo 7, every vector file); `cairn arch check`
10 notices as at the base, `cairn adr check` no findings, no T040 in
core; `cairn context model.rs` lists the index trap.

## 2026-09-26 — re-check at ff70a82: three nits

**What the savepoint swallows, and why.** Only a refusal by the file:
`SQLITE_FULL`, `SQLITE_READONLY`, `SQLITE_IOERR`, `SQLITE_BUSY`,
`SQLITE_LOCKED` (`is_refused`). Those say the disk or another holder
would not take the page, not that the entry is wrong, and the decode
already answers the reader. Everything else writing an entry — an
entry that would not serialise (`IndexEntry`), a table or column not
there, a constraint — is a fault and now fails the fill. When the
`ROLLBACK TO` itself fails, the error returned is the one the write
got, not the rollback's.

That second case is the real one. A unit test with `max_page_count`
held at the file's size, calling the walk inside a plain transaction,
shows a real `SQLITE_FULL` rolls back the whole transaction: the
savepoint is gone, and before this change the fill reported "no such
savepoint". It now reports "database or disk is full". So the
savepoint serves the refusals SQLite leaves the transaction open for
(read-only, busy, locked, and a full disk on some paths), readers rely
on `walked`'s second attempt for a full disk, and a writer fails at the
fill with the disk's error. The refused-entry tests now use `PRAGMA
query_only`, a refusal (`SQLITE_READONLY`) that leaves the transaction
open; the RAISE trigger they used gives `SQLITE_CONSTRAINT`, which is
now a fault, and is kept as the test that a fault surfaces. The partial
entry (the first table written, the second refused) has no test left:
`query_only` refuses the first insert.

`walked`'s doc comment and storage.md say both: a real `SQLITE_FULL`
takes the whole transaction, and `free_unnamed` is not read-only (its
second attempt forgets the blobs again, safe because the first was
rolled back whole).

Mutations (the sync crate's note_index tests and the narrower set):

```yaml
every error swallowed:          1: a_fault_writing_an_entry_fails_the_walk
the ROLLBACK TO's error returned: 1: a_full_file_fails_a_fill_with_what_the_disk_said
no savepoint:                   2: the refused-entry cases
no retry in walked:             2: the full file, the failing commit
```

Rebased onto a556344 (T045), clean. On 9b04aae: fmt clean, clippy
clean, `cargo test -p keepclone-sync -p keepclone-core --no-fail-fast`
784 passed, 0 failed, 49 ignored (43 binaries). The source change is
confined to note_index.rs's error path and its tests, so the full gate
at ff70a82 (1293 / 0 / 49, the browser check) stands.

## Lead, before accept
- Tip 9b04aae on a556344; three review rounds (accept after fixes, accept, nits fixed); V4 flipped by the lead: a failed index write never fails a read.
