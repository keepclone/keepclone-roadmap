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
