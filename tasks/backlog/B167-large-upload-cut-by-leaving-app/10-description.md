# Let a large picture upload on a slow link despite leaving the app often

# Abstract

Leaving the app cancels a picture upload in progress, and the next try
starts it again from the beginning; there is no background sync and no
resuming. On a slow link, a person who leaves the app more often than a
large picture takes to upload never gets it up: it stays on this device
only, and every other device shows a placeholder. Whether the old client
let an upload finish after the app was hidden is still to be traced, and
decides whether this belongs in version 1.

# Context

Found in `F150`'s preparation (Risks, `cancel_on_background_starves_slow_uploads`)
and listed again in its result ("Findings to file",
`cancel_starves_slow_uploads`). No task carries it: the board has
nothing on a cancelled or resumable upload. Read on
`feat/F150-park-the-transfer-pass`.

```yaml
core/crates/keepclone-core/src/application/sync.rs (F150):
  310-321  Background (and GoingAway): "A picture going up is cut off
           rather than left running behind a shell that is leaving ...
           the cancelled upload goes whole next time"; cancel_transfer,
           then the flush
core/doc/architecture/attachments.md (F150) 385-390: "A person who
  leaves the app more often than an upload takes never gets it up.
  Every departure cancels the upload in flight, and there is no
  background sync (ADR-0021); on a slow link a large picture can be
  started and cut off again and again."
the old client:
  frontend/lib/app.dart:309-310  OnLeavingForeground(onLeaving:
    _syncModule.deliverOnTheWayOut): a flush on the way out; nothing
    found that cancels a blob call in flight (not traced to the end)
```

## Why v2.1

On an ordinary phone uplink (1 Mbit/s and up) a picture of a few MiB
goes up in well under a minute, and each return to the app tries the
upload first, so a person who stays in the app once for that long gets
it up. The loss is on a slow link with a large picture and frequent
departures. **If the old client's upload ran on after the app was
hidden** (a Dart request is not cancelled by `hidden`; the process
lives until the system kills it), this is a behaviour the old client
had, and belongs in v2.0: the preparation traces that first.

## Open questions

- Did the old client's in-flight upload finish after the app was
  hidden? (Decides the milestone.)
- The shape: let the call run on after `Background` until the process
  is frozen (its answer handled on `Foreground`, the ticket kept), a
  resumable upload (a server change), or an OS upload job (against
  ADR-0021, a decision).
- Is `GoingAway` different from `Background` here (the process ends)?

# Goal

A picture attached on a slow link eventually goes up for a person who
uses the app in ordinary short visits, without background sync the
ADRs do not allow.

# Acceptance Criteria

- The milestone question is answered in the task (the old client's
  behaviour, traced).
- A core test: an upload in flight at `Background` is not lost to the
  departure by the chosen rule (its answer, arriving after, confirms
  the row; or the upload resumes). Red on F150's tip.
- `core/doc/architecture/attachments.md`'s paragraph and ADR-0021 (a
  revision entry if it changes) say what a departure does to an upload.
- The core gate in `core/CLAUDE.md` is clean.

# Evidence

- `F150`'s `30-plan.md`, Risks; `50-result.md`, "Findings to file"
  (`cancel_starves_slow_uploads`)
- `core/crates/keepclone-core/src/application/sync.rs:310-321` and
  `core/doc/architecture/attachments.md:385-390` (on F150's branch)
- `frontend/lib/app.dart:309-310` (at d4517683)
- `doc/adr/0021-foreground-sync-and-best-effort-delivery.md`
- Depends on `F150`: the cancel on departure is its
