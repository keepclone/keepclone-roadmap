# Outbox with a scheduled background job

# Abstract

Delivery of a queued edit still depends on the app being opened

# Context

Captured deliberately without investigation, so it is not lost. Nothing here
has been checked against the platform APIs.

The product model is sync-on-open, and `F039` adds a best-effort push while
the app backgrounds. Neither guarantees delivery: an app killed outright, or
backgrounded with too little grace, leaves the edit queued until someone
opens the app again on that device.

The outbox pattern is the reliable form — the queue is already the outbox;
what is missing is a delivery attempt that outlives the process, through
platform scheduling (WorkManager on Android, BGTaskScheduler on iOS).

# Goal

Make delivery of a queued edit independent of the app being opened again,
by draining the outbox from scheduled background work.

# Acceptance Criteria

Not yet written. The task is a placeholder.

# Open Questions

- **Web has no equivalent.** A service worker, or blocking tab close with a
  confirmation when unsynced work exists — the latter may be the better UX
  answer rather than a consolation prize. See `U006`.
- **Key availability, and it is the one with teeth.** An unattended push has
  to *seal*, which needs the keyring, so the keyring must be readable with
  no user present. That is true today — it sits unwrapped in the platform
  keychain and the app reads it on every launch (ADR-0020, "Unlocking is an
  enrolment-time step") — but it forecloses the stronger form of `F031`,
  where the keychain entry itself is gated on biometrics. Background *pull*
  has no such conflict: storing ciphertext needs no key at all. Pull and
  push are not symmetric here, and this task is the one that has to say so.
- **Backoff for unattended retries.** The give-up rule this section used
  to carry was decided on 2026-08-09:
  [ADR-0028](../../../../keepclone/doc/adr/0028-outbox-gate.md) gates the outbox, holds a
  permanently-rejected row with a typed reason and drains the rest, and
  `F043` builds it in v1 — an unattended loop can no longer burn battery
  against a request that cannot succeed. What remains genuinely this
  task's: an unattended schedule needs a backoff policy for *temporary*
  failures (the foreground loop's fixed five-second tick is paced by the
  user being present; a background job has no such pacing) and has to
  choose its wake conditions against each platform's scheduler.

# Evidence

- `doc/adr/0021-foreground-sync-and-best-effort-delivery.md` — the decision
  that defers this, and what adopting it costs
- `F039` — the best-effort version this makes reliable
- `doc/adr/0020-key-management.md`, "Unlocking is an enrolment-time step",
  and its 2026-08-03 revision on the two forms of the biometric gate
- `F031` — the biometric gate whose stronger form this would rule out
- ADR-0037 — what the web target is expected to support; `U006`, which
  carried the question, is deprecated in its favour and `F091` holds a
  closing tab
- `doc/adr/0028-outbox-gate.md` and `F043` — the gate that answers the
  permanent-rejection question this task used to carry
