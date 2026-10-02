# Test that conflict detection still works while a note is open in the editor

# Abstract

No test checks that a sync still detects a note's conflicting history
(the case the app answers by resetting the note or keeping a copy) while
that note is open in the editor; `F108` promised a sync leaves this
intact, and its other two promises, undo and anchors, are tested. The
code reads as safe, so the expected outcome is that nothing changes, but
this is where the editor and sync touch the same note from two sides.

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

**A word this task takes from F108.** An anchor is a cursor position
the core holds for the editor (`note_anchor`, later `note_resolve`),
so the cursor stays on the same character when the text changes. F108
names three things a sync must leave intact: undo, these anchors, and
the detection of a conflicting history. Only the third has no test.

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
