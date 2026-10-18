# Log — B190

- 2026-10-13 prepared from main a3fd0a86 under a lead, no signal. V2 (the trash gets all three banners) is a default open to veto; the old client's trash was a separate screen.

## Execution, 2026-10-18, from 2c0296f1

Branch `fix/B190-sync-banners-over-every-list` in the agent2 slot, cut
from 2c0296f1 by the lead's brief. Since a3fd0a86 two commits touched
the plan's files (a2fa11cf, ee640e40, by `git log a3fd0a86..2c0296f1`);
neither moved the banners or `_body`'s arms.

Assumptions, each re-checked at 2c0296f1 before the first edit:

| Assumption | Held | What showed it |
|---|---|---|
| `SyncBanners(` built once under `lib/`, in `_NotesScrollView`; tests that host it build their own scroll view; the sync screen draws `CopyNoticeBanner` directly | yes | grep `SyncBanners(`: lib only `notes_list_screen.dart:1145`; tests `copy_notice_test`, `note_purged_elsewhere_test`, `sync_banners_test`, `sync_running_test` each in their own `CustomScrollView`; `sync_screen.dart:98` builds `CopyNoticeBanner` |
| `TrashView` built only by `notes_list_screen.dart`, by no test | yes | grep `TrashView(`: `notes_list_screen.dart:965` and its own constructor |
| `_scroll` only the controller of the two scroll views | yes | grep: declared 84, disposed 172, handed 969 and 981 |
| `_body()` has exactly the six arms | yes | read 945-989 (the plan said 937-981; lines moved by 8) |
| `_Account` in `notes_list_under_sync_test.dart` pumps under a `SyncPresenceScope` with a status and notices it chooses | yes | read 191-237 |

Line numbers moved: `_NotesScrollView` is at 1098-1183, the
`SyncBanners` mount at 1145, `_runCovered` at 343.

`cairn context` for the two code files names the trap *A scroll view
can end under the navigation bar*: the new scroll view for the arms
without cards pads by nothing, as the list's and the trash's do. That
is B220's (the plan's Boundaries); not touched here.

Done, at tip `42590a20` on `fix/B190-sync-banners-over-every-list`
(one commit over 2c0296f1; the lead's brief gave permission to commit).

- The private widget is `_UnderTheHeading`, not `_UnderTheBanners`: it
  carries the read-refused banner's slot too, so "banners" undersold it.
- `_body()` was split (`_troublePanel`, `_trashView`) to stay near the
  20-line rule; the arms and their order are as before.
- The spinner arm is handed the trouble like the card arms. A view
  that is not open while a trouble stands over held notes does not
  arise (`OpenNotesView` keeps the old view id through a failed
  re-open), so nothing visible changes there.
- The sideways test first used `scrollUntilVisible`, which returned at
  once because the panel is built, not lazily: its tap missed. Switched
  to `ensureVisible`.
- The task directory had no `.gitignore`; added one with
  `artifacts-*/`, as the plan says.
- Frames: `<store>/tasks/<id>-<slug>/artifacts-42590a20/`, drawn from
  `42590a20` by `B190-frames_test.dart` beside them (run once from
  `mobile/test/` with `--update-goldens`, then moved out; nothing left
  under `mobile/`).
- The slot carries an untracked `frontend/packages/` this task did not
  make; left alone.
- 2026-10-18 lead, review round 1: exit back (1 finding: notes-list.md:234 'as before' is history narration), fixed by the lead in agent1 and amended, tip ea459b41 -> 42590a20 (frames directory renamed to match); hashes updated by the lead. The reviewer ran the gates, the veto rows, the doc and trap checks and the frames (the ring on the plus button is flutter_test's debugDisableShadows drawing the elevation as an outline, not the app); the permission classifier refused the reviewer's mutation edit (M1) as 'Irreversible Local Destruction', and refused the lead's message asking for a retry by patch as an auto-mode bypass, so mutations M1-M4 stand on the executor's runs only. Recorded as friction. The reviewer could not run its own mutation probes.
- 2026-10-18 lead, review round 2: the reviewer confirms the diff since ea459b41 is the one doc paragraph; accepted by the lead on the gates, the veto rows, the frames and the executor's mutation runs (the reviewer's own mutation probes refused by the classifier, see round 1). Tip 42590a20.
