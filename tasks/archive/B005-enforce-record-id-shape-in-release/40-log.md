# Execution Log

## 2026-08-09 — agent — context read, plan confirmed

Read `snapshot_queue.dart`, `record_ids.dart`,
`test/sync/record_id_shape_test.dart`, `doc/security.md`, ADR-0018 and
`doc/architecture.md`.

Findings that shaped the approach:

- The rule already exists as a predicate, `isRecordIdShape` in
  `sync/domain/record_ids.dart`, with its rationale documented there. The
  assert at `snapshot_queue.dart:205` restates that rationale in its message.
  Promoting it inline would leave the reason for *throwing rather than
  asserting* in the queue, which is not where the rule lives.
- Three documents claim the client "asserts" the shape, not two:
  `doc/security.md:97`, `doc/adr/0018-records-on-the-wire.md:110` **and**
  `doc/architecture.md:60`. The task named the first two; the third says the
  same thing and has to change with them.
- The existing tests already spell record ids as real v4 UUIDs
  (`snapshot_queue_test.dart:17-20`), so promoting the check breaks nothing.

Decision: put the guard next to the predicate as
`requireRecordIdShape(String)` rather than inlining an `if` in the queue. One
concept keeps one name, and the "why not an assert" reasoning belongs beside
the rule it guards, not at its single call site.

Next: implement the guard, update the queue, extend the test, correct the
three documents.

## 2026-08-09 — agent — exception type chosen

`ArgumentError`, via `ArgumentError.value(id, 'recordId', ...)`.

Reasoning, since the task asks for the choice to be deliberate:

- A malformed record id is a **bug in the caller that minted it**, not a
  condition anything above can recover from. Dart's convention for that is
  `Error`, not `Exception`; the repository's own `SyncCodecException` and
  `DecryptionFailure` are the other case — bad input from the wire, which a
  caller is expected to handle.
- `ArgumentError` specifically, because the offending value arrives as an
  argument. `StateError` would claim the receiver was in the wrong state,
  which is false: the queue is fine, the id is not.
- `ArgumentError.value` puts the rejected id and the parameter name into the
  message, so the failure names the landmark it refused rather than only the
  rule.

Deliberately **not** a new custom type: nothing catches this, and a type
nobody discriminates on buys only a name.

## 2026-08-09 — agent — how a test proves "outside debug semantics"

`fvm flutter test` runs with asserts enabled, so no test can execute with
assert semantics off. What a test *can* prove is that the check is not an
assert at all: an assert failure is an `AssertionError`, and the new test
requires an `ArgumentError`. A check that throws `ArgumentError` in debug
throws it in release too, because nothing about it is conditional on build
mode. That reasoning is written into the test rather than left implicit.

## 2026-08-09 — agent — observation, not fixed

`resumeScheduled` catches everything and logs `severe`. A `scheduled_snapshots`
row holding a malformed id — only reachable from a database written by a build
that predates this check — now aborts the resume loop and takes the remaining
rows of that launch with it, instead of the id sliding through.

Not changed: the rows are not lost (they stay in the table for the next
launch), the failure is logged loudly, and per-row error isolation in
`resumeScheduled` is a different decision from this task's. Recorded here so
the next reader finds it named rather than discovers it.

## 2026-08-09 — agent — the new test was checked for discrimination

A test that demands a throw passes for any throw, so the guard was
temporarily reverted to `assert(isRecordIdShape(id))` and the file re-run:
both new tests failed (`AssertionError` where an `ArgumentError` was
demanded), and the other five kept passing. Reverted immediately.

That is the evidence behind the "outside debug semantics" criterion: the
tests do not merely pass with the fix, they fail with the thing the fix
replaced.

## 2026-08-09 — agent — implemented and validated

Changed: `record_ids.dart` (guard added), `snapshot_queue.dart` (assert →
guard call), `record_id_shape_test.dart` (two tests, header corrected),
`snapshot_queue_test.dart` (header comment corrected), `doc/security.md`,
`doc/adr/0018-records-on-the-wire.md`, `doc/architecture.md`.

`fvm flutter analyze`: no issues found. `fvm flutter test`: 264 passing, 6
skipped — the `test/integration/` cross-boundary tests, which skip themselves
when no backend answers at `localhost:8080`, as they are built to.

`fvm dart format` left `test/sync/sync_codec_test.dart` reported as
unformatted. Pre-existing and untouched by this task, so not reformatted
here.

Next: `50-result.md`, then status `review`.
