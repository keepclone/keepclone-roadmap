# Log

## 2026-09-25 — measurement (preparation, before the plan)

Taken in preparation, to split the tick by stage and to try the plan's
candidate before choosing it. The scaffolding is not in the repository
and was removed: a thread-local probe in `keepclone-document` (a span
timer, and a count of every `LoroDocument::from_local`), spans around
each stage, the candidate behind an environment switch, and an ignored
test `B117-tick.rs` beside `keystroke_over_a_session.rs`.

```yaml
build:  c8c60b3, release, cargo test --release -p keepclone-core
        --test B117-tick -- --ignored --nocapture --test-threads=1
host:   i7-9750H, 12 threads, file-backed SQLite in /tmp. SHARED AND
        LOADED: load average 4-12 during the runs, and two runs had a
        burst that doubled every figure in one arm (N=100 twice, the
        last arm once). The cells below are from runs whose per-note
        decode sat at its quiet 0.10-0.15 ms; read one with a +-30% band.
setup:  B109's: N other notes (titled, closed; 1, 20, 100; one arm of 20
        with 5 carrying a picture), and one 200-line note (~9 KB) opened
        in the notes list, the caret in line 100. A keystroke every
        150 ms of clock: Edit (one character), then Note read. Every
        5 000 ms of clock, as the phone's schedule sends them: SyncPass,
        then TransferPass, then Note read. 1,650 keystrokes, 48 ticks.
        Nothing arrives from the server: every tick pulls nothing, seals
        the open note's owed edit and pushes it.
cells:  median of ticks 1-5 (early) and 44-48 (late, ~1,500 keystrokes
        in); "steady Edit" is every keystroke that is not the first after
        a tick. Decodes are note-row decodes during the command.
```

### What a tick costs, N = 20 (ms, early -> late)

| | today (c8c60b3) | decodes | candidate (below) | decodes |
| --- | --- | --- | --- | --- |
| SyncPass | 15.4-15.9 -> 23.3-23.8 | 43 | 14.0-14.3 flat | 40 |
| . the checkpoint (TRUNCATE) | 7.5-8.2 flat | 0 | 7.5-7.6 flat | 0 |
| . the seal (open note owed) | 0.6-0.7 -> 3.3-3.5 | 1 (open) | 0.33-0.38 | 0 |
| . pull, push, the rest of the engine | 0.4 | 0 | 0.4 | 0 |
| . the refresh of the open note | 0.7-0.8 -> 3.2 | 1 (open) | 0.04-0.06 | 0 |
| . reproject (the notes list) | 3.2-3.5 | 20 | 3.1-3.6 | 20 |
| . restate | 2.4-2.7 -> 5.0-5.1 | 21 | 2.1-2.5 | 20 |
| . . of which not_on_device | 2.3-2.6 -> 4.9-5.0 | 21 | 1.9-2.4 | 20 |
| . . the ledger, owed/too-large probes | 0.1 | 0 | 0.1 | 0 |
| TransferPass | 12.6-13.4 -> 22.7-24.5 | 104 | 4.1-4.9 flat | 40 |
| . free_unnamed walk | 2.2-2.5 -> 4.9-5.9 | 21 | one walk: 1.9-2.3 | 20 |
| . addresses_notes_name walk | 2.3-2.5 -> 4.8-5.3 | 21 | (the same walk) | |
| . addresses_by_note_recency walk | 2.3-2.4 -> 4.9-5.3 | 21 | (the same walk) | |
| . reproject after it | 3.1-3.3 | 20 | skipped: nothing moved | 0 |
| . restate after it | 2.4-2.6 -> 5.0-5.2 | 21 | 2.1-2.4 | 20 |
| first Edit after the tick | 9.9-10.3 -> 12.5-13.3 | 41 | 9.5-10.6 flat | 40 |
| . its write (merge + transaction) | 4.4-4.6 -> 7.2-7.9 | 1 (open) | 3.9-4.4 | 0 |
| steady Edit | 5.6-6.3 flat | 40 | 5.6-6.7 flat | 40 |
| **the stall: pass + transfer + first-Edit excess** | **32 -> 53** | | **22 flat** | |

Pictures (5 of the 20 notes, stored and confirmed) change nothing in
this table: the walks decode the same rows and no picture is owed, so
B107's owed-list walk never runs (it is a third N-walk per restate while
a picture waits to go up; not measured here).

### The other sizes (ms, early -> late)

| | N = 1 today | N = 1 candidate | N = 100 today | N = 100 candidate |
| --- | --- | --- | --- | --- |
| SyncPass | 10.2-10.6 -> 18.3-20.9 | 8.8-9.6 flat | 47-48 -> 47-71 | 40-47 |
| . of which the checkpoint | 7.1-7.5 | 7.2-8.0 | 13-21 | 14-21 |
| TransferPass | 2.3-2.9 -> 13.2-14.1 | 0.45-0.50 | 56-63 (504 decodes) | 19-20 (200) |
| first Edit after the tick | 5.2-5.3 -> 8.1-8.3 | 4.9-5.0 | 28-32 | 28 |
| steady Edit | 1.2-1.6 | 1.2-1.4 | 24-27 (200 decodes) | 24-26 |

### Reading

**Every decode of the open note in a tick comes from one of two
causes, and both are the kept copy not being used.**

- The tick decodes the open note's grown row eight times: the seal
  (`Sealer::seal_as`), the refresh (`refresh_open_note` ->
  `engine.read_note`), the restate after the pass, the transfer's three
  walks, the restate after the transfer, and the first keystroke's
  merge. At 0.3-0.7 ms early and 2.7-3.3 ms late each, that is the part
  of the tick that grows with the session: the whole of today's
  early -> late climb (N = 1: pass +8-10 ms, transfer +11 ms).
- **The refresh throws the kept copy away on every pass.**
  `refresh_open_note` writes the session back whatever arrived; with
  nothing new the delta is empty, `import` answers `applied: false`,
  and `merge_edit`'s early return drops the copy it took out of the
  slot. From then on `not_on_device` decodes the open row (twice a
  tick) and the next keystroke's merge decodes it (the first-Edit
  decode). The candidate's refresh skip keeps the copy; with it the
  first Edit after a tick decodes nothing (41 -> 40, the 40 being the
  list and the count).

**The first keystroke's remaining excess is the checkpoint's, not the
decode's.** With the candidate the first Edit decodes no more than a
steady one but still costs 3.5-4 ms more, all of it inside the write's
transaction (`write.txn` 3.6-4.1 ms against 0.25-0.5 ms steady). With
the checkpoint also switched off (scaffolding only), the first Edit
equals a steady one (6.3 vs 6.5 ms) and the pass falls to 5.9-6.6 ms:
the first write after a `wal_checkpoint(TRUNCATE)` restarts the log and
pays for it. That term and the checkpoint's own 7.5 ms (N = 20; 13-21 ms
at N = 100) are T055's.

**What is left of the tick after the candidate is two N-walks per
command, and it is the same term every keystroke pays.** The pass's
reproject and restate and the transfer's one walk and restate each
decode every closed note once: 4N a tick against 7N today. A keystroke
decodes 2N (reproject + count) today and after. Removing that term
needs something that answers "what does this note hold" without a
decode of an unchanged row — a projection index or a row-keyed cache —
which is T027's question; T040's measurement is taken here in passing
(restate = the `not_on_device` walk, 95%; the ledger reads 0.08 ms).

**Where the neighbours' terms sit, N = 20, late in a session, ms:**

```yaml
the stall per tick today:          53
  the open note, 8 decodes:        ~22   -> B117 (this task)
  the transfer's two extra walks
    and its no-op reproject:        ~8   -> B117 (this task)
  the checkpoint + the WAL restart: ~11   -> T055
  4N closed-note decodes left:      ~9   -> T027 (and T040)
  engine, ledger, the rest:         ~2
after B117:                        ~22, flat over the session
after T055 as well (switched off): ~11
```

### Not measured

- A pass that pulls something: every tick here pulled nothing, which is
  the case the task is about (the steady state while one person types).
- The owed-list walk (B107): no picture was owed in any arm.
- The phone: host only. The shape (a grown-row decode 4-10x a small
  one) is Loro's and should hold; the milliseconds will not.
- A debug build of the facade session: over 10 minutes for one arm, so
  a facade-level guard in the ordinary run is not possible (the plan's
  guard runs at the account level).

## 2026-09-25 — execution

Branch `fix/B117-a-sync-pass-stalls-typing`, cut from main at f39b230.
Between the plan's c8c60b3 and f39b230 only `push.rs`, `wire.rs`, the
fake server, `sync.md` and three test files moved in `core/`; no line
the plan names moved (`refresh_open_note` is still `account/notes.rs:464`).

### Baseline at f39b230

```yaml
cd core && cargo fmt --check:                         clean
cd core && cargo clippy --all-targets -- -D warnings: clean
cd core && cargo test:  78 suites, 1172 passed, 0 failed, 43 ignored
```

### The measurement: how the tick is timed without scaffolding

The plan's target reads "the checkpoint left out and reported beside
it". The preparation switched the checkpoint off with scaffolding; the
repository has no switch. A first try — a `wal_checkpoint(TRUNCATE)`
on a side connection just before each pass, timed — made the pass
slower, not cheaper (the pass's own writes restart the log again), so
it was dropped. The measurement (`what_a_tick_costs_while_typing`)
runs the same arm on a file and **in memory**: an in-memory database
has no WAL, so neither the checkpoint nor the first write's log restart
exists there, and the difference between the two arms is T055's term.
It also prints `note_rows_decoded` for the passes plus the keystroke
after them.

Before = the counter only (step 2, behaviour unchanged), release,
`--test-threads=1`, host i7-9750H shared, load average 11.1 -> 15.2
across the run. After = all four changes, load 8.9 -> 6.9. Medians of
ticks 1-5 -> 44-48, ms:

| | before | after |
| --- | --- | --- |
| N=1 file: SyncPass | 23.3 -> 30.0 | 9.1 -> 10.0 |
| N=1 file: TransferPass | 5.5 -> 17.3 | 0.5 -> 0.5 |
| N=1 file: the stall (passes + first-Edit excess) | 37.0 -> 59.1 | 14.5 -> 14.3 |
| N=1: note rows decoded a tick + keystroke | 17 | 6 |
| N=20 file: SyncPass | 26.7 -> 34.4 | 13.3 -> 14.4 |
| N=20 file: TransferPass | 15.3 -> 26.1 | 4.0 -> 4.6 |
| N=20 file: first Edit / steady Edit | 2.2 -> 2.8 | 1.6 -> 1.5 |
| N=20 file: the stall | 50.1 -> 72.1 | 20.9 -> 22.7 |
| N=20 memory (no WAL): SyncPass | 7.8 -> 15.6 | 6.0 -> 6.7 |
| N=20 memory: TransferPass | 13.6 -> 24.3 | 4.3 -> 4.7 |
| N=20 memory: first Edit / steady Edit | 1.1 -> 1.5 | 1.0 -> 1.0 |
| N=20 memory: the stall | 21.8 -> 43.1 | 10.2 -> 11.4 |
| N=20: note rows decoded a tick + keystroke | 188 | 120 |

The before cells run ~40% above the preparation's (32 -> 53 there,
50 -> 72 here on the file arm) — the load was higher; the shape and the
decode counts (8 + 9N before, 6N after) are the preparation's exactly.
The target at N = 20: a tick without the checkpoint (the memory arm)
10.2 -> 11.4 ms, under 16.7; the first keystroke 1.5-1.6x a steady one
on the file, at most 2x; late within 1.3x early everywhere (1.09-1.11).
Met. What is left on the file arm (~10 ms over the memory arm) is
T055's checkpoint and restart; the 6N closed-note decodes are T027's.

### Deviation: the refresh's skip also compares versions

The plan's rule — skip when the row is present, not tombstoned, byte
for byte the kept copy's, and no reset waits — has a hole the plan's
Risk did not name. A pull writes the open note's row and the refresh
after it fails (B093's failure path: the pass answers the refresh's
error). The next keystroke's `merge_edit` decodes that row, merges the
session in and keeps the result as the copy: the copy now describes the
row, but the session lacks what the pull brought, and a skip by bytes
alone would pass it over on every later refresh — the session would
never see that edit until reopened. The invariant the Risk states
("every write of an open note merges that session's document, so a row
the copy describes holds nothing the session lacks") is false for that
sequence: merging the session into the row does not merge the row into
the session.

Corrected inside the plan's boundaries: the skip is still decided by
the row, and additionally requires the copy's version to equal the
session's (`SyncEngine::kept_note_is_current(note_id, version)`, a
version-vector compare, no decode). A fact that turned out false, not
a contradiction between parts of the plan, so corrected here rather
than escalated. The test `a_pull_a_failed_refresh_missed_reaches_the_
session_after_a_keystroke` (a trigger breaks the note once a pull
rewrites its row, then heals it) is green at f39b230, green after, and
red with the version compare removed.

### Other deviations and choices

- **The counter needed a reader through the application.** T1 counts
  through `SyncPass`/`TransferPass`/`Edit`, and the application gave no
  way to the account short of `into_account`. Added
  `Application::note_rows_decoded()` (a Rust method, not a message;
  `application.rs` is not in the plan's file list).
- **`RecordDocument::from_local` is gone.** Once every note-row decode
  goes through `NoteRowDecodes::record`/`note`, it had no caller; left
  in, it would be the uncounted path. Rebuild's decode (account records
  only) also goes through the counter, for the rule's sake.
- **Plumbing.** The counter reaches the pull path (`Reader`, `fork`,
  `rebuild`, `account_records`) as a parameter; `fork` takes a small
  `Device { peer, keyring, note_rows }` instead of three arguments.
- **T2 is at the engine** (`keepclone-sync/tests/attachments.rs`, the
  file the plan names) rather than the account: `Account::transfer_pass`
  adds no decode. A second test there holds the walk to reading the
  open note from the copy, and a third pins the download order (most
  recently updated note first), which no test pinned before (T6).
- **T5's cut** is an engine test on an open labels record (a note never
  cuts, so only an account record held open reaches a cutting seal
  with a copy in the slot).

### Tests and mutations

Red at the baseline (the counter in, the four changes out):

```yaml
T1 a_tick_that_moves_nothing_decodes_the_open_note_not_at_all:  8, want 0
T3 a_transfer_that_moves_no_picture_decodes_each_note_...:      10, want 4
T2 a_transfer_pass_decodes_each_note_once:                       9, want 3
   a_transfer_pass_reads_the_note_held_open_from_its_kept_copy:  6, want 1
T7 a_tick_costs_the_same_late_in_a_session (debug):
     20.30 ms -> 70.81 ms, ratio 3.49; the binary 13.0 s
```

T4, T5, T6 and the version test are green at the baseline, as a guard
of behaviour must be. After the change every one is green; the suite
78 suites, 1183 passed, 0 failed, 44 ignored.

Each mutation, alone, then reverted:

```yaml
T1 the refresh reads the row before the skip:     T1 red, 1
T1 the refresh writes the session back on a skip: T1 red, 4
T1 the seal decodes its own (kept: None):         T1 red, 1
T1 the walk decodes the open row:                 T1 red, 1; the
                                                  held-open walk test red, 2
T2 the download order walks on its own:           T2 red, 6
T3 reproject unconditional:                       T3 red, 6
T3 reproject never:                               5 red, among them
   a_picture_the_account_stored_reads_delivered_and_the_pass_says_so
   and a_refused_transfer_announces_the_open_note_whose_picture_it_stored
T4 skip without the byte compare:  red across the suites (account_sync 2
   incl. the new pull-after-a-keystroke test, application_editor 8,
   application_sync 3, the caret tests ...)
T4 skip without the tombstone:     red, only
   an_open_note_deleted_here_is_closed_though_the_delete_is_not_sent —
   a note deleted elsewhere has its row forgotten by the pull, so no
   existing test could see it; a local delete that could not be sent
   keeps the tombstoned row with the copy's bytes
   skip without the version compare: red, only the failed-refresh test
T5 a cutting seal reading the copy (the !cutting guard removed):
   a_record_held_open_that_owes_a_cut_is_sealed_as_a_cut red, and the
   existing a_seal_that_cuts_survives_the_next_write red
```

**T7 runs in the ordinary suite** under decision 5's rule: the base
ratio 3.49 is over 2, and the guard takes 11.0 s alone in debug, under
20 s. After: 2.93 ms -> 3.07 ms, ratio 1.05.

### The gate, on the finished branch

```yaml
cd core && cargo fmt --check:                          clean
cd core && cargo clippy --all-targets -- -D warnings:  clean
cd core && cargo test:  78 suites, 1183 passed, 0 failed, 44 ignored
the release row (whole file, --ignored), load 4.7 -> 2.9: 4 passed,
  116 s. The tick: N=1 file stall 13.6 -> 14.0; N=20 memory 9.7 -> 10.1,
  first Edit 1.0x; N=20 file 40.6 -> 20.9 — its early window caught a
  burst that doubled every cell of those five ticks (decodes unchanged
  at 120), the preparation's +-30% band exceeded; the dedicated run
  above (20.9 -> 22.7) is the reading
grep fn note_rows_decoded:  engine.rs:640, account.rs:354
git diff --stat c8c60b3 -- messages.rs bindings storage mobile frontend:
  lists only B120's mobile files (f39b230, on main before this branch);
  the same against f39b230: empty
cairn context account/notes.rs: lists "A tick reads the open note from
  the kept copy"
```

## 2026-09-25 — review round 2

Rebased onto b29e8dd (B119 landed) without conflict; the branch is one
commit again after the amend.

### The version was compared by its bytes (MAJOR, the reviewer's)

`kept_note_is_current` compared `version()` bytes. A version is Loro's
`oplog_vv().encode()`, a hash map encoded in its entry order, and that
order follows the order the peers arrived in: the session and the kept
copy of a note several devices wrote hold the same version under
different bytes. The skip then refused (safe) and the tick decoded the
open row three times, on every tick, for as long as the note stayed
open — exactly the cost the task removes, on exactly the notes shared
across devices.

Fixed with `keepclone_document::same_version(one, other)`, beside
`peers_in_version` in `loro/version.rs`: decodes both and compares the
vectors (order-insensitive). A free function rather than a `Document`
method, like `peers_in_version`, so no trait and no test fake changes.
`Document::version`'s doc now names it.

**Deviation: `keepclone-document` is outside the plan's file list.**
Justified: the comparison belongs where the encoding is known, and a
sync-crate compare would have to decode Loro's `VersionVector` itself,
which the document crate keeps opaque on purpose.

Tests, taken over from the reviewer's scratch versions:

```yaml
keepclone-document/tests/sync_surface.rs:
  a_version_stands_equal_whatever_order_its_peers_arrived_in
    eight fixed peers typed once each, imported forward and reversed
  a_version_one_edit_behind_is_not_the_same_version
keepclone-core/tests/account_sync.rs:
  a_tick_decodes_an_open_note_many_devices_wrote_not_at_all
    2, 4, 8, 8, 8, 8 other devices write the open note; two ticks
    after a first each decode 0 rows
mutation (same_version also requiring equal bytes = 0086406's compare):
  the document test red; the account test red in 3 runs of 3
  ("2 other devices  left: [3, 3]", twice; "8 other devices  left:
  [3, 3]" once)
```

Other byte compares of a version (for the finding): the source has one
more, `records.rs` `rebuild_on_cut`: `SyncSurface::version(&record) !=
at_cut`, the same document before and after a replay; a false "wrote"
there would owe a cut that was not needed. No others in `src/`.

### The waiting reset (MINOR)

`nothing_reached` refuses a note with a reset waiting before it asks
the engine. No test can turn that red: a reset rewrote the row from the
account's checkpoint, so the row's bytes are not the copy's and the
engine refuses anyway. Kept as a guard; the plan's rule is that the log
says why rather than a test that cannot fail. Said in the doc comment
too.

### Docs (MINOR)

- `application-api.md`: the tick trap's paragraph on writers ("anything
  that writes ... breaks the skip's premise", and its list of writers)
  replaced by what the skip rests on: the copy is exactly the decode of
  the bytes it is keyed to, and versions are compared as versions. The
  trap now also binds `keepclone-document/src/loro/version.rs`. Line
  851's 81 characters rewrapped.
- `attachments.md`: the free trap's broken rewrap fixed.
- `nothing_reached` and `kept_note_is_current` doc comments: the same
  claim, restated as the two facts.

### The N = 1 arm misses two bounds (MINOR, reporting)

Round 1 reported only the N = 1 stall. On a file at N = 1 the first
keystroke after a tick is 3.6-5.1x a steady one (bound: 2x), and the
steady keystroke itself drifts 1.17-1.19 late/early (round 1: 1.17;
the reviewer saw 1.23, first keystroke 1.42). Both are T055's: the
first write after the pass's `wal_checkpoint(TRUNCATE)` pays the log
restart (~4 ms), which against a 1.2 ms keystroke is a large multiple;
in memory (no WAL) the first keystroke is 1.0x. The target was set at
N = 20, where it holds; at N = 1 T055's term is what stands in the way.

### The gate, round 2 (on b29e8dd + the change)

```yaml
cd core && cargo fmt --check:                          clean (exit 0)
cd core && cargo clippy --all-targets -- -D warnings:  clean
cd core && cargo test:  78 suites, 1187 passed, 0 failed, 44 ignored
the release row (whole file, --ignored), load 9.0 -> 3.4: 4 passed,
  114.7 s. Ticks 1-5 -> 44-48, ms:
    N=1 file:    stall 13.9 -> 13.6; first Edit 4.2x -> 3.6x steady;
                 6 rows decoded a tick
    N=20 file:   SyncPass 13.9 -> 14.0, TransferPass 4.0 -> 4.0,
                 stall 21.5 -> 21.6, first Edit 1.6x; 120 rows
    N=20 memory: stall 9.5 -> 9.4, first Edit 1.0x; 120 rows
grep fn note_rows_decoded:  engine.rs:640, account.rs:354
git diff --stat c8c60b3 -- messages.rs bindings storage mobile frontend:
  8 files — B120's and B119's files, both on main before this branch;
  the same against b29e8dd: empty
cairn context account/notes.rs: lists "A tick reads the open note from
  the kept copy"
```
