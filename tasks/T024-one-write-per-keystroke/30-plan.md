# Plan — T024

# Decision for the maintainer

**Decided 2026-09-21: A and B together, as one task; neither C nor D.**
What was decided is how much of what somebody typed a crash may take:
nothing to a kill of the app, the last seconds of typing to the machine
losing power. The options and their measured prices stay below as the
argument, and every row of *Open to veto* stands as written. One
measurement was added with the decision — what a typed character adds to
the stored note — because the write's frequency and the CRDT's size are
separate costs and only the first was measured.

## What a person typing a note lives through today

You open a note and type. Every character you press is written all the
way down to the file on the device before the editor answers — not
queued, not buffered: the app asks the operating system to put it on the
disk and waits for the disk to say it is there. That is why nothing you
type is ever lost: pull the battery mid-word and the word is there when
the phone comes back.

It is also why typing is slow. On the machine this was measured on, one
character costs **14 milliseconds** — and a screen refreshes every 17.
Nearly the whole of that is the wait for the disk, not the note: a
40-byte write costs the same 9.5 ms as the whole note does. On the web,
where the same code writes into the browser's private file store, the
same wait was measured at 10–30 ms per character (U010). That is the
frame-dropping F099 is blocked on.

**What has been believed so far is wrong in an important way.** The
0.33 ms native figure in this task's abstract, and in U008 and U010, was
taken against a database held in memory. Re-measured here, a database in
memory costs 0.40 ms and the same code on a real file costs 14.3 ms. So
the phone is not "4.7 % of a frame"; it is most of a frame, and the phone
has the same problem as the browser. The browser is not "thirty to ninety
times worse in wasm" — it is the same per-character disk wait, on a
slower file system.

## Where a keystroke goes, and where it becomes durable

```text
SD  one character, today

  key press
     │
     ▼
  the open note in memory ──────────────────── 25 µs   (200 B note)
  (the undo stack, the caret)                  256 µs  (100 KB note)
     │
     ▼
  the note is decoded from the file again ──── 152 µs … 961 µs
  the character is merged into that copy       3 µs
  the whole note is encoded again ──────────── 23 µs … 186 µs
     │
     ▼
  one row written, one transaction committed ─ 9 500 µs   ← the wait
     │                                                     for the disk
     ▼
  durable: survives the app being killed, the phone dying,
           the battery being pulled
     │
     ▼
  (later, unchanged by any option here)
  a sync pass seals it and sends it to the server
```

The two costs that matter are on different axes:

* the **disk wait** is flat — it does not care whether the note is 200
  bytes or 100 KB, and it does not care whether the write is 40 bytes or
  2 KB. It is one per character.
* the **decode-and-re-encode** grows with the note: 152 µs on a short
  note, 961 µs on a long one. That is the "cost grows with the length of
  the note" this task was filed about.

## The options

Each one says what a crash may take, what a character then costs, what it
costs to build, and what it does to the seal F108 put on every pass and
to F099's worker.

### A — ask the disk for a weaker promise (two pragmas)

SQLite is run today on its most cautious settings, which nothing in this
repository chose: they are the compiled-in defaults (`journal_mode =
delete`, `synchronous = FULL`; see *Library defaults* below). Switching
to a write-ahead log and the normal sync level is the pairing SQLite
documents for exactly this case.

```yaml
a kill may lose:
  the app crashing, being killed, the tab closing: nothing.
    the characters are already out of the app and in the operating
    system's hands
  the machine losing power or the OS panicking: the last few seconds of
    typing, as far back as the last checkpoint
cost per character:  16 µs for the write, measured, down from 9 516 µs
                     (the decode/encode above it stays)
cost to build:       small. two lines in Storage::open, read back and
                     refused if the file would not take them, a test,
                     a heading in storage.md
the seal (F108):     unchanged. every character is still in the record
                     row before any pass looks at it
F099's worker:       the browser needs a third line (locking_mode =
                     EXCLUSIVE) because its file system has no shared
                     memory. Unverified in a browser — see Risks
```

### B — stop decoding the note from the file on every character

The engine re-reads and re-decodes the stored note on every keystroke, in
order to merge one character into it. For a note an editor holds open,
that decoded copy could simply be kept.

```yaml
a kill may lose:     nothing, on any option. the character is still
                     written down before the editor answers
cost per character:  saves 152 µs on a short note and 961 µs on a long
                     one. this is the part that grows with the note
cost to build:       medium. the kept copy has to be dropped by every
                     other writer of that row — a pull, a fork, a seal, a
                     compaction, a rebuild, a fetch, an account record —
                     and getting that wrong loses somebody else's edit
the seal (F108):     it must stay out of the sealer's way. "A seal never
                     touches the live session" (application-api.md) is
                     the rule; a kept copy must not become a second live
                     document the sealer can reach
F099's worker:       same benefit, same risk
```

### C — write the character as a delta, rebuild the note later

Append each keystroke's delta to a side table and rewrite the whole
snapshot only when the note is sealed or closed.

```yaml
a kill may lose:     nothing
cost per character:  3 µs of encoding — but the row still has to be
                     committed, and a 40-byte commit costs the same
                     9 516 µs as a 2 KB one. C buys nothing on its own;
                     with A it is ~20 µs against A+B's ~40–200 µs
cost to build:       high. a new table, a replay on every read, a
                     compaction rule, and a half-written tail to define
the seal (F108):     the sealer reads `record.document`; it would have
                     to replay the tail first
F099's worker:       no separate benefit
```

### D — hold the characters in memory and write them in batches

A debounce or a write-behind buffer: the editor answers at once and the
file is written every N milliseconds.

```yaml
a kill may lose:     everything inside the window. at a typical 6–8
                     characters a second, a 200 ms window is 1–2
                     characters and a 1 s window is 6–8. the app being
                     killed in the background is exactly the case where
                     no flush ever runs
cost per character:  25 µs (short note) to 256 µs (long note) — the
                     in-memory operation alone
cost to build:       small-to-medium, plus a flush on close, on
                     backgrounding and before every seal, plus the kill
                     path that by definition cannot be made to fire
the seal (F108):     a pass seals from the stored row, so a buffered
                     character would not go out. the seal would have to
                     flush first
contradicts:         ADR-0016, 2026-08-07 — "no edit stays only in
                     memory", and "a process killed outright loses the
                     delivery attempt, never the edit". Taking D means
                     revising that ADR on purpose
```

## Recommendation

**Take A and B together, as one task. Do not take C or D.**

A is the whole of the problem F099 is blocked on and almost all of the
problem on the phone, it costs two lines, and it loses nothing to any
failure the app itself can suffer — only to the machine losing power,
where the window is seconds of typing and where Keep's own behaviour is
no better (see below). B is what makes a character on a long note cost
what a character on a short note costs, which is this task's stated Goal
and its first acceptance criterion; A alone does not deliver it.

C is a large change for a saving A already provides. D buys the least and
costs the one durability promise this project has written down.

## Where Google Keep actually stands

Grounded where it can be: Keep's editor has no "save" button and no
per-keystroke confirmation; it shows an "All changes saved in Drive"
notice, and it will let you type offline and reconcile later. Its
observable contract is *eventually saved*, not *this character is on the
disk before the cursor moves*.

**What could not be verified here:** whether Keep writes each keystroke
to its local database synchronously, and how many characters a force-stop
while typing actually costs. That is internal behaviour, this machine has
no Keep to force-stop, and nothing in this repository records it. Treat
"Keep loses the last word on a force-stop" as unverified. What can be
said without it: nothing in Keep's user-visible contract promises
per-character durability, so option A's weaker promise is not weaker than
the product this app is measured against.

---

# Open to veto

Defaults taken while writing this plan. Each is a line the maintainer can
strike.

| # | Default taken | Strike it if |
| --- | --- | --- |
| 1 | T024 changes `keepclone-storage` (the pragmas) **and** `keepclone-sync` (the kept copy) | the pragmas should be their own task, in which case T024 keeps only B and its Goal cannot be met on a real file system |
| 2 | `synchronous = NORMAL`, not `OFF` | measured identical (16.4 vs 16.3 µs); `NORMAL` is the pairing SQLite documents for WAL, `OFF` is not |
| 3 | WAL on both targets; `locking_mode = EXCLUSIVE` only on wasm | you would rather keep the browser on the rollback journal until the browser number is in hand |
| 4 | **No new message in `application/messages.rs`** — nothing crosses F110's bridge | — this one should not need striking; see *F110* below |
| 5 | No delta table (C), no debounce (D) | you want D and are prepared to revise ADR-0016 |
| 6 | The browser number is taken as *one committed write on OPFS*, through the existing `metaSet`, not as a full keystroke | you want the whole keystroke measured in a browser, which needs the editor surface the wasm binding does not have at this commit — a spike's worth of work, and F099's |
| 7 | T024 fixes `check.mjs`'s stale `SCHEMA_VERSION = 2` (it should be 5) so T024's own browser gate can run | you would rather file that as its own task and accept that T024 cannot gate on the browser check |
| 8 | The durability change is recorded as a **revision to ADR-0016**, not a new ADR | you want a new ADR, or you consider it below the ADR line |
| 9 | The measurement lands as an `#[ignore]`d test with a `doc/toolbox.md` row, as the attachments re-seal measurement already does | you want it thrown away instead |

---

# Analysis

## What the code does today

`Account::edit_note` (`core/crates/keepclone-core/src/account/notes.rs`)
runs the operation on the open `Session` and then hands the **whole live
document** to `SyncEngine::write_note`. The facade's editor
(`core/crates/keepclone-core/src/application/editor.rs`) is a thin
router over it and holds no state of its own.

`SyncEngine::write_note` → `write_records` → `write_all`
(`core/crates/keepclone-sync/src/engine.rs`) opens one
`Storage::transaction` and, inside it:

1. `cadence_millis` — one `SELECT` of the settings row;
2. `merge_edit` (`engine.rs`, `pub(crate) fn merge_edit`) — one `SELECT`
   of the record row, then
   `RecordDocument::from_local(peer, type, &record.document)`, which
   **decodes the entire stored note from its bytes**,
   `edited.export_delta(&document.version())` from the live session,
   `document.import(&edit)`, and `document.to_local()`, which **encodes
   the entire note again**;
3. `store::save_record` (`core/crates/keepclone-sync/src/store.rs`) — one
   16-column upsert carrying the whole re-encoded snapshot.

So per keystroke: **three statements, one transaction, one full decode,
one full encode, and the whole snapshot written**.

`merge_edit` merges rather than replaces on purpose — rows a pass
imported while the caller held its copy must survive — and that is why
the stored document is read at all.

## Library defaults, read from the pinned sources

Nothing in this repository sets a journal or synchronous mode. What is in
force is therefore the compiled-in default of each build:

| Fact | Source, at the pinned version |
| --- | --- |
| `secure_delete = ON` (the only pragma the repo sets) | `core/crates/keepclone-storage/src/lib.rs:49` |
| native SQLite is the bundled amalgamation | `core/crates/keepclone-storage/Cargo.toml`, `rusqlite = { features = ["bundled"] }`; `Cargo.lock` pins `libsqlite3-sys 0.38.2` |
| the bundled build sets **no** `SQLITE_DEFAULT_SYNCHRONOUS` | `libsqlite3-sys-0.38.2/build.rs:150-171` — the flag list has `SQLITE_DEFAULT_FOREIGN_KEYS=1` and no synchronous or journal-mode flag |
| so `synchronous` is **FULL** | `libsqlite3-sys-0.38.2/sqlite3/sqlite3.c:18467-18469` — `#ifndef SQLITE_DEFAULT_SYNCHRONOUS / # define SQLITE_DEFAULT_SYNCHRONOUS 2`, and `2` is FULL per the table at `:18457-18461` |
| journal mode is **delete**, page size 4096 | confirmed by reading `PRAGMA journal_mode` / `page_size` back off a database `Storage::open` created: `journal_mode=delete synchronous=2 page_size=4096` |
| the browser's SQLite sets no synchronous flag either, and uses an 8192-byte page | `sqlite-wasm-rs-0.5.5/build.rs:2-29` — `SQLITE_DEFAULT_PAGE_SIZE=8192`, `SQLITE_THREADSAFE=0`, no synchronous or journal flag, no `SQLITE_OMIT_WAL` |
| the OPFS pool VFS implements **no** `xShm*` methods | `sqlite-wasm-vfs-0.2.0/src/sahpool.rs` — no `xShm` symbol anywhere in the file; `xDeviceCharacteristics` at `:658-661` returns `SQLITE_IOCAP_UNDELETABLE_WHEN_OPEN` only |
| …but it does accept WAL files | `sqlite-wasm-vfs-0.2.0/src/sahpool.rs:70` — the open-flag mask includes `SQLITE_OPEN_WAL` |
| …and it forces an imported WAL database back to rollback mode | `sqlite-wasm-vfs-0.2.0/src/sahpool.rs:519-526`, and the doc comment at `:871-873` |
| WAL **without** shared memory is supported when the pager is in exclusive-locking mode | `libsqlite3-sys-0.38.2/sqlite3/sqlite3.c:67191-67199` — "If the pager is already in exclusive-mode, the WAL module will use heap-memory for the wal-index instead of the VFS shared-memory implementation" |

That last row is why option A's browser half is `locking_mode =
EXCLUSIVE` and why it is plausible at all. The core opens exactly one
connection per worker (ADR-0038 r5), so exclusive locking costs nothing
it was using.

## The measurement

```yaml
taken at:    3e81883, in a detached worktree, nothing committed
build:       cd core && cargo test --release -p keepclone-sync \
               --test t024_bench -- --ignored --nocapture --test-threads=1
             (release, the sync crate and its dependencies only; never
             the workspace)
toolchain:   rust 1.98.1, as core/rust-toolchain.toml pins
host:        Intel i7-9750H, 12 threads, 30 GB, Linux 5.15.0-187,
             ext4 on LVM; load average 1.6 at the time
method:      median of 200 (200 B), 120 (5 KB) or 60 (100 KB) operations
             after a 20-operation warm-up; one character inserted per
             operation, exactly as Account::edit_note runs it
caveat:      --test-threads=1 matters. run in parallel, the two tests
             stall each other and every number moves
caveat:      the note bodies are repeated words, so Loro's snapshot
             compresses far better than a real note's would. the blob
             sizes below are a floor; the timings are what carry the
             argument
caveat:      this host's disk is a laptop SSD. a phone's flash and a
             browser's OPFS will differ in absolute terms. what does not
             differ is the shape: the wait is per transaction
```

### One editor operation, end to end (median, µs)

| note | body | commits | stored blob | in-memory op | **write, as shipped** | write, WAL only | write, tmpfs | write, :memory: |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 200 B | 420 B | 200 | 651 B | 25 | **14 323** | 6 204 | 476 | 397 |
| 5 KB | 5 140 B | 5 000 | 841 B | 39 | **14 637** | 6 463 | 544 | 487 |
| 100 KB | 100 080 B | 2 500 | 1 690 B | 256 | **19 180** | 6 997 | 2 131 | 2 003 |

Bytes written per operation: the whole snapshot — 651 B for the short
note, 1 690 B for the long one. Statements per operation: **three**, in
one transaction.

The `:memory:` column is what U008 and U010 reported as "native": 0.397 ms
here against their 0.329–0.348 ms. The `as shipped` column is what a
device actually pays.

### Where that time goes (the Loro half, no storage, median µs)

| note | decode from bytes | export the delta | import + re-encode | total |
| --- | --- | --- | --- | --- |
| 200 B | 152 | 2.4 | 30 | 185 |
| 5 KB | 171 | 2.6 | 40 | 211 |
| 100 KB | 961 | 2.8 | 207 | 1 170 |

The decode is the term that grows with the note, and it is the term
option B removes.

### The wait is per transaction, not per byte

A 40-byte insert, committed on its own, on the same file system:

| pragmas | µs |
| --- | --- |
| `journal_mode=DELETE`, `synchronous=FULL` — **as shipped** | **9 516** |
| `DELETE` + `NORMAL` | 6 627 |
| `WAL` + `FULL` | 3 392 |
| `WAL` + `NORMAL` | **16.4** |
| `WAL` + `OFF` | 16.3 |

This is the load-bearing number. Making the write smaller — option C —
changes nothing while the pragmas stay. Making it less frequent — option
D — is the only other way to move it, and it moves it by dropping
characters on the floor.

Two supporting readings from the same run:

* a `write_note` that merges nothing (no row written) costs 256 µs on the
  same file against 14 569 µs for one that does. The cost is the commit.
* `read_note` on the same file costs 468 µs. Reading is not the problem.

### What is known about the browser, without building a harness

Not re-measured here, as instructed. What the existing record says:

* U010's `50-result.md`, "The numbers": one keystroke, release, in a
  worker on OPFS — chromium 9.8–25.1 ms, firefox 16.0–42.6 ms, and
  "closing every view barely moves the number".
* The browser runs the same `merge_edit` and the same
  `Storage::transaction`, on a SQLite built with the same FULL default
  and an 8192-byte page (`sqlite-wasm-rs-0.5.5/build.rs:9`), over a VFS
  whose writes go through `FileSystemSyncAccessHandle`.
* `core/doc/architecture/bindings.md` and `storage.md` record the VFS and
  the worker rule; neither records a journal or synchronous mode, because
  neither was ever chosen.

Read against the table above, U010's 10–30 ms is the same shape as this
host's 9.5–14 ms: one durable commit per character, on a slower store.
**That is an inference, not a measurement** — U010 never decomposed the
browser number — and it is the single most valuable thing for the
executor to confirm first.

It can be confirmed at this commit without any new surface: the wasm
binding already exposes `Storage.metaSet`
(`core/bindings/wasm/src/lib.rs:180-184`), which is one committed
transaction per call, and `check/worker.js` already opens the database
and writes a counter row. A timed loop of `metaSet` in that worker,
before and after the pragmas, is the browser reading this task needs.

---

# Implementation Strategy

Two changes, in this order, so that each is separately provable.

## 1. Choose the pragmas, and refuse a file that will not take them

In `Storage::open` (`core/crates/keepclone-storage/src/lib.rs`), beside
the `secure_delete` line that is already there and stays:

* `PRAGMA journal_mode = WAL` — and **read the answer back**. This
  pragma does not error when it cannot switch; it returns the mode that
  is actually in force. A returned mode other than `wal` is a failure to
  handle, not a value to ignore.
* `PRAGMA synchronous = NORMAL`.
* On the wasm target only, `PRAGMA locking_mode = EXCLUSIVE` **before**
  the journal-mode line, because the pool VFS has no shared memory
  (sources cited above) and SQLite only takes WAL without it in exclusive
  mode.

`secure_delete` is not touched: it is ADR-0040's cut, and it was measured
here to cost nothing on this path.

## 2. Keep the open note's decoded document

For a record the engine holds open (`SyncEngine::open` /
`close`, already present at `engine.rs:385-400`), keep the decoded
`RecordDocument` so `merge_edit` need not rebuild it from bytes on every
operation.

The whole difficulty is invalidation, and it is where this change can
lose data. Every other path that writes a record row must drop it:
`apply.rs` (a pull), `fork.rs`, `seal.rs`, `compact.rs`, `rebuild.rs`,
`fetch.rs`, `account_records.rs`. The safe shape is the one the plan
prefers: the kept copy carries the version it was last written at, and
any write that finds the stored row at a different version throws the
copy away and decodes again — so a missed invalidation costs a decode,
never an edit.

## Shapes rejected on the way

* **A debounce, a second schedule, or "seal only deltas while open".**
  `application-api.md`, "Every pass seals the note an editor holds open",
  forbids all three in as many words. The plan does not reopen that.
* **A delta table (option C).** Priced above: it buys nothing the pragmas
  do not, and costs a replay path and a corrupt-tail definition.
* **Handing the kept copy to the sealer.** `Sealer::seal_as` builds its
  own document from the stored record precisely so that no live document
  is in the seal's way (`application-api.md`, "A seal never touches the
  live session"). The kept copy is the engine's cache of the *stored*
  bytes, not a second live session, and the sealer keeps reading the row.
* **Making `Storage` a port so a test can count statements.** Larger than
  this task, and the claims below can be pinned without it.

---

# Files to Modify

| File | Why |
| --- | --- |
| `core/crates/keepclone-storage/src/lib.rs` | the three pragmas in `open`, the read-back of the journal mode, and the error when it is not taken |
| `core/crates/keepclone-storage/src/web.rs` | if the exclusive-locking line is target-gated here rather than in `lib.rs` |
| `core/crates/keepclone-storage/tests/` | the pragma is in force after `open`; a file that cannot take WAL is refused, not accepted quietly |
| `core/crates/keepclone-sync/src/engine.rs` | the kept decoded document for open records, and `merge_edit` using it |
| `core/crates/keepclone-sync/src/apply.rs`, `fork.rs`, `seal.rs`, `compact.rs`, `rebuild.rs`, `fetch.rs`, `account_records.rs` | each writes a record row and must drop the kept copy |
| `core/crates/keepclone-sync/tests/editor_write_cost.rs` *(new)* | the `#[ignore]`d measurement, in the shape `tests/attachments.rs:714-746` already uses |
| `core/crates/keepclone-sync/tests/notes.rs` (or a sibling) | the claims below, in the ordinary suite |
| `core/bindings/wasm/check/worker.js` | a timed `metaSet` loop, so the browser number can be taken |
| `core/bindings/wasm/check/check.mjs` | report the timing; and `SCHEMA_VERSION = 2` → `5` (veto row 7) |
| `core/doc/architecture/storage.md` | a heading stating what the journal and synchronous modes are and what a kill may lose — the page already has the `secure_delete` heading to sit beside |
| `core/doc/architecture/application-api.md` | only if the wording "stored at once" stops being true. Under A+B it stays true |
| `doc/toolbox.md` | one row for the measurement command |
| `doc/adr/0016-snapshot-cadence-and-retention.md` | a revision recording the new durability window (veto row 8) |

**`core/crates/keepclone-core/src/application/messages.rs` is not in this
list, and must not enter it.** T024 needs **no** new message: `Edit` and
`Edited` already carry everything, and every change here is below the
facade. Every new message crosses F110's bridge files serially, so a
message added here costs that task. If execution finds it cannot avoid
one, that is a reason to stop and come back, not to add it.

---

# Task Checklist

Ordered. Each line is a claim to establish, not a recipe.

1. Establish the baseline: run the done-gate commands at the starting
   commit and write down which already fail and why (`check.mjs` does —
   see Risks).
2. Land the throwaway measurement as
   `tests/editor_write_cost.rs`, `#[ignore]`d, and record the
   before-numbers it prints. The bench used to write this plan is in
   *Appendix — the bench* below and can be pasted in.
3. Take the pragmas (A). Prove: a database `Storage::open` returns is in
   WAL mode with `synchronous = NORMAL`; a file that will not take WAL is
   refused with an error naming the mode it got, not accepted silently.
4. Re-run the measurement. Prove: one editor operation on a file-backed
   database is inside a 16.7 ms frame on this host, and the commit is no
   longer the dominant term.
5. Take the browser number: the wasm build, then the browser check with a
   timed `metaSet` loop, on both browsers. Prove: a committed write on
   OPFS costs what the pragmas predict, in both. **If it does not — if
   the pool VFS will not carry WAL even in exclusive mode — stop and
   report; that is the fork this plan cannot pre-decide.**
6. Keep the decoded document for open records (B). Prove: a keystroke
   decodes the stored note zero times while the note is open.
7. Prove the invalidation: an edit arriving from a pass, a fork reset, a
   seal, a compaction and a fetch each leave the next keystroke writing
   on top of what actually landed — not on top of a stale copy.
8. Prove the Goal: a keystroke on a 100 KB note costs about what a
   keystroke on a 200 B note costs.
9. Prove nothing else moved: undo, redo, the typing step, anchors and
   fork detection behave as they did.
10. Write the numbers into `core/doc/architecture/storage.md` and the
    measurement's row into `doc/toolbox.md`; revise ADR-0016 if veto row
    8 stands.

---

# Boundaries

Named because this preparation session is the only place they are
recorded.

* **Do not add a debounce, a second timer, an idle flush, or a "seal only
  deltas while open" rule.** `core/doc/architecture/application-api.md`,
  "Every pass seals the note an editor holds open", forbids each by name.
  The decision above may overturn this — but only the maintainer, in
  writing, and then the page changes in the same pass.
* **Do not touch `Sealer::seal_as` or how a seal builds its own document
  from the stored record** (`core/crates/keepclone-sync/src/seal.rs`).
  The separation from the live session is what keeps an undo stack whole
  across a pass (`document.md`, "An undo stack may not outlive the
  history it stands on").
* **Do not change `merge_edit`'s merge-not-replace semantics.** It exists
  so rows a pass imported while the caller held its copy survive; a
  "replace, it is faster" is a lost edit.
* **Do not remove or weaken `PRAGMA secure_delete = ON`.** It is
  ADR-0040's cut (`storage.md`, "A freed page is given back zeroed"), and
  it was measured here to cost nothing on this path.
* **Do not change the cadence or anything ADR-0016 settles about when a
  snapshot is queued.** This task changes how a character reaches the
  file, not when the file reaches the server.
* **Do not add a message, a field or a variant to
  `core/crates/keepclone-core/src/application/messages.rs`**, and do not
  change `NoteOperation` or `Edit`. F110's bridge is serial.
* **Do not touch `frontend/`.** It is a read-only reference.
* **Do not restart, rebuild or wipe the shared compose stack or the
  emulator.** Nothing in this task needs a server.
* **Do not add a migration.** No schema changes here; `LATEST_VERSION`
  stays 5, which is also why veto row 7's one-line fix is a correction
  and not a moving target.

---

# Definition of done

Every line was run at `3e81883` in this worktree, so what it does today
is known.

```sh
cd core && cargo fmt --check                          # clean today
cd core && cargo clippy --all-targets -- -D warnings  # clean today
cd core && cargo test                                 # all green today
```

```sh
# the measurement this task adds; prints, does not assert
cd core && cargo test --release -p keepclone-sync \
    --test editor_write_cost -- --ignored --nocapture --test-threads=1
```

```sh
# what a typed character adds to the stored note; prints, does not assert
cd core && cargo test --release -p keepclone-sync \
    --test editor_write_cost -- --ignored --nocapture --test-threads=1
#   reports the snapshot's growth in bytes per character over 200
#   characters on text that does not compress, twice: typed in sequence
#   at one caret, and scattered across the note. Loro run-length-encodes
#   a peer's adjacent inserts and merges its changes inside one second
#   (loro/document.rs, change_merge_interval 0), so the first should be
#   near one byte a character. More than about two is a finding for a
#   task of its own, not something this one fixes
```

```sh
# the browser half
cd core && wasm-pack build bindings/wasm --release --target web
node core/bindings/wasm/check/check.mjs --browser chromium
node core/bindings/wasm/check/check.mjs --browser firefox
```

> **`check.mjs` exits 1 at this commit**, on both browsers, for a reason
> that has nothing to do with T024: `check.mjs:28` pins
> `SCHEMA_VERSION = 2` while `keepclone-storage`'s `LATEST_VERSION` is 5,
> so `migratedToLatest` is false and `passed: false`. Everything else in
> its verdict passes (`pageIsolated`, `workerIsolated`, `onOpfsVfs`,
> `rowSurvivedWorkerReload`, `everyVectorFilePassed`). Veto row 7 decides
> whether T024 moves that constant. If it does not, strike these two
> lines from the gate and take the browser number by reading the printed
> YAML instead of the exit code.

```sh
# the pragmas are chosen in code, and said out loud in the docs
grep -n "journal_mode\|synchronous" core/crates/keepclone-storage/src/lib.rs
grep -n "locking_mode" core/crates/keepclone-storage/src/web.rs \
    core/crates/keepclone-storage/src/lib.rs
grep -n "journal_mode" core/doc/architecture/storage.md
grep -n "editor_write_cost" doc/toolbox.md
```

```sh
# nothing crossed F110's bridge
git diff 3e81883 -- core/crates/keepclone-core/src/application/messages.rs
#   must print nothing
```

**What `cargo test` has to carry** (claims, not recipes — the mechanism
is the executor's):

* a keystroke on an open note decodes the stored document zero times;
* a keystroke on a 100 KB note costs about what one on a 200 B note costs
  — the ratio, not an absolute bound, because an absolute bound on a
  shared machine is a flaky test;
* an edit that arrived from a pass, a fork reset, a seal, a compaction
  and a fetch each survive the next keystroke;
* a database that will not take the journal mode asked for is an error,
  named, not a database quietly running on the old one;
* a second `Storage::open` on the same file, under exclusive locking,
  fails loudly rather than appearing to work.

---

# Risks

Design points — a permanent failure with a test — are in the checklist
and the claims above, not here. What is left is genuinely uncertain.

* **WAL may not work over the OPFS pool VFS.** The sources say it should
  in exclusive-locking mode (`sqlite3.c:67191-67199`, and the pool's open
  mask accepts `SQLITE_OPEN_WAL` at `sahpool.rs:70`), but no one has run
  it. Checklist step 5 is where this is found out, and it is deliberately
  before step 6 so the cost is a stopped task rather than a wasted one.
  What would show it: `PRAGMA journal_mode = WAL` answering `delete` in
  the worker, or the pool running out of file handles for the `-wal`
  file. If it fails, the browser falls back to the rollback journal and
  F099 is still blocked — at which point option C or D returns to the
  table for the browser only, and this plan's decision has to be retaken.
* **The kept decoded document (B) is where an edit can be lost.** Seven
  files write record rows. The mitigation is structural — key the copy by
  the stored row's version so a missed invalidation costs a decode rather
  than an edit — and it is the reason step 7 is its own step.
* **`synchronous = NORMAL` is a real, if small, loss of durability**, and
  it is the thing the maintainer is being asked to decide. It is not a
  risk to be managed after the fact.
* **The absolute numbers are this host's.** A phone's flash and a
  browser's OPFS will differ. The shape — one wait per transaction,
  independent of size — will not.
* **Load moves the numbers by a factor of two.** The measurement must run
  with `--test-threads=1`; run in parallel it reports the in-memory
  operation as six times its real cost, which is how this preparation
  nearly mis-attributed the whole finding.

---

# Appendix — the bench

The throwaway measurement this plan is built on. It was run at `3e81883`
as `core/crates/keepclone-sync/tests/t024_bench.rs` and **not committed**;
it is reproduced here so the executor can re-take the before-numbers
without rebuilding it, and so step 2 has something to start from. It
leans on `crates/keepclone-sync/tests/support/mod.rs` (`Device`,
`FakeServer`, `ManualClock`, `temporary_location`).

```rust
mod support;

use std::cell::Cell;
use std::time::{Duration, Instant};

use keepclone_crypto::keyring::Keyring;
use keepclone_document::{LoroDocument, Session, SyncSurface};
use keepclone_storage::rusqlite::{Connection, params};
use keepclone_storage::{Storage, StorageError};
use support::{Device, FakeServer, ManualClock};

const TYPING_STEP: u64 = 100;

struct Ticking(Cell<u64>);

impl keepclone_document::Clock for Ticking {
    fn now_milliseconds(&self) -> u64 {
        let now = self.0.get();
        self.0.set(now + TYPING_STEP / 4);
        now
    }
}

/// Words, so the body is not one run of the same character.
fn body_of(bytes: usize) -> String {
    let words = [
        "note", "shopping", "milk", "tomorrow", "call", "the", "plumber",
        "about", "kitchen", "tap", "and", "order", "bread", "before", "six",
    ];
    let mut text = String::new();
    let mut index = 0usize;
    while text.len() < bytes {
        text.push_str(words[index % words.len()]);
        text.push(' ');
        index += 1;
    }
    text.truncate(bytes);
    text
}

/// A note whose body is `bytes` long, written `chunk` characters at a
/// time so the oplog behind it has a realistic number of commits.
fn a_note_of(
    peer: u64,
    bytes: usize,
    chunk: usize,
) -> (Session<LoroDocument>, usize) {
    let document = LoroDocument::new(peer, 1_700_000_000);
    let mut session = Session::new(document, Box::new(Ticking(Cell::new(0))));
    let body = body_of(bytes);
    let characters: Vec<char> = body.chars().collect();
    let mut at = 0usize;
    let mut commits = 0usize;
    for piece in characters.chunks(chunk) {
        let text: String = piece.iter().collect();
        session.insert_text(at, &text).unwrap();
        at += piece.len();
        commits += 1;
    }
    (session, commits)
}

#[derive(Clone, Copy, PartialEq)]
enum Disk {
    File,
    FileWal,
    Tmpfs,
    Memory,
}

fn median(mut samples: Vec<Duration>) -> Duration {
    samples.sort();
    samples[samples.len() / 2]
}

fn micros(value: Duration) -> f64 {
    value.as_secs_f64() * 1e6
}

struct Reading {
    label: &'static str,
    body_bytes: usize,
    commits: usize,
    blob_bytes: usize,
    operation: Duration,
    write_note: Duration,
    from_local: Duration,
    to_local: Duration,
    export_delta: Duration,
    merge: Duration,
}

fn measure(
    label: &'static str,
    body_bytes: usize,
    chunk: usize,
    strokes: usize,
    on_disk: Disk,
) -> Reading {
    let server = FakeServer::new();
    let clock = ManualClock::new();
    let ring = Keyring::generate().unwrap();
    let location = match on_disk {
        Disk::File => support::temporary_location(),
        Disk::FileWal => {
            let path = support::temporary_location();
            let connection = Connection::open(&path).unwrap();
            let _: String = connection
                .query_row("PRAGMA journal_mode = WAL", [], |row| row.get(0))
                .unwrap();
            drop(connection);
            path
        }
        Disk::Tmpfs => {
            support::temporary_location().replace("/tmp/", "/dev/shm/")
        }
        Disk::Memory => ":memory:".to_owned(),
    };
    let mut device = Device::at(&location, &server, &clock, &ring, "1.0.0");

    let peer = device.peer();
    let (mut session, commits) = a_note_of(peer, body_bytes, chunk);
    let note_id = keepclone_sync::new_random_id().unwrap();
    device.engine.write_note(&note_id, session.document()).unwrap();
    device.engine.open(&note_id);

    let at = session.plaintext().chars().count();

    for index in 0..20usize {
        session.stamp_commits_at(1_700_000_000 + index as i64);
        session.insert_text(at + index, "x").unwrap();
        device.engine.write_note(&note_id, session.document()).unwrap();
    }

    let mut operation = Vec::new();
    let mut write = Vec::new();
    for index in 0..strokes {
        let caret = at + 20 + index;
        session.stamp_commits_at(1_700_001_000 + index as i64);
        let started = Instant::now();
        session.insert_text(caret, "x").unwrap();
        operation.push(started.elapsed());
        let started = Instant::now();
        device.engine.write_note(&note_id, session.document()).unwrap();
        write.push(started.elapsed());
    }

    // The three halves of that write, priced on their own.
    let mut to_local = Vec::new();
    let mut from_local = Vec::new();
    let mut export_delta = Vec::new();
    let mut merge = Vec::new();
    let stored = session.document().export_local().unwrap();
    for _ in 0..strokes.min(40) {
        let started = Instant::now();
        let mut reopened = LoroDocument::from_local(peer, &stored).unwrap();
        from_local.push(started.elapsed());
        let started_delta = Instant::now();
        let delta =
            session.document().export_delta(&reopened.version()).unwrap();
        export_delta.push(started_delta.elapsed());
        reopened.import(&delta).unwrap();
        let started_to = Instant::now();
        let _ = reopened.export_local().unwrap();
        to_local.push(started_to.elapsed());
        merge.push(started.elapsed());
    }

    Reading {
        label,
        body_bytes: session.plaintext().len(),
        commits,
        blob_bytes: stored.len(),
        operation: median(operation),
        write_note: median(write),
        from_local: median(from_local),
        to_local: median(to_local),
        export_delta: median(export_delta),
        merge: median(merge),
    }
}

#[test]
#[ignore = "T024 measurement"]
fn what_one_editor_operation_costs() {
    print_pragmas();
    let readings = vec![
        measure("200B disk", 200, 1, 200, Disk::File),
        measure("5KB disk", 5_000, 1, 120, Disk::File),
        measure("100KB disk", 100_000, 40, 60, Disk::File),
        measure("200B wal", 200, 1, 200, Disk::FileWal),
        measure("5KB wal", 5_000, 1, 120, Disk::FileWal),
        measure("100KB wal", 100_000, 40, 60, Disk::FileWal),
        measure("200B tmpfs", 200, 1, 200, Disk::Tmpfs),
        measure("5KB tmpfs", 5_000, 1, 120, Disk::Tmpfs),
        measure("100KB tmpfs", 100_000, 40, 60, Disk::Tmpfs),
        measure("200B mem", 200, 1, 200, Disk::Memory),
        measure("5KB mem", 5_000, 1, 120, Disk::Memory),
        measure("100KB mem", 100_000, 40, 60, Disk::Memory),
    ];
    println!(
        "\n{:<12} {:>8} {:>8} {:>8} {:>9} {:>9} {:>8} {:>8} {:>8} {:>8}",
        "note", "body B", "commits", "blob B", "op us", "write us",
        "from us", "to us", "delta us", "merge us",
    );
    for r in &readings {
        println!(
            "{:<12} {:>8} {:>8} {:>8} {:>9.1} {:>9.1} {:>8.1} {:>8.1} \
             {:>8.1} {:>8.1}",
            r.label,
            r.body_bytes,
            r.commits,
            r.blob_bytes,
            micros(r.operation),
            micros(r.write_note),
            micros(r.from_local),
            micros(r.to_local),
            micros(r.export_delta),
            micros(r.merge),
        );
    }
}

/// Is the cost per byte or per transaction? A 40-byte insert, committed
/// on its own, under each journal/synchronous pair.
#[test]
#[ignore = "T024 measurement"]
fn what_a_tiny_committed_write_costs() {
    for (label, journal, sync) in [
        ("as shipped: DELETE + FULL", "DELETE", "FULL"),
        ("DELETE + NORMAL", "DELETE", "NORMAL"),
        ("WAL + FULL", "WAL", "FULL"),
        ("WAL + NORMAL", "WAL", "NORMAL"),
        ("WAL + OFF", "WAL", "OFF"),
    ] {
        let location = support::temporary_location();
        let connection = Connection::open(&location).unwrap();
        connection
            .execute("CREATE TABLE deltas (n INTEGER, bytes BLOB)", [])
            .unwrap();
        let _: String = connection
            .query_row(&format!("PRAGMA journal_mode = {journal}"), [], |r| {
                r.get(0)
            })
            .unwrap();
        connection.pragma_update(None, "synchronous", sync).unwrap();
        let delta = vec![1u8; 40];
        let mut samples = Vec::new();
        for index in 0..200i64 {
            let started = Instant::now();
            connection
                .execute(
                    "INSERT INTO deltas (n, bytes) VALUES (?1, ?2)",
                    params![index, delta],
                )
                .unwrap();
            samples.push(started.elapsed());
        }
        println!(
            "  40-byte insert, {label:<26} {:.1} us",
            micros(median(samples))
        );
    }
}

/// A write that merges nothing against one that writes the row: the cost
/// is the commit, not the work above it.
#[test]
#[ignore = "T024 measurement"]
fn where_the_file_backed_write_note_time_goes() {
    for place in ["disk", "tmpfs"] {
        let server = FakeServer::new();
        let clock = ManualClock::new();
        let ring = Keyring::generate().unwrap();
        let location = if place == "disk" {
            support::temporary_location()
        } else {
            support::temporary_location().replace("/tmp/", "/dev/shm/")
        };
        let mut device = Device::at(&location, &server, &clock, &ring, "1.0.0");
        let peer = device.peer();
        let (mut session, _) = a_note_of(peer, 5_000, 1);
        let note_id = keepclone_sync::new_random_id().unwrap();
        device.engine.write_note(&note_id, session.document()).unwrap();
        device.engine.open(&note_id);

        let mut idle = Vec::new();
        for _ in 0..100 {
            let started = Instant::now();
            device.engine.write_note(&note_id, session.document()).unwrap();
            idle.push(started.elapsed());
        }

        let at = session.plaintext().chars().count();
        let mut real = Vec::new();
        for index in 0..100usize {
            session.stamp_commits_at(1_700_002_000 + index as i64);
            session.insert_text(at + index, "x").unwrap();
            let started = Instant::now();
            device.engine.write_note(&note_id, session.document()).unwrap();
            real.push(started.elapsed());
        }

        let mut reads = Vec::new();
        for _ in 0..100 {
            let started = Instant::now();
            let _ = device.engine.read_note(&note_id).unwrap();
            reads.push(started.elapsed());
        }

        println!(
            "{place}: no-op write {:.1} us, real write {:.1} us, \
             read_note {:.1} us",
            micros(median(idle)),
            micros(median(real)),
            micros(median(reads)),
        );
    }
}

fn print_pragmas() {
    let location = support::temporary_location();
    let storage = Storage::open(&location).unwrap();
    drop(storage);
    let connection = Connection::open(&location).unwrap();
    let journal: String = connection
        .query_row("PRAGMA journal_mode", [], |row| row.get(0))
        .unwrap();
    let synchronous: i64 = connection
        .query_row("PRAGMA synchronous", [], |row| row.get(0))
        .unwrap();
    let page_size: i64 = connection
        .query_row("PRAGMA page_size", [], |row| row.get(0))
        .unwrap();
    println!(
        "pragmas as the core opens it: journal_mode={journal} \
         synchronous={synchronous} page_size={page_size}"
    );
    let _ = StorageError::VfsNotInstalled;
}
```
