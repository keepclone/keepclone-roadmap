# Execution Prompt

Read `10-description.md` fully — it carries the four decisions already made,
so none of them is yours to reopen. This prompt assumes it.

Build the layer ADR-0022's 2026-08-10 revision decides: a service per
feature holding the business rules and owning the transaction boundary, a
repository holding rows, and nothing above the service reaching past it.

**Move code; do not improve it.** Every rule that comes out of a repository
lands in a service unchanged, bug for bug. If something looks wrong on the
way past, note it in `40-log.md` and leave it — a behaviour change hidden
inside a move is unreviewable, and the existing suite is the only proof this
task has.

Start with `Transactor` in `core/`, because everything else composes around
it: one method, `Future<T> run<T>(Future<T> Function() work)`, backed by
`AppDatabase.transaction`, fakeable in a test. Give it the zone marker
`T015` will read — a service opening a transaction is the only thing that
may later authorise a `markDirty` — and say so in its doc comment, so the
next reader knows why a plain wrapper carries a zone value.

Then one feature at a time, in this order — settings, labels, notes,
devices — each landing green before the next starts. Settings first because
it is the smallest and the other three read it; notes last because
`EditorSession` and `NotesListCubit` come with it.

Per feature: build the service, move the rules and `applyRemote` into it,
strip the repository to rows and queries, give the feature a `Module` that
builds and disposes both and publishes only the service, and move the call
sites. The repository leaves the widget context in the same step it stops
being needed there — do not leave a provider behind "for now".

Watch the two places the existing design is load-bearing and easy to break
while moving: the schedule must stay inside the caller's transaction
(`snapshot_queue.dart:44-51` says why), and `SnapshotQueue` must keep
creating its timers in its own zone (same file, `_ownZone`).

`fvm flutter analyze` clean, `fvm flutter test` green, and update
`frontend/doc/architecture.md` in the same pass — it currently says the
services do not exist.
