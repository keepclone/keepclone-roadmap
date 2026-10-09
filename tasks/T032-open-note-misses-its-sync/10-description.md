# Send an open note's edits in the sync that brought them due

# Abstract

A sync reads the clock, then marks the open note's edits due using a
second, later reading, and sends only what was due by the first. If the
clock ticks a millisecond between the two, the note's edits miss that
sync and go out with the next one, about five seconds later in the
foreground; nothing is lost. Tests with a manual clock cannot see it,
since it answers both readings the same.

# Context

`F108` made step 7 of a pass bring every open record due before sealing,
which is what gets a note somebody is writing out to their other
devices. The step reads the clock twice. Re-checked at `12fc8927`; no
task has changed it since it was filed:

```yaml
pass.rs:428:   let now = self.clock.now_millis();     # the pass's reading
pass.rs:429:   self.seal_open_records()?;             # reads the clock again
pass.rs:430:   self.seal_owed(Some(now), Checkpoints::Allowed)?;
engine.rs:872: let now = self.clock.now_millis();     # the second reading
store.rs:191:  ... AND (?1 IS NULL OR due_at <= ?1)  # the filter, on the first
```

`bring_due_forward` writes `due_at` from the *second* reading;
`seal_owed(Some(now))` then filters `due_at <= now` against the *first*.
If the millisecond ticks between the two calls, the record's `due_at` is
one past the filter, the open note skips that pass, and the next one
takes it.

What the person sees today: rarely, a note they are typing in reaches
their other devices one pass late. The window is the few instructions
between two clock reads, so it hits a small fraction of passes. No edit
is lost: the edit is stored, `owes_edits()` keeps saying it is not sent
yet, and the following pass seals it. No `ManualClock` test can see it,
because a manual clock answers both reads with the same value.

Decided (by default under a lead; see `30-plan.md`, "Open to veto"):

- Fix it rather than deprecate it: the fix is one parameter, and a
  pass that brings a record due and then skips it contradicts what the
  step is for.
- The pass hands its reading to `seal_open_records`. Reading the clock
  again after step 7 instead was rejected: it still uses two readings,
  and a clock set back between them skips the note the same way.

Out of scope: `close()` keeps its own reading, since no filter follows
it in the same call; and a device clock set backwards between two
passes, which delays any due record until the clock catches up, is a
property of every `due_at`, not of this step.

# Goal

The seal uses the reading the pass already took, so a record a pass
brings due is sealed by that same pass.

# Acceptance Criteria

- In a sync pass, step 7 brings each open record due to the pass's own
  reading of the clock, the same reading step 8 filters by;
  `seal_open_records` reads no clock of its own.
- An open note edited before a sync is sealed and sent by that sync even
  when the clock moves on every reading, shown by a test that fails on
  the tree before the change.
- The page that describes step 7 says which reading it uses.
- `cd core && cargo fmt --check`, `cargo clippy --all-targets -- -D
  warnings` and `cargo test` are clean.

# Evidence

- `F108`'s `40-log.md` — the review that found it
- `D023`'s `50-result.md` — triaged as not blocking version 1: "an open
  note misses one pass; delayed, not lost"
- `core/crates/keepclone-sync/src/pass.rs:428-430` — the pass's reading
  and the filter it feeds
- `core/crates/keepclone-sync/src/engine.rs:871-880` —
  `seal_open_records`; `bring_due_forward` at `:1406`
- `core/crates/keepclone-sync/src/store.rs:185-192` — `records_owing`,
  the filter
- `core/doc/architecture/application-api.md`, "Every pass seals the
  note an editor holds open" — the page that describes step 7
- `ADR-0016` — the cadence the due date implements
