# Log: B032

## Baseline, before the first edit

Branch `fix/B032-keep-holding-a-held-note` cut from `main` at `51c22df`.
The worktree's own branch carried one commit `main` does not
(`f718413`, the attachment ADRs); nothing here reads it.

```yaml
fvm flutter analyze: No issues found
fvm flutter test: All tests passed (2307)
cairn arch check: no findings
cairn adr check: no findings
grep "_release(HeldNoteVersion": "625, as expected before the change"
grep -c "holds the next one too": 0
cairn context ... | grep "hold outlives its session": nothing
git diff --stat app.dart, sync_engine, record_gateway, database: empty
```

## Two seams, because one cannot reach both windows

A transactor that runs one thing before the next outermost transaction
reaches "a release decided, its transaction not yet open", on both
paths. It cannot reach "a hold checked, not yet written": a check-then-
write `holdIfEditing` calls no transactor at all, so nothing in it fires.
Only the read is on that path, so the second seam is a held-version
repository that runs one thing after the next `heldFor`. Both are optional
`TestServices` arguments defaulting to today's wiring; the two classes
live in `editor_session_test.dart`.

The repository seam binds its callback to the test's zone. Invoked from
inside the hold's transaction without that, the release it starts nests
into the hold's transaction instead of queueing behind it.

## Against the tree before the fix

The seven existing tests in the group passed and all six new ones failed.
The committed-release test failed on `LateInitializationError`, not on an
assertion: the old `holdIfEditing` never reads the table for a note that
is not open, so the seam never fired. That failure proves nothing about
the window, so the plan's two risk checks were run against the fixed tree
instead. Each one broke a single guarantee in a scratch copy of
`note_service.dart`, then restored it (`cmp` against the copy):

```yaml
_release reads before its transaction:
  failed: [kept by a launch release that had already decided to run,
           kept by a closing editor that had already decided to release]
  passed: every other test in the group
holdIfEditing checks and holds without a transaction:
  failed: [never left held on a note whose release has committed]
  output: "isHolding: Expected a bool that ... Actual: <true>"
  passed: every other test in the group
```

In the check-then-write variant, the committed-release test sees the
release finish inside its interruption only because in-memory drift
settles a whole transaction on microtasks, well within
`pumpEventQueue`. With the transaction in place, the outcome does not
depend on that: the release queues behind the hold whatever the pump does.

## Judgement calls inside the plan

- `_heldNotes.add` runs inside the hold's transaction, before the commit,
  not after it. After it, an `endSession` landing between the commit and
  the add would miss the hold, flush and leave the note frozen until the
  next launch. Before it, that `endSession`'s release queues behind the
  hold's transaction. If the commit itself fails, the set over-reports,
  and the release it leads to finds no row and does nothing.
- `_release` still removes the note from `_heldNotes` when it finds no
  row. It announces nothing then: no copy notice, no remote apply.
- The ADR-0030 sentence sits after the "Unassembled edit" paragraph, not
  directly under the bullets, so the term stays next to its definition.
  Both are "after the three branches".
- `editor.md` said the `EditorState` swap happens "on the middle row"; the
  table has four rows now, so it says "second row".

## Plan corrected: two pages outside Files to Modify

Criterion 6 asks `frontend/doc/architecture/` to agree "wherever" it
describes when a version is held. Two pages the plan did not list do:
`outbox-gate.md` (what `frozen-by-owning-domain` is today) and
`settings-and-bootstrap.md` (the one case a note is not overwritten).
Each got one clause. Added to the plan's Files to Modify.

Left alone on purpose: the dated revision entries in ADR-0024 and ADR-0027
that quote the old condition. They record what ADR-0030 said on
2026-08-12. `cairn adr graph ADR-0030` shows no reverse edges to follow.
`persistence.md` describes `held_note_versions` as "versions waiting for
an editor to close". That was already loose before this task, because the
launch release existed, and it says nothing about when a version is held.
