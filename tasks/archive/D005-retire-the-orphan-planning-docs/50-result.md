# Commit

```
doc(roadmap): make the roadmap the linked single backlog

Add doc/roadmap/, doc/encryption.md and doc/recovery.md to CLAUDE.md's
Start here, and the roadmap to README's. Inline the three facts that
tasks were being sent to a retired doc to fetch, and drop every citation
of a retired doc from the tasks that are not at a final status.

Closes D005.
```

# Summary

D005 asked for one backlog with one set of links behind it. The retirement
half was already done by hand: all four orphan planning docs are gone and
their open work exists here as tasks. This run finished the linking half and
swept out what still pointed at the retired docs — including a class of
damage the task's plan had not looked for, where three tasks told their
executor to go and read a file that no longer exists.

The retire-or-re-scope fork the task was written with is closed in favour of
retiring: nothing was moved under `doc/history/`, and git history is the
record.

# Changes

**Linking, the task's own criteria**

- `CLAUDE.md` — "Start here" gains `doc/encryption.md`, `doc/recovery.md`
  and `doc/roadmap/`. It is the list every agent session reads, and it was
  the one place the backlog was not reachable from.
- `README.md` — "Start here" gains `doc/roadmap/`. Its "Status" section
  already pointed there.

**Facts recovered into the tasks that need them**

Three tasks instructed their executor to fetch something from a file that no
longer exists. Each fact was read back out of git and inlined, so the task
is self-contained as "Repository First" requires:

- `F006` (prompt, plan) — the snackbar string `Leere Notiz verworfen`.
- `T010` (prompt, plan) — why the container needs `docker compose down -v`:
  one in-place migration, so Flyway refuses on a checksum mismatch.
- `D004` (description, prompt, plan) — carried an acceptance criterion
  against a retired status doc whose test command omitted `test/database`.
  Every surviving doc runs `fvm flutter test` bare, which covers the whole
  tree, so the defect went with the file. The criterion was removed and the
  reason recorded in the task.

**Citations dropped from every non-final task**

45 tasks cited a retired planning doc as evidence. All of those citations
are gone. The three tasks at a final status — `D001`, `D003`, `D006` — keep
theirs: their record is closed, and editing it would misrepresent what was
known when the work was done. That rule is now an acceptance criterion of
this task rather than a convention documented elsewhere.

Four tasks were left with an empty Evidence section, all of them items that
existed only because the user had asked for them in the handwritten backlog.
Each was given evidence grounded in live code, checked against the tree:

- `D009` — no image assets anywhere in the repository.
- `F006` — `note_editor_screen.dart:57-61`, the dispose path that never asks
  whether the note it created was given content.
- `F023` — `notes_list_screen.dart:120`, one flat GridView with no pinned
  section or long-press selection, and the per-card pin button it replaces.
- `F024` — `pubspec.yaml` declares neither `flutter_localizations` nor
  `intl`, and there is no `lib/l10n`.

# Tests

No code changed — this is documentation and roadmap data — so no suite
exercises it. What was run:

- `doc/roadmap/bin/roadmap.py status` — 79 tasks, no inconsistency reported.
- `doc/roadmap/bin/roadmap.py overview` — CSV written, all tasks parse.
- A grep for every retired path across the tree, confirming what remains is
  only the three final-status tasks and this task's own log.

# Documentation

`CLAUDE.md` and `README.md`, as above. No ADR is affected: nothing here
changes a decision, only where the backlog is found.

# Follow-up

None
