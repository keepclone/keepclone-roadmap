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
  trash for labels). Phone B restores "Work". A confirms: "Work" leaves
  every note on both phones, and its name the account's history (B037).
why: >-
  Application::purge_label (keepclone-core application/labels.rs:102)
  refuses only NoSuchLabel, then Labels::purge (keepclone-document
  account/labels.rs:234) writes Purged whatever state the id is in;
  trash and restore each match the state they expect, purge does not.
labels have a trash: >-
  LabelEntry::Trashed, answered as trashed: true; ADR-0018 "Deleting a
  label" makes deleting for good a second step taken from there.
before: >-
  frontend's LabelService.purge (label_service.dart:131) had the same
  hole, only its screen limited purge to TrashedLabel. Not a regression.
```

Keep has no label trash (its delete is final at once); the invariant is
ADR-0018's, whose second tier must not reach past the first. B068's
decisions carry over: the refusal sits in `Application::purge_label`,
no shared transaction is needed (one command at a time, pulls only in
`SyncPass`), a restore not yet pulled is out of scope, `Labels::purge`
stays. **A new `Failure` variant regenerates the bindings, so this runs
alone**, in the slot `B068`, `F125`, `F128`, `F130` and `F131` take.

Open: an id already `Purged` answers `Done` (today) or `NoSuchLabel`
(default here, as `Labels` hides it).

# Goal

Deleting a label forever only ever takes a label in the label trash at
the moment the command runs.

# Acceptance Criteria

- `PurgeLabel` of an active label (never trashed, or restored) writes
  nothing, answers `Refused` with `Failure::LabelNotInTrash { label_id
  }`, and every note keeps it; a core test restores then purges, red
  first. A trashed label, or an alias of one, is still purged.
- The variant is documented on the enum and in
  `core/doc/architecture/application-api.md`; bindings regenerated.
- mobile/'s labels screen says "Restored on another device — not
  deleted" (widget test); `mobile/doc/architecture/labels.md` says so.
- The core and mobile gates are clean.

# Evidence

- `core/crates/keepclone-document/src/account/labels.rs:234` — `purge`
- `core/crates/keepclone-core/src/application/labels.rs:102` — `purge_label`
- `mobile/lib/notes/labels/labels_screen.dart:186` — `_purge`
- `frontend/lib/notes/domain/label_service.dart:131` — the old purge
- `B068` preparation, 2026-09-23 — the finding
