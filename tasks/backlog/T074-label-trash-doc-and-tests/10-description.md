# Say that renaming or creating a label brings it out of the trash, and pin Trash and Restore of a purged label

# Abstract

A doc gap and a test gap in the core's labels, found while preparing
`B075`.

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
