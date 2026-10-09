# Stop uploading a picture removed before it went up

# Abstract

A picture deleted from its note while it is still going up keeps going
up to the end, on a slow link for minutes, and the account then refuses
or deletes the bytes. All that time the sync screen says "Uploading
your changes to the server" and "Changes made here have not reached the
server yet." with no picture listed to explain it, and every other
picture waits behind the upload. Example: on a 16 kbit/s emulator link
the screen stayed that way for about 60 s after a picture was attached
and deleted at once; a person on a slow or metered link pays that time
and data for a picture they threw away.

# Context

Seen on the device batch at dcb097b (emulator), U018 step 7, which is
the check `B138` asked for ("a pending blob no note names keeps the
flag true with no picture card listed; the line would then speak with
nothing on screen to point at. Watch for it in the device batch").

```yaml
seen: link shaped to 16 kbit/s, a picture attached and deleted from the
  note before it went up, online throughout. For about 60 s the sync
  screen read "Uploading your changes to the server" / "Last synced just
  now" / "Changes made here have not reached the server yet.", no
  pictures section; then it settled on its own: the check, "Everything
  is synced", no section
frames: U018-7-sync-screen.png, U018-7-list-after-two-cadences.png,
  U018-7-sync-screen-settled.png, U018-7-list-settled.png (dcb097b)
```

### What "removed before it went up" is in the data (main `494b8963`)

```yaml
blob row: state Pending, bytes held (blobs.rs BlobState::Pending): the
  only copy; the account has answered nothing for it yet
blob_deletes: holds the address. Only an act that left no note naming
  it puts it there: a removal (engine.rs:903-937,
  write_note_removing_blob), a note deleted here (checked.rs tombstone,
  with a wait in blob_delete_waits until the server takes the note's
  delete), a pulled tombstone (apply.rs:283), a keep-the-copy that
  dropped it (checked.rs copy_onto_note)
the note: names it no more; the removal's edit is owed until pushed
the transfer: either its call out is the PUT of that address
  (TransferPlan.out = Out::Upload, transfer.rs:226-237), or the address
  is still in the pass's upload queue, planned before the removal
```

### What happens today (read, not run)

```yaml
the_put_out: nothing stops it. transfer_cancel (transfer.rs:353-355) is
  reached only from cancel_transfer (application/transfer.rs:98-107),
  called at a departure and a sign-out, never on a removal. The PUT runs
  until it is answered or its bound ends it (at least 120 s, longer for
  a body over 16 KiB/s: ports.rs RequestBounds)
the_queue: next_upload (transfer.rs:425-440) sends any queued address
  whose bytes are still held, removed or not
the_answers: DELETE answered first -> the PUT is answered 410 and the
  row is remembered deleted (transfer.rs:698-706); PUT answered first
  -> stored, then deleted by the next record pass. Either way the whole
  body went out. Which order ran on the emulator is not known; no log
  was kept, and it does not change the fix
the_line: has_undelivered_work (account.rs:416-422) counts every Pending
  row (engine.rs owes_uploads). free_unnamed (blobs.rs:497-515) lets a
  removed pending row go once its delete is answered, but only a new
  transfer pass runs the free, and none starts while this one's PUT is
  out (application/sync.rs schedule_over)
the_activity: "Uploading" is shown while a transfer's PUT is out
  (application/sync.rs:145-156, ADR-0032 §4)
the_section: "Pictures waiting to go out" lists notes naming a pending
  picture; none names this one, so the line has nothing under it
```

Google Keep shows no per-picture upload state at all, so nothing in it
stays busy for an image the person deleted. That is the bar here.

### Decided (preparation under a lead, 2026-10-09; open to veto in `30-plan.md`)

- **The upload is stopped, not only the line.** The PUT out is dropped
  by cancelling the transfer pass; a queued upload not sent yet is
  skipped. The line's rule stays: once the upload is gone, the removed
  row leaves at the first transfer pass after its delete is answered,
  a few seconds later.
- **A picture counts as removed when this device owes a delete of its
  address** (`blob_deletes` holds it). One indexed read; a stop it gets
  wrong costs one upload sent again whole, never a picture.
- **Every removal still sends its `DELETE`**, also for a picture that
  never went up: a dropped PUT may have been stored all the same, and
  the marker left on the account counts no bytes (ADR-0014 §5).
- **A removal arriving from another device as an edit is not watched.**
  Applying a version deletes nothing (ADR-0014 §5); that upload runs on
  and is answered 410, as today.
- ADR-0014 §6 already says "a device only uploads a blob some note
  still names"; this makes the transfer hold to it for an upload under
  way. No ADR changes.

# Goal

Removing a picture stops its upload: one already going up is dropped,
and one not sent yet is not sent. The sync screen then says nothing is
owed for that picture once the removal itself has reached the account.

# Acceptance Criteria

- An upload out whose picture is removed — taken off its note, its note
  deleted forever here, or its note's delete pulled from the account —
  is dropped: nothing waits on its call any more, and the account ends
  with a marker and no bytes at the address.
- An upload the pass has not sent yet is not sent once its picture is
  removed; the pass goes on to the rest.
- A removal leaves alone an upload of a picture a note still names, and
  any download.
- After the removal, once the record pass carrying it and the next
  transfer pass have run, `has_undelivered_work` is false when nothing
  else is owed.
- `core/doc/architecture/attachments.md` and
  `core/doc/architecture/application-api.md` say what a removal does to
  an upload in flight; `transfer_start`'s doc agrees.
- On the emulator, U018 step 7 at 16 kbit/s: the account holds no bytes
  at the removed picture's address, and the sync screen reads
  "Everything is synced" within about 15 s of the removal (arithmetic:
  the 5 s seal cadence, the 5 s pass interval and the pass itself).
- The core gate in `core/CLAUDE.md` is clean.

# Evidence

- The device batch at dcb097b (a debug build of main, emulator-5554,
  2026-09-27), U018 step 7 at 16 kbit/s: for about 60 s the sync screen
  read "Uploading your changes to the server" with no *Pictures waiting
  to go out* section, then settled on its own. The frames above are in
  `U018`'s `artifacts-dcb097b/`
- `B138`'s `50-result.md`, Follow-up (the watch item); `U018`'s
  `30-plan.md` Risks ("The arrow never settles") and `50-result.md`
  step 7
- At `494b8963`: `core/crates/keepclone-sync/src/transfer.rs:226-237,
  269-315, 353-355, 425-440, 698-706`; `blobs.rs:281-298, 497-515`;
  `engine.rs:903-937, 1149-1152`; `core/crates/keepclone-core/src/
  account.rs:416-422`; `application/transfer.rs:98-107`;
  `application/sync.rs:145-156`
- `core/crates/keepclone-core/tests/application_transfer.rs:508-570`
  pins today's behaviour: both tests let the upload out land after the
  removal
