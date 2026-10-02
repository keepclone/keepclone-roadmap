# Say how a trashed label comes back; test trash and restore of a deleted one

# Abstract

No doc says that creating a label under the name of one in the trash
brings that label back with its notes; B075 found that renaming a
trashed label does the same, still to be confirmed in the code. Nor does
any test cover moving to the trash or restoring a label already deleted
for good. Both gaps were found while preparing B075, and leave the next
developer without the rule or a check of it.

# Context

```yaml
doc gap:
  creating a label under the name of a trashed label brings that label
  back, with its id and its notes
  (core/crates/keepclone-core/src/application/labels.rs:97-99, the
  create_label doc comment); renaming a trashed label also brings it
  back (B075's finding, not checked here). No architecture doc says
  either (core/doc/architecture/, the labels page)
test gap:
  Trash and Restore of a label id that was deleted for good (purged)
  have no test; PurgeLabel of one is pinned to answer NoSuchLabel
  (B075)
```

# Goal

The labels doc states both ways a label leaves the trash, and the
commands on a purged id are pinned.

# Acceptance Criteria

- The core's labels doc says that a create under a trashed label's name
  and a rename of a trashed label bring it out of the trash (after
  confirming the rename case in the code).
- Core tests: Trash and Restore of a purged label id answer
  `NoSuchLabel` and change nothing.
- The core gates in `CLAUDE.md` are clean.

# Evidence

- `B075`'s preparation findings (the lead's note of 2026-09-23)
- `core/crates/keepclone-core/src/application/labels.rs:97-99`
