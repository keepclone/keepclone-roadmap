# D035 — result

## Commit

```text
doc(sync): say a purged note's refusals follow the step, not a queue

The comment on the purged-note editor test said a read or keystroke
"queued behind the pass" is refused. Commands are served while the
record pass is out, so nothing waits behind it; what is refused is a
read or edit after the step that applied the note's tombstone, as
application-api.md says. The comment takes the page's terms and names
the application_record.rs test that pins both sides of the step.

Closes D035
```

Committed as 73d5fb79 (rebased by the lead onto main d666ebff as 7a9a5061) on `doc/D035-purged-note-test-comment-on-refusals`
by this session, with the permission the lead passed on; not pushed.

## Summary

One doc comment in `core/crates/keepclone-core/tests/application_rows.rs`,
above `an_editor_open_on_a_note_purged_elsewhere_is_told_it_moved_then_refused`.
It said the refusal applies to commands "queued behind the pass"; it
says the step that applied the tombstone dropped the session, so a read
or keystroke sent after that step is refused. It points at
`application_record.rs`'s
`a_keystroke_after_the_step_that_purges_its_note_is_kept_nowhere` for
both sides of the step (V1, the lead's decision). No code changed.

## Acceptance Criteria

- **No queue behind the pass; the refusal follows the step; pointer to
  the companion test.** `git diff -U0` grepped for `queued`, `no
  longer`, `used to`, ` now`: the one match is the removed line (`-///
  keystroke queued behind the pass ...`); on the base the same grep of
  the file finds it at line 333. The new text reads "the step that
  applied its tombstone dropped its session. So a read or a keystroke
  sent after that step is refused as not open". The cited test name
  matches `application_record.rs:543` exactly (`grep -rn` of the name
  finds that one definition).
- **No assertion changes.** The diff is 4 removed and 7 added lines,
  every one starting `///`, all within lines 331-338; the test body is
  untouched.
- **fmt, clippy clean; the test passes.** `cargo fmt --check`: no
  output. `cargo clippy --all-targets -- -D warnings`: finished, no
  warnings. `cargo test --no-fail-fast`: 1504 passed, 0 failed, 55
  ignored; `an_editor_open_on_a_note_purged_elsewhere_is_told_it_moved_then_refused ... ok`.

## Changes

- `core/crates/keepclone-core/tests/application_rows.rs`: the doc
  comment above the purged-note editor test, in the page's terms.

## Tests

```yaml
cargo fmt --check: clean
cargo clippy --all-targets -- -D warnings: clean
cargo test --no-fail-fast: 1504 passed, 0 failed, 55 ignored
cairn arch check: no findings
cairn adr check: no findings
cairn context (the test file): binds ADR-0038; no traps; D035 the only task
```

## Documentation

`application-api.md` deliberately not edited (Boundaries; it is already
right, and B111 edits it).

## Steps the lead took over

The branch base (`main` at 327f6ab2), the commit (with the maintainer's
permission passed on), and every status change: `roady task start` and
`roady task review` were not run; the lead moves the board.

## Follow-up

None.
