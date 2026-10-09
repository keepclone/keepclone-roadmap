# Say how a trashed label comes back; test trash and restore of a deleted one

# Abstract

A label in the label trash leaves it three ways: Restore, a create
under its name, and a rename. The core's docs name the first two but
not the rename, and say the label comes back "under what it was
called", which is wrong when the name typed differs ("work" for a
trashed "Work"). No test covers a rename of a trashed label, nor
Trash, Restore or Rename of a label already deleted for good. The next
developer is left without the rule and without a check of it.

# Context

```yaml
create under a trashed label's name:
  brings that label back, under its own id, with its notes, and under
  the name as typed (Labels::create, document crate). Documented:
  core/doc/architecture/application-api.md, "Labels, and the names
  that must not be lost", CreateLabel row. Tested at both layers
rename of a trashed label:
  brings it out of the trash, active under the new name
  (Labels::rename: "Renames a label, and makes it active"). Confirmed
  in the code; in no doc and no test
reached from the shell:
  the Android labels screen offers no rename on a row under Deleted
  labels; a rename row left open while a pull trashes the label is
  the path, and the screen re-reads Labels after Done
commands on a purged id:
  PurgeLabel -> NoSuchLabel is tested; TrashLabel, RestoreLabel and
  RenameLabel answer NoSuchLabel too (application/labels.rs,
  no_such_label: a purged id resolves to nothing), which the API doc
  claims for Trash and Restore, and no test checks
Google Keep:
  has no label trash; deleting a label takes it off every note at
  once. The label trash is ADR-0018's own tier, so how a label leaves
  it is this app's rule, not Keep's
```

Decided (defaults under a lead, open to veto in `30-plan.md`): the
rename rule is documented as the code has it, not changed; the doc
home is the API doc's labels section, with a trap heading; Rename of a
purged id joins Trash and Restore in the tests.

# Goal

The core's labels doc states every way a label leaves the trash, and a
test pins each one that had none, as well as the label commands on a
purged id.

# Acceptance Criteria

- The core's API doc says that Restore, a create under a trashed
  label's name and a rename of a trashed label each bring it out of
  the trash, and under which name each brings it back.
- Core tests: a rename of a trashed label answers `Done` and leaves it
  active under the new name, with its id and its notes.
- Core tests: Trash, Restore and Rename of a purged label id answer
  `NoSuchLabel` and change nothing.
- The core gates in `core/CLAUDE.md` are clean.

# Evidence

- `B075`'s preparation findings (the lead's note of 2026-09-23)
- `core/crates/keepclone-document/src/account/labels.rs`, `Labels::rename`
  and `Labels::create`
- `core/crates/keepclone-core/src/application/labels.rs`, `on_label` and
  `no_such_label`
- `core/crates/keepclone-core/tests/application_account.rs`,
  `a_label_id_the_account_does_not_hold_names_itself` (an unknown id,
  never a purged one) and `a_label_already_deleted_forever_is_no_such_label`
