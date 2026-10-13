# Let a picture added after a server backup be found again after a restore

# Abstract

When the server is restored from an older backup, a picture added to a
note after that backup is gone from the server, and every device that
lacks it asks for it as "not uploaded yet" for good, while the devices
that hold it believe the server has it and never send it again. For
example, a photo added to a shopping list on the phone yesterday stays
on the phone, and a tablet or a newly signed-in device shows the list
without it, for good. A person loses a picture that still exists on one
of their own devices.

# Context

Found while preparing `B163`, which leaves pictures out on purpose
(its veto row 15). B163 makes a device that finds a restore read the
log again and put back every note it holds; the pictures those notes
name are a separate store on the server (`attachment_blobs`), restored
from the same backup.

What the code does, traced at d4d93c9b, not run:

```yaml
core/crates/keepclone-sync/src/blobs.rs, BlobState:
  Pending:   only copy here; the transfer uploads it
  Confirmed: the account holds it; the bytes here are a copy, kept while
             a note names the address; never uploaded again
transfer.rs:
  upload:   only what the account has not stored yet (Pending)
  download: a 404 means "not yet stored"; asked again later, without end
after a restore:
  the device that added the picture, or downloaded it, holds it as
  Confirmed, so it never sends it; every other device's download is
  answered 404, so it waits for good
```

Placement proposed: v2.1, right after `B163`. It loses data, which is
what v2.1 rules out, and it rests on B163's restart. Left in no
milestone here because the filer may not place it in the working
milestone.

Open questions:

- Send every picture this device holds again after a restart (each PUT
  of bytes the server has is answered 200 and stores nothing, but the
  bytes travel), or learn first which addresses the server lacks (no
  call answers that today without sending or fetching the bytes).
- Whether a picture deleted after the backup, whose delete marker the
  restore also lost, needs anything: the device that deleted it no
  longer holds the bytes, so it cannot come back from a device.

# Goal

After a server restore, every picture a device still holds and a note
still names is stored on the server again, and reaches every other
device.

# Acceptance Criteria

- A picture added after the backup, held by at least one device signed
  in across the restore, is stored on the server again after that
  device's next transfer, and a device signed in afterwards shows it.
- No device waits for good on a picture another device holds.
- A device sends nothing again when no restore happened.

# Evidence

- `core/crates/keepclone-sync/src/blobs.rs:46-60` (`BlobState`), at
  d4d93c9b
- `core/crates/keepclone-sync/src/transfer.rs:1-20` (what is uploaded,
  what a 404 means)
- `B163`'s `30-plan.md`, veto row 15
- Not reproduced
