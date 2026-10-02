# Send an open note's edits in the sync that brought them due

# Abstract

A sync reads the clock, then marks the open note's edits due using a
second, later reading, and sends only what was due by the first. If the
clock ticks a millisecond between the two, the note's edits miss that
sync and go out with the next one; nothing is lost. Tests with a manual
clock cannot see it, since it answers both readings the same.

# Context

`F108` made step 7 of a pass bring every open record due before sealing,
which is what gets a note somebody is writing out to their other
devices. The step reads the clock twice:

```yaml
pass.rs:97:  let now = self.clock.now_millis();       # the pass's reading
pass.rs:98:  self.seal_open_records()?;               # reads the clock again
pass.rs:99:  self.seal_owed(Some(now), Checkpoints::Allowed)?;
engine.rs:416: let now = self.clock.now_millis();     # the second reading
```

`bring_due_forward` writes `due_at` from the *second* reading;
`seal_owed(Some(now))` then filters `due_at <= now` against the *first*.
If the millisecond ticks between the two calls, the record's `due_at` is
one past the filter, the open note skips that pass, and the next one
takes it.

No edit is lost — the edit is already stored and the following pass
seals it — and no `ManualClock` test can see it, because a manual clock
answers both reads with the same value. Only a real clock ticks there.

# Goal

The seal uses the reading the pass already took, so a record a pass
brings due is sealed by that same pass.

# Acceptance Criteria

- `seal_open_records` takes the pass's `now` rather than reading the
  clock itself, and no path brings a record due to a time the filter
  behind it will reject.
- A test whose clock advances between the two reads — a manual clock
  that increments on every `now_millis()` — fails before the change and
  passes after.
- `cd core && cargo fmt --check`, `cargo clippy --all-targets -- -D
  warnings` and `cargo test` are clean.

# Evidence

- `F108`'s `50-result.md` and `40-log.md` — the review that found it
- `core/crates/keepclone-sync/src/pass.rs:97-99` — the pass's reading
  and the filter it feeds
- `core/crates/keepclone-sync/src/engine.rs:415-424` —
  `seal_open_records`; `bring_due_forward` at `:742`
- `ADR-0016` — the cadence the due date implements
