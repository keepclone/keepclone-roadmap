# Execution Log

## 2026-08-14 — agent — read the code the check has to be rewritten against

Confirmed the evidence still holds after D003 and D006 landed:
`tool/golden_path_check.py` queries `notes.labels_json`, `note_changes`,
`document_changes` and `sync_metadata_entries`, none of which exist in
`AppDatabase` (schema version 1, fifteen tables,
`lib/database/app_database.dart`). Its docstring still describes a mock sync
layer.

Four citations, not three. Beside the three the task names —
`frontend/CLAUDE.md:307`, `frontend/README.md:42,60`,
`backend/doc/architecture.md:389` — `frontend/doc/architecture.md:1880`
describes the same tool and is equally wrong ("create, edit, pin, label,
force-restart"). Fixing three and leaving the fourth stale would break the
"keep docs true" rule in the root `CLAUDE.md`, so it is updated in the same
pass. This is not scope creep: it is the same sentence in a fourth place.

What the golden path is now, read off the screens:

- **Enrol** is a real server. `LoginScreen` asks for an address, tests it
  (`GET /server/info`), and then either takes a recovery kit or creates an
  account. There is no mock transport left in the app, so the check needs the
  backend running — `MockSyncTransport` survives only as a test fake.
- **Create** is the list's FAB, which makes the note and pushes the editor
  with `justCreated: true`.
- **Edit** is the title field in the editor's header plus the AppFlowy body;
  pin is an app-bar `IconButton` with a tooltip, so the old
  `PIN_BUTTON_INDEX = -2` positional hack is no longer needed.
- **Format** is the markup strip behind the bottom bar's `Formatting`
  button. H1 acts on the paragraph the caret is in, so it needs a caret and
  no text selection — the only formatting adb can drive reliably.
- **Label** is the `#` picker in the body (`HashtagLabelPicker`), which
  creates the label and attaches it in one step. The label-selection screen
  cannot create one, so the picker is the shorter path.
- **Delete** is the bottom bar's more sheet, which trashes the note
  (`trashedAt`, F007) and offers an undo.
- **Sync** is the account screen's `Sync now`; `sync_status_text.dart` says
  "Everything is synced" once the outbox is empty.

Two decisions taken while reading:

1. The check asserts against `record_snapshots` (the outbox) and
   `record_heads`, not against a "synced" flag — there is no such column any
   more, and a delivered outbox row is deleted rather than marked.
2. The body caret is placed just under the title field rather than at the
   middle of the editor. The title now rides *inside* the editor's header,
   so the middle of the editor's bounds is blank space under the document,
   where a tap lands on no block.

Next: rewrite the tool, run it against `emulator-5554` with the backend up,
then fix the four citations.

## 2026-08-14 — agent — rewrote the tool; five runs to get it green

Written, then debugged against `emulator-5554` (API 36, x86_64). Four
failures, each of which changed the design rather than a constant:

1. **`adb shell input text` dropped characters** — "GpTitle" arrived as
   "Gtle". Typing one character at a time with a pause fixed it. The title
   is read back and retyped once, because a dropped character there would
   only surface as a database assertion at the far end of the run.

2. **Icon-only buttons publish no name.** Flutter maps an `IconButton`'s
   tooltip to Android's `setTooltipText`, which `uiautomator dump` does not
   record — pin, formatting, more and account all arrive as anonymous
   buttons marked `NAF`. Named controls (list tiles, anything with a `Text`
   child, and the framework's own back and drawer buttons) do publish. So
   the check locates the anonymous ones by their place in a bar, anchoring
   the bar on a button that *is* named. Recorded as a follow-up in
   `50-result.md`: it is an accessibility defect in the app, not in the tool.

3. **`find_labelled(tree, BACK) or find_labelled(tree, OPEN_DRAWER)`
   silently found nothing.** An ElementTree element with no children is
   falsy, so `or` threw away every node it was meant to return. Now tested
   against `None`.

4. **The editor's bottom bar sits behind the soft keyboard, not above it**,
   while the dump still reports it at its unshifted place — so taps aimed at
   the markup button landed on a letter key, and retrying could not help.
   The check now puts the keyboard away first, as a user has to.

   Getting *that* right cost the fifth run: `dumpsys input_method` reports
   both `mInputShown` and `mIsInputViewShown`, and the second one was still
   reading `true` on the notes list with no field in sight. Trusting it made
   the check press back until the app was on the home screen. `mInputShown`
   tracks correctly (verified: false in a fresh editor, true after a body
   tap, false again one back press later, still in the editor), and the
   press is now capped at two rather than looped until the flag agrees.

Also found and fixed while debugging: the editor was detected by the title
field's `Title` hint, which a field publishes only while it is empty — so
reopening a note that *has* a title would have waited forever. It is now
"a back button and a text field", which no other screen reached from the
list has both of.

Green twice in a row: once with `--skip-build`, once with the full build,
which is the run pasted into `50-result.md`.

Next: the four citations, and the "same pass" rule in `frontend/CLAUDE.md`.

## 2026-08-14 — agent — citations and the rule

All four updated: `frontend/CLAUDE.md`, `frontend/README.md` (both
mentions), `frontend/doc/architecture.md` and `backend/doc/architecture.md`.
The rule in `frontend/CLAUDE.md` states the reason as well as the
instruction — that nothing fails when this check rots — because that is what
makes it more than a line somebody will delete as boilerplate.

Task moved to `review`.
