# B147 — plan

Prepared 2026-10-07 against `main` at 80e25787, under a lead; the
maintainer was away.

## Held for the maintainer

**The remedy (A, B or C) is a product call and blocks execution.**
`10-description.md`, "Open questions", says each from the person's
side. This plan is written for **B**, recommended; for **A**, skip
the steps marked (B only); for **C**, cancel the task and add the
sentence V9 names to the trap. Everything else below is a default
open to veto.

## Open to veto

| # | Default taken | Why | The alternative |
|---|---|---|---|
| V1 | **When**: after a pull that drained the log (an empty page), in one transaction beside `settle_the_reread` (`pass.rs` `page_answered`), every waiting row is moved to the quarantine, except a row whose record holds a quarantined row or owes a refetch. | No well-formed row still waits then (`10-description.md`, "well_formed_bound"), so no ordinary row is caught; it needs no clock and no counter; `settle_the_reread` sets the precedent of "only on a drained pull". A held row may be what carries the history; a refetch owed brings the record's rows again in step 5. | A time or row-count bound: a number nobody can justify, and a well-formed row caught when a drain is slow. |
| V2 | **What**: held with a new error type `missing-history` (`status.rs` `error_types::MISSING_HISTORY`), stamped with the record type the row's header gives. | ADR-0024's 2026-08-12 revision: a hold with its own release rule needs its own code. None of the nine existing codes says it. | Reuse `behind-checkpoint`: wrong words, and that row never releases. |
| V3 | **Retry**: a `missing-history` row whose import still waits stays held and **does not stop its record's chain**; one that applies is released as any held row is. | The status is restated after every step (`application/record.rs` `record_events`): a row bounced to `sync_waiting` at step 1 and back at the drain would flip the health every pass. And a row that stopped the chain would keep the very checkpoint that releases it held behind it, for good. | Release it at step 1 and hold it again at the drain: the flicker. |
| V4 | **(B only) No freeze but the checkpoint's**: a record whose only held rows are `missing-history` holds no later row behind them (`apply.rs` `apply_pulled`) and gates no outbox row (`seal.rs` `gate_hold`). A checkpoint and a compaction stay off (`seal.rs` `frozen`, `compact.rs`), as for a waiting row today. | ADR-0024 r3 freezes the outbox because a checkpoint would let the server delete the held row; a delta lets it delete nothing. Edits keep reaching the other devices. ADR-0024 gains a revision saying so (V8). | (A) The full freeze: the person's edits to the note stop leaving the device. |
| V5 | **Everything else reads it as held**: Delete forever's refusal (B187), the trash sweep's skip (F126), what a delete names (`store.rs` `lowest_unapplied`), the sweep window's settings read. | Those ask "does this device lack a row the account has", which is true of it. B187's refusal replaces today's "deleted, refused, back again". | Exempt them too: Delete forever goes back to a delete the server refuses every time. |
| V6 | **Remedy**: `missing-history` is a `Report` rung, beside `malformed-*` (`keepclone-core` `application/status.rs` `remedy_of`); severity as for any held row (by record kind). | No action of this person fixes it; the row came from another client, a purge or a restore, and is worth a bug report. | `SyncNow` (today's fall-through): a retry that cannot help. |
| V7 | **Sentence** (`mobile/lib/sync/sync_words.dart` `reasonForQuarantinedRow`): *"This change builds on an earlier one the server no longer has. It applies if that one arrives. Please report it."* | Says what happened, that it may still resolve, and the remedy. Without an arm it falls to "Reason: missing-history". | No mobile change: the fallback sentence. |
| V8 | **Docs**: `core/doc/architecture/sync.md`'s waiting-row trap gains the drained bound and the hold (and drops "It is not a hold … is not reported" as an absolute); ADR-0024 gains a revision (B only: the one code whose freeze is the checkpoint's alone); ADR-0040 is not edited (r7 already says such a row "is quarantined"). | Keep docs true; ADR-0024's claims are logical, so a revision is proposed with its reason (`doc/adr/00-RULES.md`). | A new ADR: one rule does not need one. |
| V9 | **The neighbour stays**: a stuck row's first arrival still counts as received work; moving it to the quarantine counts nowhere. The trap says so. | Counting it again would pulse the icon for work nobody did (ADR-0032 §4). | Count the move. |

## Analysis

```yaml
apply.rs apply_pulled (152-176): a record with a quarantined row holds
  the arriving row BEHIND_A_HELD_VERSION; else Read::Waiting ->
  store::keep_waiting
apply.rs retry_quarantine (284-328): Read::Waiting -> release from the
  quarantine and keep_waiting; still_held blocks the record's chain
pass.rs page_answered (563-597): an empty page -> settle_the_reread,
  finish_pull, pull_drained -> refetch (step 5) -> refetched
seal.rs: frozen (390-394) is_waiting || is_quarantined -> no checkpoint;
  gate_hold (449-462) is_quarantined -> frozen-by-quarantine
compact.rs (27-33): skips a quarantined record; store.rs
  records_to_compact (227-241) skips a waiting one
store.rs lowest_unapplied (391-402): quarantine and waiting both
keepclone-core account/notes.rs 858, 894: is_quarantined (sweep skip,
  sweep window); B187 adds Delete forever's refusal over it
keepclone-core application/status.rs remedy_of (331-351): rungs by code
existing tests that pin today's behaviour of a stuck row:
  notes.rs a_row_waiting_on_its_history_neither_checkpoints_nor_compacts_its_note
    asserts status.quarantined.is_empty() -> flips, intended
  deletes.rs a_delete_over_a_row_waiting_below_an_applied_one_is_refused
    -> the row is held, not waiting; the server's refusal stands
```

```text
SC  a pulled row, after this task (B)

  arrives --import waits--> [waiting] --a row of its record applies,
     |                          |        import now applies--> applied
     |                          | drained pull, no held row,
     |                          | no refetch owed
     |                          v
     |                  [held: missing-history] --retry applies--> applied
     |                       | retry still waits: stays, chain goes on
     +--import applies--> applied
```

## Implementation Strategy

One step added to the drained pull, one rule in the retry, two reads
narrowed (B only), one rung, one sentence. The waiting table and the
quarantine table keep their schemas: no migration.

Rejected: a flag on `sync_waiting` reported as a hold (a migration
beside B206's 0010, and every reader of "held" learning a second
table); letting the row go (loses the change on the account once this
device checkpoints; ADR-0024 r1); a server-side check (ADR-0001).

## Files to Modify

```yaml
core/crates/keepclone-sync/src/status.rs:  error_types::MISSING_HISTORY
core/crates/keepclone-sync/src/pass.rs:    the step beside settle_the_reread
core/crates/keepclone-sync/src/apply.rs:   the move (a Reader method or a
  store function); retry_quarantine's rule (V3); apply_pulled's read (B)
core/crates/keepclone-sync/src/store.rs:   the reads the step needs; a
  "held for a reason other than missing-history" read (B)
core/crates/keepclone-sync/src/seal.rs:    gate_hold's read (B)
core/crates/keepclone-sync/tests/notes.rs, deletes.rs: the claims below
core/crates/keepclone-core/src/application/status.rs: the rung (V6)
core/crates/keepclone-core/tests/application_sync.rs: the rung's claim
mobile/lib/sync/sync_words.dart, mobile/test/sync/sync_words_test.dart: V7
core/doc/architecture/sync.md, doc/adr/0024-…md: V8
```

## Task Checklist

1. Check the assumptions below; a broken one is a log line.
2. Tests first, red at the base. Each proves one claim:
   - **C1** — a delta whose predecessor was never pushed, on a device
     that holds its note: after a pass it is in the status's
     quarantined rows under `missing-history`, and the note reads as
     before.
   - **C2** — the same on a device that held nothing of the note: the
     row is held, and no note is listed.
   - **C3** — (B) the device's own edit to that note reaches the server
     as a delta, never held; no checkpoint of it is sealed and it is
     not compacted. (A: the edit is held `frozen-by-quarantine`.)
   - **C4** — passes that bring nothing leave the row held: it does
     not leave the quarantine between them, and a pass over an
     unchanged account raises no `StatusChanged` (the core's level).
   - **C5** — once a later row of the record carries the history (its
     writer's checkpoint), the row leaves the quarantine within a pass
     and the note holds the change; the device then checkpoints it.
   - **C6** — a delta waiting on a checkpoint that is itself held
     (sealed under a key epoch the device lacks) is not moved; once
     the key arrives both apply.
   - **C7** — every `B143` surviving-delta test stays green, the
     page-split one included: a row released in a later page of the
     same drain, or by the next pass after a pull that stopped short,
     is never held.
   - **C8** — the remedy for a note's `missing-history` row is
     `Report`, local; for the settings record's, systemic.
   - **C9** — with B187 landed: Delete forever on such a note answers
     B187's refusal and no delete is sent.
3. The code, in the order of the Files table.
4. Update the two existing tests named in the Analysis; the log says
   why each assertion changed.
5. Mobile: V7, its test; `fvm dart format`, `analyze`, `test`.
6. Docs (V8, V9). The trap's binds keep `apply.rs`, `store.rs`,
   `seal.rs` and gain `pass.rs`.
7. Each test fails under the mutation aimed at it (the step removed;
   the retry releasing; the gate reading every held row); the log says
   so.

## Boundaries

- **No wire, backend or message change.** The error type is a string
  in the existing `QuarantinedRow`; no new `Failure`, no `Status`
  field, no binding regenerated. ADR-0016's purge endpoint stays.
- **The waiting table's ordinary life is unchanged**: `keep_waiting`,
  `import_waiting`, `stop_waiting`, `forget_rows_of` and what a fork
  or rebuild drops keep their behaviour (T089 pins the last two).
- **No other hold changes**: every other error type keeps the full
  freeze and blocks its chain as today; `retry_quarantine`'s order and
  the hold reasons on outbox rows are unchanged.
- **B182's states are untouched**: what a delete names, the
  fetch-back, the pass's step order (one step is added inside step 4).
- **B187's** `delete_forever` gate, messages and sentences are not
  touched; this task only makes its gate see one more row. **B183's**
  sweep and window are not touched. **B206's** `blobs.rs` and
  migration 0010 are not touched; no migration here.
- **B146's** `retire` is not touched. **T089's** tests are not edited
  beyond what a moved row changes in them, and the log says so.
- `frontend/` is not touched.

## Definition of done

Product checks:

```bash
cd core && cargo fmt --check
cd core && cargo clippy --all-targets -- -D warnings
cd core && cargo test
cd mobile && fvm dart format .
cd mobile && fvm flutter analyze
cd mobile && fvm flutter test
```

Assumptions about the tree (check before the first edit):

- B187 and T089 have landed (B187's gate exists in
  `account/notes.rs`; T089's tests pin what a fork and a rebuild drop,
  which the drained step relies on); B206's
  edits to `apply.rs`/`pass.rs` doc comments and `sync.md` are on
  `main` or rebased over.
- `is_quarantined`'s callers are the six in the Analysis and no other.
- `retry_quarantine` runs only at step 1 of a sync pass; the exit
  flush does not retry.
- The keepclone-core tests reach the sync crate's fake server, and its
  `inject`, through `support/two_devices.rs`.

## Risks

- A well-formed row caught by the step would show as a held note for
  one pass and then release; C7 and C6 are what would show it.
- (B) A later row of the record that depends on the held one waits in
  `sync_waiting`, unreported, behind it: its record already shows. C5
  shows it released with the held row.
- The exit flush's pull drains without a retry before it: a row held
  then is retried by the next sync pass. One pass of delay, never a
  lost row.
