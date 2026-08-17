# Analysis

Small and almost entirely additive: the sequence already exists and is
correct, and what changes is who owns it. The risk is not in the move but in
the two properties that are easy to drop with it — the retry that makes an
offline first launch still get its fetch, and the fact that the second step
is unreachable until the first has been applied.

# Implementation Strategy

The type first, then the handlers (which the compiler then demands), then the
gateway query, then the sequence, then the engine. Each step compiles.

# Files to Modify

- new `frontend/lib/sync/domain/record_fetch.dart`
- new `frontend/lib/sync/domain/before_first_pull.dart`
- new `frontend/lib/account_bootstrap.dart`
- `sync/domain/record_gateway.dart` — `addressesFor`, the entry-point assert,
  two abstract members; `knownAddressOf` goes.
- `sync/domain/sync_engine.dart` — `_bootstrap` out, the trigger in.
- the four handlers, `sync_module.dart`, `app.dart`.
- `test/support/test_services.dart`, and the four test files that build a
  `SyncEngine` or a `SyncModule`.
- `frontend/doc/architecture.md`, `doc/adr/0018`, `doc/adr/0023`.

# Task Checklist

- [x] `RecordFetch`; both handler members abstract.
- [x] `addressesFor`; exactly-one-entry-point asserted at composition.
- [x] `BeforeFirstPull`, `AccountBootstrap`.
- [x] `SyncEngine` keeps the trigger and the retry, and nothing else.
- [x] Devices bootstrapped.
- [x] `fvm flutter analyze` / `fvm flutter test` green; docs and ADRs updated.

# Risks

- **The retry is easy to lose.** Moving the sequence to `app.dart` and
  running it once at startup silently drops the optimisation for a device
  that starts offline — which is exactly the device it exists for. The flag
  stays in the engine, set after success.
- **The second step's addresses do not exist yet on a fresh device.** A test
  has to prove the ordering rather than assume it: record what each round
  asks for, with the entry point landing between them.
- **Scope pull towards a general phase system.** Two steps is what the
  pointer map has. A third is a new decision, not a generalisation.
