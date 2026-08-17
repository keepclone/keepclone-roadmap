# Execution Log

## 2026-08-12 — agent — started

Read the task, `ADR-0024`, `ADR-0023`, `ADR-0030` and the sync layer.
Dependencies `T004` and `T015` are `done`, and the seam the plan is written
against exists.

Implementation order: app version → `UnreadableRecord` → the read seams →
the transport's `RemoteContent` → the ledger → `SyncEngine` → wiring →
tests → docs.

Next: the value types, bottom-up, so the compiler drives the rest.

## 2026-08-12 — agent — implemented

Built bottom-up, compiler-first: `UnreadableRecord` and the read seams, the
`RemoteContent` sealed type, the ledger, then `SyncEngine`. `lib/` was clean
before any test was touched, which kept the mechanical churn (every
`RemoteSnapshot` construction) separate from the behaviour change.

Five things the plan did not say, and why:

1. **`errorType` holds a short constant, not a runtime type name.**
   `FormatException` tells a user nothing, and its message is exactly what
   must not be stored. The constants live in `unreadable_record.dart`.
2. **`readPayload` catches `TypeError` as well as `FormatException`.** The
   hand-written `fromJson`s cast (`json['title'] as String?`) as well as
   parse, so a wrong-typed field arrives as a `TypeError`. It is confined to
   the read, which does nothing but parse — so this is not the `catch (_)`
   §5 forbids.
3. **No `restamp` on the repository.** A retry that fails holds the same
   `seq` again and the upsert replaces the verdict, so the method the plan
   listed would have been a second way to do one thing.
4. **The replay runs before `_fetchFirst`, not just before `_pullAll`.** A
   held settings record is the account's entry point; repairing it before
   the prioritised fetch means the fetch has the addresses it names.
5. **`_kindOf` reads the envelope's kind when holding a version behind
   another hold.** Nothing applies it, but it can still say what it is, and
   a report that says "kind unknown" for a note nobody tried to read would
   be needlessly vague.

`RecordGateway._handlerFor`'s `StateError` kept its throw and lost its
"names B003" comment: with `RecordKind` a closed set, a record from a newer
build is held at `fromWire` and never reaches the registry, so reaching it
with no handler can only mean a gateway assembled by hand. `ADR-0023` said
that seam differently and was corrected in the same pass.

Validation: `fvm flutter analyze` clean; `fvm flutter test` 385 passed, 8
skipped. The 8 are the live-backend tests, so the backend was started with
`docker compose up -d --build` and they were run separately — 8 passed
against a real server with real ciphertext — and the stack was torn down
again.

Next: `50-result.md`, and the task to `review`.
