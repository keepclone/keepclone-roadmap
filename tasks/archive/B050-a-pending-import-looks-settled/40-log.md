# Log: B050

## Baseline (branch point 74b466f, core target of the main checkout)

```text
cargo fmt --check                               clean
cargo clippy --all-targets -- -D warnings       clippy-exit 0
cargo test (first run)                          test-exit 101:
  keystroke_over_a_session a_tick_costs_the_same_late_in_a_session FAILED
  "the tick 8.27 ms -> 18.81 ms ... costs 2.28 times the first"
  load average 26 (T027's review gate running on the other target)
cargo test -p keepclone-core --test keystroke_over_a_session (alone)
  test result: ok. 2 passed; 0 failed; 6 ignored
cargo test --no-fail-fast (second run)          test-exit 0
  1256 passed, 0 failed, 46 ignored, over 80 test binaries
```

The timing test is load-sensitive, not broken at the base: it passes alone
and in the second full run. `cargo test` stops at the first failing
binary, so the first run's count is not a baseline; the second is.

## Red at the base (step 2)

Loro answers `pending`, not an error: the reproduction the plan was unsure
of holds, so the fallback does not apply. The shape: the row is a note
written on the engine's peer; the edited document is that row taken up on
another peer, "a" and "b" typed, "c" a day later, and compacted between
(`Document::compact_to`), so its root is "b" and "a" is history the row
lacks. The partial variant also takes in a third peer's "r" typed on the
row's own history, stamped after the horizon, so it stays above the root
and exports on its own.

```text
test engine::tests::a_local_edit_that_would_wait_on_history_the_row_lacks_is_refused ... FAILED
  panicked at crates/keepclone-sync/src/engine.rs:1532:9:
  answered Ok(())
    (the row's text, bytes and due_at are unchanged: the edit is dropped
     and the write says it succeeded)
test engine::tests::a_local_edit_that_would_apply_in_part_stores_none_of_it ... FAILED
  panicked at crates/keepclone-sync/src/engine.rs:1529:9:
  assertion `left == right` failed: the row's text moved
    left: "r"
   right: ""
    (the row is rewritten holding the third peer's "r" only; "abc" is lost)
test result: FAILED. 0 passed; 2 failed; 0 ignored; 0 measured; 7 filtered out
```

## Gate (after the fix)

```text
cargo test -p keepclone-sync --lib a_local_edit_that_would
  test result: ok. 2 passed; 0 failed; 0 ignored; 0 measured; 7 filtered out
mutation, `if false && imported.pending`: both FAILED again, with the base's
  messages (answered Ok(()); left: "r" right: ""); reverted
cargo fmt --check                          fmt-exit 0 (after one rustfmt
                                           reflow of a test helper)
cargo clippy --all-targets -- -D warnings  clippy-exit 0
cargo test --no-fail-fast                  test-exit 0; 1258 passed,
                                           0 failed, 46 ignored, 80 binaries
grep -n "pending" engine.rs                1201:    if imported.pending {
grep -n "waits inside its" seal.rs         (nothing; exit 1)
cairn context engine.rs                    A local edit's import never
cairn context notes.rs                     waits, and is refused if it does
                                           (both)
cairn arch check                           10 findings, all `unused`
                                           may_depend_on notices in
                                           core/doc/slices, which this
                                           task does not touch
```

`LoroDocument` has `export_local`, `from_local`, `version`, `export_delta`,
`import` and `compact_to` through both `Document` and `SyncSurface`, and
engine.rs's test module sees both, so the helpers call them as
`Document::...`.

## Lead, before accept
- The lead amended the tip in agent1 (28831676 -> d172a3a5): doc/architecture/sync-loop.md:129 says a pulled change waits beside the record, not inside its document; the result no longer points the failed-refresh window at B151 and names T088 for the timing guard.
