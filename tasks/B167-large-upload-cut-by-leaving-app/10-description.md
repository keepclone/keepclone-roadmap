# Let a large picture upload on a slow link despite leaving the app often

# Abstract

Leaving the app, even for a moment, cuts off a picture upload in
progress, and the next try starts it again from the first byte. On a
slow link a person who switches away more often than a large picture
takes to go up never gets it up: a 4 MB photo at 20 kB/s needs about
3½ minutes (arithmetic), so someone who opens the app for a minute at a
time keeps it on this phone only, and every other device shows an empty
space where it should be. The old client let an upload already on its
way run on after the app was left, and Google Keep keeps uploading in
the background.

# Context

Found in `F150`'s preparation (Risks,
`cancel_on_background_starves_slow_uploads`) and its result ("Findings
to file", `cancel_starves_slow_uploads`).

## What the app does today (main `58f8009c`)

```yaml
core/crates/keepclone-core/src/application/sync.rs:
  316-345 shell_lifecycle: Background and GoingAway both call
    cancel_transfer, then cancel_record, then the exit flush
core/crates/keepclone-core/src/application/transfer.rs:
  98-107 cancel_transfer: forgets the pass, raises
    PassFinished { Cancelled }; the call's ticket is no longer waited on
core/bindings/flutter/src/actor.rs:
  434-464 follow_the_calls: aborts every call whose ticket nothing waits
    on, so the request is dropped and the picture goes whole next time
core/doc/architecture/attachments.md 555-559: "A person who leaves the
  app more often than an upload takes never gets it up."
```

## Decided

- **The old client did not cut an upload off when the app was left.**
  Its lifecycle observer only flushed the edits on `hidden`
  (`frontend/lib/core/lifecycle/on_leaving_foreground.dart:73-83`,
  `frontend/lib/sync/sync_module.dart:569-581`: "No transfer is started
  or waited for ... an upload the platform cuts off stays pending").
  Its transfer was cancelled only on a stack release or a sign-out
  (`frontend/lib/sync/domain/sync_scheduler.dart:272-282, 302-312`).
  Its 5-second timer was not stopped on `hidden` either (`:245`,
  `:314-318`), so it went on starting passes while the process ran,
  against its own doc (`frontend/doc/architecture/sync-scheduler.md`:
  "There is no background sync"). So this is a regression from the old
  client.
- **The milestone stays v2.1.** v2.0 is done; v2.1's goal is sync on a
  slow link.
- **The shape: an upload already out runs on; nothing new starts while
  the app is away.** It is what `ADR-0014` §7 already says: "Leaving the
  foreground starts no transfer and waits for none ... an upload the
  platform cuts off goes again at the next launch". The platform cuts
  it off, not the app. A download out is still let go (`ADR-0021` r2:
  inbound freshness is no reason to work in the background). A sign-out
  and the server's drop still cancel everything.
- **`GoingAway` is treated as `Background` here.** If the process ends,
  the call ends with it and nothing is lost; if it does not, the upload
  gets its chance.
- **Not in this task:** resumable uploads (a wire change), going on to
  upload other owed pictures after the app is left, and a platform
  upload job. Which follow-up is filed is decided from the device
  step's measurement (`30-plan.md`, "Measured first").
- **Re-scoped on 2026-10-17 after `RFC011`.** The device step measured
  that Android 16 blocks a left app's network 5 to 10 seconds after it
  leaves the front, so a kept call gains seconds, not minutes, and a
  large picture does not go up across short visits by anything the app
  does in the foreground. `RFC011` answered with option d: the core
  orders, the shell moves the bytes with what each platform offers,
  written by hand. That is `F155`'s work. This task keeps what it
  built, which `RFC011` found correct and which the follow-up builds
  on: the kept call and the `away` state of the transfer. Its Goal no
  longer claims the slow-link outcome, and the device criterion asks
  for the measurement, not for the upload to land.

# Goal

An upload already on its way when the person leaves the app is not cut
off by the app. It goes on for as long as the phone lets the app run,
and its answer is kept whenever it comes. Nothing new is started while
the app is away (`ADR-0014` §7, `ADR-0021`). How long the phone lets
it run is measured and written down, so the follow-up (`F155`, from
`RFC011`) starts from a number. A large picture going up across short
visits is that follow-up's outcome, not this task's.

# Acceptance Criteria

- An upload whose call is out when the app goes to the background, or
  goes away, is not cancelled. Its answer, arriving afterwards,
  confirms the picture, and the picture is not sent a second time.
  Red at `58f8009c`.
- While the app is away, that upload's pass makes no further call after
  its answer. Another owed picture waits for the app's return.
- When the app comes back before the answer, the pass goes on as if the
  app had never left.
- A download out when the app is left, and every call out at a sign-out
  or the server's drop, is still let go as before.
- `core/doc/architecture/attachments.md` and
  `core/doc/architecture/application-api.md` say what leaving the app
  does to a call already out. `ADR-0014` and `ADR-0021` are unchanged,
  and the result says why.
- On an emulator with a slow shaped uplink, a picture whose upload was
  out when Home was pressed keeps sending after Home for as long as the
  phone allows, and is sent whole at most once more. How long the app
  ran on with another app in front, what ended the sending (the network
  block, the freeze, a kill) and whether the upload completed, is
  measured and recorded in the result and in
  `core/doc/architecture/attachments.md`.
- The core gate in `core/CLAUDE.md` is clean.

# Evidence

- `F150`'s `30-plan.md`, Risks; `50-result.md`, "Findings to file"
  (`cancel_starves_slow_uploads`)
- The code paths above, at `58f8009c`
- The old client under `frontend/`, frozen (ADR-0038)
- `doc/adr/0014-attachments-as-content-addressed-blobs.md` §7,
  `doc/adr/0021-foreground-sync-and-best-effort-delivery.md`
- Depends on `F150`, which made a departure cancel the transfer
