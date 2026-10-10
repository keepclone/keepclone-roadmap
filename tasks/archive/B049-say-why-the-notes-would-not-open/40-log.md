# B049 — log

## Start

Executed under a lead, in the slot agent3, on branch
`fix/B049-say-why-the-notes-would-not-open` cut from main `52a4a96a`.
The plan was written at `7a590648`; main since holds T061 and B226.

Baseline at `52a4a96a`, before any edit:

```yaml
cargo test --no-fail-fast: 1862 passed, 0 failed, 60 ignored
fvm flutter test:          2246 passed, all
```

## Assumptions under "Definition of done"

```yaml
CoreUnavailableKind read in mobile/lib only through kind.name:
  held. main.dart _described and bridge_core_client.dart _described
  spell kind.name; start_screen.dart matched `CoreUnavailable()` with
  no kind; no exhaustive switch over the kind anywhere in lib/.
storage_refused and cannot_open called only in actor.rs and api.rs:
  held (grep over core/bindings/flutter/src).
EnrolmentError and StorageError exported from keepclone_core's lib.rs:
  held (lib.rs:100-101 and :134).
FakeCoreClient can throw a CoreUnavailable from Command.start:
  held. phase_route_test.dart:712-735 at 52a4a96a does it.
line numbers in Context:
  moved slightly with T061 and B226, the code they point at is the
  same (actor.rs open at 300-312, api.rs kinds at 149-166).
```

## Notes

- `DeviceFull` and `SchemaAhead` reach `open` as
  `EnrolmentError::Storage(..)` from `Session::new`'s migrate. The
  mapping went into a second helper beside `storage_refused`,
  `CoreUnavailable::session_refused`, so the two roads share one
  table; the plan's "open maps it through storage_refused" is that.
- The facade exports no schema-version constant, so the SchemaAhead
  test reads this build's version by migrating a fresh database.
- The regeneration moved only the kind enum's three encoders in
  `frb_generated.rs`, the enum and the ignored-functions comment in
  `api.dart`. `frb_generated.dart` did not change, so the content hash
  between the halves did not move.
- First run of the updated client test failed with one unhandled
  `CoreUnavailable`: the test attached its handler to the command sent
  before the refusal only after `pumpEventQueue`, by which time the
  reply had failed unhandled. The test was wrong, not the client; it
  now attaches `_settled` at send.
- 2026-10-11 review round 1 at a9df9091: exit accept, 0 findings, 2 notes (under Noticed in the result), no RFC. The reviewer ran its own probes but one mutation Edit was refused by the classifier.
