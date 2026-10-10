# Plan — T085

Prepared under a lead, without the maintainer, at main `3835d23d`.

## Open to veto

| # | Default taken | Why | The alternative |
| --- | --- | --- | --- |
| V1 | Measure first; a fixed rule (V2) picks between accepting the term and stopping for the maintainer. No storage change is built in this task without his word. | The only fix that removes both terms changes what the device stores (H1). Nobody knows yet whether the phone feels the term. | Build the journal straight away and measure after. |
| V2 | **Overridden by the lead on 2026-10-10, open to veto:** the rule reads the project's written bar for a keystroke's answer, **50 ms** (`storage.md`, "What a keystroke waits for"), not 2 ms. The term is accepted when the worst figure at 20,000 held (V8) is far under it: 4.5 ms on the host, 4.7 ms on the emulator. | The 2 ms line assumed the write sits in a frame. It does not: the editor draws the character without waiting for the core, so what comes late is the save, and `storage.md` already records 13 ms of that as not felt. RFC017 (H1) was withdrawn on this ground. | Keep 2 ms and send H1 to the maintainer. |
| V3 | Histories held: 0, 1,600 and 20,000 changes, each with 1,600 session keystrokes on top. | 1,600 is B109's session. 20,000 is U017's long-lived note, about 220 keystrokes a day over the ninety-day horizon. The trimmed path grows across sessions until the next trim, so one session cannot show the real case. | B109's arms alone, 0 to 1,600 in one session. |
| V4 | An arm64 phone over `adb`, through the toolbox's phone row. An emulator figure does not count. Since V2's override (2026-10-10) the phone run is a confirmation of the accepted term, not a gate: the task does not wait for it. | The emulator measures the host's CPU (`doc/toolbox.md`). | Accept an emulator figure if no phone is attached. Without a phone the task stops at checklist step 4. |
| V5 | The accepted reason goes in `core/doc/architecture/storage.md`, as a new heading after "What a keystroke waits for", with a `trap:` block. | The acceptance criteria name that page. It already holds what a keystroke waits for. | `sync.md`, beside the kept-copy trap. |
| V6 | The measurement lands whichever way the rule goes. It goes in `keystroke_over_a_session.rs`, next to B109's Loro split, and the toolbox row's text is updated. | The figure has to be re-taken when Loro, the row's form or the kept copy changes. The phone row already runs any test in that file. | A one-off probe that is not committed. |
| V7 | B109's Loro split arm may change to take the kept copy in its editing form (`for_editing`), as `merge_edit` now does. | Its figures describe a kept copy that `merge_edit` no longer holds. Nothing has shipped, so comparing against B109's old figures is not needed. | Keep B109's arm unchanged and add the new arms beside it. |
| V8 | Added by the lead after review round 1. At 20,000 held the arm arranges three histories: words of 1, 8 and 40 characters typed and deleted again (0 and 1,600 held keep the 8). V2's rule reads the worst of the three. Each figure is the median of the three largest of a row's five 50-keystroke windows. | Which pattern a person types is not the product's choice: on the host the same 20,000 changes cost 1.5 to 4.5 ms by word length, so a limit that holds for one pattern is not a limit. One noisy window should not decide the rule. | One pattern only, or the largest single window. |

## Held for the maintainer

Nothing is held before execution starts. One question opens **only if
the rule (V2) says stop**. The executor then blocks the task and the
lead brings this to the maintainer:

**H1. If the phone feels it: change what the device stores?**

What the user sees: on a second phone (every note there came from the
server) or in a long-kept note, every typed character takes longer to
save the longer the note has been edited. This continues until the
note's history is trimmed at ninety days. Example: a shopping list
edited daily for two months.

Options:

| | Shape | For | Against |
| --- | --- | --- | --- |
| (a) | **A journal.** Each keystroke appends its delta to a per-record table (migration 0011) in its own transaction. The row is folded and rewritten at the pass, at close and by every other writer of the row. `store::record` folds before it answers. | A keystroke costs one small export and one insert, whatever the history. ADR-0016 holds, because every keystroke is still committed. | It changes what a device stores. Every `RecordRow` reader goes through the fold. It shares files with B136 (`engine.rs`) and B147 (`store.rs`, `seal.rs`, `pass.rs`). It needs its own preparation (B109's first plan estimated 2-3 days). It is a second stored form, which is U017's question too. |
| (b) | **Accept it anyway**, and write down the figure. | No storage change. | The user feels it on the cases the rule flagged. |
| (c) | **Write the row less often.** | Cheapest. | It breaks ADR-0016 ("no edit stays only in memory"). Keep keeps what was typed when the app is killed. Rejected. |

Recommendation: (a), decided together with U017, because both
questions ask what a note row is on the device. The task goes back to
preparation for the journal plan.

ADR wording (a) would need, for the maintainer's word. ADR-0040,
revision 2026-09-26, says: "what a device stores is the document's
snapshot of what applied". Proposed: "what a device stores is what
applied: the document's snapshot, and beside it the edits typed since
that snapshot was written". The rest of the revision, the waiting
delta beside its record, stands. ADR-0016 needs no change.

## Analysis

What one keystroke writes today:

```text
SD  one keystroke into a note a shell holds open

shell -> facade Edit -> Account::edit_note -> engine merge_edit
  store::record(db, id)            read the row (flat, B109)
  kept.take(id, row)               the kept copy, if the row is the one
                                   it was decoded from
  edited.export_delta(kept.version)  flat
  kept.import(delta)                 flat
  kept.to_local()                  export_local -> ExportMode::Snapshot
                                   <- this task's term
  store::save_record               write the row (flat, B109)
  kept.keep(id, row, kept)
```

- `engine.rs:1210-1263` `merge_edit`; `:1258` is the export.
- `records.rs:55` `RecordDocument::to_local` ->
  `loro/document.rs:781-784` `export_local` (a commit, then
  `export_snapshot`, `:122-124`).
- The kept copy is in its editing form (`engine.rs` `Kept::held_as`
  -> `for_editing`, `document.rs:175`). A compacted note's editing
  form imports its root state first, so it is shallow too.

What Loro 1.16.0 does on `ExportMode::Snapshot` (read, not measured):

- **Full document**: `fast_snapshot.rs:299-` encodes the change store
  (`change_store.rs:211` `encode_all`). `flush_and_compact` (`:905`)
  re-encodes only the blocks that are not yet flushed. A block holds up
  to 4 KiB (`MAX_BLOCK_SIZE`, `:42`). Then `loro-kv-store`
  `mem_store.rs:235` `export_all` rebuilds the table over all blocks,
  and the state store is encoded. The measurement shows whether this
  levels off after one block or keeps growing.
- **Trimmed document** (a shallow root store): `fast_snapshot.rs:291-297`
  goes to `export_shallow_snapshot_inner` every time.
  `shallow_snapshot.rs:339` -> `change_store.rs:217` `export_from`
  re-inserts and re-encodes **every change since the root**. It reuses
  the root's state bytes (`:379-382`). So the cost grows with every
  change since the last trim, across sessions. The trim cuts at the
  ninety-day horizon, not closer (`compact.rs`, `seal.rs`
  `horizon_seconds`).
- **A received note is trimmed.** `export_checkpoint`
  (`document.rs:756-761`) is a shallow snapshot. `apply.rs` `import`
  (`:487-540`) imports it into a blank document and stores
  `to_local()` of that. So every note a device first got from the
  server takes the trimmed path.

B109's figures are in `10-description.md`: 0.11 and 0.14 µs per
keystroke on the host, over one session, with the kept copy decoded as
a reader decodes it.

## Implementation Strategy

1. **Measure** (V3, V4, V6, V7). Add arms to the Loro split in
   `keystroke_over_a_session.rs` that time `export_local` of the kept
   copy per keystroke. Per start (fresh, shallow) and per history held
   (0, 1,600, 20,000), take a window at the session's start and after
   1,600 session keystrokes. Run in release on the host, then on an
   arm64 phone.
2. **Apply the rule** (V2) to the phone's figures.
3. **Accept**: write the storage page's heading with both machines'
   figures, the two Loro paths, the rule and what would reopen it.
   **Stop**: log the figures, block the task, signal the lead with H1.
   Either way the measurement and the toolbox row land.

Rejected on the way:

- **Writing less often** (H1 (c)): ADR-0016.
- **Avoiding the trimmed path for the kept copy.** A trimmed note
  cannot be held untrimmed: its history behind the root is gone. The
  editing form takes the root state as a shallow import (B118).
- **Storing the root state and the updates since it as two parts.**
  `ExportMode::updates` goes through the same `export_from` and
  re-encodes every change since the root. Nothing is saved.
- **Composing Loro's snapshot bytes ourselves** from the root's
  cached bytes. That is a format nobody here owns, which is a patched
  Loro by another name (T087's preparation rejected the same for
  reading headers).
- **A Loro upgrade or patch**: out of scope (`10-description.md`).

## Measurement claims

The executor picks the mechanism. Each claim must hold for the figures
to answer the question:

- **M1.** The timed copy is in the form `merge_edit` holds: opened from
  a stored row with `for_editing`, then one import per keystroke. It is
  not a reader's decode.
- **M2.** The history held is reached the way typing reaches it. Each
  earlier keystroke went into a kept copy as its own import, with
  stamps as the harness stamps them (several keystrokes a second). It
  is not one bulk import, because Loro merges changes differently then
  (`document.md`, "Loro merges a peer's changes within an interval
  under the first timestamp").
- **M3.** The shallow arm's row is shallow at every history size, and
  the fresh arm's is not (`is_shallow`).
- **M4.** The figures separate the history held from the session's
  length: the same session window at different histories held.
- **M5.** A note a second device first receives from the server is
  stored shallow. Shown once, for example with `stored_is_shallow` on
  the second device of `TwoDevices`. If this fails, the doc does not
  say it, and the log says what was found.

## Files to Modify

```yaml
core/crates/keepclone-core/tests/keystroke_over_a_session.rs:
  the arms of V3 in the Loro split (ignored, printed), and M5
doc/toolbox.md:
  the keystroke row's description names the new arms; the phone row's
  example may name this test
core/doc/architecture/storage.md:
  accept branch only - a heading stating the claim, a trap block
  binding engine.rs and keepclone-document's loro/document.rs, and the
  figures from both machines
```

No other file. On the stop branch, `storage.md` is not touched.

## Task Checklist

1. Check the assumptions below against the tree. A broken one is a
   line in `40-log.md`.
2. Write the arms (M1-M4) and M5. Keep the file's two always-run
   guards and the reopen guard as they are.
3. Run the measurement in release on the host (toolbox row) and put
   the table in `40-log.md`.
4. Build for arm64 and run the arms on a phone (toolbox phone row).
   Put the table in `40-log.md` with the phone's model. Without a
   phone, stop here and say so to the lead.
5. Apply V2 and write the result in one line in `40-log.md`.
6. Accept branch: write the storage page's heading. Stop branch: block
   the task with the reason in `40-log.md`, and report H1 with the
   figures to the lead.
7. Update the toolbox row.
8. Run the product checks.

## Boundaries

- **No production code changes.** `engine.rs` (`merge_edit`, `Kept`,
  `KeptDocuments`), `records.rs`, `store.rs`, `seal.rs`, `apply.rs`,
  `compact.rs`, `loro/document.rs` and `migrations.rs` are read, not
  edited. A fix is H1's, after the maintainer's word.
- **No ADR is edited.** ADR-0040 and ADR-0016 stay as they are. H1
  carries the proposed wording.
- **Loro stays at 1.16.0**, unpatched.
- **The file's guards are not edited**:
  `the_count_a_keystroke_runs_costs_the_same_late_in_a_session`,
  `a_tick_costs_the_same_late_in_a_session` and
  `a_reopened_note_types_as_fast_as_one_never_closed` keep their
  thresholds and arms.
- **Every new arm is `#[ignore]`d** with the file's reason string, so
  `cargo test` gains no time.
- **`storage.md`'s existing sections are not rewritten.** The new
  heading is added after "What a keystroke waits for". The existing
  figures there are about a commit, and stay.
- **T053, U017 and T087 are not edited.** A finding for them goes into
  the result's Follow-up.
- No `mobile/`, `backend/`, binding, message or migration change.

## Definition of done

The product checks the paths imply (`doc/toolbox.md`):

```sh
cd core && cargo fmt --check
cd core && cargo clippy --all-targets -- -D warnings
cd core && cargo test
cd core && cargo test --release -p keepclone-core \
    --test keystroke_over_a_session -- --ignored --nocapture \
    --test-threads=1
cd core && cargo ndk -t arm64-v8a test --release -p keepclone-core \
    --test keystroke_over_a_session --no-run     # then the adb lines
cairn context core/crates/keepclone-sync/src/engine.rs
```

The T115 grep gate (`doc/toolbox.md`, the three `awk` lines) reads
`keepclone-sync/src` only, which this task does not touch. Run it
anyway; it must keep printing nothing.

Assumptions about the tree at `3835d23d`, checked before the first
edit:

- `merge_edit` writes `document.to_local()` on every keystroke that
  applies something (`engine.rs:1258`). The kept copy it writes from
  is in the editing form once the merge applied (`Kept::held_as`).
- `RecordDocument::to_local` of a note is `LoroDocument::export_local`,
  which is `ExportMode::Snapshot` (`records.rs:55`,
  `loro/document.rs:781-784`, `:122-124`).
- `core/Cargo.lock` pins `loro` 1.16.0.
- `keystroke_over_a_session.rs` has `loro_note`, `loro_arm`,
  `Start::{Fresh, Shallow}`, `is_shallow`, `stored_is_shallow`,
  `START_SECONDS`, `MARKS` and `STROKES`, and
  `where_the_store_spends_a_keystroke_over_a_session` runs
  `loro_arm` for both starts.
- No page but `doc/toolbox.md` names that test or its printed table.

## Shared with work in flight

The planned path edits only the measurement file, `doc/toolbox.md` and
`storage.md`. Rebase onto whichever of these lands first:

```yaml
B183 (in progress): no shared code file. Its plan names doc/toolbox.md
  only as a check; if its diff edits the file, the rows differ.
B147 (in progress): none on this path. H1's journal would share
  keepclone-sync store.rs, seal.rs and pass.rs.
B136 (ready): none on this path. Its plan cites the guards of
  keystroke_over_a_session.rs, which this task leaves alone. H1's
  journal would share engine.rs merge_edit.
B137 (ready): none.
T115 (landed): its gate must keep printing nothing.
```

No message or binding change. No migration on this path; H1 (a) would
take 0011.

## Risks

- **The 20,000 arm is slow to arrange**, mostly on the phone: one
  export per earlier keystroke. If an arm takes minutes, the log says
  how long. M2 may not be weakened to save time.
- **The fresh path levels off and the trimmed one does not.** Then the
  rule is decided by the shallow arm alone, and the doc says the two
  paths differ.
- **A noisy host.** The toolbox row says to read a cell with a ±30%
  band. The rule uses the phone, so the host's noise does not decide.
- **The figure sits near 2 ms.** If the phone's cell is within ±30% of
  the threshold, take the stop branch and report the figure. The
  maintainer decides a close call.
- **M5 fails**: a received note is not stored shallow. Then the
  trimmed path is only the compacted note's, and the doc says so.
