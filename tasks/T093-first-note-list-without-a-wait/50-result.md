# T093 — Result

Branch `fix/T093-first-note-list-without-a-wait`, cut from main's hash
4fcbb59f (T092's tip) and rebased onto 2c8dc2aa after review round 1,
tip **12d4cd62936cf9507a9e99c91c0d658ead2e37ab**. Committed under the
lead's permission; the lead took over the status commands and `roady
task review` (not run here), and which pages to read first.

## Commit

Four commits on the branch; the first carries the footer.

```text
5c82914a fix(notes): open the app without a long wait when the note index
         is rebuilt                                  (footer: Closes T093)
7edcfa2a test(core): time the first Start over an emptied index and the
         list after
8c98f470 doc(core): say when the note index is empty over held notes, and
         how it fills
12d4cd62 doc(core): say the decode counter is shared by the fill's workers
         (review round 1: engine.rs's comment, the cost table's note)
```

## Summary

Over an emptied note index the first walk of the notes decoded every
note on one core before it answered; in the app that walk is `Start`'s
trash sweep, 1.65-1.73 s at 10,000 notes on the host, with every other
command waiting. Now a walk that meets 32 misses or more reads their
rows on the owner, 256 at a time, decodes them into notes and their
entries' JSON on one worker thread per core (`std::thread::scope`), and
writes the entries on the owner, in the walk's transaction, in id order,
through the savepoint that exists. The workers hold bytes and return
notes; they never see a connection, so ADR-0038's one writer holds. A
fill stops at the miss one at a time stops at, with its error. The
browser build compiles none of it and fills one at a time (one
`cfg` predicate, the sync crate's).

Where to look: `note_index.rs` — `fill_misses`, `one_by_one`, `Filled`,
`mod on_workers`, and the walks `notes`, `held_among`, `naming` now read
first and fill after (`Read`, `answered`, `named`).

## Acceptance Criteria

1. **The arm prints the first `Start` over an emptied index and the
   `OpenView` after it, at 1,000 and 10,000; at 10,000 together under
   1 s** — `what_a_view_costs_at_scale`, release, host, 12 cores:

   ```yaml
   N = 10,000          Start          OpenView after   together   load
   base 4fcbb59f       1684.6/1647.4  55.1/49.4        1740/1697  1.4
   tip, run 1          385.2/403.1    55.6/55.8        441/459    2.3-2.6
   tip, run 2          417.9/425.4    51.8/49.1        470/474    3.0-6.0
   (nothing owed / one picture owed; Start decodes 10000, OpenView 0)
   N = 1,000: base 154.8/168.3 + 5.0/6.0; tip 28.8-34.0 + 4.4-5.1
   the old first OpenView (cold) row, 10,000: base 1556-1585, tip 351-401
   ```
   Outputs (scratchpad): `T093-base-scale-probe-2.txt` (base, with the
   uncommitted probe), `T093-after-scale-1.txt`,
   `T093-after-record-and-scale.txt`. On the base, a run at load 5-13
   gave 1728/2538 ms (`T093-base-record-and-scale.txt`): load, not code.

2. **Many entries at once write the same entries, answer the same notes
   in the same order, count each decode once** —
   `a_walk_over_many_misses_answers_and_writes_what_decodes_give`
   (`notes` and `held_among` over 40 notes, an open one, an indexed one,
   one whose entry does not parse: the answer and both tables equal what
   each row's decode gives, 38 decodes) and
   `many_misses_on_workers_and_one_at_a_time_answer_and_write_the_same`
   (the worker fill with 0, 1, 3 and 45 workers against one at a time:
   notes, tables, decode count equal). Mutations: the workers' shares
   joined in reverse order fails both and three more; no entry written
   on the worker path fails both, the undecodable-row test, and the
   application test below (120 decodes against 40).

3. **A row that does not decode still fails the walk; a refused fill
   fails no read, on the many-entry path** —
   `a_row_that_does_not_decode_fails_many_misses_as_one_at_a_time`
   (same error, same 20 notes before it, same tables, the walk's own
   error the same; mutation: skip an undecodable row, fails),
   `a_refused_fill_over_many_misses_answers_every_note` (read-only file:
   every note listed and named, no entry; mutation: write without the
   savepoint, fails), `a_full_file_answers_many_misses_and_holds_no_entry`
   (`walked`'s second attempt answers all 40, no entry; mutation: the
   workers serialise entries when the walk does not fill, fails),
   `the_open_note_is_never_indexed_over_many_misses` (mutation: the open
   check dropped, fails with two older tests).

4. **The browser build fills one at a time; the wasm build and the
   browser check pass** — the seam is `#[cfg(not(all(target_family =
   "wasm", target_os = "unknown")))]` on `mod on_workers` and on its one
   call. The equality test above runs one at a time (the browser's fill)
   against the workers. Wasm clippy clean (`T093-wasm-clippy.txt`);
   wasm-pack build and the browser check below.

5. **Gate clean; `storage.md` says how the fill runs and when the index
   is empty over held notes; `application-api.md` carries the figures**
   — below; both pages updated.

After `Start` over an emptied index, `OpenView` decodes no row and
draws the full index's cards: `application_index.rs`
`a_start_over_an_emptied_index_leaves_the_list_nothing_to_decode` (40
notes, so the worker path; Start decodes 40, the list 0).

## Changes

- `core/crates/keepclone-sync/src/note_index.rs`: the walks read first
  and fill after; `fill_misses` chooses one at a time or the workers;
  `on_workers` (native only): cut-over 32, batches of 256, one statement
  reading the `document` column, scoped workers that decode and
  serialise; `entry_of`; `write_entry` takes the JSON. Six tests.
- `core/crates/keepclone-core/tests/application_index.rs`: one test.
- `core/crates/keepclone-core/tests/keystroke_over_a_session.rs`:
  `cold_start` and two rows in `scale_arm`'s output.
- `core/doc/architecture/storage.md`: the trap says when the index is
  empty over held notes (not a sign-in) and how the fill runs on workers
  with only the owner on the file, and the browser's one-at-a-time.
- `core/crates/keepclone-sync/src/engine.rs`: the comment on
  `NoteRowDecodes` says the fill's worker threads count there at once.
- `core/doc/architecture/application-api.md`: the cost table with the
  two rows and the tip's figures, and a note saying which rows are one
  sample per run; the paragraph on the first walk.
- `doc/toolbox.md`: the keystroke row names the two rows.

## Tests

```yaml
gate on the rebased tip 12d4cd62 (outputs T093-r1-*.txt):
cd core && cargo fmt --check:                       clean
cd core && cargo clippy --all-targets -D warnings:  clean
cd core && cargo test --no-fail-fast:               1610 passed, 0 failed,
                                                    57 ignored (main 2c8dc2aa:
                                                    1603, 57; +7 new)
wasm-pack build bindings/wasm --release --target web: built
cargo clippy --target wasm32-unknown-unknown -p keepclone-wasm -D warnings:
                                                    clean
node core/bindings/wasm/check/check.mjs --browser chromium:
                                                    passed: true, migratedTo 11
keystroke_over_a_session release row:               above, and the record
  pass below, taken at 2c5ee42b; the fill has not changed since
cairn arch check:                                   no findings
cairn adr check:                                    no findings
the model gate's three awk lines:                   each printed nothing
mutations:                                          T093-mutation-1..6-*.txt
```

`what_a_command_waits_behind_a_record_pass` (a figure, not a
criterion), first sync at 10,000, two views / none:

```yaml
base (load 6-9):  whole 7865 / 8523 ms, longest step 156 / 144
tip  (load 3-6):  whole 6323 / 6819 ms, longest step 147 / 140
outputs: T093-base-record-2.txt, T093-after-record-and-scale.txt
```

Outputs are in the session scratchpad,
`/tmp/claude-1000/{keepclone}-agent1/48355f8a-3b6e-4d49-935b-c5a81e780aca/scratchpad/`.
No phone run (V6: optional).

## Documentation

Updated as listed. Left alone: ADR-0038 (the workers open no connection
and write nothing; the first threads a core crate starts are named here
for the maintainer), `application.md`'s "holds no thread" (the scoped
threads end inside the walk).

## Follow-up

- Noticed: the browser build's cold `Start` at 10,000 pays the one-core
  cost (1.5 s on the host, more in a browser); the web shell is v2.2
  (F099), which is where that would be weighed.
