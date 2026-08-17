# Commit

```
fix(tool): rewrite the golden-path check against the shipped app

golden_path_check.py queried notes.labels_json, note_changes,
document_changes and sync_metadata_entries -- all dropped -- and drove a
mock sync layer that no longer exists, so the check four documents cited
as the on-device one could not run at all.

It now walks the v1 golden path against a real server: enrol, create,
edit, format, label, delete to the trash, sync. Each step is asserted
twice, once against what the screen publishes and once against the
on-device SQLite file, and the four citations say what it actually does.
```

# Summary

`frontend/tool/golden_path_check.py` is rewritten and passes end to end on
`emulator-5554` against the backend from `../backend/docker-compose.yml`.
Its four citations are corrected, and `frontend/CLAUDE.md` now carries the
rule that keeps them from going stale again.

The check covers the golden path as v1 ships it, including `trashedAt` from
B004 and delete-to-trash from F007: it deletes the note through the editor's
more sheet, finds it in the trash, and asserts both the `trashed_at` stamp
and that the delete reached the server.

# Changes

**`frontend/tool/golden_path_check.py`** — rewritten.

| Step | Driven through | Asserted by |
| --- | --- | --- |
| enrol | address → Test connection → Create account → kit | the notes list appears |
| create | the list's FAB | the editor opens |
| edit | title field, body, app-bar pin | `notes.title`, `notes.pinned` |
| format | markup strip → H1 | a `heading`/`level: 1` block in `documents.content_json` |
| label | `#gplabel` in the body → Create | `labels` + `note_labels` rows |
| — | back to the list, force-stop, relaunch | the card survives a cold start |
| sync | Account → Sync now | "Everything is synced"; empty `record_snapshots`, a `record_heads` row |
| delete | more sheet → Delete | `notes.trashed_at`, the note in Trash |
| sync | Account → Sync now | the note's head `seq` advanced |

Four things about it are worth a reviewer's attention:

- **It needs a running backend.** Enrolment is against a real server, so the
  run preflights `GET /server/info` and fails with "start it with
  `docker compose up`" rather than as a login screen that will not connect.
- **Nothing is located by pixel coordinates**, and the `PIN_BUTTON_INDEX`
  hack the old version apologised for is gone. Named controls are found by
  name; the icon-only ones are found by their place in a bar that is itself
  anchored on a named button.
- **The sync assertion reads the outbox, not a flag.** There is no "synced"
  column any more: a delivered row is deleted, and where a record got to is
  `record_heads`. So "it synced" is an empty `record_snapshots` plus a head
  for the note — and the delete is proved by that head's `seq` advancing.
- **The formatting step uses H1, not bold.** A block style applies to the
  paragraph the caret is in; a character style needs a selected run, and
  selecting one over adb means dragging two handles.

**Citations** — four, not the three the task named.
`frontend/doc/architecture.md` described the same tool in the same wrong
terms, and leaving it would have broken the rule this task exists to
enforce:

- `frontend/CLAUDE.md` — what the check does, that it needs a device *and* a
  backend, and the standing rule below.
- `frontend/README.md` — both mentions, with the two commands to run it.
- `frontend/doc/architecture.md` — what it does, plus the two device
  behaviours that shape it.
- `backend/doc/architecture.md` — how it and `smoke_test.py` divide the
  wire between them.

**The rule**, in `frontend/CLAUDE.md`: a change to the local schema or to
the golden path updates this check in the same pass. It states *why* — no
test covers the tool, so nothing fails when it rots, which is exactly how it
came to query four tables that no longer existed while three documents went
on citing it.

# Tests

No automated test covers this tool and none can: it drives a device. Its
evidence is the run below — `emulator-5554` (Android API 36, x86_64) with
the backend up, from a clean `pm clear`, including the APK build. It passed
twice in a row, once with `--skip-build` and once as recorded here.

```
== Checking what this run needs
   [ok] server at http://127.0.0.1:8080/server/info is up, api version 1

== Building debug APK
✓ Built build/app/outputs/flutter-apk/app-debug.apk
   [ok] build succeeded

== Installing on device
   [ok] installed

== Clearing app data for a clean, deterministic run
   [ok] cleared

== Launching the app
   [ok] sign-in gate is up

== Pointing the app at http://10.0.2.2:8080
   [ok] address field already reads http://10.0.2.2:8080

== Testing the connection (retrying past the launch splash)
   [ok] server answered and offers to create an account

== Creating an account
   [ok] account created and this device enrolled
   [ok] standing recovery-kit prompt postponed

== Tapping the FAB to create a note
   [ok] note created and its editor opened

== Typing the title

== Typing the body
   [ok] title and body typed

== Pinning the note
   [ok] pinned

== Putting the keyboard away to reach the bottom bar

== Opening the markup strip

== Making the body a heading

== Closing the markup strip
   [ok] body formatted as Heading 1

== Typing a hashtag in the body

== Accepting the offer to create the label
   [ok] label 'gplabel' created and attached

== Going back to the notes list
   [ok] the card shows title, body and label

== Force-stopping and relaunching (persistence check)
   [ok] the note survived a full app restart

== Syncing from the account screen
   [ok] account screen says 'Everything is synced'

== Reading the database the app wrote
   [ok] note row: id=a8c5014b-4dd4-465c-b418-6278b44ebcdc title='GpTitle' pinned=1 trashed_at=None
   [ok] document: 'GpBody #gplabel' stored as a level-1 heading
   [ok] label: id=aaee540d-cb86-440b-bbe2-73505dc1c417 name='gplabel' state=active
   [ok] outbox drained, nothing quarantined, note at seq 7 and the labels record acked

== Opening the note again

== Deleting it to the trash
   [ok] the note was moved to the trash, with an undo offered
   [ok] and it left the notes list

== Looking for it in the trash
   [ok] the note is in the trash

== Syncing from the account screen
   [ok] account screen says 'Everything is synced'

== Reading the database again, after the delete
   [ok] note row: id=a8c5014b-4dd4-465c-b418-6278b44ebcdc title='GpTitle' pinned=1 trashed_at=1786668747
   [ok] outbox drained, nothing quarantined, note at seq 8 and the labels record acked
   [ok] the delete synced: seq moved 7 -> 8

GOLDEN PATH: ALL CHECKS PASSED
```

No application code changed, so `fvm flutter test` and `fvm flutter analyze`
are untouched by this task.

# Documentation

The four citations above, and the new rule in `frontend/CLAUDE.md`.
`frontend/doc/architecture.md` also gained the two device behaviours that
took real effort to work out, in the spirit of its "things that bit us"
section — both are in the tool's own docstring too, where somebody changing
it will actually be looking.

No ADR is affected: nothing here decides anything about the system. The
check reads what ADR-0011, ADR-0013 and ADR-0028 already settled.

# Follow-up

**The app's icon-only buttons publish no accessible name.** Flutter maps an
`IconButton`'s tooltip to Android's `setTooltipText`, which is not a label —
so pin, archive, formatting, more, account, the column and sort controls and
the FAB all reach the accessibility tree as anonymous buttons, and
`uiautomator` marks them `NAF` ("not accessibility friendly"). TalkBack
announces them as "button" and nothing else.

This is a real defect against `frontend/CLAUDE.md`'s own accessibility rule
("use the `Semantics` widget to provide clear, descriptive labels"), and it
is why this check has to count along a bar rather than ask for a control by
name. It is deliberately **not** fixed here: it is app code, it touches
every screen, and this is a documentation task. It wants its own task —
adding `semanticLabel` or a `Semantics` wrapper beside each tooltip — after
which the positional locators in this tool can be replaced by names, and
the tool gets shorter.

Two smaller notes for whoever next touches the check:

- It creates a fresh account on the server on every run, and never removes
  it. Harmless against a development backend; worth knowing before pointing
  `--server-url` at anything else.
- It drives account creation only. Joining an existing account with a
  recovery kit is the other half of enrolment and needs a kit from
  somewhere, so it stays out of a check that starts from `pm clear`.
