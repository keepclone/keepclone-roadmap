# Log

- 2026-10-09 lead: prepared; V1 (re-scope to one conversion type in lib/core, not deprecate) is the lead's decision, open to veto, as are V2 to V11. Readied and started in its own worktree from 6ee846ce; no mobile task in flight. B221 gains depends_on T042.
- 2026-10-09 executor: assumptions checked at 6ee846ce; all held.
  - callers of `relativeTime`/`relativeTimeOrDate`: sync_words.dart,
    editor_bottom_bar.dart, devices_screen.dart and the test only (grep).
  - `fromMillisecondsSinceEpoch` only in relative_time.dart (x2),
    sync_clock.dart:323, sync_screen.dart:279; `DateTime.tryParse` only in
    devices_screen.dart:402.
  - lib/core reads no time field: the one hit, core_notes.dart:71, is a doc
    comment naming `Schedule.nextTrashDueAt`.
  - auth's only port into editor is relative_time.dart; sync's are
    note_editor_screen.dart and relative_time.dart (meta.yml).
  - fixtures build Status, Schedule, Note with plain ints; unchanged.
  - generated fields and units as the description says (doc comments in
    messages.dart; `Status.lastSyncedAt` names no unit there, millis per
    application-api.md and the clock's own reading).
- `test/core/core_times_test.dart` builds its own Status and Note rather than
  importing `test/sync/status_fixture.dart` or `test/notes/editor/note_fixture.dart`:
  those belong to other slices, and `core` reaches nothing.
- `NoteStamps` fields renamed to `updatedTime` / `trashedTime` to keep V4's
  name for a DateTime; no test builds a `NoteStamps`.
- The trap on core.md binds two files Files to Modify did not name:
  sync_screen.dart and note_editor_screen.dart, which read the getters too.
- The zone claim (V6) can only fail on a host off UTC. This host is
  Europe/Berlin. With `.toLocal()` removed from `relativeTimeOrDate`, two of
  the three new claims fail here ('May 9' for 'May 10', 'Dec 31, 2030' for
  'Jan 1'), and under TZ=America/New_York the third fails ('May 10' for
  'May 9'). With it, all pass under Berlin, New York and UTC.

- 2026-10-09 lead: executor tip 9a91db2d over 6ee846ce; rebased onto 100a68b7 (main after T031) with no conflict, tip 25bef499; reviewed at 25bef499. No signal reported.

- 2026-10-09 lead, review round 1: exit back, 1 blocking finding (the trap and the file doc said the getters do not go local; eight of twelve answer a local DateTime), no RFC; the reviewer ran every probe itself. The lead reworded the two sentences in a second commit, 6aaa2ebd, no code change; round 2 re-checks it.

- 2026-10-09 lead, review round 2: exit accept, 0 findings, no RFC; the reviewer ran its probes itself. Tip 6aaa2ebd, two commits over 100a68b7 (main); accepted. B221's Context names the old path and the int signature and needs a refresh when B221 is prepared.
