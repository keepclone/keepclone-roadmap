# Commit

```text
doc(frontend): stop calling the client's own tables materialized

"Materialized" means derived-and-stored, and for everything the client
writes the derivation runs the other way: the notes, documents, labels
and settings tables are the source a snapshot is assembled from, not a
projection of any log — there is no local log at all. Say "domain
tables", and keep "materialize" for the inbound apply path, where an
arriving record really is turned into rows.
```

# Summary

21 occurrences of "materiali*" outside task history were judged against the
rule in `10-description.md`. Ten were replaced, eleven kept.

The word survives in exactly two places, and both are correct:

- **The inbound apply path**, where a pulled record is turned into rows —
  `SyncRepository`, ADR-0024 §1, ADR-0027's fork narrative.
- **ADR-0001's sense**, "no server-side materialized copy", meaning no
  readable copy rather than no projection — ADR-0001 itself, untouched by
  the rule, and the sentence in `doc/security.md` that restates it.

# Changes

**Code comments (11 files, comments only).**

- `frontend/lib/sync/data/snapshot_queue.dart` — the five clearest
  inversions, including the one the task was raised over ("reads the
  materialized rows back at flush time"), now "reads the domain tables at
  flush time to build the payload". The scheduling rule becomes "Schedule
  inside the transaction that **wrote** the change".
- `frontend/lib/sync/data/record_snapshots_table.dart`,
  `scheduled_snapshots_table.dart`, `sync_repository.dart` (the `_forget`
  doc; the apply-path sentence above it is unchanged).
- `frontend/lib/notes/data/notes_table.dart`, `documents_table.dart`,
  `note_repository.dart`, `document_repository.dart`,
  `label_repository.dart`. The idiom `"materialize, then queue"` becomes
  `"write the row, then queue"` in both repositories that name it.
- `frontend/lib/sync/domain/sync_activation.dart`,
  `sync_module.dart` — a reification sense rather than the defect, rewritten
  as plainer English; see `40-log.md` for why they were in scope at all.
- `frontend/test/notes/document_repository_test.dart` — one test name and
  one comment.

**Documentation.**

- `frontend/doc/architecture.md` — the persistence table's two rows, the
  `EditorSession` funnel, the outbox paragraph, the coalescing paragraph,
  and the preconditions heading. Plus the direction sentence the task asks
  for, at the head of `## Sync`:

  > **The domain tables are primary, and the client keeps no local change
  > log.** `notes`, `documents`, `labels` and `settings` are written
  > directly by their repositories; a snapshot is assembled *from* those
  > rows at flush time, never the other way round. History lives on the
  > server (ADR-0016), so there is nothing local to replay — a pulled
  > record is applied and discarded.

  Placed after the flush diagram rather than before it, so the section's
  opening colon still introduces the diagram. The persistence table then
  gained the definition the term needed — the first five rows named as the
  domain tables, the rest as sync's bookkeeping — because "the domain
  tables above" was already being used there before anything said what
  they were.
- `doc/adr/0016` §Cadence, `doc/adr/0024` §What is decided, `doc/adr/0027`
  §The defect this closes, `doc/adr/0028` §What is decided — wording only.
  No decision content moved, and no `## Revisions` section was touched
  (checked against each ADR's section boundaries).
- `doc/architecture.md` and `doc/security.md` needed no edit: their single
  occurrence each is a sense the rule keeps. Recorded here because the
  acceptance criteria name both files.

**Unexecuted tasks.** `doc/roadmap/tasks/**` is excluded as *history*, but
a task that has not run is a specification, not a record — its words become
tomorrow's comments. So four were carried:

- `B010`, `F042`, `F043` write prose into exactly the files this swept.
  `B010`'s Context now says "domain tables"; all three prompts state the
  rule and point at the direction sentence. `ai_confidence` unchanged at 5,
  since no Goal or Acceptance Criteria moved.
- `F021`'s Goal and one criterion said the FTS index is maintained by "the
  same write funnel that materialises notes" — the inversion in the one
  place it would have misled a builder, since the index hangs off that
  funnel precisely because the funnel *writes* the domain tables. Both now
  say so. It has no `ai_confidence` (predates the field, backfilling
  forbidden), so the Goal/AC reset rule does not apply.
- `F013` and `B003` were checked and left: both use the inbound sense.

**Untouched, deliberately:** `doc/adr/0001-*`, completed tasks under
`doc/roadmap/tasks/**`, every `## Revisions` section, and
`doc/history/architecture-v1.md` — an archived document, history on the
same reasoning that excludes finished task files.

# Tests

- `fvm flutter analyze` — **No issues found!**
- `fvm flutter test` — **264 passed, 6 skipped.** The skips are
  `test/integration/`, which self-skips when the backend is unreachable
  ("no backend at http://localhost:8080"); that is the suite's documented
  design, not a failure introduced here.

Both results are the evidence that the sweep stayed in comments: no
identifier was renamed, so nothing could have compiled differently.

# Documentation

This task *is* the documentation change. Nothing in `doc/adr/` changed
meaning, so no ADR needed superseding and no index entry moved.

# Follow-up

None. Every occurrence outside finished task files was judged, the four
unexecuted tasks that would have reintroduced the word were carried, and
the term is now defined where it is first used rather than only implied by
consistent usage.
