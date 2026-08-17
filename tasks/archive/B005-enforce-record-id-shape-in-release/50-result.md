# Commit

```text
fix(frontend): enforce the record-id shape in release builds

The client's half of the record-id shape rule was an assert, which Dart
strips from release builds -- so in the shipped app only the server held
the line, the one party doc/security.md and ADR-0018 say the property
must not depend on.

Promote it to a plain check that throws ArgumentError, placed beside the
predicate it guards rather than at its call site, and correct the three
documents that described the client half as an assert.
```

# Summary

`SnapshotQueue` is the single point every outgoing record passes through, and
it asserted that each record id is a lowercase v4 UUID. Dart strips asserts
from release builds, so the shipped app enforced nothing — while
`doc/security.md`, `doc/adr/0018-records-on-the-wire.md` and
`doc/architecture.md` all stated the property is established client-side and
holds regardless of what the server does.

The check is now an ordinary `if` that throws in every build mode. The cost is
one regex per record against a five-second debounce, which is not a cost worth
an assert.

# Changes

**`frontend/lib/sync/domain/record_ids.dart`** — new
`requireRecordIdShape(String)`, next to the `isRecordIdShape` predicate it
guards. Placed here rather than inlined in the queue because the rule and the
reason for enforcing it unconditionally belong together; the queue is its
caller, not its owner.

It throws `ArgumentError.value(id, 'recordId', ...)`. The type is a decision,
not a default:

- An id of the wrong shape is a **bug in whatever minted it**, not a condition
  to recover from. Dart's convention for that is `Error`. The codebase's
  `SyncCodecException` and `DecryptionFailure` are the other case — bad input
  arriving from the wire, which a caller is expected to handle.
- `ArgumentError` rather than `StateError`, because the offending value
  arrives as an argument; the queue's own state is fine.
- `.value` puts the rejected id and the parameter name in the message, so the
  failure names the landmark it refused rather than only the rule.

No custom type was added: nothing catches this, and a type nobody
discriminates on buys only a name.

**`frontend/lib/sync/data/snapshot_queue.dart`** — the five-line assert
becomes `requireRecordIdShape(recordId)`, still the first statement in
`_schedule`, so a malformed id is refused before a row is written.

# Tests

`fvm flutter test`: **264 passing, 6 skipped.** The six are the
`test/integration/` cross-boundary tests, which skip themselves when no
backend answers at `localhost:8080` — their designed behavior, not a failure.

`fvm flutter analyze`: **no issues found.**

Two tests added to `test/sync/record_id_shape_test.dart`:

- *the queue refuses a record id of the wrong shape* — requires an
  `ArgumentError` carrying the rejected id.
- *a refused record id leaves nothing scheduled* — proves the failure is loud
  rather than partial: it lands before `scheduled_snapshots` is written.

**How they prove the check survives release.** The suite runs with asserts
enabled, so no test can execute under release semantics. What these prove
instead is that the check does not depend on those semantics at all: a failed
assert is an `AssertionError`, and demanding an `ArgumentError` passes only
while the rule is an ordinary `if` that no build mode strips.

That discrimination was verified, not assumed. The guard was temporarily
reverted to an assert and the file re-run: both new tests failed, the other
five passed. See `40-log.md`.

# Documentation

Three documents described the client half as an assert; the task named two,
and `doc/architecture.md` said the same thing.

- **`doc/security.md`** — "an assert at `SnapshotQueue`" becomes a rejection
  "in every build mode rather than only where asserts run". The surrounding
  paragraph, which calls this a schema tripwire rather than a security control
  and says the property is established client-side, is now true as written.
- **`doc/adr/0018-records-on-the-wire.md`** — the enforcement paragraph now
  says the client half is a plain check rather than an assert, and why: the
  ADR's own claim that the shape is built client-side is what a debug-only
  check contradicts.
- **`doc/architecture.md`** — "The client asserts it where records enter the
  sync queue" becomes a rejection in every build mode.

No decision changed, so ADR-0018 keeps its `Accepted, revised` status and no
other ADR's reasoning is affected: the two-sided enforcement it decided is
intact, and what changed is the mechanism on one side. Two test header
comments that told the next reader the queue "asserts" the rule were corrected
in the same pass.

# Follow-up

**`resumeScheduled` swallows this throw into a `severe` log.** It catches
everything by design, so a `scheduled_snapshots` row holding a malformed id
now aborts that launch's resume loop and takes the remaining rows with it.
Only reachable from a database written by a build predating this check, the
rows are not lost, and the failure is logged loudly — but per-row error
isolation there is a real question this task deliberately did not open.

**`test/sync/sync_codec_test.dart` is reported as unformatted** by `fvm dart
format`. Pre-existing and unrelated; left alone rather than folded into this
change.
