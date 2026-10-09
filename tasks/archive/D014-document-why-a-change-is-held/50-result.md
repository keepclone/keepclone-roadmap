# Result: D014

Branch `doc/D014-document-why-a-change-is-held`, base 2654b76c (the lead
rebased it from f3c63e77), tip 7f9cafa33241029ed41a7084d1aa16c56b46ef2e.

## Commit

Committed by the executor under the lead's permission:

```
doc(sync): say how a row gets and loses each hold, and what is not one

The gate section named the three reasons but only one way into
rejected-permanently, and nothing said which states leave a row queued
with no reason. No cairn context on the code that branches on a reason
led to the page, so the frozen web client's page, with more reasons,
was the one found first. A trap now binds the six files that define or
branch on HoldReason; the core and mobile pages link the section, and
ADR-0028 binds and details it.

Closes D014
```

Steps the lead's brief took over: the status changes (`roady task
start`, `roady task review`), the store commit, and the cut of the branch
from f3c63e77 instead of `main`.

## Summary

`doc/architecture/sync-loop.md`, "The outbox gate", now says for each of
the three reasons what it means, every way a row gets it and every way it
loses it, and that a row of any reason goes with its record's outbox. A
new heading in that section is a trap bound to the six files that define
or branch on `HoldReason`; under it, a list of the states that are not a
hold and where the row is meanwhile. The core and mobile sync pages link
the section instead of naming the reasons. `ADR-0028` binds and details
the page, and binds `status.rs`.

## Acceptance Criteria

- Each reason, every way in and out: the gate section's yaml block has
  `set:` and `cleared:` per reason and one `any reason: gone:` line,
  grounded in `push.rs:155, 274, 296`, `seal.rs:74-87, 415-468`,
  `seal.rs:359-385` (`kind_for`: the next edit is a delta or a
  checkpoint), `engine.rs:1220-1252`, `apply.rs:310-334` (the four ways
  the quarantine's retry takes a row out), `apply.rs:606` and the
  `forget_record` / `forget_rows_of` callers (log). On the base the
  section named one way into `rejected-permanently` (`record_deleted`,
  outside the section).
- States that are not a hold, each with where the row is: the list under
  "A held row has one of three reasons, and nothing else is a hold":
  unsealed edit, concurrent edit, version under an open editor, fork,
  full account, pass ending (401, 426, unreachable, 5xx, 429), rejoin's
  re-read, behind checkpoint or `record_deleted` (same pass or next, per
  `push.rs:115-129`), a pulled row waiting on its history. Where a screen
  finds the states instead: `account_state`, `is_offline`, and
  `NoAccount { cause: SignedOut }` (`messages.rs:1458-1464, 1575-1584`).
  Absent on the base.
- `cairn context` names the section: run on `status.rs`, `account.rs`,
  `application/status.rs`, `application/messages.rs`,
  `application/rows.rs` and `sync_words.dart`, it lists the trap for all
  six and `doc/architecture/sync-loop.md#a-held-row-has-one-of-three-reasons-and-nothing-else-is-a-hold`
  under "read next". On the base the same command listed no gate trap and
  no sync-loop page for any of them.
- Component pages point, not restate: `core/doc/architecture/sync.md`
  step 9 says what `gate()` does (two holds recomputed, a
  `rejected-permanently` row skipped; `seal.rs:73-85`), and a sentence
  after the pass's text block links `sync-loop.md#the-outbox-gate` (on
  the base step 9 listed the reasons and no link); `mobile/doc/architecture/sync.md`'s
  `HeldRows` line names the same anchor (on the base it had no link).
- `ADR-0028`: `binds:` gains `core/crates/keepclone-sync/src/status.rs`
  and `doc/architecture/sync-loop.md`; `detail:` is
  `doc/architecture/sync-loop.md` in place of `doc/architecture.md`. No
  prose, no revision entry.
- `cairn adr check`: no findings. `cairn arch check`: no findings. Both
  also ran clean in the pre-commit hook.

## Changes

- `doc/architecture/sync-loop.md`: the gate section only. The reasons as
  a yaml block with `means`, `set`, `cleared`; "held" for outbound rows,
  "quarantined" for inbound; the trap heading, its `trap:` block and the
  not-a-hold list.
- `core/doc/architecture/sync.md`: step 9 of the pass says what the gate
  does; a sentence after the pass's block links the section.
- `core/doc/architecture/sync.md` step 10: the pull for record_deleted
  and a behind checkpoint is in the same pass only after the first batch
  when the pass may pull, otherwise in the next (`push.rs:115-129`).
- `mobile/doc/architecture/sync.md`: the `HeldRows` answer names the
  section.
- `doc/adr/0028-outbox-gate.md`: `binds:` and `detail:` only.

## Tests

Docs only; no build, no cargo, no fvm, per the brief. Checks run on the
tip: `cairn adr check`, `cairn arch check`, and `cairn context` on the
six bound files, as above.

## Documentation

Changed: the four files above. Left alone: `frontend/` (F117), the
screen's wording, `ADR-0028`'s prose and revisions, the rest of
`sync-loop.md` (including its use of "held" for quarantined rows in other
sections), and the core page's other mentions of a reason (lines 84,
355, 441, 502, 1075, 1088), which explain a single trap each and do not
list the reasons.

Veto row 3 bound four files; the trap binds six. `application/messages.rs`
defines a third `HoldReason`, the one a shell's binding is generated from,
and `application/rows.rs` branches on it (`can_retry`). The criterion asks
for every file that defines or branches on a reason. Generated bindings
are not bound.

## Follow-up

None.

Rebased by the lead onto 2654b76c with no conflict (cdd974ea). Review
round 1's six findings, and step 10's same-pass sentence, are answered in
the log and amended into the one commit, tip `7f9cafa3`.

## Noticed

- `sync-loop.md:167-171` leaves out that an exit flush without a pull, or a frozen record, seals a delta; the page's "Pull before a checkpoint" paragraph covers the first (reviewer's nit, not changed after the review).
- Two new link lines in `sync-loop.md` run to 82 and 92 characters, as four older lines on the page do; a link cannot wrap (reviewer's nit).
