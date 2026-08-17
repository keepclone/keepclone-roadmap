# Analysis

Position 31 of 34 in the v1 execution order.

The check is repaired rather than retired, but not until the rest of v1 is
finished. The local schema moves through T010, T004, B004 and F007, so
repairing the check earlier means repairing it repeatedly; against a
finished v1 the rewrite happens once. What keeps it from going stale again
is the rule this task writes into frontend/CLAUDE.md, not its position.

Refined against the code before starting. Three things the legacy prompt
could not know:

- **The check now needs a running backend.** Enrolment is against a real
  server (`LoginScreen` → `GET /server/info` → create account), and the mock
  transport the old docstring described survives only as a test fake. So the
  tool preflights the server before it touches the device, and fails with
  "start it with `docker compose up -d`" rather than as an enrolment that
  will not connect.
- **There are four citations, not three.**
  `frontend/doc/architecture.md:1880` describes the same tool and is equally
  wrong. It is corrected in the same pass; leaving it would violate the "keep
  docs true" rule the task exists to enforce.
- **Nothing in the schema records "synced".** A delivered outbox row is
  deleted (`record_snapshots`), and where a record got to is
  `record_heads`. The sync assertion is therefore "the outbox is empty and
  the note has a head", plus "that head advanced" after the delete.

# Implementation Strategy

One rewrite of `frontend/tool/golden_path_check.py`, keeping its shape — adb
+ uiautomator dumps + direct SQLite reads — and replacing what it drives and
what it asserts.

**Controls are located by their accessibility label**, which for an icon
button is its tooltip and for everything else its visible text. This
replaces the old positional `PIN_BUTTON_INDEX = -2` hack, whose comment
already admitted it would break when the app bar's order changed. The labels
are listed together at the top of the file, so a renamed tooltip is a
one-line fix.

**The screens and the database are asserted separately, on purpose.** The
tree says what the user can see; the database says what the app actually
wrote — the heading node the formatting produced, the `note_labels` row the
picker created, the `trashed_at` stamp, the drained outbox. Neither can
stand in for the other.

The run, in the order of the golden path:

| Step | Driven through | Asserted by |
| --- | --- | --- |
| enrol | address → Test connection → Create account → kit | the notes list appears |
| create | the list's FAB | the editor opens |
| edit | title field, body, app-bar Pin | `notes.title`, `notes.pinned` |
| format | Formatting → H1 | a `heading`/`level: 1` block in `documents.content_json` |
| label | `#gplabel` in the body → Create | `labels` + `note_labels` rows |
| — | back to the list, force-stop, relaunch | the card survives a cold start |
| sync | Account → Sync now | "Everything is synced"; empty `record_snapshots`, a `record_heads` row |
| delete | more sheet → Delete | `notes.trashed_at`, the note in Trash |
| sync | Account → Sync now | the note's head `seq` advanced |

# Files to Modify

- `frontend/tool/golden_path_check.py` — rewritten
- `frontend/CLAUDE.md` — citation, plus the rule that keeps it current
- `frontend/README.md` — citation (two places)
- `frontend/doc/architecture.md` — citation
- `backend/doc/architecture.md` — citation
- `doc/roadmap/tasks/D007-.../{40-log,50-result}.md`

# Task Checklist

- [x] Rewrite `frontend/tool/golden_path_check.py` against the finished v1
      schema and the login screen, covering enrol, create, edit, format,
      label, delete and sync.
- [x] Run it against a device or emulator and paste the output into
      50-result.md.
- [x] Make the citations in frontend/CLAUDE.md, frontend/README.md,
      frontend/doc/architecture.md and backend/doc/architecture.md describe
      what the repaired tool does.
- [x] State in frontend/CLAUDE.md that a change to the local schema or to
      the golden path updates this check in the same pass.

# Risks

- **The tool is not covered by any test**, and cannot be: it drives a
  device. Its evidence is the recorded run in 50-result.md, which is why the
  acceptance criteria ask for one.
- **Text entry through `adb shell input text` is the fragile part.** Short,
  single, non-dictionary words keep autocorrect and dropped characters out
  of it, and `#` has to survive the device-side shell as well as the IME.
- **Placing the caret in the body is a geometric tap**, not a located
  control — AppFlowy publishes no editable node to aim at. It is taken
  relative to the title field so it scales with density.
