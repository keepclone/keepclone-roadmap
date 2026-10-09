# B099 plan

## Open to veto

Prepared under a lead, with no maintainer in the session. Each row is
the default taken; the task follows it unless the maintainer says
otherwise.

| # | Default taken | Why | The alternative |
| --- | --- | --- | --- |
| 1 | The storage read changes nothing on a status nothing recognises, and the pass goes on | The doc already says so; unreachable, 5xx, refusals and unparsable bodies already change nothing; the byte-cap read (`limits.rs:86-93`) does the same; Keep does not let one failed side call stop the other pictures | Keep the error and rewrite the doc to say an unrecognised answer refuses the pass |
| 2 | One rule for all three callers: the transfer's 507 read, the record pass's room read, the read after an `account_full` push | It is one function with one doc sentence; on the record pass the error also stops the checkpoints a full account may still send | Change only the transfer's caller, and leave the record pass ending in an error |
| 3 | Nothing is recorded: no failed attempt, no flag | The read runs only while the account is full, and full already reads `Broken`, `FreeSpace`, alarm (`application/status.rs:226-273`); a failed attempt would show the person nothing more | Mark the transfer a failed attempt, as a rejected upload does (a new field on `TransferOutcome`, and a record-pass equivalent) |
| 4 | The storage fault is test support only: a second connection to the device's database file adds a SQLite trigger that aborts a chosen write. No code in the shipped engine | It fails through the real SQLite error path; core test support already opens a second connection over the same file (`two_devices.rs:77-81`); the shipped engine gains no seam | A fault-injecting wrapper or `cfg(test)` hook inside `keepclone-storage` |
| 5 | `B092`'s refused-transfer tests keep their claims and move onto the fault; `answer_storage_reads_with` stays for the new tests | The claims (what a refused transfer announces) are still true and still need a way to refuse a transfer | Delete them, since no wire answer refuses a transfer any more |
| 6 | The one new test the fault enables is the claim `B092` left untested: a transfer that fails after a picture landed still announces it | It is the gap `B092`'s result names, and the reason the fault is wanted | Any other mid-pass fault |

## Held for the maintainer

None. No ADR changes: ADR-0035 says nothing about a failed storage
read, and ADR-0032 (revision 2026-09-24) already keeps a full account
its own broken state, out of the failed-attempt rule.

## Analysis

`SyncEngine::storage_answered` (`keepclone-sync/src/push.rs:332-357`)
judges every storage read. It calls `record_answer_of(answer)?`
(`http.rs:138-163`), which returns `SyncError::UnexpectedStatus` for any
status outside 2xx, 401, 426, 429, 5xx and 400/409/413/422. Every other
answer without a usable figure returns `Ok(())` and changes nothing. A
401 or 426 is recorded as the account's state inside
`stop_or_response` (`http.rs:221-246`) before the classifier, and stays.

Callers, all while the account is full:

```yaml
transfer.rs:320  Out::StorageRead -> storage_answered()?; after_upload
                 (after_upload clears the uploads when full, then the
                 downloads run)
pass.rs:368      Out::RoomRead -> room_answered (push.rs:75-90): still
                 full -> fold the queued deltas, push the checkpoints
pass.rs:374      Out::FullRead -> storage_answered()?; delivered (the
                 pull a push's refusals asked for)
```

So today the error costs the transfer its downloads, and the record
pass its checkpoints or its asked-for pull. The person sees no
difference in the status: the account already reads full.

The error is also the only wire answer that ends a transfer in an
error. `limits_answered` swallows everything; `blob_answer` classifies
every status. After the change, only a fault on this device ends a
transfer `Refused`. `B092`'s tests reach that ending through
`answer_storage_reads_with(Some(418))`:

```yaml
keepclone-sync/tests/attachments.rs:623-652
  a_transfer_refused_after_an_upload_still_names_the_upload
keepclone-core/tests/application_sync.rs:2185-2328 (a refused transfer)
  helper a_transfer_refused_at_the_full_account, and five tests
keepclone-core/tests/application_sync.rs:2414-2430
  a_transfer_refused_with_an_error_is_a_failed_attempt
```

Each of these turns green-for-the-wrong-reason or red after the change,
so they need the local fault this task also builds.

How the application reads a transfer step
(`keepclone-core/src/application/transfer.rs:116-185`): it reads
`attachment_standing` before and after each step, and a read that
fails either time counts as "pictures moved" and rebuilds the views.
So a fault that hits a **read** changes which events a refused transfer
raises. The fault must hit a **write**.

## Implementation Strategy

1. **The read.** `storage_answered` treats `UnexpectedStatus` from the
   classifier like any other answer without a figure: it changes
   nothing and returns `Ok`. Every other error still propagates: a
   storage fault in `record_state` (401, 426) or in the cursor
   transaction. The executor picks the shape (a match on the
   classifier's result, or a reader in the style of `limits.rs`'s
   `usable` that still records 401 and 426). It is not matched on the
   error's message.
2. **The doc on the function** says the rule in one sentence: any
   answer that carries no figure changes nothing.
3. **The fault.** One test-support file shared by both test crates,
   the way `keepclone-storage/tests/support/temporary_database.rs` is
   included by `#[path]` into `keepclone-sync` and `keepclone-core`
   test support. It opens a second connection to a device's database
   file and adds a trigger that aborts one kind of write, optionally
   for one address. Devices under test that use it open on a file, not
   `:memory:` (`Device::at` in sync support, `TwoDevices::device_at`
   and a shell over it in core support).
4. **Move `B092`'s tests** onto the fault, one claim each as before.
5. **New tests** for the claims below.
6. **Docs** that name the storage read's failure or the transfer's only
   wire error are made true.

Rejected on the way:

- A `Storage` trait or a wrapper to inject faults: the engine holds a
  concrete `Storage`, and making it generic for a test touches every
  crate.
- A fault on `note_index` or `changed_records` writes: `T093` is
  rewriting the index fill now, and the free at a pass's start writes
  the index; a fault there stops the pass before any picture moves.

## Claims the tests must prove

The executor picks the mechanism and the mutation for each.

```yaml
sync (keepclone-sync/tests):
  S1: a transfer whose upload is answered 507 and whose storage read is
      answered with an unrecognised status goes on - a picture the pass
      owes is downloaded in the same pass, the pass ends Completed, the
      account stays full and the refused picture stays pending.
      Red on today's code.
  S2: a full account's room read answered with an unrecognised status
      ends the record pass without an error, and it pushes what a read
      showing no room would have pushed.
  S3: a push refused account_full whose storage read is answered with
      an unrecognised status ends the pass without an error, and the
      account reads full.
  S4: a transfer refused by a storage fault after an upload committed
      still names the upload (B092's claim, on the fault).
core (keepclone-core/tests/application_sync.rs):
  C1-C5: B092's five refused-transfer claims, on the fault: the stored
      picture's open note announced alone, in order; the 413'd note
      announced and reads TooLarge; a refused transfer that moved
      nothing redraws nothing; no re-announcement of the pass before;
      the activity the stored upload earned stands.
  C6: a transfer refused by a storage fault is a failed attempt and is
      not offline.
  C7: a transfer refused by a storage fault after a picture landed
      raises AttachmentsArrived for that picture, then PassFinished
      Refused.
```

## Files to Modify

```yaml
core/crates/keepclone-sync/src/push.rs:
  storage_answered - the rule and its doc
core/crates/keepclone-sync/src/transfer.rs:
  only if a comment there says the storage read can end the pass
  (Out::StorageRead, TransferMoved's doc); no behaviour
core/crates/keepclone-storage/tests/support/<the fault>.rs:
  new, test support only, included by #[path] like temporary_database
core/crates/keepclone-sync/tests/support/mod.rs:
  include the fault; a device over a file if Device::at does not do
core/crates/keepclone-core/tests/support/two_devices.rs (or mod.rs):
  include the fault; a shell over a file the test can reach
core/crates/keepclone-sync/tests/attachments.rs:
  S1, S4 (B092's test moved)
core/crates/keepclone-sync/tests/server_states.rs:
  S2, S3
core/crates/keepclone-core/tests/application_sync.rs:
  "a refused transfer" section and the failed-attempt test: C1-C7
core/doc/architecture/sync.md:
  "How a status is classified" - the storage read is the exception;
  "A full account" if it says otherwise
core/doc/architecture/application-api.md:
  the paragraph "A transfer pass refused with an error still announces
  what it moved" (about :2299-2316) - its example and the "by
  construction" sentence
core/doc/architecture/attachments.md:
  the 507 row (about :437) if it needs a word on a read that answers
  no figure
```

No other file. No change under `core/bindings`, `mobile/`, `backend/`,
`keepclone-storage/src`.

## Task Checklist

1. Check the assumptions below against the tree; log any that broke.
2. Write S1 and see it red on today's code.
3. Change `storage_answered` and its doc; S1 green.
4. Write S2 and S3.
5. Add the fault support file and the file-backed device and shell.
6. Move `B092`'s sync test (S4) and core tests (C1-C6) onto the fault;
   each still fails if what it guards breaks.
7. Write C7.
8. Fix the docs listed above; grep the tree for any other sentence that
   says the storage read ends a pass, or that a 507 is the way a
   transfer ends in an error.
9. Run the core gates.

## Boundaries

- **Only the storage read's judgement changes.** `record_answer_of`
  and `blob_answer` stay as they are: every other record call keeps
  `UnexpectedStatus` as an error (`sync.md`, "How a status is
  classified").
- **401 and 426 on the storage read are still recorded** as the
  account's state. A storage fault inside the read still ends the pass
  with an error.
- **No new outcome, field or flag.** `TransferOutcome`, `PassOutcome`,
  `TransferMoved` and the status are unchanged (veto row 3).
- **The fault is test support.** Nothing in `keepclone-storage/src`,
  `keepclone-sync/src` or `keepclone-core/src` exists to serve it.
- **The fault hits a write, never a read**, and never `note_index`,
  `note_index_addresses` or `changed_records` (`T093` is changing the
  index fill).
- **`B092`'s claims keep their meaning.** A moved test asserts what it
  asserted, except what only the 507 made true (the full account in
  the failed-attempt test).
- No message, binding or migration change. No change to
  `READ_WHILE_FULL_EVERY_MILLIS` or when the read is due (`B189`'s).
- Do not touch the download stall path (`put_off_stalled`,
  `BodyLost`): it is `B149`'s.

## Definition of done

Product checks the paths imply (`doc/toolbox.md`):

```bash
cd core && cargo fmt --check
cd core && cargo clippy --all-targets -- -D warnings
cd core && cargo test
```

Not the mobile checks or the binding build: no message or binding
changes.

Assumptions about the tree at `4fcbb59f`, to check before the first
edit:

- `storage_answered` is the only place a storage read's answer is
  judged, and its three callers are `transfer.rs:320`, `pass.rs:374`
  and `room_answered` (`push.rs:81`).
- `answer_storage_reads_with` is used only at `attachments.rs:639` and
  `application_sync.rs:2194`.
- After the change, `transfer_answer` returns an error only for a fault
  on this device: `limits_answered` and `blob_answer` turn no status
  into an error.
- The engine's `Storage` is `pub(crate)`; a test reaches the database
  only through its file.
- `TwoDevices::device` opens `:memory:`; `device_at` opens a file.
- `application_full.rs`, which counts storage reads, does not depend on
  the read ending the pass.

## Risks

- **A trigger added on a second connection is not seen by the engine's
  connection.** SQLite re-prepares a statement whose schema changed, so
  it should be. What would show it: a refused-transfer test that
  asserts `Refused` sees the pass complete.
- **The fault fires too early.** A write at a pass's start (the free
  deletes rows) aborts before any picture moves, and the "moved
  before the refusal" claims pass vacuously. What would show it: C1's
  stored note is not announced. Target the write by address, or add
  the fault after the first step.
- **A swallowed answer hides a server that always answers the read
  oddly.** The account then stays full until a read answers with a
  figure, and the status says full throughout. That is what a server
  answering 503 forever already does.
- **A moved test passes for the wrong reason.** Each moved test must
  still fail when the record of what moved is ignored (`B092`'s
  mutations, `40-log.md` of `B092`).

## Shared with other tasks

```yaml
T093 (in progress): core/doc/architecture/application-api.md - T093
  edits "What a reprojection costs", B099 the refused-transfer
  paragraph. note_index.rs is T093's alone: B099 neither edits it nor
  aims a fault at its tables.
T101 (in progress): a core test file of its executor's choosing, which
  may be application_sync.rs; different sections. doc/toolbox.md is
  T101's; B099 adds no command.
B149 (backlog): transfer.rs (B149 the download stall; B099 at most a
  comment), attachments.md (download answers vs the 507 row), sync.md
  (the bounds trap vs the classification paragraph), and the test
  files attachments.rs and application_sync.rs. Both decide which
  transfer endings count as failed: B149 makes a stall neither offline
  nor failed; B099 leaves a local fault failed and not offline. Neither
  depends on the other. B099 lands first: it is core-only with no
  message change, while B149 needs a shell change and a device check.
B189 (backlog): push.rs - when the storage read is due; B099 only how
  its answer is judged.
landed, checked as assumptions: T092 (blobs.rs queries; standing read
  per step), B206 (blob_delete_waits), B147 (missing-history holds).
```

## Device

Not needed. The change is in the core, with no message, binding or
shell change; the core tests drive it end to end.
