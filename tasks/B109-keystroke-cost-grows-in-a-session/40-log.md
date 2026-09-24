# Log

## 2026-09-24 — measurement (lead's experiment, before execution)

Run by a subagent for the maintainer's decision, before the task was
ready. It is the plan's V1 test, written as the plan describes. It is
not in the repository. The executor's copy is the scratch file
`B109-keystroke_over_a_session.rs`, handed over by the lead. Three
ignored tests:

- `what_a_keystroke_costs_over_a_session`: arms A–G and A0 through
  `Application::dispatch`
- `what_the_account_alone_costs_over_a_session`: the same keystrokes
  on `Account`, with no application over it
- `where_the_store_spends_a_keystroke_over_a_session`: merge_edit's
  steps on Loro

```yaml
build:   6016cf2, release, cargo test --release -p keepclone-core
         --test keystroke_over_a_session -- --test-threads=1 --ignored
         --nocapture
host:    i7-9750H, 12 threads, x86_64 Linux, file-backed SQLite in /tmp
         SHARED AND LOADED: load average 4-22 during the runs. Run 3
         (load 4-9) is the quietest and gives the tables below. Runs 1,
         2 and 4 (load 10-22) agree on the shape but not on the
         constants. Read a single cell with a +-30% band.
setup:   account on a file, 20 other notes and one 200-line note
         (~9 KB body), sealed by 2 passes. The notes-list view is
         open, the note is open, and the caret is in the middle of
         line 100. Per keystroke: clock +150 ms, then Edit (a
         1-character InsertText), then Note read, then HoldCaret.
         1,650 keystrokes. Each cell is the median of 50 keystrokes
         starting at N.
shallow: D compacts the note after 91 days, so the stored row is a
         shallow snapshot. This was checked: a document with unrelated
         history refuses the row with BehindCut.
```

### The facade, per arm (Edit, µs; run 3)

| arm | N=0 | 400 | 800 | 1200 | 1600 | slope µs/ks | 1600/0 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| A0 fresh, the one note only (B087's setup) | 1429 | 1825 | 3115 | 3289 | 4149 | 1.73 | 2.90 |
| A fresh | 5974 | 6981 | 7658 | 8547 | 8861 | 1.84 | 1.48 |
| B pass every 400 | 5615 | 6402 | 7753 | 8532 | 10478 | 2.96 | 1.87 |
| C close+reopen every 400 | 6698 | 8329 | 8748 | 10447 | 12180 | 3.27 | 1.82 |
| D shallow start | 6438 | 6943 | 9232 | 11557 | 8798 | 2.33 | 1.37 |
| E insert/delete pairs | 5748 | 6121 | 6309 | 7129 | 7400 | 1.08 | 1.29 |
| F no HoldCaret | 6785 | 7834 | 9511 | 10410 | 10934 | 2.72 | 1.61 |
| G no view open | 3314 | 4232 | 5236 | 6239 | 6746 | 2.22 | 2.04 |

The other runs had the same shape. A0's slope was 2.22 (run 2) and
1.98 (run 4), with ratios 4.08 and 3.65, from 1.1–1.2 ms to 4.3–4.7 ms.
That reproduces B087. In every run, B and C kept growing through
their pass and their reopen. E was always the flattest arm: slope
0.16 in run 2, and 1.08–1.87 in the loaded runs. Run 1 was taken
under load 21. Its A arm fell over the session (ratio 0.79), so it is
not used.

Beside the Edit (run 3, arm A):

| per keystroke, µs | N=0 | 1600 | slope |
| --- | --- | --- | --- |
| Note read | 215 | 206 | 0.00 |
| HoldCaret | 3.2 | 3.7 | 0.00 |
| Command::Status (restate's work, asked apart) | 2286 | 5007 | **1.73** |

Arm B: a pass took 21–35 ms. The first Edit after a pass took
11–18 ms. The median Edit around it was 6–9 ms.
Arm C: a close+open took 1.0 → 4.3 ms, growing with the session.

### Below the facade (account arm: run 3; attachments row: run 4)

| µs, fresh start | N=0 | 400 | 800 | 1200 | 1600 | slope | 1600/0 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Account::edit_note (the session op + merge_edit) | 476 | 524 | 561 | 629 | 696 | 0.14 | 1.46 |
| Account::note | 142 | 138 | 132 | 135 | 139 | 0.00 | 0.98 |
| Account::status (the engine ledger) | 90 | 87 | 86 | 87 | 89 | 0.00 | 0.99 |
| Account::attachments_not_on_device | 2349 | 3107 | 3829 | 4633 | 4810 | **1.61** | 2.05 |

Shallow start: `edit_note` 558 → 909 µs (slope 0.20).
`attachments_not_on_device` 2683 → 6058 µs (slope 2.08).

### merge_edit's steps on Loro (run 3; decode row: run 4)

| µs | fresh N=0 | fresh 1600 | slope | shallow N=0 | shallow 1600 | slope |
| --- | --- | --- | --- | --- | --- | --- |
| session insert_text | 163 | 174 | 0.01 | 161 | 181 | 0.01 |
| export_delta since the kept copy | 17 | 16 | 0.00 | 15 | 16 | 0.00 |
| kept.import (the delta) | 32 | 37 | 0.00 | 34 | 37 | 0.00 |
| kept.export_local (the whole snapshot) | 58 | 230 | **0.11** | 39 | 268 | **0.14** |
| SQLite read + write of the row | 39 | 34 | 0.00 | 38 | 36 | 0.00 |
| `LoroDocument::from_local` of that row (a decode) | 240 | 3044 | **1.74** | 210 | 4966 | **2.71** |
| snapshot bytes | 2592 | 2766 | | 1393 | 2818 | |

The decode grows 13–24x while the bytes grow 7% (fresh start). It
costs per change held, not per byte.

### Reading

**Where the slope is.** A keystroke's growth, about 1.7–2.2 µs a
keystroke, is almost all one step: the open note's stored row decoded
once per keystroke. `restate` → `status_over` →
`Account::attachments_not_on_device` → `blobs::not_on_device` →
`addresses_notes_name` runs `LoroDocument::from_local` over **every
note row**. It does this on every writing command, to count the
pictures that are not on the device. The open note's row keeps every
change since its last compaction. Its decode grows from 0.24 to 3.0 ms
over 1,600 keystrokes (slope 1.7–2.7 µs/ks). The other rows stay the
same, so the growth comes from the open note alone. The figures
match at three levels:

| level | slope, µs/ks |
| --- | --- |
| `attachments_not_on_device` | 1.6–2.1 |
| `Command::Status` | 1.73 |
| the facade Edit | 1.7–2.2 |
| `Account::edit_note` | 0.1–0.25 |

**The candidates:**

| candidate | verdict | evidence |
| --- | --- | --- |
| H1 as the plan wrote it (merge_edit's import and export) | real but minor | The whole-snapshot export grows 4–7x, but only by 0.11–0.14 µs/ks, about 5–8% of the slope. It is steeper from a shallow start, as predicted. The kept copy's import is flat, so the diff-tracker rebuild does not happen on this path. |
| H1's mechanism (Loro walking the history an open note keeps) at a site the plan did not list | **the cause, strongly** | It survives the pass (B) and the reopen (C), as H1 predicts. It is present at N=0 of a shallow start and at N=0 of a fresh one. The step is restate's decode, not the store's. |
| H2 (the row's bytes) | no | SQLite read + write is flat. The row grows 174 B over the session. |
| H3 (the note's length) | not separated, possibly a minor part | E (length flat, ops growing) grew less than A in every run. Either length matters, or Loro holds an insert+delete pair more cheaply. The body grows only 18% over the session, and Note read is flat. So H3 cannot be most of it. |
| H4 (session state) | no | A close+reopen every 400 keystrokes (C) does not reset the cost. It grows as fast as A, and the reopen itself grows. |
| H4a (T043's anchors) | no | F (no HoldCaret) grows like A. HoldCaret is flat at 3–4 µs. |
| H5 (the -wal) | no | A pass every 400 keystrokes (B) does not saw back. |
| H6 (the pass) | a separate cost | A pass takes 21–35 ms, and the first keystroke after it takes 11–18 ms. That is felt lag, not the slope. |

**By the plan's rule, this is the stop at Checklist step 3.** The
cause is not in merge_edit, so the V2 journal would not remove it: a
per-keystroke decode of the row's full history remains whatever the
store writes. The fix points elsewhere. The restate on each keystroke
should not decode every note to count missing pictures. For example,
it could count from the blob table and a per-record address set kept
up to date on write, or count only when a record's attachments
change. That is a decision for the maintainer, and it touches T040's
ground.

**The constant is T040's, and it is large here.** With 20 other notes
a keystroke costs 5.6–6.7 ms at N=0. With the one note alone it costs
1.2–1.4 ms. Without the view open (G) it costs 3.3 ms. Every
keystroke decodes every note twice: once for reproject's non-open
cards and once for restate's attachment count. On a phone with
hundreds of notes this constant dwarfs the slope.

**The acceptance bar (1,600th ≤ 2 × the first):**

| arm | ratio, 1,600th/first |
| --- | --- |
| A0 | 2.9–4.1, fails |
| A, with 20 notes | 1.5, passes only because the constant hides the slope |
| G | 2.0–2.4 |

A guard built on arm A0 would catch the slope.

**Not built as the plan describes:** none. Every arm ran. Additions:

- A0, B087's one-note setup, because A's constant hides the slope
- the account-only level
- the Loro step split, which adds the `from_local` decode to the
  plan's list
- a p10 row beside every median, because of the load

H1's Loro split was taken on `Session<LoroDocument>` plus a stand-in
kept copy and a raw SQLite row, not inside `merge_edit`. `merge_edit`'s
private steps cannot be timed from a test.

## 2026-09-24 — execution

Branch `fix/B109-keystroke-cost-grows-in-a-session`, cut from main at
e511e93 (the plan says 75276d5; main had moved two commits, neither in
the status path). Host: i7-9750H, load average 2-3 during every timed
run below.

### Baseline (e511e93)

```yaml
cargo fmt --check:                          clean
cargo clippy --all-targets -- -D warnings:  clean
cargo test:                                 1093 passed, 0 failed, 39 ignored
```

### The guard: where it runs, and a correction to the plan (V3)

The plan's first choice, the facade on A0 in debug, is too slow and not
red: 44 s, ratio 1.97 at e511e93. Its own fallback, the account level
(`edit_note` plus `attachments_not_on_device` per keystroke), is red at
e511e93 (3.56, 21 s) but **cannot go green**: after the fix it reads
1.93-2.04 over four runs. Split apart, the count is flat (75 -> 83 us)
and `Account::edit_note` alone doubles in debug (2671 -> 5372 us, 2.0),
where release gives it 1.42. That is the store's whole-snapshot export,
which the Boundaries leave standing, and a debug Loro exports slower
than a release one by more than it decodes.

So the guard times the **count** after each keystroke on A0's note at
the account level, in memory, and keeps k = 2; it prints the edit's
ratio beside it and does not assert on it. k is not lowered or raised;
what the guard measures narrowed from "the keystroke" to "the per
command derivation that grew". Flagged in the result for the
maintainer's veto.

```yaml
the guard, debug (the_count_a_keystroke_runs_costs_the_same_late_in_a_session):
  at e511e93 (fix reverted by checkout, then restored):
    the count 2332 -> 11400 us, ratio 4.89   RED
    the edit  2692 ->  5396 us, ratio 2.00   (printed)
    20.0 s
  with the fix:
    the count 75 -> 76 us, ratio 1.02-1.10   green
    the edit  2671 -> 5372 us, ratio 1.98-2.01
    8.1 s
```

### Correctness

- `application_sync.rs`, a note held open counted across a keystroke,
  a pass and a transfer (the pull brings another device's picture into
  the open note): [1, 1, 1, 0, 0]. Green before and after, and green
  with the byte compare mutated out: through the application a pull
  into an open note refreshes the session and the next write heals a
  stale copy, and the account-level variant of the same test did not
  catch the mutation either, so it was dropped.
- `keepclone-sync/tests/attachments.rs`, a pull into a note held open
  counted before its next edit: the engine alone, where nothing writes
  the session back after the pull. With `note_describing` comparing the
  id only it fails `(0, 1)` against `(1, 1)`; with the byte compare it
  passes. That is the test that pins the kept copy's rule for the new
  reader.

### The measurement after the fix (release, load 2.0-2.2)

Facade, Edit median in us, window 50:

| arm | N=0 | 400 | 800 | 1200 | 1600 | slope us/ks | 1600/0 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| A0 fresh, the one note only | 914 | 969 | 1024 | 1065 | 1132 | 0.133 | 1.24 |
| A fresh | 5691 | 5729 | 5696 | 5710 | 5752 | 0.026 | 1.01 |
| B pass every 400 | 5585 | 5712 | 5848 | 5930 | 5845 | 0.185 | 1.05 |
| C close+reopen every 400 | 5778 | 5993 | 6329 | 6708 | 7017 | 0.798 | 1.21 |
| D shallow start | 5152 | 5096 | 5148 | 5263 | 5327 | 0.129 | 1.03 |
| E insert/delete pairs | 5712 | 5855 | 5798 | 5859 | 6072 | 0.181 | 1.06 |
| F no HoldCaret | 6106 | 5925 | 6038 | 6011 | 6060 | -0.001 | 0.99 |
| G no view open | 2674 | 2762 | 3009 | 2760 | 2765 | 0.045 | 1.03 |

Beside the Edit, arm A: `Command::Status` 2052 -> 1988 (slope -0.05),
Note read 202 -> 197, HoldCaret 4.4 -> 4.6.

Account level, fresh: `edit_note` 423 -> 599 (0.110, 1.42);
`attachments_not_on_device` 1953 -> 1827 (-0.073, 0.94); shallow:
`edit_note` 497 -> 772 (0.163), count 1462 -> 1421 (-0.030). The Loro
split is unchanged (it does not go through the count): export_local
0.107-0.133 us/ks, the decode of the row 1.72-1.75 us/ks.

A0's residual slope, 0.133 us/ks, is the export's 0.11-0.16: under the
plan's 0.5, and what the plan predicted (ratio near 1.2).

**Two findings the run shows, outside this task's claim:**

- Arm C still grows, 0.8 us/ks, and its Note read too (205 -> 412 us,
  0.128 us/ks): a reopen decodes the grown row into a new session, and
  the session's reads then walk that history. A note closed and
  reopened without a compaction in between keeps the cost. Not the
  slope of one open session; a candidate task.
- Arm B: a pass took 17.6, 20.0, 22.3, 25.0 ms, growing with the
  session, and the first Edit after one 10-13 ms. That is H6, filed
  apart by the plan.

### Deviations

- The guard times the count, not the whole keystroke (above).
- The measurement file differs from the scratch copy only where clippy
  asked (a caret computed from the index rather than counted) and in
  `arrange_at`, which lets the guard run in memory.
- The facade test named in the plan's Files (`tests/attachments.rs` in
  the core) went to `application_sync.rs`, beside the test that already
  counts a picture another device added, because it needs two devices
  and the status.

### The done gate (after the docs, on the final tree)

```yaml
cargo fmt --check:                          clean
cargo clippy --all-targets -- -D warnings:  clean
cargo test:          1096 passed, 0 failed, 42 ignored (baseline 1093 / 39)
release measurement: ran; the tables above
grep toolbox row:    doc/toolbox.md:303, :328
grep kept in blobs.rs: not_on_device takes `kept: &KeptDocuments` (:527),
                     addresses_named_reading_kept reads note_describing (:549)
git diff --stat e511e93 -- mobile frontend core/bindings messages.rs
  keepclone-storage: empty
cairn context core/crates/keepclone-sync/src/blobs.rs: lists "The count
  of pictures not on this device reads the open note from the kept copy"
```

T043's description got the measured HoldCaret figure (the store,
uncommitted: `roady task review` commits only this task's directory).

## 2026-09-24 — Review round 1

- Nothing pinned "every other row is decoded". Added
  `a_closed_note_is_counted_beside_a_note_held_open`
  (`keepclone-sync/tests/attachments.rs`). The open note's copy is in
  the slot, and a closed note from another device names a picture this
  device (downloading on demand) lacks, so the count must be 1. The
  mutation that skips every row the copy does not describe makes it
  fail `left: 0, right: 1`. Restored, it passes.
- Reflowed the trap paragraph in `application-api.md` (a stray break at
  "different term:").
- The follow-up items in `50-result.md` are unchanged. The lead files
  arm C and fixes the description's production limits.

```yaml
cargo fmt --check:                          clean
cargo clippy --all-targets -- -D warnings:  clean
cargo test --no-fail-fast:  1097 passed, 0 failed, 42 ignored
```
