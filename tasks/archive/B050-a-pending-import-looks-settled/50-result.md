# Result: B050

## Commit

Branch `fix/B050-a-pending-import-looks-settled`, cut from `main` at
74b466f; tip d172a3a5. Two commits (57f93f70, d172a3a5), already made on
the task branch at the lead's instruction and not pushed:

```text
fix(sync): refuse a local edit whose import would wait

merge_edit read only `applied` from the import. An edit exported from a
document shallow at a root the stored row lacks answered Ok and was
dropped whole, or, when part of it applied, rewrote the row with that
part only: a row that looked settled without the edit, with nothing kept
to import again. It now reads `pending` first and refuses with
DocumentError::Refused, so the write's transaction rolls back.
```

```text
doc(sync): say why a local edit's import never waits

The argument that no caller of the engine hands it an edit that waits
lived only in B050's description. It is now a sync.md section bound to
engine.rs and notes.rs, which merge_edit's doc comment points at; and
kind_for no longer says a waiting row waits inside its document, which
B143 made untrue.

Closes B050
```

## Summary

`merge_edit` reads `pending` before `applied`. A local edit whose import
would wait on history the stored row lacks is refused with the existing
`SyncError::LocalDocument(DocumentError::Refused)`; `write_all` and the
other write paths run it inside `storage.transaction`, so the row, its
`due_at` and every other edit of the same call roll back. The early
return on `!applied` is unchanged in behaviour and now means "nothing
applied, nothing waits". Why no caller reaches the refusal today is
written down as a trap in `core/doc/architecture/sync.md`.

Both failure modes the description predicted were reproduced at the
base; Loro answers `pending`, not an error, so the plan's fallback did
not apply.

## Changes

```yaml
core/crates/keepclone-sync/src/engine.rs:
  merge_edit: refuses a pending import before the `applied` check; its
    doc comment says a local edit's import never waits and points at the
    trap; the `!applied` comment says what the return now means
  tests: a_local_edit_that_would_wait_on_history_the_row_lacks_is_refused,
    a_local_edit_that_would_apply_in_part_stores_none_of_it, and their
    helpers (a note taken up on another peer, typed across a horizon and
    compacted between, so its root stands on history the row lacks)
core/crates/keepclone-sync/src/seal.rs:
  kind_for's doc comment: "held or waiting beside it" (D4)
core/doc/architecture/sync.md:
  new section "A local edit's import never waits, and is refused if it
    does", after the B143 waiting-row section, binding engine.rs and
    keepclone-core/src/account/notes.rs
```

## Tests

```text
red at the base (40-log.md has the output):
  ..._wait_on_history_the_row_lacks_is_refused   answered Ok(()), row unchanged
  ..._apply_in_part_stores_none_of_it            row rewritten holding "r" only
after the fix:
  cargo test -p keepclone-sync --lib a_local_edit_that_would   2 passed
mutation (pending check disabled): both fail again, as at the base
cargo fmt --check                               clean
cargo clippy --all-targets -- -D warnings       clean
cargo test --no-fail-fast                       1258 passed, 0 failed,
                                                46 ignored (base 1256 + 2)
grep -n "pending" engine.rs                     1201: if imported.pending {
grep -n "waits inside its" seal.rs              nothing (exit 1)
cairn context engine.rs / notes.rs              both list the new trap
cairn arch check                                10 notices, all "unused"
                                                may_depend_on in slice
                                                meta.yml files this task
                                                does not touch
```

No device step and no live run: nothing a person sees changes.

## Documentation

- `sync.md`: the new trap carries the description's argument in short:
  the shallow export as the only way a local delta waits, why each caller's
  document descends from the row, the fork-reset window and
  `refresh_after`, what widens that window, why a waiting local part has
  nowhere to go, and why the refresh (which reads only `applied`) is left
  alone (D2).
- Left alone: ADR-0028:117 still says a waiting row "waits inside its
  document" (the maintainer's, per the plan); `document.md`'s traps, which
  stay true.

## Deviations

- The two tests went in with the fix in one commit rather than as a red
  commit of their own, so no commit on the branch fails its own tests; the
  red run is in the log.
- The trap names one window the description did not: a refresh after a
  fork reset that fails keeps the reset for the next refresh
  (`refresh_after`'s doc comment), and until then a keystroke merges from
  the session opened before the reset.

## Findings

- A failed `refresh_after` leaves the fork-reset window open until the
  next refresh. Whether a keystroke in that window can export a waiting
  delta depends on where the session's root sits against the reset row;
  after this task such a keystroke is refused loudly rather than dropped.
  No task covers this window: B151 is the view log after the reopen,
  not the failed refresh before it (filed as a finding by the lead).
- ADR-0028:117's "waits inside its document" is the same stale wording
  D4 fixed in seal.rs (D026); the lead fixed sync-loop.md:129 before
  accepting.
- `keystroke_over_a_session`'s `a_tick_costs_the_same_late_in_a_session`
  failed the first baseline run under a load average of 26 (2.28x against
  a 2x bound) and passed alone and in the next full run (T088 owns it): a timing bound
  that a concurrent build on the same machine can break.

## Follow-up

- B136 (put the kept copy back on `!applied`) can now rely on `!applied`
  meaning nothing waits.
