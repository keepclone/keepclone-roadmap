# B179 plan

## Open to veto

Prepared under a lead at main `494b8963`, with no maintainer in the
session. Each row is the default taken; the task follows it unless the
maintainer says otherwise.

| # | Default taken | Why | The alternative |
| --- | --- | --- | --- |
| 1 | **The upload out is stopped by cancelling the whole transfer pass** (`cancel_transfer`, `PassFinished { Cancelled }`); the schedule names the next transfer, due at once when the cancelled one started 5 s or more before | The cancel path exists and is tested end to end, binding included (`actor.rs` `a_cancelled_passs_call_is_dropped_and_never_answers`). What the pass had not reached stays owed and goes in the next pass, at most 5 s later | Drop only the call and step the same pass to its next call. Keeps the pass's downloads going without a 5 s gap; needs a new engine step and a second ticket rule beside the cancel |
| 2 | **"Removed" means this device owes a delete of the address**: `blob_deletes` holds it, whether or not a wait holds the delete back | One read by primary key. Every act that queues a delete has just found no note naming the address (Context). A wrong stop costs one upload sent again whole; the row stays pending and nothing is lost | "No note names it": a walk of every note on each command while an upload is out |
| 3 | **The check runs after every writing command and every record step**, and only while the transfer's call out is an upload | Covers each act that queues a delete: a removal, delete forever, emptying the trash, keep-the-copy (commands) and a pulled tombstone (a record step). The upload gate makes it free the rest of the time | Only after `RemoveAttachment`. Smaller; a note deleted forever, here or elsewhere, keeps sending its picture |
| 4 | **A queued upload not sent yet is skipped once its address owes a delete**, read in the step that would send it | The same waste as the upload out, one call later: a pass planned before the removal still holds the address | Leave the queue: the upload goes and is answered 410, or stored and then deleted |
| 5 | **Every removal still sends its `DELETE`**, also for a picture that never went up | A dropped PUT whose body was all sent may have been stored; the delete covers it, and the marker counts no bytes (ADR-0014 §5). Knowing that no PUT was ever sent needs a new column | Skip the delete when no PUT was sent. Saves one bodiless request per such removal |
| 6 | **The line's rule is unchanged**: a removed pending row counts as undelivered until its delete is answered and the next transfer pass frees it | With the upload gone, a transfer pass is due every 5 s, so the row leaves at most about 5 s after its delete (arithmetic). The removal's own edit is owed until the same record pass pushes it, so the line is rarely true on this row alone | Mark the row deleted on the account when its delete is answered (`blobs::settle_delete`), or leave rows with a delete owed out of `owes_uploads`. Either clears it up to 5 s sooner and edits `blobs.rs`, which `F153` also edits |
| 7 | **A removal that arrives from another device as an edit is not watched**; that upload runs on and is answered 410 | ADR-0014 §5: applying a version deletes nothing, so no delete is owed here and the predicate (row 2) cannot see it. Rare: another device must remove a picture this device has not finished sending | Walk the notes after every applied page while an upload is out |
| 8 | **A failed read in the check leaves the upload running**, as today, and raises nothing | The read is of this device's own database; the command's other reads meet the same fault and say so. The upload ends on its own and loses nothing | Cancel on a failed read |
| 9 | **A device step is required**: one run of U018 step 7 at 16 kbit/s | The symptom was seen only on a device, its cause was never logged, and the screen's settling is the person's view of the fix | No device step: the core tests and the binding's own test only |
| 10 | **No ADR is edited** | ADR-0014 §6 already says "a device only uploads a blob some note still names"; this holds the transfer to it for an upload under way. §5's deletes and §7's order are unchanged | A revision entry in ADR-0014 naming the cancel |
| 11 | **(execution) A picture a note names again while its delete is still owed is not sent either**, until the delete has gone; the engine test `a_picture_named_again_before_the_free_is_kept_and_still_uploaded` now says so (`..._while_its_delete_is_owed_is_kept_and_not_sent`) | Row 2's predicate reads no notes. The owed delete goes all the same (`owed_deletes` reads no notes either), so an upload ahead of it is deleted right after: the account ends with a marker either way, and the later upload is answered 410, which leaves the row `DeletedOnAccount` rather than `Confirmed` over a deleted picture | Skip only addresses whose delete was queued after the pass's free: one more set on the plan, and the upload ahead of the delete still goes |
| 12 | **(execution) The two doc lines B167 rewrites are edited in a commit of their own** (the cancel list in `attachments.md`, the slot table's cancelled row and the sentence after it in `application-api.md`) | The main commit then rebases onto B167 without a conflict; the second conflicts by design and is resolved by keeping B167's wording and adding the removal | Leave the lines alone until B167 lands: the docs would say less than the code until then |

## Held for the maintainer

None. No row above breaks a written rule, is hard to undo or reaches
past the transfer.

## Analysis

What happens at `494b8963` when a picture is removed while it goes up:

```yaml
command: Command::Edit { RemoveAttachment } -> Application::write_and_follow
  (application.rs:246-279) -> Account::remove_attachment
  (account/attachments.rs:167-191) -> SyncEngine::write_note_removing_blob
  (engine.rs:903-937): the edit merged, and queue_delete when no note
  names the address. The row stays Pending with its bytes
other acts queueing a delete: Command::DeleteForever and EmptyDueTrash
  (checked.rs tombstone, Owed::OnceTheNoteIsDeleted, with a wait);
  KeepCopyContent (checked.rs copy_onto_note); a pulled tombstone in a
  record step (apply.rs:283, Owed::Now)
transfer in flight: application/transfer.rs InFlight { command_id,
  ticket, request, uploading }; the engine's TransferPlan.out is
  Out::Upload { address, sent_at } (keepclone-sync transfer.rs:226-237)
  and its queue `uploads` was read at transfer_start (284-315)
nothing reads the removal: transfer_cancel (353-355) is reached only from
  cancel_transfer (application/transfer.rs:98-107), whose callers are
  shell_lifecycle (application/sync.rs:339) and Session::closing
  (session.rs:550)
next_upload (transfer.rs:425-440): sends any queued address whose bytes
  are held; a removed pending row keeps its bytes (free_unnamed keeps a
  pending row with a delete owed, blobs.rs:497-515)
the binding: follow_the_calls (core/bindings/flutter/src/actor.rs:
  433-464) runs after every dispatch and arrival and aborts a call whose
  ticket calls_in_flight (calls.rs:238-242) no longer names: a cancel
  stops the bytes
the schedule: no transfer is named while one is in flight
  (application/sync.rs schedule_over); next_transfer_at is
  last_transfer_at + 5 s otherwise
the status: activity Uploading while the transfer's call out is a PUT
  (sync.rs:145-156); has_undelivered_work = queued || owes_edits ||
  owes_uploads (account.rs:416-422), owes_uploads = any Pending row
  (engine.rs:1149-1152)
```

Today's tests pinning the old behaviour
(`core/crates/keepclone-core/tests/application_transfer.rs`):

```yaml
a_note_deleted_forever_while_its_picture_goes_up_converges (508-543):
  asserts the held call's arrival ends the pass as a Transfer. Breaks:
  the delete forever cancels the pass first
a_picture_removed_while_it_goes_up_is_deleted_after_it_lands (545-570):
  polls the held call after the removal, so the fake server stores the
  PUT, and asserts the account deletes it after. Its claim (stored, then
  deleted) still holds as "stored before the removal"; the arrival now
  writes nothing
```

A call in these tests is held by not polling it: the fake server answers
a call when it is polled (the file's module doc). A dropped call is one
never polled, which is what the binding does.

## Implementation Strategy

```text
SC  the transfer's upload out, against a removal

  Upload out (address A) ──command or record step queues delete of A──▶
      check: transfer's call out is a PUT, and blob_deletes holds A
        yes ──▶ cancel_transfer: plan forgotten, ticket no longer named,
                binding aborts the call, PassFinished { Cancelled }
                ──schedule──▶ next TransferPass: free keeps A (delete
                owed), upload skips A (no note names it), rest goes on
        no  ──▶ unchanged (another picture removed, a keystroke)

  queued upload B, not sent ──removal of B──▶ next_upload skips B
```

- **Engine** (`keepclone-sync`): one read, "does this device owe a
  delete of this address" (`blob_deletes`, by primary key), used twice:
  in `next_upload`, inside the transaction that reads the bytes, so a
  queued address that owes a delete is skipped; and in a new public
  method answering whether the transfer's call out is an upload of such
  an address. The executor names both.
- **Facade** (`Account`): a pass-through for that method, beside
  `transfer_cancel`.
- **Application**: one function in `application/transfer.rs` that, when
  `self.sync.transfer` is uploading and the account answers yes, calls
  `cancel_transfer` and hands back its events; a failed read hands back
  none (row 8). Called from `write_and_follow` after a write that was
  not refused, and from `after_record_step` after the step. In both the
  cancel runs before the status is restated, so the restated status no
  longer reads `Uploading` for this call. The transfer's
  `PassFinished { Cancelled }` comes after the step's or command's other
  events, and before the record pass's own `PassFinished` when the same
  step ended that pass.
- **Docs**: what a removal does to an upload in flight, where each
  reader already looks (Files to Modify).

Rejected on the way:

- **Only stop the line counting the row** (the description's first open
  question): the bytes still go, the activity still reads `Uploading`
  and every other picture still waits behind it.
- **Cancel inside the engine on the removal's write**: the engine cannot
  drop the binding's call; only the application's ticket does.
- **A shell-side rule**: the shell does not know which address is out.

## Claims the tests must prove

The executor picks the mutation for each. K1-K4 and K6 are red at the
base; K5 and K7 pin what does not change.

```yaml
K1: a picture removed from its open note while its upload is out: the
  removing command's events end with the transfer's PassFinished
  { Cancelled }; the status it restates does not read Uploading; the
  upload's ticket is no longer among calls_in_flight; after the next
  record pass the account holds a marker and no bytes at the address,
  the dropped call never having been polled
K2: a note deleted forever here while its picture's upload is out: the
  DeleteForever command cancels the transfer as in K1, and the account
  ends with a marker and no bytes once the server has taken the note's
  delete (replaces a_note_deleted_forever_while_its_picture_goes_up_
  converges)
K3: another device deletes the note forever while this device's upload
  of its picture is out: the record step on this device that applies
  the pulled tombstone cancels the transfer, and the account ends with
  a marker and no bytes
K4: two pictures owed, the first's upload out, the second removed: when
  the first's answer comes, the pass sends no PUT for the second, ends
  as a transfer that uploaded one, and the second's address is on the
  account only as a marker
K5: no false stop: a keystroke, the removal of a picture other than the
  one going up, and a removal while a download is out each leave the
  call out waited on, and the pass ends as a transfer
K6: the line: after K1's removal, with the dropped call never answered,
  the record pass that carries the removal and the next transfer pass
  leave has_undelivered_work false and notes_with_pictures_owed empty
K7: bytes the server stored just before the removal (the call polled to
  its arrival, the arrival handed in after the removal): the late
  arrival writes nothing, and the next record pass's delete leaves a
  marker (keeps a_picture_removed_while_it_goes_up_is_deleted_after_it_
  lands's claim)
kept: B206's tests (a delete held by a wait) stay green: a stop of an
  upload whose note later comes back costs one upload sent again, and
  the picture goes up on a pass after the return
```

## Files to Modify

```yaml
core/crates/keepclone-sync/src/blobs.rs:
  the read "a delete of this address is owed" (blob_deletes by key)
core/crates/keepclone-sync/src/transfer.rs:
  next_upload skips an address that owes a delete; the new public
  method on the upload out; transfer_start's doc ("an address a note
  dropped is answered 410 ... or stored and freed by the next free"
  now says what holds); owed_uploads' and next_upload's docs
core/crates/keepclone-core/src/account/attachments.rs:
  the pass-through, beside transfer_cancel
core/crates/keepclone-core/src/application/transfer.rs:
  the stop function; the module doc (what ends a pass); cancel_transfer's
  doc (who calls it)
core/crates/keepclone-core/src/application.rs:
  write_and_follow calls the stop
core/crates/keepclone-core/src/application/record.rs:
  after_record_step calls the stop
core/crates/keepclone-core/tests/application_transfer.rs:
  K1-K3, K5-K7; the two tests in Analysis rewritten; the module doc
core/crates/keepclone-sync/tests/attachments.rs: K4, if the executor
  proves it at the engine; otherwise in application_transfer.rs
core/doc/architecture/attachments.md:
  "The facade's surface", remove_attachment: the upload out is dropped
  "The transfer runs beside the flush": a heading stating "A removal
    stops its picture's upload", a trap block binding
    application/transfer.rs and keepclone-sync transfer.rs, and why
    (row 2's predicate, what a wrong stop costs)
  "One transfer pass is in flight ...": the list of what cancels a pass
  "The free reads the notes ...": "an upload of a picture a note
    dropped is stored and freed by the next free, or answered 410" now
    holds only for a removal another device made (row 7)
core/doc/architecture/application-api.md:
  PassFinished (about :2266-2275): a writing command or a record step
    may raise the transfer's Cancelled, and where it comes in the order
  the slot table's "cancelled (Background, GoingAway, sign-out)" row
    and the sentence after it (about :1400-1407)
```

No other file. Nothing under `mobile/`, `backend/`, `frontend/`,
`core/bindings` (no regeneration), `keepclone-storage`; no
`messages.rs`, no `Cargo.toml`, no migration, no ADR.

## Task Checklist

1. Rebase onto main after each task in "Shared with tasks in flight"
   that has landed; check the assumptions below; log any that broke.
2. K1-K4 and K6 written and red at the base; K5 and K7 green.
3. The engine's read, `next_upload`'s skip and the upload-out method;
   K4 green.
4. The facade pass-through and the application's stop, called from
   `write_and_follow` and `after_record_step`; K1-K3 and K6 green.
5. The two tests in Analysis rewritten (K2, K7); K5 and B206's tests
   green.
6. Docs: `attachments.md`, `application-api.md`, and the doc comments
   named above. Grep `core/doc`, `doc/` and `mobile/doc` for any other
   sentence saying an upload of a removed picture is sent, stored and
   freed, or answered 410; fix it in the same pass. One in an ADR stops
   the task and goes to the lead.
7. The core gate.
8. The device step; its numbers into the result.
9. `50-result.md`.

## Boundaries

- **The line's rule is not touched**: `has_undelivered_work`,
  `owes_uploads`, `blobs::undelivered`, `blobs::pending` and
  `free_unnamed` keep their meaning (row 6). `blobs.rs` gets one read
  and nothing else; `F153` edits the same file.
- **Every delete still goes**: `queue_delete`, `owed_deletes`,
  `start_blob_deletes`, `blob_delete_answered` and `settle_delete` are
  unchanged (row 5).
- **`cancel_transfer`, the ticket guard and `calls_in_flight` are used,
  not changed.** The binding is not touched; if a test shows the call
  not dropped, that is a finding to stop on.
- **`SyncNow` still does not cut a transfer off** (`record.rs` sync_now:
  "an upload half sent would be lost"). Only a removal does.
- **`shell_lifecycle` and `Session::closing` are not touched**; what a
  departure does to an upload is `B167`'s.
- **No download is stopped**, a drawing's parked one included
  (`B178`'s area).
- **No new `Command`, `Reply` or `CoreEvent`, and no field on one.**
  `messages.rs` is `F153`'s in flight.
- **`RequestBounds` and the transfer budget are not touched.**
- **Nothing reads the notes for the check** (row 2): no walk per
  command.
- **Nothing in the shell.**

## Definition of done

Product checks, from `core/` (`doc/toolbox.md`):

```bash
cd core && cargo fmt --check
cd core && cargo clippy --all-targets -- -D warnings
cd core && cargo test --no-fail-fast
```

No mobile gate: nothing under `mobile/` changes. The device step needs
the core cross-built and the APK installed by their `doc/toolbox.md`
rows.

**The device step** (emulator, a backend of the executor's own, not
the shared `:8080`; the link shaped with `tc` under `adb root` on the
interface `adb shell ip route get 10.0.2.2` names — `wlan0` while
Wi-Fi is on, not `eth0`, as `B167`'s plan records from `D048`). Shape
it to 16 kbit/s as U018 step 7 did. Attach a picture large enough to
be out for over a minute at that rate (about 120 KB or more,
arithmetic), and delete it from the note within about 10 s. Claims:

- the account holds no bytes at the address: a `GET` of it answers
  410, or the server's blob table holds only a marker;
- the sync screen reads "Everything is synced" within about 15 s of
  the deletion (row 9; the description's arithmetic). Record the
  seconds it took and the frames, as U018 did.

Assumptions about the tree, to check after the rebase:

- `cancel_transfer` is called only from `shell_lifecycle` and
  `Session::closing` (plus `B167`'s departure rule, if it has landed).
- Every writing command that can queue a blob delete goes through
  `write_and_follow`: `Edit` (RemoveAttachment), `DeleteForever`,
  `EmptyDueTrash`, `KeepCopyContent`.
- `queue_delete`'s callers are `write_note_removing_blob`,
  `queue_deletes_of_note` (tombstone here, pulled tombstone, checked
  paths) and `copy_onto_note`, each after finding no note naming the
  address.
- `InFlight::uploading` is true exactly when the transfer's call out
  is a blob `PUT`.
- The fake server in `tests/support/two_devices.rs` acts on a call only
  when it is polled.
- No Dart code reads `PassFinished` (`mobile/lib/core/core_sync.dart`).

## Risks

- **A stop the predicate gets wrong.** A delete held by a wait for a
  note deleted here whose delete the server then refuses: the note
  comes back naming the picture, and the upload goes again whole on a
  pass after. Shown by B206's tests and K-kept. Nothing is lost.
- **Two `PassFinished` in one record step**, the transfer's
  `Cancelled` and the record pass's end. The order is the plan's
  (Implementation Strategy); `application-api.md` says it. A shell
  reads neither today.
- **One extra read per command while an upload is out.** A primary-key
  lookup; not measured. If `tests/keystroke_over_a_session.rs` or
  another timing test moves, that is the place it shows.
- **A queued upload skipped by `next_upload` while its delete is held
  by a wait** (a note deleted here): the same as the stop above, one
  pass later.
- **At 16 kbit/s the edit and the delete share the link with nothing
  else once the upload is dropped**; if the screen still takes far
  longer than 15 s on the device, record it, and say which of the
  record pass or the transfer held it.

## Shared with tasks in flight

```yaml
order assumed: F153, B166, B178, B167, then B179 (the milestone's
  order, B165 held by RFC010). B179 rebases onto each one's landing
  hash before step 1, and again before any step that edits a file it
  shares with one that lands meanwhile
F153 (review, branch feat/F153-sync-screen-says-what-is-missing, tip
  5f38c737):
  shared: keepclone-sync blobs.rs (F153 BlobsNotOnDevice, not_on_device,
    read_apart; B179 one new read), transfer.rs (F153 Stall,
    put_off_stalled, end_picture_wait; B179 next_upload and a new
    method), account/attachments.rs (F153 missing_attachments,
    end_picture_wait; B179 a pass-through), tests/application_
    transfer.rs and keepclone-sync tests/attachments.rs (both add
    tests), attachments.md and application-api.md (other sections)
  assumes: lands first; its status fields (notes_with_pictures_not_
    stored and the rest) are not read by B179's claims, which use
    has_undelivered_work and notes_with_pictures_owed, both at the base
B166 (ready): transfer.rs download functions and attachments.md's
  download paragraph and stall trap. No shared function. Either order;
  if it lands first, rebase before step 3
B178 (ready): application/transfer.rs (transfer, transfer_arrived),
  account/attachments.rs (attachment_bytes_start), transfer.rs
  (next_download), calls.rs, tests/application_transfer.rs,
  attachments.md, application-api.md. B179 adds beside them and
  changes none of its functions. Assumes it lands first; B179 stops no
  download, so B178's hold is untouched
B167 (ready): application/transfer.rs (InFlight's departure mark,
  transfer_arrived) and application/sync.rs (shell_lifecycle),
  tests/application_transfer.rs, attachments.md (the cancel trap and
  the leave-the-app paragraph), application-api.md (the slot table's
  cancelled row). Assumes it lands first: B179's stop calls
  cancel_transfer, which drops a kept upload with its mark (B167's
  plan, "Also on this code"); B179 then edits the cancel trap and the
  slot table row as B167 left them
B165 (backlog, held by RFC010): transfer.rs TransferPlan, next_call,
  upload_step, after_upload; attachments.md's upload answers. If it
  lands before B179, B179 rebases and puts the skip wherever B165 left
  the choice of the next upload; if after, B165 keeps the skip
B206 (done): the waits B179's predicate counts as owed (row 2); its
  tests are among the kept claims
B212 (filed, no milestone): fork.rs, keepclone-sync tests/
  attachments.rs and attachments.md's horizon section. No shared rule;
  either order
also on this code: B209 (ready) edits application/record.rs (the
  raise of its notice) beside after_record_step; a rebase, no shared
  rule
```
