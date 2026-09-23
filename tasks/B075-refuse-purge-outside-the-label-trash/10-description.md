# Refuse to delete forever a label that is not in the trash

# Abstract

`PurgeLabel` purges whatever label it resolves without checking that it
is trashed, so a Delete forever confirmed on one phone takes a label
another device restored meanwhile off every note, name and all.

# Context

```yaml
the person: >-
  phone A shows 'Delete "Work" forever?' on a row under Deleted labels
  (the per-row Delete forever is mobile/'s only purge; there is no Empty
  trash for labels). Phone B restores "Work", and A pulls it. A
  confirms: "Work" leaves every note on both phones, and its name the
  account's history (B037).
why: >-
  Application::purge_label (keepclone-core application/labels.rs:102)
  refuses only NoSuchLabel, then Labels::purge (keepclone-document
  account/labels.rs:248) writes Purged whatever state the id resolves
  to; trash and restore each match the state they expect, purge does not.
labels have a trash: >-
  LabelEntry::Trashed, answered as trashed: true; ADR-0018 "Deleting a
  label" makes deleting for good a second step taken from there, and
  ADR-0013 makes purge a separate act from trashing.
before: >-
  frontend's LabelService.purge (label_service.dart:131) had the same
  hole, only its screen limited purge to TrashedLabel. Not a regression.
```

Keep has no label trash (its delete is final at once); the invariant is
ADR-0018's, whose second tier must not reach past the first.

Decided here, B068's decisions carried over:

- **The refusal is the core's, per label**, in `Application::purge_label`:
  the id is resolved once (`Account::resolve_label`, the read
  `no_such_label` already makes); an id resolving to nothing answers
  `NoSuchLabel`, one resolving to an active label answers
  `Failure::LabelNotInTrash { label_id }` carrying the id as sent, and
  only a trashed one reaches `Account::purge_label`. Named as B068's
  `NoteNotInTrash`, declared beside `NoSuchLabel`.
- **No shared transaction.** One command runs at a time (the phone's
  actor `block_on`s each `dispatch(&mut self)` on one thread; a pull
  runs only inside `SyncPass`), and `purge_label` is synchronous with no
  `.await` between the resolve and the write. `Labels::purge` and
  `Account::purge_label` stay as they are.
- **An id already purged answers `NoSuchLabel`**, as today: `resolve`
  reads a purged id, and an alias ending in one, as nothing, so
  `TrashLabel`, `RestoreLabel` and `PurgeLabel` all say `NoSuchLabel`
  there. This task pins it; it changes nothing.
- An alias resolves to its label: an alias of a trashed label is purged,
  an alias of an active one refused.
- A restore made elsewhere and **not yet pulled** is not visible to the
  check; that race is ADR-0013 r4's, not this task's.
- **The shell maps the variant in this branch**, since it regenerates
  the bindings anyway: the labels screen says "Restored on another
  device — not deleted." and reads the labels again, so the row moves
  back among the active ones.
- **A message change: the bindings regenerate, so this runs alone**
  among branches that regenerate them, after `F130` and `F139`.

# Goal

Deleting a label forever only ever takes a label in the label trash at
the moment the command runs.

# Acceptance Criteria

- `PurgeLabel` of an active label (never trashed, or restored) writes
  nothing, answers `Refused` with `Failure::LabelNotInTrash { label_id
  }`, and the label keeps its name and every note keeps it; a core test
  restores then purges, seen red first.
- A restore pulled from another device is refused the same way (core
  test over `TwoDevices`, seen red first).
- A trashed label, or an alias of one, is still purged; an id already
  purged answers `NoSuchLabel`.
- The existing `a_label_operation_loses_no_name_and_brings_none_back`
  trashes `shopping` before purging it, and still proves the name leaves
  the account.
- The variant is documented on the enum and in
  `core/doc/architecture/application-api.md`; bindings regenerated.
- mobile/'s labels screen answers a refused Delete forever with
  "Restored on another device — not deleted." and shows the label among
  the active ones (widget test); `mobile/doc/architecture/labels.md`
  lists the sentence.
- The core and mobile gates are clean.

# Evidence

- `core/crates/keepclone-document/src/account/labels.rs:137,248` —
  `resolve`, `purge`
- `core/crates/keepclone-core/src/application/labels.rs:102,125` —
  `purge_label`, `no_such_label`
- `core/crates/keepclone-core/tests/application_account.rs:361,401`
- `mobile/lib/notes/labels/labels_screen.dart:121,186` — `_write`, `_purge`
- `frontend/lib/notes/domain/label_service.dart:131` — the old purge
- `B068` preparation, 2026-09-23 — the finding
