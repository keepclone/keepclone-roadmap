# Give the core an application API: sync, status, settings, labels and devices

# Abstract

The core has passes but no schedule, a status no shell can switch on,
settings reached by string key, and no way to tell a shell that a record
is held, quarantined or forked — so everything a sync surface draws is
still rule state in Dart.

# Context

Unit 2c of `F100`. **Rust only**, judged by `cargo test` and the live
tests, and shared with `F099` in full. It extends `F107`'s `Command`
vocabulary and `CoreEvent` enum — `StatusChanged` and `NoticeRaised` are
the two variants this unit fills — and can run beside `F108`.

`P001` r3 puts "how a sync status is classified, and when a pass is due"
in the core. Today both are in Dart:
`frontend/lib/sync/domain/sync_scheduler.dart` is 438 lines with no twin
in the core, and `sync_status_tracker` classifies the two axes
`ADR-0032` defines. The facade has `bootstrap()`, `sync_pass()`,
`flush_on_exit()` and `status()`, and nothing that decides when to call
them. `F104` adds a transfer pass and says outright: "when a transfer
pass is due is unit 2's and the shell's."

## What this unit builds

```yaml
the schedule:
  the rule of when a pass is due is the core's; the timer is the shell's,
  and the shell feeds lifecycle and connectivity and nothing else.
  frontend/lib/sync/domain/sync_scheduler.dart and the page
  frontend/doc/architecture/sync-scheduler.md are the specification —
  the two passes, the per-session stack, the activation value, the
  failure classification and the API floor
the Lifecycle port:
  the last of ADR-0038's ports with no implementation (SecureStore
  landed with F103; F108 turns Image into fields on a command). The
  shell says foreground, background and going away; the core decides
  what that means, including flush_on_exit.
  frontend/lib/core/lifecycle/ is what fills it today
status:
  the two axes of ADR-0032 as a typed enum, never a string, so a shell
  switches on it exhaustively. StatusChanged carries no payload; the
  shell asks
held and quarantined:
  the outbox gate's five reasons (ADR-0028) and the quarantine
  (ADR-0024) as typed rows a screen can list, with retry and with what
  each row is waiting for. F046 is the Dart screen this replaces
notices:
  NoticeRaised — a fork and its copy (ADR-0027), a held row, a horizon
  copy (F101/F098). acknowledge, and what a review screen needs to show
  both sides
settings:
  typed, not settings_get(key) / settings_set(key, value). Which are the
  account's and which are this device's is settled here
labels and devices:
  through the same vocabulary as everything else — create, rename, trash,
  restore, purge a label; list and rename a device — so no shell reaches
  past the API for them
```

## Decided: the core owns the rule, the shell owns the timer

The core decides when a pass is due and answers when to be asked again;
each shell schedules that with the facility it has and feeds lifecycle
events back through the `Lifecycle` port. A Web Worker and a phone have
different timer facilities — the browser has no foreground service and
Android has rules of its own — and the rule is the half that must not be
written twice.

## Open questions

- Whether connectivity is a port of its own or part of `Lifecycle`.
- Whether per-device preferences (theme mode, column count, sort order)
  live in the core's `meta` table or in the shell. Sort feeds a
  projection and belongs here; theme does not.
- What the sync indicator and the conflict review look like once forks
  are rare (`F100`'s open question; the shape of the notice follows from
  it, and `F115` draws it).

# Goal

A shell hands the core lifecycle and connectivity and draws what it is
told: one typed status, the rows that are held or quarantined and what to
do about them, the notices an account has raised, and typed settings,
labels and devices — with no rule about when to sync left in Dart.

# Acceptance Criteria

- When a pass is due is decided in the core and tested there; the core
  answers when to be asked again and holds no timer, and the shell's only
  input is lifecycle and connectivity. Everything
  `frontend/doc/architecture/sync-scheduler.md` describes has a test in
  the core or a written reason why it is gone.
- A `Lifecycle` port exists with a hand-written fake, and a flush on the
  way out is driven through it; `ADR-0038`'s port list and `built_note`
  are updated.
- `status()` answers a typed two-axis value (`ADR-0032`), and
  `StatusChanged` fires when either axis moves.
- Held and quarantined rows are listable with their reason typed
  (`ADR-0028`, `ADR-0024`), each retryable, and a retry that succeeds
  removes the row.
- Fork, copy and horizon notices are raised as `NoticeRaised`, listable,
  acknowledgeable, and carry what a review screen needs to show both
  sides (`ADR-0027`).
- Settings, labels and devices are reached through typed commands; no
  string key remains in the surface a shell sees.
- `cargo fmt --check`, `cargo clippy --all-targets -- -D warnings`,
  `cargo test` and the wasm clippy line are clean; the live tests pass
  against a stack of the branch.
- The core's architecture pages say where the schedule now lives, and
  `frontend/doc/architecture/sync-scheduler.md` is left alone — `F117`
  deletes it with the tree.

# Evidence

- `ADR-0032` (what the app says about sync), `ADR-0028`, `ADR-0024`,
  `ADR-0027`, `ADR-0021`, `ADR-0038` r4 and its port list
- `P001` r3 — "how a sync status is classified, and when a pass is due"
- `frontend/lib/sync/domain/sync_scheduler.dart` (438 lines) and
  `frontend/doc/architecture/sync-scheduler.md`, `sync-status.md`,
  `outbox-gate.md` — the specification of the successor
- `F104`'s `50-result.md`, follow-up "no scheduler"
- `F101` and `F098` — the copy notice that no shell renders
