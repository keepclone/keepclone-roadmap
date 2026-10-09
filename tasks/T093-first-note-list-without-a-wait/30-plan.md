# T093 — Plan

Prepared 2026-10-09 at main `743eb61b`, under a lead, without the
maintainer, against main plus what `T092`'s plan says it will add.
Every question was closed by a default; no cargo was run.

## Open to veto

| # | Default taken | Why | The alternative |
|---|---|---|---|
| V1 | **The fill decodes on every core.** A walk that meets many missing entries reads their rows, decodes them on worker threads into `Note`s, and writes the entries on the owner, in the walk's own transaction, as now. Nothing else about the index changes | Every list, count and walk keeps its answer at every moment, so no part-filled state exists. No message, no migration, no binding change. One function in one file. Every place a walk meets many misses gains: `Start` over an emptied index, a first sync's page steps (`T095`), a full disk | (a) **Pages**: fill a page per step between commands (a local step through the call path) and let views answer from what is filled, as a first sync does. The list fills in on screen after an update, where Keep shows the whole one; the count of pictures not on the device undercounts meanwhile; the transfer's free, a delete's addresses and `CreateNote`'s rank still need every note, so whichever runs first pays the rest; and it drops the draft's "same cards" criterion. (b) **Leave it**: write the one wait down in `storage.md` and cancel the task: about 0.9 s at 10,000 on the S23, once per index-emptying release |
| V2 | **The budget: the first `Start` and the `OpenView` after it, together under 1 s at 10,000 on the host** | The draft's own figure; at the base the fill alone is 1.5-1.6 s, so it fails there | 500 ms: closer to Keep's launch, but on this shared host (12 threads, load 12-15 when prepared) a parallel figure may not reach it however good the code is |
| V3 | **The arm times what the app sends**: `Start`, then `OpenView`, over an emptied index, as new rows. The existing "first OpenView (cold)" row stays as it is | In the app `Start` pays the fill (its trash sweep walks every note), not `OpenView`; the old row is what `T027` and `T094` compare against | Change the old row to come after a `Start`: one row fewer, but `T094`'s phone figures no longer compare |
| V4 | **`std::thread::scope`, no new dependency**; thread count from `available_parallelism` | One loop does not need a thread-pool crate; scoped threads borrow the rows and need no `'static` | `rayon`: less code in the loop, a dependency with its own pool (root `CLAUDE.md`: explain a new dependency first) |
| V5 | **A cut-over**: below some number of misses the fill runs one by one, as now; the number is the executor's | A keystroke's walk meets one miss or none, and starting threads for it costs more than the decode. It cannot change an answer | Always parallel: simpler, slower for small walks |
| V6 | **No phone needed to finish.** The S23 run is an optional Device check | The criterion is the host's. What the phone adds is how the speed-up holds on its mixed fast and slow cores | Require the S23 before review |
| V7 | **The draft's sign-in, enrolment and rejoin cases are dropped from the claim** (Description, "When the whole fill lands in one command") | Read at the line: those fill page by page inside a record pass; a first sync's longest step at 10,000 is `T095`'s | Keep them: there is nothing in this task's shape that serves them beyond V1's side effect |
| V8 | **Rebase onto `T092`, land after it**; `T092` joins `depends_on` | `T092`'s plan (V9) says so; it adds fill callers this task must cover | This task first: `T092` would rebase onto a changed `fill` |
| V10 | **On the browser build the fill runs one note at a time, as today.** One `cfg` seam in `note_index.rs`, on the predicate the sync crate already uses (`not(all(target_family = "wasm", target_os = "unknown"))`): worker threads on native, the walk unchanged on `wasm32-unknown-unknown` | A thread spawned there panics unless the build uses shared memory and a worker pool, which this project does not; the web shell (F099) is v2.2, and its first fill pays what it pays today. A compile-time seam means the threaded code never exists in the wasm build, rather than a spawn that fails at run time. These would be the first threads a core crate starts; the Flutter binding's actor is the only thread today | Drop threads and find the budget another way, the same on both targets: cheaper writes on the owner (below). **If step 2 shows the decode, the `Note` and the JSON under half of the fill, the thread design is moot**: what replaces it is making the owner's part cheaper (the rows read in the listing query rather than a `SELECT` per miss, cached statements, the addresses in one statement), which serves wasm too. That goes to the lead before any code |
| V9 | **Re-scored**: impact 4 to 3 (the trigger is an index-emptying release, not every sign-in), ease 4 to 6 (one function) | V7 and V1 | Keep the draft's scores |

Held for the maintainer: none. No ADR changes: the workers open no
connection and write nothing, so ADR-0038's one-writer rule holds;
these would be the first threads a core crate starts (the Flutter
binding's actor is the only one today), which the lead may want
the maintainer to see (V1).

## Analysis

What happens on the first launch after an emptied index, at main
`743eb61b`:

```yaml
Start (application.rs:495 start_and_announce):
  empty_due_trash -> Account::sweep_trash (account/notes.rs:860)
    -> checked.notes() (checked.rs:201) -> note_index::notes
    a writer's transaction: every note a miss, each filled
  restate (application/sync.rs:403) -> status_over
    -> attachments_not_on_device (engine.rs:919)
    -> note_index::walked(blobs::not_on_device) -> naming
    fills what the sweep did not (none, unless the sweep failed)
OpenView (application.rs:507) -> project -> Account::notes()
  -> note_index::walked(notes): every entry present, a parse each
```

The fill, `note_index.rs`:

```yaml
notes (:123):   LISTED query, then per row: open -> None; entry parses
                -> the note; else fill(db, walker, id)
naming (:159):  NAMING query and every indexed address, then per row:
                open -> open_naming; indexed -> the addresses; else
                fill
fill (:264):    store::record(db, id) (a SELECT per miss), then
                walker.rows.note(peer, bytes) (LoroDocument::from_local,
                counted by NoteRowDecodes, an AtomicU64, engine.rs:193),
                .note(), then write_entry_if_it_fits: a savepoint,
                serde_json, an INSERT, a DELETE and an INSERT per address
walked (:72):   one transaction; on a storage error, once more with
                fills = false
```

So a miss costs a row read, a decode, a `Note` built, a JSON string
and three or more statements, all on the owner, one note after
another. At 10,000 that is 150-160 µs a note on the host. How much of
it is the decode and the JSON (which can move to a worker) and how much
the reads and writes (which cannot) is not measured: step 2 measures
it.

**The core already branches on the target** with one predicate,
`all(target_family = "wasm", target_os = "unknown")`:
`keepclone-storage/src/lib.rs` picks a backend per target (`native.rs`,
`web.rs`); `keepclone-sync/src/lib.rs:75` and `http.rs:10` keep the
native HTTP adapter off the browser; `keepclone-core` keeps
`Application` and its modules native-only (`application.rs`). V10's
seam follows that pattern. The browser build compiles `keepclone-sync`
and so `note_index.rs`; `core/bindings/wasm` depends on
`keepclone-core` and `wasm-bindgen` only.

`Walker` (`note_index.rs:49`) carries `&KeptDocuments` and the open
set, which a worker does not need: only the peer id and the decode
counter cross to a worker, and a `Note` (plain data) comes back.

The scale arm (`keystroke_over_a_session.rs:908`) builds a `Shell` that
has sent no `Start` and copies rows under the index
(`copy_rows`, :864), which is the emptied-index state. Its first
`OpenView` is therefore the first walker; in the app it is `Start`.

What `T092`'s plan adds that this task must cover (assumptions,
re-checked after rebasing):

- a read of "these notes as the index answers them", which fills a
  miss: a fill caller that meets few misses;
- the count of pictures not on this device as a query over
  `note_index_addresses`, with "a miss filled first": after `T092` this
  is a fill caller that can meet every note;
- step 0011 and its triggers on `sync_records`; this task adds no step;
- a `SyncPass` row in `scale_arm`;
- `project` stays the full walk, and the fill, its savepoint and
  `walked`'s retry unchanged (`T092`'s Boundaries).

## Implementation Strategy

1. **Measure first** (Checklist step 2): the split of a miss, and
   `Start` then `OpenView` at the base.
2. **One batched fill in `note_index.rs`.** Every walk that fills
   (`notes`, `naming`, and whatever `T092` added) first collects its
   misses, then fills them through one function: below the cut-over
   (V5) one by one as now; above it the rows are read on the owner, in
   bounded batches, decoded and turned into `Note`s (and their JSON, if
   step 2 shows it worth moving) on scoped worker threads, and the
   entries written on the owner in id order through the savepoint
   path that exists. The walk then answers from the filled notes as
   before.
3. **The target seam** (V10): the threaded batch exists only on
   native, behind one `cfg`; on `wasm32-unknown-unknown` the batch
   fills one by one through the path that exists.
   **Errors as today.** A row that does not decode fails the walk with
   the error the one-by-one path gives for the first such row in id
   order; a worker that panics re-raises on the owner; a refused entry
   is let go per entry, and a refusal that ends the transaction fails
   the walk so `walked` reads again without filling. On native, where a
   worker thread cannot be started (`available_parallelism` or the
   spawn fails), the misses are filled one by one.
4. **The arm** (V3): rows for the first `Start` over an emptied index
   and the `OpenView` after it, at 1,000 and 10,000, beside the rows
   that are there.
5. **Docs**: `storage.md`'s trap says the fill decodes on worker
   threads while only the owner touches the file, and when the index is
   empty over held notes (V7's correction: not a sign-in);
   `application-api.md`'s cost table and its sentence "The first view
   after an empty index — a new file, a sign-in, cleared account data —"
   corrected the same way; `doc/toolbox.md`'s keystroke row names the
   new rows.

Rejected on the way: V1's (a) and (b); a second connection that fills
in the background (ADR-0038 rejects a second writer, and the browser
refuses a second handle); filling during the migration step itself (the
storage crate cannot decode a note: it does not depend on the document
crate); a cheaper decode (that is `U017`'s and `T084`'s).

## Files to Modify

```yaml
core/crates/keepclone-sync/src/note_index.rs:
  the batched fill; notes, naming and T092's callers use it; unit tests
  for the claims below (this module's tests module)
core/crates/keepclone-core/tests/keystroke_over_a_session.rs:
  scale_arm only: the Start and OpenView rows (V3)
core/crates/keepclone-core/tests/application_index.rs:
  only if a claim below is best shown through the application (the
  emptied index answering the same cards after Start)
core/doc/architecture/storage.md:
  the trap "A derived table is invalidated by the database, never by
  its writers": how the fill runs; when the index is empty over held
  notes
core/doc/architecture/application-api.md:
  "What a reprojection costs": the cost table's rows and the sentence
  on an empty index
doc/toolbox.md:
  the keystroke_over_a_session row's sentence on the scale arm
```

No other file. If the batched fill needs a change in `engine.rs`
(where `NoteRowDecodes` lives), log why first: `T087` is changing that
file now.

## Task Checklist

1. Rebase onto `T092` once it has landed, and onto whatever of `T087`,
   `T088` and `T085` has landed (shared files below). Check the
   assumptions below, and `T092`'s points in the Analysis.
2. **Measure before any code**, release, on the host, the load average
   and `nproc` written beside each figure; put it all in `40-log.md`:
   - the toolbox row's `what_a_view_costs_at_scale` at the base;
   - with a probe that is not committed: the first `Start` over an
     emptied index at 10,000 and the `OpenView` after it, with the
     note rows each decodes (the assumption that `Start` pays the fill);
   - with the same probe: per miss at 10,000, the row read, the decode,
     building the `Note`, the JSON and the entry's writes, each summed
     over the fill.
   **Stop rule**: if the decode, the `Note` and the JSON together are
   under half of the fill, a parallel decode cannot bring 10,000 under
   a second on this host, and the thread design is moot (V10 names what
   replaces it: a cheaper owner's part, on both targets). Report the
   split to the lead before writing code; do not switch to another
   shape on your own.
3. Write the tests for the claims below first; see each that can be red
   at the base go red.
4. The batched fill (Strategy 2-3).
5. The arm's rows (V3). The release run after, with the load average;
   then `what_a_command_waits_behind_a_record_pass` before and after,
   as a figure, not a criterion (a first sync's steps share the fill).
6. Docs (Files to Modify). The gate, the wasm build and the browser
   check.
7. Optional, for "## Device check" (V6): the toolbox's arm64 row on the
   S23, `what_a_view_costs_at_scale`, five runs as `T094` ran them; the
   first `Start` and `OpenView` at 1,000 and 10,000 per run beside
   `T094`'s 929 / 889 ms. The emulator does not measure a phone.

The claims the tests must prove (the executor picks the mutation):

- A walk that fills many entries writes, for every note, the entry and
  addresses a one-by-one fill writes, answers the same notes in the
  same id order, and counts each decoded row exactly once.
- The many-entry path is the one the tests drive: a claim proven only
  below the cut-over proves nothing about `Start` at 10,000.
- A row that does not decode fails the walk on the many-entry path,
  with the error the one-by-one path gives.
- A fill the file refuses fails no read on the many-entry path: the
  listing and the count answer whole, no entry is left half-written,
  and `walked`'s second attempt answers without filling.
- The open note is neither read from the index nor written into it on
  the many-entry path.
- Where no worker thread can start on native, the walk answers the
  same.
- The one-by-one fill the browser build compiles answers what the
  threaded one answers for the same misses (the native test of the
  first claim, run with the threads off, is the evidence; the browser
  check proves the build loads and migrates, not the fill).
- After `Start` over an emptied index, `OpenView` decodes no note row
  and answers the cards a full index gives.

## Boundaries

- No change to `messages.rs`, the bindings, `mobile/` or `frontend/`.
  No migration step.
- Workers never touch `Storage`, a `Connection` or a transaction: every
  read and write of the file stays on the owner (ADR-0038, "One writer,
  and what it serialises").
- The index's meaning is unchanged: the triggers, the entry's shape,
  the open note left out, the savepoint, `is_refused`'s list, `walked`'s
  second attempt.
- No part-filled answer: every walk answers from every note, as now.
- `engine.rs` only if the log says why (`T087`).
- `keystroke_over_a_session.rs`: `scale_arm` and its output only; the
  guards are `T088`'s and the Loro arms `T085`'s. The existing
  "first OpenView (cold)" row keeps its meaning.
- No new crate dependency (V4); no shared-memory wasm (no atomics
  target feature, no worker pool in the browser); nothing under
  `core/bindings/wasm` edited (V10).

## Definition of done

Product checks (`doc/toolbox.md`):

```yaml
- cd core && cargo fmt --check
- cd core && cargo clippy --all-targets -- -D warnings
- cd core && cargo test
- the keystroke_over_a_session release row (what_a_view_costs_at_scale,
  and what_a_command_waits_behind_a_record_pass)
- cd core && wasm-pack build bindings/wasm --release --target web
- node core/bindings/wasm/check/check.mjs --browser chromium
- cairn arch check
```

The wasm build and the browser check are here because `note_index.rs`
gains a branch on the target (V10): the build proves the threaded half
is not compiled for `wasm32-unknown-unknown`.

Assumptions about the tree (checked before the first edit):

- Every fill goes through `note_index::fill`, called from `notes` and
  `naming`, plus whatever `T092` added; `checked.rs:201` and the
  transfer reach it through those two.
- `Start` walks every note in `sweep_trash`'s writer transaction before
  its status walk, so it is the first walker in the app.
- `NoteRowDecodes` is an `AtomicU64` and so can be shared with workers.
- `Note` is plain data that can be sent between threads; whether
  `LoroDocument` can is irrelevant, as it is built and dropped inside a
  worker.
- No crate under `core/crates/` starts a thread today; the Flutter
  binding's actor (`bindings/flutter/src/actor.rs`) is the one thread
  the core runs on.

## Risks

- **The write side dominates** the fill on this host: then V1 cannot
  meet the budget. Step 2's stop rule shows it before code.
- **The host is shared.** At a load near its 12 threads a parallel
  figure says little. Measure when the load is low, write it beside the
  figure, and read it with the toolbox row's ±30% band.
- **Memory.** Reading every missing row before decoding holds 10,000
  rows at once; batches bound it. A note with a long history has a
  large row.
- **The UI thread competes** with the workers for a moment on a phone,
  during `Start` and a first sync's steps. The Device check shows
  whether it matters.
- **Shared files** with work in flight:
  `T092` (ready, lands first): `note_index.rs`, `scale_arm`,
  `application-api.md`'s cost table, `storage.md`, `doc/toolbox.md`;
  `T087` (in progress): `engine.rs` and the document crate, which this
  task leaves alone, but its change to how a change is read moves the
  per-note decode cost, so take before and after on one base;
  `T088` (in review): `keystroke_over_a_session.rs` (the guards),
  `doc/toolbox.md`, `application-api.md`, `application_index.rs`;
  `T085` (ready): `keystroke_over_a_session.rs` (the Loro arms),
  `doc/toolbox.md`, `storage.md`;
  `U017` (backlog): a storage decision that changes the decode this
  fill multiplies and may want a step number; this task takes none.
