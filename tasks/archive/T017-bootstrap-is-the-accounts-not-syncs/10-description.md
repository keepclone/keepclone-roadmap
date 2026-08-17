# Move the account's bootstrap sequence out of the sync engine

# Abstract

A startup sequence is buried in a private method in sync

# Context

`SyncEngine._bootstrap()` fetches the settings record, reads the labels
pointer out of it, and fetches that too, before the first cursor scan
([ADR-0018](../../../adr/0018-records-on-the-wire.md)). It is a
prioritisation, not a correctness mechanism, and it runs once per session.

Two things are wrong with where it lives.

**It is a startup concern sitting below the record layer.** `RecordGateway`
moves records between a domain and the wire (`T015`,
[ADR-0023](../../../adr/0023-records-route-to-their-domain.md)); it has no
business with an app being ready. Reading "what happens when this account
starts" means reading a private method in `sync/domain/`, and the one fact
worth stating there — that the order exists because the second address is
*inside* the first record — has to be reconstructed from the code.

**The set of records is a hard-coded pair.** A domain added in a year is
prefetched only if somebody remembers to edit sync. The omission is already
there: device names are addressed by the same pointer map, are wanted on the
account screen, and are not bootstrapped.

## Two shapes rejected on the way

Recorded because they are the obvious answers and both were argued.

- **A fixpoint** — fetch every address currently known, repeat until a round
  adds nothing. Correct, shorter, and it discovers at runtime a dependency
  that is static, documented and one level deep. It hides in control flow the
  fact the reader came for, and `while (true)` is a smell here rather than a
  solution.
- **`RecordKind` carrying the attribute.** The right instinct — the enum is
  the chokepoint a new kind cannot pass — and the wrong location. The enum is
  the wire's own vocabulary and its values are serialised; whether a domain's
  state is wanted before the shell renders is a property of that domain. It
  would also reverse `T015`, which moved `keepsOnlyNewestVersion` off the
  enum for exactly that reason. The handler is the same chokepoint one step
  later, in the layer that has the answer.

`Module.bootstrap()` was considered and dropped on something concrete:
`NotesModule` owns two kinds, so a module-level answer cannot say "the label
set yes, notes no".

# Goal

The order is one file, read top to bottom, above sync. Membership is declared
by each domain and impossible to skip. `sync/` keeps only the *when*.

# Acceptance Criteria

- `AccountBootstrap` at the composition layer, stating the two steps in
  order, with the reason for the order in the code.
- `sync/` depends on it only through `BeforeFirstPull`, whose one method is
  handed a fetch-and-apply function and can therefore do nothing else.
- `SyncEngine` keeps the trigger and the retry: once per session, behind a
  flag set only after the step succeeds, so a launch that starts offline
  still gets the fetch when the network returns.
- `RecordHandler` declares a `RecordFetch` — **abstract, no default**, so a
  new domain cannot acquire an answer by inheriting one. `knownAddress()`
  becomes abstract for the same reason.
- Composition asserts exactly one kind claims `accountEntryPoint`.
- Device names are bootstrapped, which they were not.
- No wire change, no schema change, and no change to what is fetched for the
  kinds that already were.
- Tests: the entry point is fetched before the addresses inside it; a device
  the account has told nothing asks only for the entry point; a returning
  device asks for what it already knows; no entry point and two entry points
  each fail composition.
- `fvm flutter analyze` clean, `fvm flutter test` green, and both ADRs and
  `frontend/doc/architecture.md` describe where the sequence lives.

# Evidence

- `frontend/lib/sync/domain/sync_engine.dart` — `_bootstrap()` as `T015` left
  it: two hard-coded kinds, in a private method, in the wrong layer.
- `doc/adr/0018-records-on-the-wire.md` — prioritised bootstrap, and why the
  settings record is the entry point.
- `doc/adr/0023-records-route-to-their-domain.md` — what the gateway is for,
  and why per-kind properties live on the handler rather than on the enum.
- `40-log.md` — the design argument, including the two rejected shapes.
