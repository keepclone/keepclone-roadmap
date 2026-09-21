# Give the core an application API: sync, status, settings, labels and devices

# Abstract

The core has passes but no schedule, a status no shell can switch on,
settings reached by string key, and no way to tell a shell that a record
is held, quarantined or forked — so everything a sync surface draws is
still rule state in Dart.

# Context

Unit 2c of `F100`. **Rust only**, judged by `cargo test` and the live
tests, and shared with `F099` in full. It extends `F107`'s `Command`
vocabulary and `CoreEvent` enum — `StatusChanged` is declared there and
raised by nothing, and `NoticeRaised` is this unit's to declare — and it
runs beside `F108` and `T026`.

`P001` r3 puts "how a sync status is classified, and when a pass is due"
in the core. Today both are in Dart:
`frontend/lib/sync/domain/sync_scheduler.dart` is 438 lines with no twin
in the core, and `sync_status_tracker` classifies the two axes
`ADR-0032` defines. The facade has `bootstrap()`, `sync_pass()`,
`transfer_pass()`, `flush_on_exit()` and `status()`, and nothing that
decides when to call them.

## What this unit builds

```yaml
the schedule:
  the rule of when a pass is due is the core's; the timer is the
  shell's, and the shell feeds lifecycle and nothing else. The core
  answers when it wants to be asked again.
  frontend/lib/sync/domain/sync_scheduler.dart and the page
  frontend/doc/architecture/sync-scheduler.md are the specification —
  the two passes, the five-second loop, the activation value, the
  failure classification and the API floor
lifecycle:
  the last of ADR-0038's ports with no implementation. It arrives as a
  plain-data command and not as a trait: the shell tells the core, the
  core never calls back. The core decides what foreground, background
  and going away mean, including the flush on the way out.
  frontend/lib/core/lifecycle/ is what fills it today
status:
  the two axes of ADR-0032 as typed enums, with the severity, the
  loudness ladder and the remedy derived beside them, so a shell
  switches and never classifies. StatusChanged carries no payload; the
  shell asks
held and quarantined:
  the outbox gate's three reasons (ADR-0028 as revised 2026-09-17) and
  the quarantine (ADR-0024) as typed rows a screen can list, with a
  retry and with what each row is waiting for. F046 is the Dart screen
  this replaces
notices:
  NoticeRaised — the copy a device behind the horizon keeps
  (ADR-0027, ADR-0040; F101/F098 built it and no shell renders it).
  Listable and acknowledgeable
settings:
  typed, not settings_get(key) / settings_set(key, value). Which are
  the account's and which are this device's is settled here, in the
  type
labels and devices:
  through the same vocabulary as everything else — create, rename,
  trash, restore, purge a label; list, rename and revoke a device — so
  no shell reaches past the API for them
```

## Decided: the core owns the rule, the shell owns the timer

The core decides when a pass is due and answers when to be asked again;
each shell schedules that with the facility it has and feeds lifecycle
events back. A Web Worker and a phone have different timer facilities —
the browser has no foreground service and Android has rules of its own —
and the rule is the half that must not be written twice.

## Decided in preparation

These close this task's open questions. Each is argued in `30-plan.md`
under **Open to veto**, which is where a maintainer overturns one.

```yaml
lifecycle is a command, not a port:
  the four ports the core has are traits it calls out through. Lifecycle
  is the other direction, and a trait for it would be a callback into a
  shell — the shape F108 removed for Image. ADR-0038's port list drops
  it; the record is edited here
connectivity is not fed at all:
  the Dart client never had a reachability API and its schedule is the
  specification. Offline is derived from the pass, which is the only
  source that cannot lie: a device on wifi with no route to a private
  server is connected and unreachable. A shell that knows the network
  came back asks for a pass, which is what "sync now" already is
per-device preferences:
  the note sort order is the core's, in this device's `meta` rows,
  because it feeds a projection. Theme mode and column count stay in
  the shell: they are view state and draw nothing the core owns
the activity axis is reported after the pass, latched:
  a serialized command API cannot report what a pass is doing while it
  runs. What it moved is the core's answer, entered when the pass
  returns and held for ADR-0032's one-second floor
```

# Goal

A shell hands the core its lifecycle and draws what it is told: one
typed status on two axes with its loudness and its remedy, the rows that
are held or quarantined and what to do about them, the notices an
account has raised, and typed settings, labels and devices — with no
rule about when to sync, or about how a failure is classified, left in
Dart.

# Acceptance Criteria

- When a pass is due is decided in the core and tested there; the core
  answers when to be asked again and holds no timer and no thread, and
  the shell's only input is lifecycle. Everything
  `frontend/doc/architecture/sync-scheduler.md` describes has a test in
  the core or a written reason why it is gone.
- Lifecycle arrives as a plain-data command; foreground, background and
  going away each move the schedule, and the flush on the way out is
  driven through it. `ADR-0038`'s port list and `built_note` are made
  true in the same commit.
- `Status` answers the two axes of `ADR-0032` as typed enums, with the
  severity, the loudness ladder and the remedy derived in the core, and
  `StatusChanged` fires when the status or the schedule moves — after a
  pass and after any command that writes.
- Held and quarantined rows are listable with their reason and their
  record kind typed (`ADR-0028`, `ADR-0024`), no field that could carry
  a payload, a retry per record, and a retry that succeeds removes the
  row.
- Horizon copies are raised as `NoticeRaised`, listable and
  acknowledgeable, and a review screen reaches both sides by the two
  note ids the notice carries.
- Settings, labels and devices are reached through typed commands. No
  string key is left anywhere under `src/application/`, and the type
  says which settings are the account's and which this device's.
- A permanent failure has a test: a status that says synced when it is
  not, a label create or rename that loses a name, and a device revoked
  by naming the wrong id.
- `cargo fmt --check`, `cargo clippy --all-targets -- -D warnings`,
  `cargo test` and the wasm clippy line are clean; the four live test
  files pass unchanged against a stack of the branch.
- The core's architecture pages say where the schedule and the status
  now live, and `frontend/doc/architecture/sync-scheduler.md` is left
  alone — `F117` deletes it with the tree.

# Evidence

- `ADR-0032` (what the app says about sync, and its three revisions),
  `ADR-0028` (three reasons since 2026-09-17), `ADR-0024`, `ADR-0027`,
  `ADR-0021`, `ADR-0018`, `ADR-0003`, `ADR-0038` r4 and its port list
- `P001` r3 — "how a sync status is classified, and when a pass is due"
- `frontend/lib/sync/domain/sync_scheduler.dart` (438 lines),
  `sync_status.dart` (635), `sync_status_tracker.dart` (336), and
  `frontend/doc/architecture/sync-scheduler.md`, `sync-status.md`,
  `outbox-gate.md`, `settings-and-bootstrap.md` — the specification of
  the successor
- `F104`'s `50-result.md`, follow-up "no scheduler"
- `F101` and `F098` — the copy notice that no shell renders
