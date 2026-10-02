# Stop a picture's upload when the picture is removed before it has gone up

# Abstract

A picture removed from its note while its `PUT` is out is not stopped:
the transfer pass sends the whole body, and until that call and the
removal's `DELETE` are answered the picture's pending row keeps
`has_undelivered_work` true. On a slow link the sync screen then says
"Uploading your changes to the server" over "Changes made here have not
reached the server yet." for about a minute, with no *Pictures waiting
to go out* section to point at, because no note names the picture any
more. The link is spent on bytes nobody wants, and they may be stored on
the account only to be deleted after.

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

### What the code does (read at dcb097b, not run)

```yaml
removal: engine.rs:814-817 queues a DELETE for an address no note names
  any more, whether or not it ever went up; the DELETE goes out as the
  record pass's first step (transfer.rs:23-27)
the_put: nothing stops it. transfer_cancel (transfer.rs:315-317) is
  called only by the application's cancel_transfer
  (application/transfer.rs:98-107), never on a removal; transfer_start's
  doc (transfer.rs:240-256) accepts "at worst one call per address ...
  answered 410 once its delete has gone, or stored and freed by the
  next free"
the_answers:
  DELETE first, then the PUT's answer: 410 -> BlobExchange::Deleted ->
    remember_deleted (transfer.rs:662-670); the whole body was still sent
  PUT answered first: 201 -> confirm (transfer.rs:636-640), then the
    DELETE -> 204 (transfer.rs:478-502); the bytes were stored, then
    deleted
the_line: has_undelivered_work counts every Pending row
  (blobs.rs:273-290, undelivered), named by a note or not; free_unnamed
  (blobs.rs:391-430) keeps a pending row while its delete is owed, and
  no new transfer pass (so no free) runs while this one's PUT is out
the_section: "Pictures waiting to go out" lists notes naming a pending
  picture; none names this one, so the line has nothing under it
```

Which of the two orders ran on the emulator is not known: no log was
kept. That the upload ran to its end is the reading that fits 60 s at
16 kbit/s for a phone picture; it is not proven.

## Open questions

- The shape: stop the `PUT` on removal (cancel the transfer pass when
  the address it is sending loses its last note, and let the next pass
  plan afresh), or let it run and only stop the line counting a pending
  row no note names, or both. Cancelling loses nothing: the row is
  still pending and the DELETE is still owed, so the account ends the
  same either way.
- Whether a removed, never-uploaded picture needs its `DELETE` at all.
  The account never held it unless the `PUT` got there first, which is
  exactly the case the DELETE covers; so probably yes, but an address no
  record ever named on the account (the note's edit was never pushed)
  owes none.
- Whether the line should count a pending row that no note names. It is
  a change made here that has not reached the account (its removal), so
  "not reached the server yet" is not false, only unpointed.

# Goal

Removing a picture that has not gone up stops its upload, and the sync
screen does not say work is owed for a picture no note shows for longer
than the removal's own delete takes.

# Acceptance Criteria

- A core test: a transfer pass with a `PUT` out for an address, the
  address removed from its note, then the `PUT`'s answer: the pass sends
  no further bytes for it (the chosen shape asserted), and the account
  ends with the address deleted, not stored.
- A core test: once the removal's `DELETE` is answered,
  `has_undelivered_work` is false with no other work owed.
- `core/doc/architecture/attachments.md` says what a removal does to an
  upload in flight; `transfer_start`'s doc agrees.
- A device check, U018 step 7 at 16 kbit/s: the sync screen settles
  within about one pass of the removal.
- The core gate in `core/CLAUDE.md` is clean.

# Evidence

- The device batch at dcb097b (a debug build of main, emulator-5554,
  2026-09-27), U018 step 7 at 16 kbit/s: for about 60 s the sync screen
  read "Uploading your changes to the server" with no *Pictures waiting
  to go out* section, then settled on its own. Not proven which
  transfer it was. The frames above are in
  `{keepclone}/screenshots/dcb097b`
- `B138`'s `50-result.md`, Follow-up (the watch item); `U018`'s
  `30-plan.md` Risks ("The arrow never settles") and `50-result.md`
  step 7
- `core/crates/keepclone-sync/src/transfer.rs:23-27, 240-256, 315-317,
  478-502, 629-670`; `blobs.rs:273-290, 391-430`; `engine.rs:814-817`;
  `core/crates/keepclone-core/src/application/transfer.rs:98-107` (at
  dcb097b)
