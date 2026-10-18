# Log — B189

- 2026-10-13 prepared from main a3fd0a86 under a lead, no signal; needs a slot and an own stack for the live row.

## Execution, 2026-10-18 (slot agent3, branch fix/B189-send-at-once-after-freeing-room from 8e50fdce)

Under a lead: the lead set `in-progress`, commits under its permission,
and runs `roady task review`. The slot's `core/target` was cleaned first
(57 GiB), so the first build was cold.

The plan's assumptions, checked at 8e50fdce before the first edit:

- **`last_storage_read` has one stamp, one reader, one forget — held.**
  grep over `core/crates`: stamped only in `push.rs` `storage_request()`
  (now line 388), read only in `push()` (62-64), set `None` only by
  `read_storage_on_next_push()` (380-382) and at construction; the
  other hit, `engine.rs:599`, is `with_policy` moving the field.
- **Both ways into Full read at once — held.** `account_state = Full` is
  written in two places: `push.rs` `record_ack` (325), followed in
  `push_answered` by `storage_request()` parked as `FullRead`; and
  `transfer.rs` `mark_account_full` (1175), whose caller answers
  `AfterUpload::ReadStorage`, which calls `storage_request()` (842-843).
  `http.rs` `record_state` and the rejoin/upgrade paths write only
  `SignedOut`, `UpgradeRequired` or `Ok`.
- **Steps 2 and 3 run before the pull in every Sync, the exit flush
  sends no delete — held.** `pass.rs` `first_step`: `Sync` goes
  `start_blob_deletes(RecordDeletes)` -> `start_record_deletes` ->
  `start_blob_deletes(Pull)` -> `pull_next_page`; `ExitFlush` goes to
  `seal_gate_and_push` or `pull_next_page`, neither through a delete.
- **The fake server's figure drops once a delete is answered — held.**
  `fake_server.rs` `storage()` (1583) sums the live log rows and the
  `Blob::Stored` bytes on each read; `purge()` (1559) removes the rows
  and leaves a tombstone of no content; `delete_blob()` (1004) leaves a
  `Blob::Deleted` marker counting 0.
- **`application_full.rs`'s `TwoDevices` can trash and empty the trash —
  held.** `application_empty_trash.rs` does it with `Command::Trash` and
  `Command::EmptyTrash` through `send`, over the same `two_devices.rs`.
- **Line numbers moved; the code they name did not.** At 8e50fdce
  `blob_delete_answered` is `transfer.rs:716-736`,
  `record_delete_answered` `pass.rs:724-754`.
- **New since a3fd0a86 (B163): `record_delete_answered` has an
  `Exchange::LogRestarted` arm** that restarts the log and pulls from 0.
  It is not a 2xx and frees nothing on this device's word, so it does
  not forget the stamp; the plan's "on `Exchange::Answered`" already
  leaves it out. B167 and B234 touch the transfer's uploads, not the
  delete answers.

During the work:

- **The fake server's `total_bytes()` counts the log's rows only**, while
  its limit and its storage figure count the pictures too. The picture
  test first set the limit to `total_bytes()`: the account was already
  past it, so the read after the picture's delete found room, the push
  was refused `account_full` again, and the pass read twice. The test
  now sets the limit from rows plus stored pictures (`stored_bytes`),
  and `total_bytes` has a doc comment saying what it leaves out.
- **`application_full.rs`'s new setup** uses the trashed note itself as
  the room: limit = what is stored after the trashed note's sync, then a
  new note is refused. The Risk "a limit of zero refuses again" does not
  arise.
- **Picked V6's file name**: `keepclone-sync/tests/freeing_room.rs`, all
  seven engine claims in it (the picture's too), with its own `attach`
  and `unname`, as `deletes.rs` keeps its own.
- **Doc made false by F144 and fixed here**: `core/doc/architecture/
  sync.md`'s "the fold runs ... at most once a minute" now names the tap
  and a taken delete.
- **"Many deletes, one read" has no mutation of this change behind it.**
  The forget is idempotent by construction; reading after each delete
  would need a new parked step, which the Boundaries forbid. The test
  guards against that shape coming in later.
- Tip eec321a7 on `fix/B189-send-at-once-after-freeing-room`, committed
  under the lead's permission; the slot is left detached at it, the
  stack `keepclone-b189` taken down with `-v`.
- 2026-10-18 lead: rebased clean onto 2c0296f1 by the lead (B176 landed; no shared file); tip eec321a7; hashes updated by the lead; the reviewer runs every gate at this tip.
- 2026-10-18 lead, review round 1: exit back (1 finding: no test pins that a picture delete answered 404, 410 or refused leaves the read where it is; the fake server cannot answer a blob delete with anything but 204). Nits: application_full.rs:181 checks neither the reply nor the outcome; mobile sync.md:63 says the floor alone. Gates, five mutations and the live suite rerun by the reviewer on its own stack; every check could run. Tip eec321a7.

## Review round 1

- **Finding (picture delete answered other than 204): fixed.** The fake
  server gains `answer_blob_deletes_with(status)`, in the pattern of
  `answer_pushes_with`: every blob `DELETE` gets that status and deletes
  nothing. New test `freeing_room.rs`
  `a_picture_delete_answered_gone_reads_no_storage_inside_the_minute`
  (full, read 10 s ago, the picture's delete answered 410: 0 storage
  reads, still full, the picture still stored). Mutation M6, the
  reviewer's `_ => true` in `blob_delete_answered`: the test fails,
  reads 2 ≠ 0 (`B189-r2-m6.txt`); reverted.
- **Nit, `application_full.rs`: taken.** The setup also answers the
  trashed note's id; the test asserts the `EmptyTrash` reply
  (`ActedOnNotes`, that note applied, none refused) and the pass's
  outcome `Completed`.
- **Nit, `mobile/doc/architecture/sync.md`: taken.** "Coming back to the
  front ... the once-a-minute floor" now names the exception: a pass
  sending a delete the server takes reads at once. The plan's Boundaries
  list `mobile/` as not edited; this is a doc the change made false,
  edited at the lead's instruction, no code.
- Folded into the one commit (`--amend`, message and footer kept). New
  tip 488d77c4 on 2c0296f1; the slot is detached at it. The live row was
  not rerun (lead: not needed).
- 2026-10-18 lead, review round 2: exit accept (0 findings) at ac6587fd; the reviewer ran the new mutation red and the core suite (2002 passed). Then rebased clean onto 42590a20 by the lead (B190, mobile only); tip 488d77c4; the reviewer reruns the core suites at the new tip.
- 2026-10-18 lead: core suites rerun at 488d77c4 by the reviewer: 2002 passed, 0 failed, 63 ignored; fmt and clippy clean. Accepted.
