# Analysis

First in the v1 order, deliberately: three sync tasks (`B010`, `F042`,
`F043`) and their ADRs are about to add prose to exactly these files, and
fixing the vocabulary after they land means correcting more text than
exists today. Cheap now, cheaper than later, and it costs nothing to
sequence first because it depends on nothing.

Mechanical, with one judgement per site. The rule in `10-description.md`
decides every case; where it does not, the site is inbound-apply and keeps
the word.

# Implementation Strategy

Sweep by layer, because the direction of the derivation is obvious per
layer: `frontend/lib/notes/` and `frontend/lib/sync/data/` first (mostly
outbound, mostly renamed), then the two architecture docs and
`doc/security.md`, then ADR prose outside Revisions. Add the direction
sentence last, once the surrounding text is consistent with it.

# Files to Modify

Code comments (9 files):

- `frontend/lib/sync/data/snapshot_queue.dart` (5 occurrences — the
  clearest inversions)
- `frontend/lib/sync/data/sync_repository.dart`,
  `record_snapshots_table.dart`, `scheduled_snapshots_table.dart`
- `frontend/lib/sync/sync_module.dart`,
  `frontend/lib/sync/domain/sync_activation.dart`
- `frontend/lib/notes/data/note_repository.dart`,
  `document_repository.dart`, `label_repository.dart`

Docs:

- `doc/architecture.md`, `doc/security.md`,
  `frontend/doc/architecture.md` (plus the new direction sentence)
- ADR prose outside Revisions: `0016`, `0024`, `0027`, `0028`

Untouched: `doc/adr/0001-*` and everything under `doc/roadmap/tasks/`.

# Task Checklist

- [x] Sweep `frontend/lib/sync/` comments per the rule.
- [x] Sweep `frontend/lib/notes/` comments per the rule.
- [x] `doc/architecture.md`, `doc/security.md`,
      `frontend/doc/architecture.md`.
- [x] ADR prose outside Revisions; ADR-0001 untouched.
- [x] Direction sentence added to `frontend/doc/architecture.md`.
- [x] `fvm flutter analyze` clean, `fvm flutter test` green.

Two sites the plan did not list, resolved during execution and recorded in
`40-log.md`: `frontend/test/notes/document_repository_test.dart` is in
scope (prose, and a test name is read as documentation),
`doc/history/architecture-v1.md` is not (history, like
`doc/roadmap/tasks/**`).

`doc/architecture.md` and `doc/security.md` turned out to need no edit:
their single occurrence each is a correct sense the rule keeps.

# Risks

- **Scope creep into identifiers.** Nothing in `lib/` is *named*
  `materialized`, so there is no rename to be tempted by — if one turns
  up, leave it and note it.
- **Over-correcting the inbound path.** ADR-0024's usage is right; losing
  it would remove the one place the word is accurate and make the rule
  look arbitrary to the next reader.
- **Collision with in-flight sync work.** If `B010`/`F042`/`F043` have
  started, rebase order is this task first — that is why it is sequenced
  ahead of them.
