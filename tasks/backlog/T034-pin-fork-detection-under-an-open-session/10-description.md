# Pin fork detection under an open editor session

# Abstract

`F108` pinned "a pass leaves undo, anchors and fork detection intact"
for undo and anchors only; no test resets or forks a note's record while
an editor holds it open.

# Context

`F108`'s acceptance criterion names three things a pass must leave
whole. Two of them have tests. Fork detection has none under an open
session: every reset and fork test in the suite runs with no editor
holding the note.

The gap is a test gap and not, as far as the code reads, a defect. The
seal is structurally clear of it:

```yaml
seal_open_records:  reads and writes the record row's due_at only
reset_records:      engine.rs:158, a BTreeSet the seal neither reads
                    nor writes — fetch.rs and pass.rs fill it, and
                    take_reset_records (engine.rs:530) drains it
```

So the expected answer is that nothing changes. A criterion nothing
tests is still a criterion nobody has checked, and this is the one of
the three where an editor session and the sync engine touch the same
note from two directions.

# Goal

The third of `F108`'s three is pinned like the other two.

# Acceptance Criteria

- A two-device test resets or forks the open note's record while an
  editor session holds it, and the fork is detected exactly as it is
  with no session open.
- The same test shows what the open session sees afterwards — whether
  the editor keeps its document, and what the shell is told.
- `cd core && cargo fmt --check`, `cargo clippy --all-targets -- -D
  warnings` and `cargo test` are clean.

# Evidence

- `F108`'s `50-result.md` and `40-log.md` — the criterion and what was
  tested against it
- `core/crates/keepclone-sync/src/engine.rs:158`, `:530` —
  `reset_records` and `take_reset_records`
- `core/crates/keepclone-sync/src/engine.rs:415` — `seal_open_records`,
  which touches neither
- `ADR-0027`, `ADR-0040` — what a fork is and what is kept
