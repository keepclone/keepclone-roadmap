# T048 — plan

## Analysis

- `Account::retry_refused_attachments` (`account/attachments.rs:247`)
  → `SyncEngine::retry_refused_blobs` (`transfer.rs:200`): download
  waits end, `blobs::clear_too_large_marks` runs one `UPDATE`. It
  returns `()` and marks no open note, unlike `transfer_pass`
  (`mark_open_notes_naming`).
- No `Command` reaches it. `RetryHeld` goes through `write_and_follow`,
  which raises `Local` origins for one named note — the wrong shape.
- A delivery is read from the blob table on every answer (F125), so a
  cleared mark reads `Owed` at once; the events tell open views and
  editors to ask. `transferred()` (`application/sync.rs`) is the order
  to copy: reproject, changed notes, restate.
- *Sync now*: `_SyncNowButton` → `SyncPresence.passNow`, wired in
  `sync_running.dart:54` to `_clock.passNow()`, which `Foreground` also
  calls (`:138`): the closure is the one place that is *Sync now* alone.
  It runs the record pass; the transfer pass follows on the schedule.
- Web: wasm compiles `messages`, not the dispatch; its binding exports
  no command or retry, so nothing there changes.

## Implementation strategy

```yaml
engine:  retry_refused_blobs() -> Result<Vec<String>, SyncError>
         reads the marked addresses and clears them in one transaction;
         the download waits still end, and raise nothing
facade:  retry_refused_attachments() -> Result<Vec<String>, AccountError>
         marks every open note naming a cleared address as changed,
         returns the cleared addresses
command: Command::RetryRefusedAttachments -> Done   (runs-alone message
         change, after F139 and B075: the bindings regenerate)
dispatch: own arm, not moves_the_account; nothing cleared -> (Done, [])
         else last_transfer_at = None, then reproject(Remote),
         changed_notes(Remote), restate()
shell:   CoreSync.retryRefusedAttachments() via doing(); sync_running's
         passNow closure sends it, then _clock.passNow()
```

Rejected: an automatic retry (V1), a refusal when nothing was marked
(V3), `Local` origins (V4), a `SyncClock.syncNow` beside `passNow`.

## Files to modify

```yaml
core/crates/keepclone-sync/: src/transfer.rs, src/blobs.rs (return what
  was cleared); tests/attachments.rs (the call site)
core/crates/keepclone-core/src/: account/attachments.rs (mark, return),
  application/messages.rs (variant), application.rs (arm),
  application/sync.rs (handler)
core/crates/keepclone-core/tests/: attachments.rs, application_sync.rs
core/doc/architecture/: application-api.md (vocabulary, events),
  attachments.md (facade surface, the 413 row)
generated: frb_generated.rs, mobile/packages/keepclone_core/lib/src/rust
mobile/: lib/core/core_sync.dart, lib/sync/sync_running.dart,
  test/sync/sync_running_test.dart, doc/architecture/sync.md
```

## Task checklist

- [ ] Baseline: the core gate and the mobile gate, before any edit
- [ ] Engine and facade return the cleared addresses; facade marks open
      notes; the two crate tests' call sites follow
- [ ] Core tests 1-3 (below) written and seen red, then the variant,
      the arm and the handler; green
- [ ] Core test 4 (the next pass stores / refuses again) green
- [ ] application-api.md and attachments.md state the command, its
      events, the transfer made due, and who sends it
- [ ] Regenerate the bindings; the collision check prints nothing; the
      generated diff names only the new variant
- [ ] Shell: the seam method, the wiring closure, test 5 seen red then
      green; mobile sync.md
- [ ] Both gates; no doc still says no command reaches the retry

## Load-bearing tests (the claim; the mechanism is the executor's)

| # | claim | mutation that must turn it red |
| - | --- | --- |
| 1 | a retry clears the marks and raises `ViewChanged` and `NoteChanged { Remote }` for an open note naming the picture, before `Done`; the card and the note read `Owed`, the status lists no note | drop `changed_notes` from the handler; or drop the facade's marking |
| 2 | the next transfer pass after a retry is due at once, re-uploads, and with the limit raised stores it (`Delivered`) | drop `last_transfer_at = None`; or skip the clear |
| 3 | with the limit kept, that pass's 413 marks it again: `TooLarge`, note id back on the status | have the retry take the row out of pending (confirm it) instead of clearing its mark; or leave the 413 arm's row unmarked |
| 4 | a retry with nothing refused answers `Done`, raises no event and leaves the schedule where it was | drop the empty-guard, so the arm always reprojects and resets the transfer |
| 5 | the shell's *Sync now* sends `RetryRefusedAttachments` then `SyncPass`, in that order; `Foreground` sends no retry | swap the two awaits; or put the retry in `SyncClock.passNow` |

Each seen red first. 1-4 go through `dispatch` in `application_sync.rs`;
the fake server's `set_max_blob_bytes` is the limit.

## Open to veto

| # | default taken | the other way |
| - | --- | --- |
| V1 | a person triggers it: *Sync now* retries once per tap (the old client) | the core retries when the account leaves Full — but a 413 is the per-picture limit, not room; it would retry on nothing that changed its answer |
| V2 | *Sync now* only; no "Retry" on F135's too-large rows | a Retry affordance on the sync screen's too-large list (F135's surface), *Sync now* unchanged |
| V3 | nothing marked answers `Done`, no events | a refusal (`NoRefusedPicture`, like `NoHeldRow`) — *Sync now* sends it every tap, so it would need swallowing |
| V4 | events carry `Origin::Remote`, as the transfer pass that moves the same field | `Local { command_id }` via `write_and_follow` |
| V5 | a cleared mark makes the transfer pass due now (the old client started transfers on the tap) | leave it on the five-second schedule |
| V6 | a refused retry throws out of *Sync now* and the pass is not sent (the button says it) | swallow it and send the pass |

## Boundaries

- Core: one new `Command` variant and nothing else in `Reply`,
  `Failure`, `CoreEvent` or `Status`; no field renamed (the bindings
  trap). `transfer_pass`, the 507/room path and `blobs::pending` do not
  change. No automatic retry anywhere in the core.
- Mobile: `core_sync.dart` gains the seam method; `sync_running.dart`'s
  `passNow` closure is the one call site. Nothing else in `mobile/lib`:
  not `sync_clock.dart`, not `sync_screen.dart`, not the Foreground path.
- `frontend/` is read-only. The wasm binding does not change.
- Generated files only by the generator; never commit, never push.

## Definition of done

```sh
export CARGO_TARGET_DIR={keepclone}/agent2/core/target
cd core && cargo fmt --check                              # clean
cd core && cargo clippy --all-targets -- -D warnings      # clean
cd core && cargo test                                     # all green
cd mobile/packages/keepclone_core && flutter_rust_bridge_codegen generate
cd mobile/packages/keepclone_core && flutter_rust_bridge_codegen generate \
  2>&1 | grep 'randomly pick one' \
  | perl -ne 'my ($k) = /\(key="([^"]+)"/; my %n; $n{$1} = 1 while /"name":"([^"]+)"/g; print "$k\n" if keys %n > 1'
                                                          # prints nothing
cd mobile/packages/keepclone_core && fvm flutter analyze  # no issues
cd mobile && fvm dart format .                            # diff unchanged
cd mobile && fvm flutter analyze                          # no issues
cd mobile && fvm flutter test                             # all green
grep -rn "retryRefusedAttachments" mobile/lib | wc -l     # 2 (seam, site)
```

Touched tests first (`-p keepclone-sync --test attachments`,
`-p keepclone-core --test attachments --test application_sync`), then
the suite. Live tests are not in the gate: a 413 needs a server limit
set by hand, and they belong to no test task.

## Risks

- Generator drift: the generated change names only the new variant.
- F135/F116 (ready) share this slice and seam: the later one rebases.
