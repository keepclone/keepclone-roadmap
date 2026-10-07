# B114 result

## Commit

Committed as `575d0e68` on `fix/B114-sync-now-retries-pictures-too`,
on main `bed70a1f`.

```text
fix(sync): let sync now try every picture again, not only the notes

Sync now ran the record pass alone. A picture whose download was told
"not yet" or stalled sat out its wait, up to an hour for a stall,
whatever the person tapped, and the next transfer came on the
schedule's own time. ADR-0032's 2026-10-06 revision makes the tap the
person's own try.

The tap now ends every picture's wait, keeping its length, so one that
fails again waits twice as long, and makes a transfer due at once. The
core does it, so every shell gets it; the clock sends the transfer from
the schedule it reads after the tap, with no shell code change. A
picture whose bytes did not hash, or refused as too large, is not tried
again. Only Command::SyncNow's doc comment changes in the vocabulary,
so the bindings are regenerated with no shape change.

Closes B114
```

Taken over by the lead's brief: the status changes (`roady task start`,
`roady task review`), the branch base (`5f247661`, not the plan's
`484bc7cb`, then rebased onto `1e4679be` and `bed70a1f`, each with no
conflict) and the
commit, made on
`fix/B114-sync-now-retries-pictures-too` with the maintainer's
permission passed on by the lead.

## Summary

`SyncNow` now does three things before its record pass: the storage
read made due (as before), every picture's wait ended, and the last
transfer's start forgotten, so the schedule names a transfer due at
the clock's now. The plan's V1-V6 were taken as written: the core
makes the transfer due rather than starting it (one `PassFinished`
per command still holds); the 404 wait and the stall wait end,
`refused_blobs` and the too-large mark stay; the return to the front
ends no wait; the button still settles when the record pass is over; a
tap during a transfer starts no second one; `D036` is not folded in.

Where to look: `SyncEngine::end_picture_waits` (`transfer.rs`) and
`sync_now` (`application/record.rs`). The rest is a forward, tests and
docs.

## Acceptance Criteria

Every new core test was run against a mutant to show it can fail: the
two new lines in `sync_now` removed; `end_picture_waits` forgetting the
length (`waited_millis = 0`); and `end_picture_waits` ending nothing and
clearing `refused_blobs`.

```yaml
after SyncNow the next transfer asks for a stalled and a 404'd picture;
after SyncPass, a scheduled transfer or the front, neither:
  facade: the_transfer_after_sync_now_asks_for_every_picture_waited_on
    passes; on the sync_now mutant it fails, left (false, false),
    right (true, true).
    a_transfer_after_anything_but_a_tap_asks_for_no_picture_waited_on
    passes on both: the negative half.
  engine: a_stalled_picture_is_asked_for_on_the_next_pass_once_the_waits_end
    and a_picture_told_not_yet_is_asked_for_on_the_next_pass_once_the_waits_end
    pass; both fail on the end-nothing mutant.
a picture that fails again waits twice its earlier length, both waits:
  a_picture_that_stalls_again_after_the_waits_end_waits_twice_as_long
  and a_picture_told_not_yet_again_after_the_waits_end_waits_twice_as_long
  pass; both fail on the forget-the-length mutant.
bytes that did not hash, or too large, not tried again by a tap:
  ending_the_waits_asks_again_for_no_picture_whose_bytes_did_not_hash
  passes; it fails on the mutant that clears refused_blobs.
  ending_the_waits_sends_no_picture_refused_as_too_large passes; no
  mutant of this method can fail it, since the mark is a blob row the
  method never reads. It pins the claim, not the code.
after SyncNow a transfer is due at once, unless one is in flight; then
the next is due as it ends:
  sync_now_makes_a_transfer_due_at_once_and_a_due_pass_does_not and
  sync_now_while_a_transfer_is_out_makes_the_next_due_as_it_ends pass;
  on the sync_now mutant they fail (5 s after the last start instead of
  now). The second also shows no blob call and no second PassFinished
  while the first transfer is out.
a transfer-only failure the tap's transfer clears leaves Blocked:
  the_transfer_a_tap_makes_due_clears_a_failed_transfer_once_it_ends:
  Blocked and offline before; the schedule names the transfer at now;
  Healthy, not offline, no failed attempt after it. Fails on the
  sync_now mutant at the schedule (5 s later). The status half holds on
  the base too, since an upload has no wait; what the tap adds is when.
the clock sends the transfer a tap makes due at once, through its guard:
  sync_clock_test "the transfer a tap makes due is sent at once, after
  the tap and through the same guard": no TransferPass while the tap's
  SyncNow is held, one after it lands, no time passed. The clock's
  code did not change, so this passes on the base too: it pins the
  shell half, and the core half (the schedule names now) is the facade
  test above.
a refused SyncNow still reaches the snack bar; a transfer that ends
refused is said by the status:
  "a Sync now the core refused reaches whoever tapped" passes
  unchanged. The tap's transfer is sent by the clock's _fire, the same
  path as a scheduled one, which reports through the status
  (sync_clock.dart, _fire's catch); no code changed there.
docs say what the tap does; ADR-0032's built_note and row drop B114:
  application-api.md (command table, the SyncNow paragraph, the
  connectivity paragraph), attachments.md (download answers, the stall
  heading's last two paragraphs), mobile sync.md (diagram, three
  passages, a new one on the spinner), Command::SyncNow,
  CoreSync.syncNow, SyncClock.syncNow, _SyncNowButton.
  grep -rn B114 doc core/doc mobile/doc: one hit, ADR-0032's
  2026-10-06 revision entry ("built by B114, B149, F153"), which
  records the revision and is left as written. The built_note now reads
  "of the 2026-10-06 revision only Sync now's tries are built" and
  names the busy button among F153's missing parts; the README row
  matches the 0032 row `cairn adr list --table` renders.
gates clean, bindings regenerated, cairn adr check clean:
  see Tests.
```

## Changes

```yaml
core/crates/keepclone-sync/src/transfer.rs:
  SyncEngine::end_picture_waits — every entry in wanted_blobs and
  stalled_blobs asked again from now, waited_millis kept
core/crates/keepclone-core/src/account/attachments.rs:
  Account::end_picture_waits, a forward
core/crates/keepclone-core/src/application/record.rs:
  sync_now ends the waits and forgets last_transfer_at before the
  record pass; module doc and fn doc say so
core/crates/keepclone-core/src/application/messages.rs:
  Command::SyncNow's doc comment only
mobile/packages/keepclone_core/lib/src/rust/third_party/keepclone_core/application/messages.dart:
  regenerated: that doc comment, nothing else
core/crates/keepclone-sync/tests/attachments.rs: six engine tests
core/crates/keepclone-core/tests/application_transfer.rs:
  five facade tests and their helpers
mobile/test/sync/sync_clock_test.dart: one clock test
mobile/lib/core/core_sync.dart, mobile/lib/sync/sync_clock.dart,
mobile/lib/sync/sync_screen.dart: doc comments only
core/doc/architecture/application-api.md, attachments.md,
mobile/doc/architecture/sync.md, doc/adr/0032-...md (built_note),
doc/adr/README.md (its row): docs
```

## Tests

```yaml
cargo fmt --check:                       clean
cargo clippy --all-targets -- -D warnings: clean
cargo test --no-fail-fast:               1515 passed, 0 failed, 55
                                         ignored, on the rebased tip
  a_tick_costs_the_same_late_in_a_session failed once under load in an
  earlier full run ("costs 2.03 times the first"), passed re-run alone,
  and passed in every run since
regeneration, twice:                     the md5 of all 9 generated
                                         files identical after both
                                         runs; frb_generated.rs
                                         unchanged; one Dart file's
                                         doc comment changed. Not
                                         rerun after the rebase: main
                                         changed no message file and
                                         no generated file since
                                         5f247661
"randomly pick one" row:                 prints nothing
fvm dart format .:                       0 changed
fvm flutter analyze:                     No issues found
fvm flutter test:                        1814 passed (the new clock
                                         test among them, confirmed by
                                         running its file with the
                                         expanded reporter)
cairn adr check / cairn arch check:      no findings
device:                                  none; the plan names no device
                                         step
```

## Documentation

Updated as listed under Changes. Left alone: `core/doc/architecture/
sync.md` and `doc/architecture/sync-loop.md`, whose *Sync now*
sentences are about the storage read and still true; ADR-0032's
revision entries and ADR-0014 (§6 already says a 404's wait ends when
the person asks to sync, which is now true).

## Follow-up

None. Folded in: `application-api.md`'s schedule paragraph said a
pass's end always names the next five seconds after it started; it now
says a transfer a `SyncNow` arrived during names the next at once.
