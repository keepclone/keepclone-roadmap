# Log — T024

## Baseline, at `3e81883`, before the first edit

Branch `feat/T024-one-write-per-keystroke`, cut from `3e81883` by sha.

```yaml
cd core && cargo fmt --check:                   clean
cd core && cargo clippy --all-targets -- -D warnings:  clean
cd core && cargo test:                          every binary ok, 0 failed,
                                                34 ignored
cd core && wasm-pack build bindings/wasm --release --target web:  built
node core/bindings/wasm/check/check.mjs --browser chromium:  exit 1
node core/bindings/wasm/check/check.mjs --browser firefox:   exit 1
```

Both browser checks fail on exactly the one field the plan predicted and
nothing else:

```yaml
pageIsolated: true      workerIsolated: true    bothWorkersFinished: true
onOpfsVfs: true         migratedToLatest: false rowSurvivedWorkerReload: true
everyVectorFilePassed: true                     unlockTimed: true
# migratedTo: 5 in both workers, against check.mjs's SCHEMA_VERSION = 2
```

Chromium 153.0.8010.12 (the Playwright headless shell), Firefox 153.0.4.
So the browser gate's expectation and its output agree with the plan's
Risks section: veto row 7's one-line fix is what makes it pass.

Host for every number in this log: Intel i7-9750H, 12 threads, 30 GB,
Linux 5.15.0-187, ext4 on LVM; rust 1.98.1 as `core/rust-toolchain.toml`
pins. Release build of `keepclone-sync` and its dependencies only.

## Step 5 first: WAL over the OPFS pool VFS works, in both browsers

The fork the plan could not pre-decide, taken before the expensive work.
`Storage::open` refuses a journal mode other than `wal`, so the worker
opening its database at all is the proof that
`PRAGMA journal_mode = WAL` answered `wal` behind the pool VFS in
exclusive-locking mode. It did, in both browsers, and the second worker
still read back the row the first wrote.

One committed write on OPFS (`metaSet`, 100 writes, median and slowest),
taken with and without the two pragmas on the same build otherwise:

| browser | delete + FULL | WAL + NORMAL |
| --- | --- | --- |
| Chromium 153.0.8010.12 | 7.6 ms / 11.3 ms | **0.075 ms / 0.20 ms** |
| Firefox 153.0.4 | 13.4 ms / 34.3 ms | **0.18 ms / 1.88 ms** |

So U010's 10–30 ms per keystroke was the per-transaction wait and
nothing else, and the inference in the plan's *What is known about the
browser* is now a measurement. Firefox's worst write before was two
dropped frames; after, it is inside one.

The before-column was taken by commenting out the one call in
`Storage::open`, rebuilding the wasm and running both checks, then
restoring it. Nothing of that is in the diff.

With `SCHEMA_VERSION` at 5 the browser check passes outright on both
browsers — the first time it has.

## Step 3–4: what the pragmas did natively

`cargo test --release -p keepclone-sync --test editor_write_cost`, on the
host named above. One editor operation, median µs:

| note | write, before | write, after | in-memory database |
| --- | --- | --- | --- |
| 200 B | 14 326 | **416** | 391 |
| 5 KB | 15 226 | **518** | 465 |
| 100 KB | 18 521 | **2 355** | 2 007 |

The commit has stopped being the dominant term: a file-backed write now
costs what the same write costs against a database held in memory. What
is left is the decode, which is step 6's.

The 40-byte commit under each pair, same run: DELETE+FULL 10 119 µs,
DELETE+NORMAL 6 977, WAL+FULL 4 176, WAL+NORMAL 77, WAL+OFF 76. The
machine was busier than the preparation's (which read 9 516 for the
first), so the absolute numbers are larger and the ratios are the same.

**A temporary database is what refuses the log natively.** SQLite gives
an unnamed database (`Storage::open("")`) a rollback journal and will
not move it, which is the one refusal this build can reach; a database
held in memory answers `memory`, which is accepted, since nothing it
holds outlives the process. The wasm target is where the real refusal
would have come from.

## Step 6–7: the kept document, and what invalidates it

**The shape is validate-at-use, not invalidate-at-write, and it is
smaller than the plan's Files to Modify expected.** The plan's own safe
shape — "the kept copy carries the version it was last written at, and
any write that finds the stored row at a different version throws the
copy away" — is implemented by keeping the row's `document` bytes beside
the decoded copy and comparing them on the next keystroke. There is no
version column on the row and no way to learn a stored document's CRDT
version without decoding it, which is the cost being removed; the bytes
are exact, are already in hand (the merge wrote them), and cost a memcmp.

So `apply.rs`, `fork.rs`, `seal.rs`, `compact.rs`, `rebuild.rs`,
`fetch.rs` and `account_records.rs` are **not** modified: there is no
invalidation call for any of them to forget. Each still has its test.

`SyncEngine::decodes_while_open` is new, public, and is what the tests
assert on: a count is exact where a timing on a shared machine is flaky.

### Which of the seven can be made to fail

Mutation: `KeptDocuments::take` stops comparing the stored bytes, so a
kept copy is always reused. Restored afterwards; the suite is green
again.

| writer | went red | what it printed |
| --- | --- | --- |
| a pull | **yes** | `the pulled edit is gone: list bread eggs` |
| a fork reset | **yes** | abort inside Loro's `richtext_state.rs:1606`, then `poisoned LoroMutex` |
| a fetch (a reset note refetched) | **yes** | the same abort, `panic in a destructor during cleanup`, SIGABRT |
| a seal | no | a seal writes the row back without changing `document`, so there is nothing for the copy to be stale against |
| a compaction | no | it never runs under an open note, and `close` drops the copy first |
| a rebuild on a cut | no | see below |
| an account record's own repair | no | see below |

**Why the last two stay green, and why the invalidation is still what
holds them up.** A labels screen reads the record, writes it, and reads
it again next time; the delta it exports against a stale kept copy
therefore carries the rebuild's own changes back in, and the merge
lands correct by accident of the caller's freshness. A note's editor is
the opposite — it holds one live session across a burst of keystrokes,
so a stale copy silently drops whatever arrived in between. That is the
case the three red ones cover, and it is the case the editor is.

## The Goal, measured

`write us`, one editor operation on a file, median (same bench, same
host; the run's own load moved the 40-byte DELETE+FULL reading to
23 ms, so these are if anything pessimistic):

| note | as shipped | A alone | A + B |
| --- | --- | --- | --- |
| 200 B | 14 326 | 416 | **282** |
| 5 KB | 15 226 | 518 | **271** |
| 100 KB | 18 521 | 2 355 | **294** |

A keystroke on a 100 KB note now costs 1.04× one on a 200 B note, and
every one of them is 2 % of a frame.

**The plan's claim about the ratio needed correcting on the way, and
then did not.** Read against the plan's own table, A alone makes the
ratio *worse* (1.3× → 5.7×), because the flat 14 ms commit was what made
a long note look like a short one; the ratio only becomes meaningful
once the commit is gone. It lands at 1.04× because the re-encode of a
document that was updated in place is far cheaper than the 223 µs the
bench measures for re-encoding a freshly decoded one.

**No timing assertion went into `cargo test`.** The plan asked for a
ratio rather than an absolute bound, for the right reason — a bound on a
shared machine is flaky — but a *ratio* of two timings in a debug build
on a shared machine is the same flaky test wearing a different hat. The
claim is pinned two ways instead: exactly, by the decode count (zero
while open, on a long note as on a short one), and by the bench above,
which is a toolbox row anybody can re-take.

## What a typed character adds to the stored note

Unchanged by either half of this task — it is the document encoding, not
the write — and taken twice to be sure:

```yaml
200 characters, drawn from all 95 printable ASCII so the snapshot has
nothing to compress, one write per character, stamped at 7 a second:
  in sequence at one caret:   537 B -> 1072 B    2.67 B/character
  scattered across the note:  537 B -> 2384 B    9.23 B/character
```

**2.67 is above the plan's ~1 B/character expectation, and 9.21
scattered is the number to look at.** Loro's run-length encoding of
adjacent inserts is working — sequential typing is 3.5× cheaper per
character than scattered — but neither is one byte. A note somebody
edits all over costs about 9 bytes of stored snapshot per character
typed, and every checkpoint of that note carries them. Reported, not
fixed here (the plan says so in as many words).

## Refused, and worked around inside the rules

* `sed -i` and `Edit` on `<store>/tasks/<id>/00-meta.yml` were both
  refused by the permission system as a shared resource, so the status
  is still `ready` in the store and the transition is the lead's. The
  log and the result were written (a `Write` to the same directory was
  allowed), which is the part this executor owes.
* `roady <group> … --roadmap <path>` is not a flag `roady skills` takes:
  `roady skills path task-execute --roadmap …` exits 2 with
  `unrecognized arguments`. `roady task path T024 --roadmap …` printed
  the path and exited 2 for the same reason.

## The branch

Six green commits on `feat/T024-one-write-per-keystroke`, squashed onto
`3e81883` at the end. Pre-squash tip `02fe641`; the one commit is
`ab2c0a5`. Nothing pushed, nothing committed in the store.

## Rebased onto F110

`git rebase --onto be400e5 3e81883`, clean, no conflicts — which proves
nothing, so the seams were read and run.

### The binding's error mapping needs no change, and that is a choice

`core/bindings/flutter/src/api.rs` matches the **facade's**
`StorageError` exhaustively and with no wildcard arm:

```rust
Inner::SchemaAhead { .. } => CoreStorageErrorKind::SchemaAhead,
Inner::Database(_) | Inner::VfsNotInstalled | Inner::Vfs(_) =>
    CoreStorageErrorKind::Database,
```

The facade maps `JournalModeRefused` onto its existing
`Database(String)` rather than growing a variant, so that match still
compiles untouched and `flutter_rust_bridge_codegen generate` moves
nothing (run: 0 files changed under `core/bindings/flutter` and
`mobile/packages`).

**What a shell sees when a file will not take WAL**, measured through
the facade:

```yaml
kind:    CoreStorageErrorKind.database
message: "the database refused: the database would not take
          journal_mode wal; it is on delete"
```

So it is named in the message and generic in the `kind`. Nothing is
swallowed, but a Dart `switch` cannot tell this from any other database
refusal. Giving it a `kind` of its own means `CoreStorageErrorKind` +
`api.rs` + both generated halves, which is serial and the lead's call —
not taken here.

### The database is a pair of files, and three more helpers needed it

`a_row_written_before_a_kill_is_read_back_from_the_log` is new in
`keepclone-storage`: it copies the database **and** its `-wal` away from
a live connection (a clean close would checkpoint the log away, so a
copy is the only way to stage a kill), reopens the copy and reads the
row back. Proved load-bearing — with the `-wal` removed before the
reopen, the copy answers `no such table: meta`. The whole migration and
every row of a live database live in the log until something
checkpoints it, which a killed process never does; `actor.rs` holds one
connection for the life of the process, so a kill is the ordinary end of
the phone's database.

That is also why three more `temporary_location` helpers were fixed —
`keepclone-core`'s `tests/support/mod.rs`, `tests/live_support/mod.rs`
and `tests/storage.rs` all removed the `.sqlite` and left `-wal`/`-shm`
behind. `golden_path.rs`, which F110 added, opens through the first of
them. A fresh database beside a foreign log is the shape that loses or
resurrects rows.

### The other seams, and one finding left for F110's owner

```yaml
actor.rs tests:      Database::bound() already removes -wal and -shm on
                     drop, and never removes a file before opening, so a
                     database and its log stay a matched pair. No change.
tool/measure:        Directory.systemTemp.createTempSync per run — a
                     fresh directory every time. No stale-log path.
two opens of one file in one process: none. start() opens once for the
                     life of the process and a second start() re-
                     subscribes without opening, which is what
                     core_bridge_test's restart test says in as many
                     words. Exclusive locking is wasm-only, so nothing
                     native can be refused by it.
```

**Finding, not fixed, because it is under `mobile/`:**
`mobile/packages/keepclone_core/test/crypto_vectors_test.dart`'s
`_temporaryLocation` builds a stable path per pid and name and deletes
only the `.sqlite`, at the start and again at the end. The clean path is
safe — `close()` checkpoints and removes the log — but a run that fails
before `close()` leaves a `-wal` behind, and the next run with the same
pid opens a fresh database beside it. One line, the same as the four
Rust helpers: delete `-wal` and `-shm` too.

### The gate, on the rebased tree

```yaml
cargo fmt --check:                                     clean
cargo clippy --all-targets -- -D warnings:             clean
cargo clippy --target wasm32-unknown-unknown -p keepclone-wasm:  clean
cargo ndk -t x86_64 clippy -p keepclone-flutter:       clean
cargo test:                                            793 passed, 0 failed
                                                       (7 actor + golden_path's 3)
cargo build -p keepclone-flutter:                      built
mobile/packages/keepclone_core && fvm flutter test:    19 passed
mobile && fvm flutter test:                            21 passed
tool/measure against the shared stack, release:        3 passed
check.mjs chromium / firefox:                          exit 0, passed: true
flutter_rust_bridge_codegen generate:                  0 files moved
```

**The number this task exists to move, seen through the bridge**
(`core_bridge_test.dart`, 200 samples, release library, shared stack):

```yaml
one keystroke over the bridge:  median 998 us, mean 1 014, slowest 1 563
F110 measured, same test:       11-17 ms
Command.phase over the bridge:  median 152 us   # the bridge's own floor
```

So about a twelvefold cut end to end, and the round trip itself is now
a sixth of what is left.

## After the review

Pre-fix tip `4c19b34`. Both findings that touch what this task promises
are fixed by one mechanism; five small ones with them.

### F2 — what the sources actually say

```yaml
wal_autocheckpoint, both targets: 1000 pages
  libsqlite3-sys-0.38.2/sqlite3/sqlite3.c:14856-14857
    #ifndef SQLITE_DEFAULT_WAL_AUTOCHECKPOINT / # define … 1000
  :190852  sqlite3_wal_autocheckpoint(db, SQLITE_DEFAULT_WAL_AUTOCHECKPOINT)
           — per connection, on open
  :10353   "Every new database connection defaults to having the
            auto-checkpoint enabled with a threshold of 1000 …"
  :10350   "Checkpoints initiated by this mechanism are PASSIVE"
  libsqlite3-sys-0.38.2/build.rs — no WAL or synchronous flag
  sqlite-wasm-rs-0.5.5/build.rs:3-28 — 23 flags, none of them either
synchronous = NORMAL in WAL mode syncs a commit: it does not
  sqlite3.c:60219-60222  "Note that with synchronous=NORMAL in WAL mode,
                          transaction commit is not synced meaning that
                          the 0x04 and 0x08 bits are both zero."
  sqlite3.c:69612-69624  "All I/O barrier operations (a.k.a fsyncs) occur
                          in this routine when SQLite is in WAL-mode in
                          synchronous=NORMAL" — the routine is the
                          checkpoint; "Fsync is called on the WAL before
                          writing content out of the WAL and into the
                          database."
```

So the fsync is in the checkpoint and nowhere else, and left alone the
checkpoint waits for a thousand pages. At one or two pages a keystroke
that is hundreds of keystrokes: "the last seconds of typing" was
unfounded, exactly as the review says.

### F1 — probed, and it is as reported

A large `meta` value written, overwritten, and neither connection
closed:

```yaml
database  4096 bytes, holds the removed string: false
log     144232 bytes, holds the removed string: true
```

The database was 4 KB because at that point *everything* was in the log.

### The mechanism

`Storage::checkpoint()` runs `PRAGMA wal_checkpoint(TRUNCATE)` and
answers `Emptied` or `Busy` — the pragma reports a busy reader in its
row rather than failing, so the answer is read. `SyncEngine::sync_pass`
and `flush_on_exit` call it **after** the pass, outside every early
return, so it runs on a pass that ended offline or errored; `close()`
calls it before closing. Nothing crosses the facade as a message: the
call is engine → storage. `documents_decoded` replaces
`decodes_while_open` (see F8).

The pass interval, read from the code: `INTERVAL_MILLIS = 5_000` in
`core/crates/keepclone-core/src/application/sync.rs:24`. So the window
is **one sync pass, or a thousand pages, whichever comes first**.

### The four design points

```yaml
(a) the probe as a test:
    a_value_overwritten_is_in_neither_file_once_the_log_is_checkpointed
    and a_pass_empties_the_write_ahead_log (the pass level)
    red with the checkpoint skipped:
      "assertion `left == right` failed: the pass left the log where it
       was;  left: 168952  right: 0"
(b) a checkpoint that cannot complete:
    a_log_something_is_still_reading_is_busy_rather_than_an_error —
    Busy, not an error, and Emptied once the reader lets go. The pass
    ignores both on purpose, and says why in pass.rs. On wasm under
    EXCLUSIVE it completes: the browser check reports emptied: true in
    both browsers.
    a_database_held_in_memory_takes_a_checkpoint_without_complaining
    covers the third case, since most tests run on :memory:.
(c) the delete-for-good paths: NOT given a checkpoint of their own.
    Each is followed by the pass that sends the delete, so the image is
    gone by the time the account knows; a second mechanism would buy one
    pass interval on a file only the device's owner can read. The window
    is written into storage.md and history.md instead, which is the
    cheaper half and makes the claim true rather than absolute.
(d) what it costs, per pass, never per keystroke:
      host file:  20 keystrokes / 198 KB log — 22.1 ms
                 200 keystrokes / 939 KB log — 22.1 ms
                1000 keystrokes / 4.1 MB log —  7.4 ms
      OPFS:      chromium 6.5 and 32.2 ms, firefox 7.9 and 11.2 ms
    It does not grow with the log — the fsync is the cost — and the
    larger log was faster because the automatic checkpoint had already
    run under it. The 32 ms is a first checkpoint on a cold file.
```

**One thing the measurement says that the fix does not remove**: the
checkpoint is on the same thread as the editor, so a keystroke arriving
during one waits for it. That is a frame or two once every five seconds
against the 14 ms every keystroke paid before. The 200-keystroke bridge
run showed a slowest of 1 426 µs, so nothing of that size landed in it.
Written into storage.md, and the second read connection
(`attachments.md`) is what would take it off the editor's path.

### F3 — the full-byte compare, and the weaker key that passed

`KeptDocuments` now has unit tests inside `engine.rs`, which is where
two rows can differ in a way a note cannot be made to differ on demand.
Under the reviewer's mutation (`kept.stored.len() == stored.len()`):

```text
test engine::tests::a_row_of_the_same_length_with_other_bytes_is_not_the_row_kept … FAILED
  panicked at crates/keepclone-sync/src/engine.rs:1041: assertion failed: taken.is_none()
```

The behavioural case is
`a_character_another_device_replaced_survives_the_next_keystroke` — a
remote edit that deletes a character and inserts another. It does not
kill the length mutation (two Loro snapshots of different content are
not the same length), and it does kill the invalidation outright:

```text
the replacement is gone: milk and and eggs
```

— note the second symptom, the duplicated " and": a stale copy written
back loses what arrived and repeats what did not.

**It only means that with a keystroke before the pull**, which the first
version of the test did not have: `create_note` writes before `open`, so
the slot is empty until the first keystroke on an open note. Corrected,
and the same reading applies to every "survives" test here.

### F4 — the seal that cuts

`a_seal_that_cuts_survives_the_next_write`: a purge makes the record owe
a cut, the next checkpoint writes the cut's own bytes into the row
(`seal.rs`), and the write after it must land on the cut. Red under the
invalidation mutation:

```text
the cut was undone: the purged name is back in the row
```

### F8 — the names that oversold

```yaml
a_note_nobody_opened_is_decoded_on_every_write:
  kept, and made able to fail. The counter now counts every document an
  edit had to rebuild rather than only an open record's misses, so the
  test asserts 3 decodes for 3 writes; it goes red the moment an
  unopened record starts being cached. That is why the accessor is
  `documents_decoded` now.
a_seal_survives_the_next_keystroke ->
  a_note_typed_into_across_two_seals_reaches_the_server_whole
a_compaction_survives_the_next_keystroke ->
  a_note_typed_into_after_a_compaction_keeps_the_shortened_history
```

### F5, F9, F7 and the nit

The last three Rust temp helpers (`keepclone-storage/src/lib.rs`
`a_file`, `keepclone-core/tests/live_session.rs` `location`) and the
Dart one (`crypto_vectors_test.dart` `_temporaryLocation`, plus the
`deleteSync` at the end of its storage test, both through one `_remove`)
take `-wal` and `-shm` with them. `attachments.md` now says the write-
ahead log is in force and that only the second connection is missing;
"pair of files now" lost its "now".

### ADR-0040 is named, not edited

`doc/adr/00-RULES.md` says a record with a preference claim is the
maintainer's, and ADR-0040 has two (r9, r10, both `owner: user`). So the
ADR-0016 revision names ADR-0040 r13 in prose and proposes no edit to
it; `50-result.md` carries the text for the maintainer.

**The forward edge already exists, in the other direction.** ADR-0040
refines ADR-0016. Adding `refines: [ADR-0040#r13]` to ADR-0016 made
`cairn adr check` report four cycles, so it was removed and the prose
carries the relationship:

```text
doc/adr/0016-…: cycle: ADR-0016 -> ADR-0040 -> ADR-0016
doc/adr/0016-…: cycle: ADR-0016 -> ADR-0040 -> ADR-0024 -> ADR-0023 -> ADR-0016
doc/adr/0016-…: cycle: ADR-0016 -> ADR-0040 -> ADR-0027 -> ADR-0016
doc/adr/0016-…: cycle: ADR-0016 -> ADR-0040 -> ADR-0030 -> ADR-0016
```

### The gate, after the fixes

```yaml
cargo fmt --check:                                      clean
cargo clippy --all-targets -- -D warnings:              clean
cargo clippy --target wasm32-unknown-unknown -p keepclone-wasm:  clean
cargo ndk -t x86_64 clippy -p keepclone-flutter:        clean
cargo test:                                             803 passed, 0 failed
cargo build -p keepclone-flutter:                       built
mobile/packages/keepclone_core && fvm flutter test:     19 passed
mobile && fvm flutter test:                             21 passed
tool/measure, release, shared stack:                    3 passed
check.mjs chromium / firefox:                           exit 0, passed: true
cairn adr check:                                        no findings
```

One keystroke over the bridge: **median 982 µs**, mean 992, slowest
1 426 — the checkpoint is per pass and did not move it.

### The branch, after the review

Folded into the one commit on `be400e5`: pre-fix tip `4c19b34`, the
commit now `be482b7`. Its body gained the paragraph about the
checkpoint, because the promise's wording changed. Nothing pushed;
nothing committed in the store.
