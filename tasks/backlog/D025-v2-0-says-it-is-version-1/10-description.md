# Say in the v2.0 milestone that it is version 1, the transition closed

# Abstract

The v2.0 milestone's title and goal in the store still say what it was
planned as ("the note model catches up with Keep's": checkboxes,
Keep's markup, attachments, v1's postponed defects). What it is now is
the release path: version 1 of the app, the shell transition closed at
F117, holding only what loses data, freezes, or is met weekly. v2.1's
goal is already written against that ("what can follow version 1");
v2.0's is not, so the two read as unrelated plans. Store-only.

# Context

```yaml
milestones/v2.0-checklists/meta.yml, at store c32f3f1:
  title: "the note model catches up with Keep's"
  goal:  "Finish what a note is - checkboxes as a view over one
          document, Keep's own markup, and attachments - and clear the
          defects v1 deliberately postponed. v3 imports into the model
          this leaves behind."
milestones/v2.1-after-version-1/meta.yml:
  title: "what can follow version 1"
  goal:  "Everything v2.0 held that a person using version 1 daily
          would not lose data to, see freeze, or hit in a normal week"
the rule the lead places by (2026-09-26): v2.0 is version 1; only what
  loses data, freezes, or is met weekly belongs before F117; everything
  else is v2.1
```

No task, no roady command and no repository file needs to change for
this: the milestone's `meta.yml` is the store's own record.

## Open questions

- The directory is `v2.0-checklists`. Renaming it to match (as v2.1's
  `v2.1-after-version-1` does) is in reach if roady keys a milestone by
  its `id` and not its directory; `roady task check` after the rename
  says. Otherwise the name stays and only the title and goal change.
- The exact wording is the maintainer's; a draft: title "version 1:
  the transition closed", goal naming the shell on the core (F117 as
  its last step) and the placement rule above.

# Goal

A reader of `roady roadmap status` sees v2.0 described as version 1
with the transition closed, and v2.0 and v2.1 read as the two halves of
one release path.

# Acceptance Criteria

- `milestones/v2.0-*/meta.yml`'s `title` and `goal` say v2.0 is
  version 1 of the app with the transition closed, and state the
  placement rule (data loss, a freeze, or met weekly).
- `roady task check` is clean afterwards.
- No task's placement changes.

# Evidence

- `milestones/v2.0-checklists/meta.yml` and
  `milestones/v2.1-after-version-1/meta.yml` in the store
- The lead's filing brief of 2026-09-26 (the placement rule)
- `F117` (the transition's last step)
