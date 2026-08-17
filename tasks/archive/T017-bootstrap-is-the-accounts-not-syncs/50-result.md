# Commit

```text
refactor(frontend): let the account own its bootstrap sequence

"Fetch the settings record, then the addresses inside it" was a private
method in `SyncEngine`. It is a startup sequence rather than a property of
syncing, and burying it below the record layer meant the one fact worth
reading -- that the order exists because the second address is inside the
first record -- had to be reconstructed. The set of records was a hard-coded
pair, so a domain added later is prefetched only if somebody remembers to
edit sync. Device names already showed the omission.

`AccountBootstrap` now states the two steps in order, above sync. Each
`RecordHandler` declares a `RecordFetch` -- abstract and without a default,
so joining record-based sync means answering. Sync keeps only the *when*,
through `BeforeFirstPull`: it is the layer that knows there is connectivity,
so it runs the step before its first pull and again if it failed.

Device names are bootstrapped now, which they were not.

No wire change and no schema change.

Implements T017. ADR-0018 and ADR-0023, both revised.
```

# Summary

The sequence is `frontend/lib/account_bootstrap.dart`, two statements with
the reason for their order beside them. `SyncEngine` keeps the trigger and
the retry and nothing else. `RecordGateway` gains one address query and keeps
no opinion about startup.

**318 passed / 8 skipped before, 324 / 8 after.** `fvm flutter analyze` is
clean.

# Changes

**New**

- `sync/domain/record_fetch.dart` — `accountEntryPoint`, `afterEntryPoint`,
  `withTheCursorScan`, each documented with what makes a kind that one.
- `sync/domain/before_first_pull.dart` — the interface sync depends on, and
  `FetchRecords`. Handing the fetch in rather than holding it is what bounds
  an implementation: its whole capability is in the signature.
- `account_bootstrap.dart`, beside `app.dart`.

**Handlers**

`fetchedWhen` is abstract with no default, and `knownAddress()` became
abstract for the same reason — a kind declaring `afterEntryPoint` while
inheriting a null address would be silently left out. Notes answer
`withTheCursorScan` and null, and say why in one line each.

**Gateway**

`addressesFor(RecordFetch)` replaces `knownAddressOf(RecordKind)`, which had
one caller. `requireComposed()` gained its third check: exactly one kind
claims the entry point.

**Engine**

`_bootstrap()` is gone. `_fetchFirst()` runs the injected step once, behind a
flag set only on success; `_fetchAndApply` takes a list and is what the step
is handed.

# Tests

`test/account_bootstrap_test.dart` — four. The order is pinned by recording
what each round asks for while the entry point lands between them, so the
test fails if the two steps are ever collapsed: a fresh device asks for the
entry point and *then* for the two addresses that did not exist a moment
earlier. Plus a device the account has told nothing (one round, then
nothing), a returning device (asks for what it already knows), and that every
kind answering `afterEntryPoint` is asked for.

`test/sync/record_gateway_test.dart` — two more: no entry point and two entry
points each fail composition.

# Documentation

`frontend/doc/architecture.md` — the bootstrap paragraph now says where the
sequence lives, what sync keeps, and why the attribute is not on
`RecordKind`.

ADR-0018 gains a revision: what moved, what sync kept, and the two shapes
rejected on the way — a fixpoint, and `RecordKind` carrying the attribute.
ADR-0023 gains one: the handler's surface grew by one required member, for
the same reason `keepsOnlyNewestVersion` is there, and the gateway did not
gain a startup concern.

# Follow-up

- **Two steps is what the pointer map has.** A third phase would be a new
  decision rather than a generalisation of this one; `RecordFetch` should not
  grow a priority number.
- **`Module.bootstrap()` becomes right** the moment a domain needs to *do*
  something at startup rather than fetch something — invoked from the
  sequence, which knows the order, rather than from construction.
