# Analysis

Position 34 of 34 in the v1 execution order.

Closes v1 by leaving one backlog and one set of links behind - only possible
once the v1 items have settled into done or deferred.

The retirement half happened outside this task, ahead of its position: all
four orphan docs are gone and their open items are tasks here. Only the
linking half is left, and it no longer depends on v1 settling - it can run
whenever. It stays at position 34 because that is where "the links are
correct" is worth asserting.

# Task Checklist

- [x] Fold the open items from the four planning docs into doc/roadmap/ as
      tasks, so this is the single backlog. The user's handwritten backlog
      was never edited, only read.
- [x] Retire the four docs. Done by deletion rather than by re-scoping them
      as handoff notes or moving them under doc/history/; git history is the
      record.
- [x] Add doc/roadmap/, doc/encryption.md and doc/recovery.md to CLAUDE.md's
      "Start here".
- [x] Confirm README.md points at the roadmap where a reader looks for what
      comes next. It did, in "Status"; also added to README's own "Start
      here", which had encryption.md and recovery.md already and was missing
      only the roadmap.
- [x] Grep for any remaining pointer to a retired planning doc.

Added during execution, once that grep showed the plan had looked only at
docs and not at the roadmap's own files (see `40-log.md`):

- [x] Recover the three facts that tasks were being sent to a retired doc to
      fetch, and inline them: F006's German snackbar string, T010's
      `docker compose down -v` caveat, D004's test-command item.
- [x] Strip every citation of a retired doc from the 45 non-final tasks that
      carried one, and ground the four left with an empty Evidence section
      in live code.
- [x] Leave the three final-status tasks untouched: their citations are part
      of a closed record.

# Risks

- The "Start here" list is read by every agent session, so a wrong or
  bloated line there costs more than an ordinary doc edit. Match the
  existing entries' length and voice.
