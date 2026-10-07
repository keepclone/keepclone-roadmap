# B114 log

## Assumptions, checked at 5f247661 (main's tip; the plan was written at 484bc7cb)

```yaml
SyncNow handled only in application.rs:178 and record.rs:94-99:
  held. The other matches are messages.rs (the variant and two doc
  links) and status.rs's Remedy::SyncNow, a different enum.
last_transfer_at written only in transfer.rs:62 and sync.rs:319, read
  only in schedule_over:
  held (sync.rs:278).
wanted_blobs / stalled_blobs / refused_blobs touched only in
  keepclone-sync's transfer.rs and engine.rs:
  held. keepclone-core reaches refused_blobs only through
  SyncEngine::holds_refused_blobs (engine.rs:911).
Nothing in mobile/lib reads PassFinished; the clock re-reads the
  schedule after every command:
  held. PassFinished appears in doc comments only; _work calls reArm.
B111 is not on main:
  no longer true and no longer matters. B111 landed before 5f247661
  with its own regeneration; this branch is cut after it, so the
  regeneration here starts from B111's generated files.
line numbers:
  transfer.rs moved by about 15 lines since 484bc7cb (owes_download
  is at :743, put_off_stalled at :841). Nothing else the plan names
  moved in a way that matters.
```

## What happened

- `end_picture_waits` sets each wait's `ask_again_at` to the engine
  clock's now and leaves `waited_millis` alone, as the plan says.
  A first draft took `min(ask_again_at, now)`; it changes nothing a
  test can see, so the plain assignment stayed.
- The facade tests went into `application_transfer.rs`, under their
  own heading, rather than a new test file: the arrangement reuses
  that file's helpers (`a_shell_that_has_read_the_cap`,
  `an_open_note_with_a_picture`, `a_transfer_with_its_call_out`).
- The status after a transfer that ended `Unreachable` (A4's "before")
  reads `Health::Blocked` with `is_offline` set, as the plan expected.
- A4's first draft could not fail: it advanced the clock by `CADENCE`
  after the failed transfer, and `CADENCE` equals the 5 s interval, so
  the schedule without the change also named the clock's now. The
  mutant run (`sync_now` without its two new lines) showed it passing;
  the advance was dropped, and the test now fails on that mutant.
- Each new core test was run against three hand-made mutants (the
  `sync_now` lines removed; `end_picture_waits` zeroing the length;
  `end_picture_waits` ending nothing and clearing `refused_blobs`),
  each reverted after its run. The result names which test fails on
  which. The too-large test fails on none: no change to this method
  touches the blob row it reads.
- `cd mobile && fvm flutter pub get` was run once: the fresh worktree
  had no package config, and `fvm dart format .` warned it could not
  resolve `flutter_lints`. It changed no tracked file.
