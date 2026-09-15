# Hold a closing tab while work is undelivered

# Abstract

A tab closes with no exit grace, and the last edit waits for the next visit

# Context

ADR-0021 gives a backgrounding app a best-effort push and a desktop close
a bounded wait. A closing tab gets neither: `AppLifecycleState.hidden`
fires and is not waited on (`F039`), and `beforeunload` is synchronous,
so nothing can push inside it. ADR-0037 r5 settles the answer: block the
close while work is undelivered, and let the user see why.

- The predicate is **pending or syncing**, not *syncing*. Offline, or
  between ticks, nothing runs and the edit is still undelivered, which is
  the case the dialog is for. A pull-only flush with nothing outstanding
  does not block.
- The reason is visible: the sync indicator (`F001`, ADR-0032) already
  distinguishes *work pending* from *syncing now*, so the block reads as
  honest rather than as a bug.
- The wording is the browser's, fixed and not customisable since about
  2016. Do not spec a message.
- It fires only after sticky activation and unreliably on mobile
  browsers: a discarded tab, an app switch or the back-forward cache
  skip it. It is a desktop-browser answer and the docs say so.
- What that state cannot see is a picture. The outbox holds no row for an
  attachment — a note goes out as soon as it is written and its bytes
  follow on a pass of their own (`OutboxHold`, ADR-0014 §7) — so bytes
  still queued behind a delivered note are undelivered work the status
  does not count. That is the limit of reading one state rather than two,
  and it is written down rather than worked around.

`sendBeacon` was rejected: its response is unreadable and the outbox
retires a row only on the ack. A service worker was rejected as a second
outbox in another runtime.

The hook is browser-only and belongs beside the lifecycle plumbing in
`frontend/lib/core/lifecycle/`, behind a conditional import, reading the
same state the indicator reads.

# Goal

Closing a tab with undelivered work asks first; closing one with nothing
pending does not.

# Acceptance Criteria

- With a queued edit and the server unreachable, closing or reloading
  the tab shows the browser's confirmation; with nothing pending and no
  sync running, it does not.
- The predicate is read from the sync state the indicator reads, not
  from a second flag, and it is a unit-tested pure function.
- The native builds are untouched: no `package:web` import reaches them.
- `frontend/doc/architecture/outbox.md` names the web exit beside the
  two it already describes, and says where it does not fire.

# Evidence

- ADR-0037 r5; ADR-0021 "The web has no exit grace at all" and its
  2026-08-10 revision
- ADR-0037 `built_note` — "a closing tab is not held (F091)" is the line
  this task retires
- `frontend/doc/architecture/outbox.md:140-154` — what the lifecycle
  gives a hidden tab
- `frontend/lib/platform_storage.dart` — the conditional-import shape
  `F090` established for a browser-only half, and its native twin
- `dart:js_interop`, `FunctionToJSExportedDartFunction.toJS`: "Calling
  this on the same Function again will always result in a new JavaScript
  function" — so a listener added and removed through two `.toJS` calls
  is never removed
- `U006` (deprecated), which carried the analysis from `F039`
