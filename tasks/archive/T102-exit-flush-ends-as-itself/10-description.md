# Let a pass's end say it was the exit flush, so the trash sweep can sit with the account

# Abstract

A completed Sync pass and an exit flush that pulled both end
`PassOutcome::Completed`, and the account's step keeps no record of
which pass it is, so a rule that belongs to the first only — `F126`'s
trash sweep — has to live a layer up, in the Application.

# Context

Found in `F126`'s preparation, 2026-09-27 (its Strategy: "sweeping in
`Account::record_stepped` ... cannot tell the exit flush, which also
ends `Completed` after a pull, from a sync pass").

```yaml
at ff4cfbc8:
  core/crates/keepclone-core/src/account.rs
    sync_pass / flush_on_exit (296-304): both drive(pass)
    record_start(pass) (340): the pass is passed to the engine, not kept
    record_stepped (369): Ended(outcome) -> RecordNext::Ended - the
      pass is not in hand
  core/crates/keepclone-sync/src/status.rs: PassOutcome::Completed -
    "Pulled to the end of the log, and pushed what the gate and the
    account let through"; ExitFlush reaches it through its pull branch
    (pass.rs first_step)
on F126's branch:
  application/record.rs record_ended: `outcome == Completed` then
    Account::sweep_trash - correct only because the Application only
    ever drives RecordPass::Sync (the exit flush is lifecycle's
    Account::flush_on_exit)
```

The cost today is placement, not behaviour: a caller of
`Account::sync_pass` (the live suites, a future shell that drives the
account directly) gets a pass that never sweeps, and the rule "a
completed Sync pass sweeps" is enforced by which layer happens to call
what. Nothing a person sees changes.

**Deprecated, 2026-09-29.** `B183` was decided: a device deletes a
note from its trash when the note's 7 days are up, on the core's own
clock, whether or not a pass runs — the maintainer's word is that
emptying the trash is a product promise that must not depend on sync.
The sweep then belongs to no pass at all, completed or exit flush, so
the fact this task would add to a pass's end has no rule left to
serve. Should another rule ever need to tell an exit flush from a Sync
pass, the analysis above still holds and is where to start.

## Open questions

- **Which carries the fact**: an outcome of its own for the exit flush
  (every match on `PassOutcome` grows an arm, the status's words
  included), a pass field on `RecordStepped`/`RecordNext::Ended`, or
  the account remembering the pass it started.
- **Whether the sweep then moves** into the account's step. The
  default is yes, since that is the point; `F126`'s module doc on
  `record.rs` and `application-api.md` follow it.

# Goal

The account knows which record pass ended, so a rule for one kind of
pass is written where the account's other writes are.

# Acceptance Criteria

- A step that ends a pass says, in the account's own types, whether it
  was a Sync pass or an exit flush.
- The trash sweep runs at the end of a completed Sync pass however the
  account is driven (`Account::sync_pass` included) and never at an
  exit flush; `F126`'s sweep tests stay green unchanged.
- The doc comments and `core/doc/architecture/application-api.md`
  say where the sweep runs.
- `cd core && cargo clippy --all-targets -- -D warnings` and
  `cargo test` are clean.

# Evidence

- `F126`'s `30-plan.md`, Strategy (the placement and its reason),
  2026-09-27
- `core/crates/keepclone-core/src/account.rs:296-304, 340, 369` at
  ff4cfbc8
- `core/crates/keepclone-core/src/application/record.rs` `record_ended`
  on `feat/F126-the-trash-empties-itself`
