# Web as a supported target

# Abstract

Scaffolded, unlayouted, and without secure storage

# Deprecated

Answered on 2026-09-15 in a design session
(`doc/design-notes/2026-09-15-web-as-a-supported-target.md`). The position
is ADR-0037: web is a supported target, best-effort by construction. The
work this task carried went to four tasks, and its analysis below stays
as the record of what they rest on:

- `F090` — run the app in a browser, with its storage in the origin; the
  unlock measured, and the worker fallback if the number is refused
- `F091` — hold a closing tab while work is undelivered, as "The intended
  answer" below specifies
- `F092` — serve the web build from the backend, same origin
- `F093` — lay the notes out for a wide screen, the way Keep does

Two claims below were already stale when it closed: the list has a
masonry, whose column count is a toggle rather than a function of width,
and the web build already fetches attachments on demand under `kIsWeb`.

# Context

No document states whether web is supported: prototype.md calls it
scaffolded, security.md calls the hostile-host case fatal, ADR-0020 records
that there is no keychain and a non-extractable WebCrypto key is the
ceiling, and the layout is untouched from mobile.

One question was handed here from `F039`. A closing tab gets none of the
exit grace a backgrounding app gets, so an edit written just before it
closes may never be delivered. `F039` covers what
`AppLifecycleState.hidden` gives a hidden tab and nothing more.

## The intended answer, if web is supported

Not `sendBeacon`, and not a service worker: **block the close while there is
undelivered work, and let the user see why.**

`beforeunload` is synchronous, so it buys no time to push — it is a warning
mechanism, not a delivery one. That is the whole asymmetry with desktop,
where `didRequestAppExit` returns a future the embedder genuinely waits for.
ADR-0021 already calls the confirmation a legitimate answer rather than a
consolation prize, and it is the one option that needs no delivery window:
the user waits a beat while the ordinary loop pushes, then closes the tab.

- **The predicate is "work is pending", not "a sync is running".** Offline,
  or between ticks, nothing is running and the edit is still undelivered —
  which is the case the dialog is for. A pull-only flush is running with
  nothing outstanding, and blocking there is friction. `pending OR syncing`.
- **It depends on `F001` having shipped**, not merely on the state existing.
  Its icon already distinguishes *work pending* from *syncing now*, and a
  dialog the user cannot see a reason for reads as a bug. The spinner is
  what makes the block fair.
- **The wording is not ours.** Browsers have shown a fixed, non-customizable
  string since ~2016 ("Changes you made may not be saved"), which is not
  quite true here — the change is saved locally and merely undelivered. Do
  not spec a message; there is nowhere to put one.
- **It is suppressed without sticky activation**, and does not fire reliably
  on mobile browsers at all — a discarded tab, an app switch or bfcache
  skips it. It is a desktop-browser answer.

This also assumes a durable local store on web, which does not exist:
`app_database.dart` opens a `NativeDatabase` on a file path and there is no
`WasmDatabase`, worker or `kIsWeb` anywhere in `lib/`. Until this task
builds one, a closing tab loses the edit outright rather than delaying it,
and no dialog changes that.

`sendBeacon` was considered and is the wrong tool regardless: its response
is unreadable, and `SyncEngine._pushQueued` needs the ack — `firstSeq` and
`lastSeq` to advance the cursor without downloading its own writes back, and
`seqByClientChangeId` for `trackServerVersion` — so a beacon would deliver
bytes and leave every row queued anyway.

## Attachments on web: fetched on demand

Every other client keeps a full copy of the account's attachments
(`F086`, ADR-0014). Web will not, because browser storage is bounded and
the browser may evict it. The intention, recorded by the maintainer on
2026-09-13 (`doc/design-notes/2026-09-13-attachments-simplified.md`): a
web client downloads an attachment only when something is about to draw
it, and keeps a note's history on the server (`F089`). That the web build
does not run today is not a reason to decide otherwise, because web is
meant to be made to work.

# Goal

Decide the position first, then either build the responsive layout and the
WebCrypto storage path or state plainly that web is a development target
only.

# Acceptance Criteria

- One document states plainly whether web is a supported target.
- If it is: the responsive layout and the WebCrypto storage path exist.
- If it is not: every document implying otherwise is corrected.

# Evidence

- prototype.md:35
- security.md:36
- ADR-0020:137-141
- `frontend/lib/database/app_database.dart:80-84` — `NativeDatabase` on a
  file path; no web storage path exists
- `F039` — the exit push, which stops at what `hidden` gives a hidden tab
- `F001` — the sync indicator whose "work pending" state a close-blocker
  would read, and without which the block has no visible reason
