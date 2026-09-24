# Plan — B109

Core only, and small. The measurement is done (`40-log.md`); this plan
fixes the cause it named, keeps the measurement, and guards the slope.
**No message changes**: `Command`, `Reply`, `CoreEvent` and `Status`
stay as they are, the bindings are not regenerated, and the
golden-path fixture does not move.

Defaults marked **V1..V4** are open to the maintainer's veto before
`ready`.

## Analysis

### The path that carries the slope (at 75276d5)

```yaml
Command::Edit -> write_and_follow                    application.rs:220
  write(): Account::edit_note -> merge_edit           engine.rs:945
    takes the kept copy (the row byte-compared), imports the delta,
    writes the whole snapshot, keeps the copy for the next keystroke
  reproject: open note from the session, others decoded (T027)
  restate                                             application/sync.rs:405
    Account::status (the ledger: flat)
    status_over                                       application/status.rs:51
      attachments_not_on_device                       status.rs:115
        -> SyncEngine::attachments_not_on_device      engine.rs:687
        -> blobs::not_on_device                       blobs.rs:518
        -> blobs::addresses_notes_name                blobs.rs:397
           records_of_type(note): every row, and
           LoroDocument::from_local on each  <- THE SLOPE (open row)
                                              <- half the constant (others)
        then holds_bytes per address
```

The open note's row is the only one that changes during a session, so
it carries the whole slope; the other rows are the constant (T040).

### What the kept copy already guarantees

`KeptDocuments` (`engine.rs:146-205`) holds one decoded document, the
one `merge_edit` wrote last for a record a shell holds open, keyed by
the exact bytes it wrote to `sync_records.document`. Every other writer
of the row writes different bytes, so a copy is used only where the row
is still what it was decoded from (`sync.md`, "An open record's
document is kept decoded between keystrokes"). Right after a keystroke,
the row the count is about to decode is byte for byte the kept copy's
`stored`. Its `attachments()` is the same answer without the decode.

## Implementation Strategy

### 1. The fix (V1)

The options, ranked:

| # | option | removes | cost | misses / risk |
| --- | --- | --- | --- | --- |
| **a** | **Read the open note from the kept copy.** `not_on_device` takes the engine's kept slot; for a note row whose id and bytes match it, the addresses come from the kept document, and every other row is decoded as today. | the whole slope, for every command and for `Command::Status` | sync crate only: `blobs.rs`, `engine.rs`; a read-only accessor on `KeptDocuments`. No schema, no invalidation | the constant stays (restate still decodes every other note: T040). Correct by the kept copy's existing rule; after a pass reseals the row the first count decodes it once, as the keystroke's own merge does |
| b | Skip the count on commands that cannot change it: restate reuses the last count after an `Edit` of text | the slope and restate's half of the constant, on text keystrokes only | facade only, a few lines | a classification that has to stay right: `Undo`/`Redo` can take an attach back (B112), so they are excluded; any future operation that touches a picture freezes the count silently. `Command::Status` and every other writing command still pay the slope |
| c | Cache the count in the engine; invalidate on what changes it | slope and restate's half of the constant, on every command that does not invalidate | every note-row writer (merge of an attach, a detach, an undo or redo; a pull; a fork reset; a rebuild; a forget) and every `blob_contents` writer (seal, download, free, forget) clears it | a missed site is a stale line on the sync screen that no test of the negative catches; this is T040's shape of fix, over the whole constant |
| d | An index: a table of the addresses each note names, maintained by every note-row writer; the count is one SQL query against `blob_contents` | slope and restate's half of the constant, for good | a migration, a backfill that needs Rust (the addresses live in the document), the seven row writers, a derived table that can drift | the blob tables alone cannot answer (a pull writes no `blobs` row: `10-description.md`); drift would be a wrong count, and a picture lost if the free ever read it. It is T027's index territory, and should be designed with it |

**Recommended: (a).** It removes exactly what grows within a session,
reuses a guarantee the engine already has rather than adding a second
one to keep true, and leaves the constant whole for the tasks that own
it, so T040 still measures one thing. (b) is cheaper at the facade but
trades a by-construction rule for a list of commands; (c) and (d) are
fixes to the constant, which is T027's and T040's. **Open to veto**:
choosing (c) or (d) would fold T040's status half into this task.

Shape of (a), as a claim rather than a recipe: the count decodes a note
row only when the kept slot does not describe it; the addresses it
counts are the same set either way. `free_unnamed`,
`addresses_by_note_recency`, `queue_deletes_of_note` and
`write_note_removing_blob`'s check keep reading rows as they do
(Boundaries).

### 2. The measurement (V2)

The lead's scratch file `B109-keystroke_over_a_session.rs` (in the
lead's scratchpad; the lead hands it over) becomes
`core/crates/keepclone-core/tests/keystroke_over_a_session.rs`, three
`#[ignore]`d tests as they ran on 2026-09-24: the facade arms A–G and
A0, the account-only level, and the Loro split. It uses
`tests/support/two_devices.rs` as it stands. It prints and asserts
nothing, and gets a `doc/toolbox.md` row beside `editor_write_cost`'s:
release, `--test-threads=1`, when to run it (a change to the status
path, the kept copy or the document encoding).

```sh
cd core && cargo test --release -p keepclone-core \
    --test keystroke_over_a_session -- --ignored --nocapture \
    --test-threads=1
```

Run it after the fix and put the tables in `40-log.md` beside the
2026-09-24 ones, with the host's load average: the host is shared,
and a cell carries a ±30% band.

### 3. The guard (V3)

A test in the ordinary `cargo test` run, on arm A0's setup (one
200-line note, fresh, the notes list open, the note open, per
keystroke an `Edit`, the `Note` read and a `HoldCaret`): the median of
a window of keystrokes around the 1,600th costs at most **k = 2** times
the median of the first window.

Why A0 and why 2. A0 is the arm whose ratio the slope decides: with 20
other notes the constant hides it (arm A: 1.5 today). Today A0 is
2.9–4.1 (release), so the guard is red. After (a) what grows is
`Account::edit_note`'s 0.14 µs a keystroke (the store's snapshot
export) plus a body 18% longer: about 1.4 → 1.7 ms, a ratio near 1.2.
Two sits between with room for a debug build and a loaded runner, and
windowed medians keep one stall from deciding it.

It must stay quick in debug (**under about 20 s**). If the facade is
too slow there, it drives the level below that showed the same cause
(`Account::edit_note` plus `Account::attachments_not_on_device`, as the
account arm does), with the same ratio and k. Whichever level, it is
**seen red against 75276d5** (the fix reverted by script, then
restored) and the log says so with the ratio it failed at.

### 4. The doc

- `core/doc/architecture/application-api.md`, in "The status: two
  axes, already classified": a heading stating the claim (for example
  "A status derived per command reads the open note from the kept
  copy"), a `trap:` block binding
  `core/crates/keepclone-core/src/application/status.rs`,
  `core/crates/keepclone-sync/src/blobs.rs` and
  `core/crates/keepclone-sync/src/engine.rs`, then the prose: the open
  row keeps its history until the note is closed and compacted, its
  decode costs per change held, so a derivation that runs per command
  must not decode it; the figures at N = 0 and 1,600 before and after;
  and that the other notes' decode is the constant T040 owns.
- `sync.md`, "An open record's document is kept decoded between
  keystrokes": the copy has a second reader, the count, under the same
  byte-compare rule.
- `attachments.md`, the `attachments_not_on_device()` entry: one line
  on the open note.
- Written as the target, with no "used to" wording.

### 5. What stays out (V4)

- **The constant**: T027 (reprojection) and T040 (restate). The figure
  is in `10-description.md` so the limit is visible.
- **H6, the pass's 21–35 ms and the first keystroke after it**:
  **filed as its own task, not folded** — the lead files it before
  `ready`. It is a different claim (a stall every 5 s, not a slope),
  and part of it is the transfer pass's own walks of every note
  (`free_unnamed`, `addresses_by_note_recency`), which decode the
  grown open row too. Folding it would make this task's done gate
  answer two questions. Veto: fold it, and the gate grows a pass-cost
  criterion.
- The store's snapshot export (5–8% of the slope): recorded, not
  fixed. The first preparation's journal (its V2) is dropped.

## Files to Modify

```yaml
core/crates/keepclone-sync/src/blobs.rs:
  not_on_device (and only it) reads a note matching the kept slot from
  the kept document
core/crates/keepclone-sync/src/engine.rs:
  attachments_not_on_device hands the slot over; KeptDocuments gains a
  read that does not take the copy out
core/crates/keepclone-core/tests/keystroke_over_a_session.rs (new):
  the measurement (ignored) and, if it drives the facade, the guard
core/crates/keepclone-core/tests/attachments.rs or
core/crates/keepclone-sync/tests/attachments.rs:
  the count held open across a keystroke, a pass and a transfer
doc/toolbox.md:                        the measurement's row
core/doc/architecture/application-api.md, sync.md, attachments.md
store: 40-log.md (after-figures, the red run), T043's description (a
  line with the measured figure), 50-result.md
```

## Task Checklist

1. Record the baseline: `cargo test` pass and ignored counts; an empty
   working-tree diff.
2. Land the measurement file as is and run it once on the baseline
   in release; log the host and load.
3. Write the correctness test: with a note open that names a picture
   this device holds no bytes for, the count is right after a
   keystroke, after a pass rewrites the row, and after a transfer
   brings the bytes. It passes on the baseline.
4. Write the guard (V3). Confirm it is red on the baseline and log the
   ratio.
5. Apply (a). The correctness test and every existing count test stay
   green; the guard goes green.
6. Re-run the measurement; log the tables. A0's slope must be near
   the export's 0.1–0.25 µs a keystroke, with the number.
7. Revert the fix by script, see the guard red, restore; log it.
8. Docs and the toolbox row; T043's line.
9. The gate, then `50-result.md` with the before and after figures and
   the constant named as T027's and T040's.

## Boundaries

- **Nothing in the shell.** `mobile/`, `frontend/`, `core/bindings/`
  and `application/messages.rs` are untouched.
- **The free and the delete debts keep reading rows.** `free_unnamed`
  reads what the notes name inside the transaction that forgets
  (`attachments.md` trap "The free reads the notes inside the
  transaction that forgets the rows"); `queue_deletes_of_note`,
  `addresses_by_note_recency` and `write_note_removing_blob`'s check
  are not changed. Only `not_on_device` learns the kept copy.
- **The kept copy's rule stands**: keyed by the bytes it came from,
  never invalidated by a call, one slot. The count reads it and never
  takes it out, keeps it, or decodes into it; a count must not change
  what the next keystroke finds.
- **No schema change**, no new table, no cache of the count.
- **The constant is not touched**: `reproject` and the decode of the
  other notes in `not_on_device` stay as they are (T027, T040).
- **`merge_edit`, the seal, compaction and the store's export are not
  changed.** An open note is never compacted.
- B107's `attachments_owed` and B112's undo are theirs; if either has
  landed first, rebase onto it without taking its scope.
- Loro stays at 1.16.0.

## Definition of done

```sh
cd core && cargo fmt --check
cd core && cargo clippy --all-targets -- -D warnings   # clean
cd core && cargo test          # green; passed = baseline + the new
                               # tests, ignored = baseline + 3
cd core && cargo test --release -p keepclone-core \
    --test keystroke_over_a_session -- --ignored --nocapture \
    --test-threads=1           # runs; its after-numbers are in 40-log.md
grep -n "keystroke_over_a_session" doc/toolbox.md          # the row
grep -n "kept" core/crates/keepclone-sync/src/blobs.rs     # not_on_device reads it
git diff --stat -- mobile frontend core/bindings \
    core/crates/keepclone-core/src/application/messages.rs \
    core/crates/keepclone-storage             # empty
cairn context core/crates/keepclone-sync/src/blobs.rs      # lists the new trap
```

Also: every acceptance criterion in `10-description.md`, and the guard
seen red against 75276d5 (the log says so, with the ratio).

## Risks

- **The guard flakes** under a loaded runner or in debug. The windowed
  median and k = 2 are the defence; if it flakes anyway, add a
  deterministic proxy beside it (the count decodes no row of the open
  note after a keystroke) through a counter of its own, never by
  changing what `documents_decoded` counts: `keystrokes.rs` pins exact
  figures of it. Log the reason before loosening k.
- **The guard is not red in debug at 75276d5** (a debug build could
  slow the constant parts more than the decode). Then it drops to the
  account level, where the decode is a larger share; if neither is
  red, stop and report rather than pick a smaller k.
- **The kept slot is empty or stale when the count runs** (after a
  pass, a reopen, a write of another record). The count decodes the
  row, which is today's behaviour and correct; the guard would show it
  if it happened on every keystroke.
- **The residual slope is larger than the split said.** The re-run
  shows it; if A0 still grows past about 0.5 µs a keystroke, the log
  names the step before the result claims the goal.
