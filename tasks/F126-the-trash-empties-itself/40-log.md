# F126 — log

## Baseline (before the first edit)

Branch `feat/F126-the-trash-empties-itself`, cut from `ff4cfbc8`.

```yaml
cargo test --no-fail-fast:   1391 passed, 0 failed, 53 ignored
application_trash_sweep at the base (tests written first, no change):
  9 red:  past the window, boundary, pictures, open note, exit flush,
          window shortened, purged elsewhere, two devices, unreadable window
  9 green (claims the base already holds: inside the window, unreachable,
          503, restored, deleted by hand once, non-positive windows, a
          restore elsewhere, decodes nothing)
gate greps at the base: "another unit's" hit views.rs:134 and
  application-api.md:451, as the plan expected; the boundary diff empty
```

## What the plan did not foresee

- **The unreadable window cannot be reached through a pass.** With the
  settings record's bytes spoiled, the pass is refused before its end
  by the other readers of that record (the seal's cadence read:
  "the bytes are neither a delta nor a checkpoint of a note"), so an
  application-level test passes whether or not the sweep falls back.
  The claim moved to a unit test in `account/notes.rs` that calls
  `sweep_trash` directly over a file a second connection spoils, with
  a control test that the same arrangement, readable, sweeps.
- **The open note is read before it is skipped.** `CheckedWrite::notes`
  lists an open note by reading it (the kept copy while it describes
  the row, a decode otherwise; `reading` borrows immutably, so the
  copy is neither dropped nor refilled). Skipping it *before* the read,
  as the plan's last Risk put it, needs a walk that leaves open notes
  out, which is a surface change in `keepclone-sync` — not taken
  (Boundaries). The tick guard
  (`a_tick_that_moves_nothing_decodes_the_open_note_not_at_all`) stays
  green, so the read costs no decode on the tick.
- **A present but non-integer `trash_window_days` reads as the week**
  in the sweep too: `Settings::trash_window_days` answers the default
  for absent and wrong-typed alike, and the plan named that reader for
  V5. No device writes a non-integer there; recorded as a finding.
- `SECONDS_A_DAY` moved from `application/notes.rs` into
  `account/notes.rs` beside `trash_window_start`, the one cutoff the
  view, `TrashDueUnder` and the sweep now share (Strategy 3). The
  cutoff saturates rather than overflows: a window read off a settings
  record may be any integer another device wrote.

## Done gate

See `50-result.md` for the counts. `cargo fmt` reformatted four lines
of the new test file and one `use` order in `account.rs`; nothing else.

The pre-commit hook's slice check printed ten "no import goes through
any of its via" notices, all in slices this change does not touch; it
did not block.

Tip of the branch: `7c3850b6` (`763538b9` the code and tests,
`7c3850b6` the doc with `Closes F126`), on base `ff4cfbc8`.
