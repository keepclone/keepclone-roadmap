# Log — F125

Branch `feat/F125-per-picture-delivery-state`, cut from `72033c8` (main,
carrying B068's `Failure::NoteNotInTrash` and its bindings). Every cargo
run and the generator ran with `CARGO_TARGET_DIR` set to the shared
target under `agent2/core/target`.

## Baseline, before the first edit (2026-09-23)

```yaml
cargo fmt --check:                  clean
cargo clippy --all-targets -D warnings: clean
cargo test:                         877 passed, 0 failed, 39 ignored
codegen generate, twice:            0 tracked files moved
mobile fvm dart format .:           0 changed
mobile fvm flutter analyze:         no issues
mobile fvm flutter test:            964 passed
keepclone_core fvm flutter analyze: no issues
mobile fvm flutter test tool/measure:
  debug library, default paths:     2 passed, 1 failed (core_bridge_test
                                    wants the release second_device
                                    example, which was not built)
  release library + second_device, backend on :8080: 3 passed
```

`tool/measure` opens `core/target/...` relative to the checkout by
default, and this worktree builds into the shared target, so the runs
name the library and the second device by `KEEPCLONE_CORE_LIB` and
`KEEPCLONE_SECOND_DEVICE`, which the toolbox row provides for.

roady warned that the plan is five minutes older than U012's
50-result.md. Read: U012's result points at this plan's V7 shape and
changes nothing in it.

## The shared target serves another checkout's artifacts

Twice, `keepclone-core` compiled against a `keepclone-sync` rlib with
none of this branch's changes (`no Undelivered in the root`, `no field
refused`). A workspace crate's artifact name carries no path, so a
build from another checkout into the same target replaces it, and
cargo's freshness check then passes. Touching this checkout's sync
sources before each run fixed it every time. The same cause showed
once as 17 `keepclone-crypto` vector tests panicking on a missing
vector file (`CARGO_MANIFEST_DIR` baked in by the other build); the
crate is untouched here and passes alone. Every result quoted below
was taken right after a touch.

## Load-bearing tests, each seen red

Each mutation was applied to the finished implementation, the one test
run after a forced rebuild, and the file restored from the WIP commit.

| Test | Mutation | Red at |
|---|---|---|
| `a_picture_attached_here_reads_owed_on_its_card_and_in_its_note` | `attachments_of` sets `delivery: Delivery::Delivered` for every entry | card: left `Delivered`, right `Owed` |
| `a_picture_the_account_stored_reads_delivered_and_the_pass_says_so` | `Account::transfer_pass` no longer calls `mark_open_notes_naming` for either list | the `NoteChanged { Remote }` assertion |
| `a_picture_refused_as_too_large_reads_too_large_and_leaves_health_alone` | (a) `blobs::undelivered` files a refused row under `owed` (`if row.too_large && false`) | card: left `Owed`, right `TooLarge` |
| same | (b) `notes_with_refused_attachments` answers empty whatever the probe says (`\|\| true`) | left `[]`, right `[note id]` |
| `a_picture_another_device_added_reads_delivered_before_it_is_here` | `delivery_of` falls through to `Delivery::Owed` for a hash with no row | left `Owed`, right `Delivered` |
| `a_cleared_too_large_mark_reads_owed_on_the_next_answer` (`tests/attachments.rs`, account level) | `undelivered_attachments` keeps its first answer in a thread-local and returns it thereafter | the `owed` assertion after the retry |
| `a_pass_that_downloads_one_picture_raises_one_arrival_naming_it` | (a) the event names every hash every note names | left two hashes, right the one landed |
| same | (b) the arrival pushed after `restate()` | the order assertion `view < note < arrival < summary` |
| `a_pass_that_downloads_nothing_raises_no_arrival` | the event raised unconditionally (`if true`) | arrivals not empty |
| `the_outcome_names_the_address_a_413_refused_and_the_one_it_stored` (sync crate) | `upload()` pushes a 413's address onto `addresses` (uploaded) | left both addresses, right the stored one |

The event order the plan fixes (views, open notes, arrivals, status) is
pinned by the second assertion of the one-download test: it finds the
card's `ViewChanged`, the open note's `NoteChanged`, the arrival and
`StatusChanged` in one pass and requires them in that order.

## Where the plan's facts were short

Three files the plan did not name had to change. Each is the same
mechanical consequence of a field or variant the plan adds, and none
widens the scope.

- `mobile/test/sync/status_fixture.dart` builds a `Status`, so V7's
  `notes_with_pictures_too_large` is a required argument there too. The
  plan's analysis listed the `CardAttachment` sites only. The fixture
  gains the parameter, defaulting to empty. `cairn context` on it was
  run just after the edit rather than before; nothing binds the path
  and no trap aims at it.
- `core/crates/keepclone-core/tests/application.rs` compares a whole
  `CardAttachment` literal, which now needs `delivery`. The picture in
  that test was sealed on the device and never transferred, so the
  literal says `Owed`. The stale shared artifacts hid this from the
  first builds; clippy over freshly touched sources found it.
- `core/bindings/flutter/src/third_party/keepclone_core/application/messages.rs`
  needs a `#[frb(non_opaque)]` stub per vocabulary enum, which
  `tests/vocabulary_stubs.rs` enforces. `Delivery` is a unit enum and
  crosses without one, so the line changes nothing generated: two runs
  of the generator after it moved 0 tracked files. It is a hand-written
  stub file, not `api.rs`.

`UndeliveredAttachments` is re-exported from `keepclone_core` beside
`TransferOutcome`, because a public `Account` method returns it. The
generator's collision check (the toolbox's `randomly pick one` line)
prints nothing.

## The baseline's test count was not this tree's

The baseline `cargo test` said 877 passed and 39 ignored, 916 in all.
After the change, `cargo test -- --list` lists 918, with all eight new
tests among them, and `#[test]` attributes number 876 at `72033c8`
against 884 now. So `72033c8` holds 910, and the baseline run counted
six tests that one of the other checkout's stale binaries carried. The
final count below was taken with every `.rs` under `core/crates` and
`core/bindings` touched first.
