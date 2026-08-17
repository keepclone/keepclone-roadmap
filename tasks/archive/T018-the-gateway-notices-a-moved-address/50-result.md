# Commit

```text
refactor(frontend): let the gateway notice a moved address

`SettingsRecordHandler` compared its two pointers either side of an apply and
reported each move by naming `RecordKind.labels` and `RecordKind.devices` --
one feature knowing two others by name, and stale the day a third
pointer-addressed domain appears.

The registry already knows which record carries the addresses: it is the
account entry point, which `RecordFetch` names. `RecordGateway.receive` now
snapshots addresses before an apply and compares after, but only for that one
kind; every other record skips it on a single comparison. No handler names
another's kind, and a domain added later gets the recovery by answering the
members every handler already answers.

The settings handler loses the override and `SettingsService` with it.

Implements T018. ADR-0018 and ADR-0023, both revised.
```

# Summary

Detection joins the routing it was always paired with. `SettingsRecordHandler`
is now payload mapping plus a derived address, and holds nothing from another
feature.

**324 passed / 8 skipped before, 325 / 8 after** — the same 324, plus one.
`fvm flutter analyze` is clean.

# Changes

**Gateway**

`_knownAddresses()` returns every address by owning kind, with nulls dropped,
so "this device had no address for that kind" is *absent* rather than null and
the first-sighting case falls out instead of being tested for.
`_reportMovedAddresses()` re-reads each and calls `onAddressMoved()` where it
differs. `receive` runs both around the apply, inside the transaction that
already wrapped it, and only when `handler.fetchedWhen` is
`RecordFetch.accountEntryPoint`.

`addressMoved()` is gone from the public surface.

**Handler**

`RecordHandler.gateway` is gone; `markDirty()` is a handler's whole reach
back, with the registration check inside it. `setGateway` — public since the
class moved to its own file — now refuses a second, different gateway, so the
wider visibility cannot re-point a registered handler.

**Settings**

The `applyRecord` override and `_reportMove` are deleted, and `SettingsService`
with them. The class doc says where the reaction went and why it is not
written there, since that is what a reader of this file will look for.

# Tests

The five in `moved_pointer_republish_test.dart` were not touched and pass,
which is the proof this is a move: they already drove `gateway.receive`.

One added — *a record that is not the entry point cannot move an address*.
It guards the short-circuit, which is both the saving on the bulk-pull path
and the reason an arriving note can never trigger a republish.

# Documentation

`frontend/doc/architecture.md`, and the two ADR revisions that named the old
mechanism, now say the gateway sees the move. ADR-0023 gains a revision: what
moved, why it is the same fact as the entry point rather than an overload of
it, and what stopped being public.

# Follow-up

- **A record that carried addresses without being the entry point** would
  break the guard's premise. Composition already asserts exactly one entry
  point, so it would be a new decision rather than an accident — but it is
  the assumption to check if the pointer map ever grows a second level.
