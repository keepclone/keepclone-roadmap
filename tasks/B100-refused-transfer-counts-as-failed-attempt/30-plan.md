# Plan — B100

## Analysis

- `SyncState` (`core/crates/keepclone-core/src/application/sync.rs`)
  holds one `last_ending: Option<Ending>`, written by `record_pass`
  (`Finished(outcome)`) and `record_refusal` (`B091`'s classes:
  `Unreachable` → `Finished(Unreachable)`; an answer from the server →
  `Refused { is_offline: false }`; anything else keeps the previous
  ending's offline). `last_attempt_failed()` and `is_offline()` read it,
  and `status_over` (`status.rs`) feeds both into `health_of` as
  `delayed`, which gives `Blocked` and, with no other rung, `SyncNow`.
- `transfer()` (`sync.rs`, after `record_pass`) writes no ending on any
  arm. Its `Err` arm replies `Refused` and raises `transferred()`; its
  `Ok` arm replies `TransferFinished` with `outcome_of(moved.ended)`.
  Both end in `restate()`, so a status that moves raises one
  `StatusChanged` with no new event code.
- `keepclone-sync/src/transfer.rs`, `upload()`: 413 marks the row
  too large (`refused`), 507 records the account full, and
  `BlobExchange::Refused` (any status the blob classifier does not
  read: the backend's 400 `blob_hash_malformed` / `blob_hash_mismatch`,
  a proxy's 403) does nothing — the row stays pending, the pass goes
  on and ends `Completed`, and the next pass sends it again.
- `transfer_steps()` asks the server nothing when no picture is owed
  and none is missing: such a transfer is `Completed` whatever the
  server would have answered.
- The engine's `TransferOutcome` / `TransferMoved` (sync crate) are
  restated by `account::TransferOutcome` / `account::TransferMoved`
  (`account.rs`, the `From` impls near the end); no binding sees any of
  them (`core/bindings` names none).
- `messages.rs`'s field docs are copied into the generated Dart
  (`mobile/packages/keepclone_core/.../messages.dart` carries "Derived
  from the pass"), so a doc edit there is a regeneration.
- Mobile: `sync_words.dart` `_blockedSentence` says "The last sync
  failed. Trying again shortly." when `Blocked` and not offline, and
  "Offline. …" when offline. Both read true for a failed transfer; no
  shell change. `B107`'s "pictures waiting" sentence is independent.

## Implementation Strategy

A second ending, for the transfer, beside the record pass's; both
readers answer with an "or".

```yaml
SyncState:
  last_ending:           the record pass and the flush, as today
  last_transfer_ending:  the transfer pass; None before one has run
last_attempt_failed:     failed(last_ending) || failed(last_transfer_ending)
is_offline:              offline(last_ending) || offline(last_transfer_ending)
refusal classes:         B091's, applied to the slot being written, so a
                         fault on this device keeps *that slot's* offline
```

What a transfer writes into its slot:

| Transfer ends | Written | failed | offline | health (nothing else wrong) |
| --- | --- | --- | --- | --- |
| `Err`, server answered (the 507 + unreadable storage read) | `Refused { false }` | yes | no | `Broken` (the account is full) |
| `Err`, fault on this device | `Refused { previous transfer's }` | yes | unchanged | `Blocked` |
| `Ok(Unreachable)` | `Finished(Unreachable)` | yes | yes | `Blocked`, "Offline" |
| `Ok(ServerUnavailable)` (5xx, 429) | `Finished(ServerUnavailable)` | yes | no | `Blocked` / `SyncNow` |
| `Ok(UpgradeRequired)` / `Ok(SignedOut)` | `Finished(that)` | yes | no | as the account state says (same rule as a record pass) |
| `Ok(Completed)`, an upload refused with an unread status (400, 403 …) | `Refused { false }` | yes | no | `Blocked` / `SyncNow` |
| `Ok(Completed)`, a 413 among the uploads | `Finished(Completed)` | no | no | unchanged: the tile says it (`T048`: permanent) |
| `Ok(Completed)`, a 507 stopped the uploads | `Finished(Completed)` | no | no | `Broken` / `FreeSpace` from the account state |
| `Ok(Completed)`, downloads 404 / 410 / hash mismatch | `Finished(Completed)` | no | no | unchanged: waiting is expected (ADR-0014 §6) |
| `Ok(Completed)`, nothing refused | `Finished(Completed)` | no | no | clears the transfer's part |

The unread-status refusal reaches the core as a new
`rejected: Vec<String>` on `keepclone-sync`'s `TransferMoved` (the
accumulator `upload()` writes, beside `uploaded` and `refused`) and
`TransferOutcome`, and on `account::TransferOutcome`.
`account::TransferMoved` does not gain it: nothing reads it on the
`Err` arm, which counts as failed anyway. When the outcome is not
`Completed` the outcome is written, rejected or not; `rejected`
decides only a `Completed` one.

Rejected on the way:

- **One slot shared by both passes** — a record pass completing five
  seconds after a failed transfer turns health green while the picture
  is still owed, the case the maintainer named.
- **Newest ending wins for `is_offline`** — a transfer with nothing to
  send completes without asking the server, and would clear an
  `Unreachable` record pass's offline on no evidence.
- **A new `PassOutcome` or a `Status` field for the transfer** — a
  message change the shell draws the same, and the runs-alone slot for
  nothing.
- **Counting a 413** — permanent (`T048`), so the status would read
  `Blocked` / `SyncNow` for good, offering a sync that moves nothing.
- **Leaving the unread-status refusal to a follow-up** — it is exactly
  "a photo that never uploads", silently, on every pass.

## Open to veto

| Question | Default |
| --- | --- |
| Which outcomes count | the table above: any non-`Completed` outcome, any `Err`, and an upload refused with an unread status |
| 413, 507, download 404/410/mismatch | not counted |
| Combining with the record pass | two slots, "or" for both flags |
| `is_offline` from a transfer | as a record pass: `Unreachable` sets it, a server answer clears the slot, a local fault keeps the slot's |
| What clears it | the next `Completed` transfer with no rejected upload |
| Remedy for a hash-mismatch upload refused forever | `SyncNow`, as any other failed attempt; a truer `Report` is `U015`'s |
| ADR-0032 | a new dated revision (text below); the first 2026-09-14 revision's sentence is left as written, and the new one says it no longer holds |
| Message / bindings | none |

## ADR-0032 revision (wording to use, dated the day it lands)

> **<date>** — A picture that cannot go up is a failed attempt (task
> `B100`).
>
> The first 2026-09-14 revision kept every failed transfer off health,
> because whatever stopped it was said elsewhere: offline by the record
> pass, a picture too large on its tile, a full account by its own
> state. That holds while the record pass fails the same way, and not
> when only the transfer does — a fault on this device while pictures
> go up, a server that answers the record calls and ends the blob calls
> with a 5xx, or refuses an upload with a status no blob answer reads.
> The notes then read synced, the icon settles, and a photo never
> reaches the account.
>
> So the transfer is an attempt too, beside the record pass rather than
> in its place: each keeps its own ending, and the last attempt failed,
> or the device is offline, while either says so. A completed record
> pass does not clear a transfer's failure; only a transfer that
> completes does. The two exclusions stand for the reasons first given:
> a picture refused as too large is its tile's to say, and permanent,
> so a status failing over it would offer a sync that moves nothing;
> and a full account is its own broken state.

Add the date to the frontmatter's `revised:` list.

## Files to Modify

```yaml
core/crates/keepclone-core/src/application/sync.rs:
  the transfer's ending slot, both readers, the refusal classes over a
  slot, transfer()'s two arms; in-crate tests for the slot rules
core/crates/keepclone-sync/src/transfer.rs:
  TransferMoved and TransferOutcome gain `rejected`; upload()'s
  BlobExchange::Refused arm records the address (NotYetStored stays
  silent)
core/crates/keepclone-core/src/account.rs:
  account::TransferOutcome gains `rejected`, and its From impl
core/crates/keepclone-core/tests/application_sync.rs:
  the load-bearing tests below
core/crates/keepclone-sync/tests/attachments.rs:
  a test that a 400 upload lands in `rejected` and the row stays
  pending; anything that pins an outcome's fields
core/doc/architecture/application-api.md:
  the connectivity sentence ("Offline is derived from the pass"), the
  status facts paragraph ("A pass or flush refused with an error is a
  failed attempt"), and "The events"' refused-transfer paragraph
  ("… answers the record pass and the flush alone")
core/doc/architecture/attachments.md:
  transfer_pass's entry, and the upload-answer list's 400 line
core/doc/architecture/sync.md:
  last_transfer_moved()'s field list
doc/adr/0032-what-the-app-says-about-sync.md:
  `revised:` and the new revision
```

## Task Checklist

- [ ] Baseline: the done gate on the starting commit, recorded in the
      log with its test count.
- [ ] `application_sync.rs`: tests 1-4 below, each seen red on the
      unchanged sources.
- [ ] `sync.rs`: the transfer's slot, the readers, the per-slot refusal
      classes, `transfer()` writing its ending on both arms.
- [ ] `keepclone-sync` `transfer.rs` and `account.rs`: `rejected`;
      test 5 red first, then green.
- [ ] Tests 6-7; the existing too-large, full-account and B091/B092
      tests stay green unchanged.
- [ ] ADR-0032 revision; `application-api.md`, `attachments.md`,
      `sync.md`; `cairn context` on each source file touched, and fix
      any rule it names that the change breaks.
- [ ] Done gate; result with the outcome table as built.

## Load-bearing tests (claims; the mechanism is the executor's)

1. After a completed record pass, a transfer with a picture owed that
   the server answers 503 reads `last_attempt_failed`, not offline,
   `Blocked`, `SyncNow`, and raises exactly one `StatusChanged`.
2. With that failure standing, a record pass that completes leaves
   health `Blocked`; a transfer that then completes reads `Healthy`
   and `last_attempt_failed` false.
3. A transfer with a picture owed while the server is unreachable
   reads `is_offline` and `last_attempt_failed`.
4. A transfer refused with an error (507, then the storage read
   answered 418) reads `last_attempt_failed` and not offline.
5. An upload answered 400 leaves the transfer replying
   `TransferFinished { Completed }`, the picture `Owed`, and the status
   `Blocked` / `SyncNow`, not offline.
6. A transfer with nothing owed and nothing missing, after an
   unreachable record pass, leaves the device offline (the "or" and
   the no-evidence case).
7. In-crate (`sync.rs`): a fault on this device in a transfer keeps the
   transfer slot's offline and does not touch the record pass's.

The log names, per red claim, the line whose removal turns it red
again, as `B091`'s did.

## Boundaries

- **No field of `Status`, `Transfer`, `PassOutcome` or `Reply`
  changes, and `messages.rs` is not edited at all** — its doc comments
  are copied into the generated Dart, so even a comment is a
  regeneration. Not the runs-alone slot.
- `status.rs`'s `health_of`, `loudness_of`, `remedy_of` and the ladder
  do not change: a failed transfer enters through the existing
  `delayed` input only.
- The transfer's reply and events stay as `B092` left them: the `Err`
  arm still replies `Refused` and raises `transferred()`, and it still
  enters no activity.
- `record_pass`, `pass()` and `flush()` keep writing `last_ending`
  exactly as today; B091's tests stay unchanged.
- In `keepclone-sync`, `upload()`'s other arms and the row states do
  not change: a rejected row stays pending, a 413 stays marked, a 507
  still records the account full, `NotYetStored` stays silent.
  `http.rs`'s classifier is not touched.
- The too-large mark and `retry_refused_blobs` are `T048`'s; not
  touched here.
- No `mobile/`, `frontend/` or `core/bindings/` edit.
- The first 2026-09-14 revision in ADR-0032 is not reworded.

## Definition of done

```sh
cd core && cargo fmt --check                            # clean
cd core && cargo clippy --all-targets -- -D warnings    # clean
cd core && cargo test                                   # all green; count above baseline
cairn adr check                                         # no findings
git diff --stat <base> -- core/crates/keepclone-core/src/application/messages.rs core/bindings mobile frontend   # empty
grep -n "the record pass and the flush alone" core/doc/architecture/application-api.md   # nothing
grep -c "task \`B100\`" doc/adr/0032-what-the-app-says-about-sync.md   # 1
grep -n "last_transfer_ending" core/crates/keepclone-core/src/application/sync.rs   # the slot exists
grep -n "rejected" core/crates/keepclone-sync/src/transfer.rs   # the new field and its write
```

Plus every acceptance criterion in `10-description.md`, each ticked in
the result against the test or doc line that shows it.

## Risks

- **A transfer that asks nothing completes.** A test without a picture
  owed passes against today's code for the wrong reason; tests 1-5
  need an owed picture, and each is seen red first.
- **"Or" keeps "Offline" a beat after the record pass reconnects**,
  until the next transfer (five seconds, or at once on `Foreground`).
  Accepted over newest-wins (see the rejected shapes). A reviewer who
  sees it in a device check should read this line.
- **A hash-mismatch picture reads `Blocked` for good** with a remedy
  that does not help. True that it never uploads; the remedy is
  `U015`'s.
- **`answer_every_request_with` answers every call.** A test that runs
  a record pass while it is set tests the record pass too; turn it off
  before the record pass test 2 needs, or add a blob-only seam to
  `keepclone-sync/tests/support/fake_server.rs` if a test needs both at
  once (test support; allowed).
- **Cargo targets are shared** between worktrees: run the gate where
  the lead says, and report failures with their output.
