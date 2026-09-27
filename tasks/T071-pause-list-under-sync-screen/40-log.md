# T071 — log

Branch `refactor/T071-pause-list-under-sync-screen`, cut from `main` at
`44dc3fab` (after F144 landed; the plan was read at `4f4693cf`).

## Baseline, before the first edit

```yaml
fvm dart format .:      0 changed (218 files)
fvm flutter analyze:    No issues found
fvm flutter test:       +1666, All tests passed
cairn arch check:       10 findings, all `unused` notices under core/doc/slices; none in mobile
grep -L runCovered (4 sync widgets): all four listed (expected at the base)
grep -rln runCovered mobile/lib/notes/list/: nothing (expected at the base)
grep -rn "not paused while it is open" mobile/doc/: nothing — already, at the base
```

**The last gate line cannot fail.** The sentence it looks for in
`mobile/doc/architecture/sync.md` is wrapped across two lines ("…is not
paused while it" / "is open…"), so the grep answered nothing before the
change too. Checked by hand instead: the sentence is gone, and
`grep -rn -e "not paused" mobile/doc` answers nothing after the change.
A gate-line defect of preparation; the line itself left as written.

## F144's seams

F144 edited `sync_screen.dart` (Sync now sends `SyncNow`),
`sync_presence.dart`, `sync_running.dart`, `sync_clock.dart`. None of
them is touched here: `SyncPresence(core:, syncNow:)` is what the new
list test constructs, as the sync tests already do; the three pushes
the plan names were where it said, unchanged by F144.

## Red first

The list's seven claims (`test/notes/list/notes_list_under_sync_test.dart`)
were run against `_runCovered` with its `_covered` taken out (the route
run bare — what the base does, since the base cannot compile a surface
with `runCovered`): all seven failed, each on the count of view reads
(e.g. `Expected: <2> Actual: <8>`) or of label reads (`<1>` / `<3>`).
Restored, all seven pass. The sync surfaces' own three claims
("… up for as long as the host's run lasts") cannot be red at the base,
which has no run to hand; they would fail on `runs == 0` against a push
that bypassed the run.

## Choices inside the plan

- The surfaces take the navigator before handing the push to the run
  (`final navigator = Navigator.of(context)`), so the push does not
  reach a `BuildContext` across the run's async gap.
- The banners' taps go through `unawaited(...)`: the run's future is
  the host's to await, and `unawaited_futures` is on.
- `CoveringRun` / `justRun` live in `test/sync/covering_run.dart`, beside
  `fake_timers.dart`: three sync test files and the editor test need
  them, the same reason `fake_timers.dart` is shared there.
- The list test finds the sync screen by its title `Sync` and the copy
  review by the button `Review`, not by type, so the list's tests import
  nothing of sync outside the list's `via`.

## Done gate, after

```yaml
fvm dart format .:      clean (a reformat of the new test file only, before its commit)
fvm flutter analyze:    No issues found
fvm flutter test:       +1676, All tests passed (1666 + 7 list + 3 sync)
cairn arch check:       the same 10 core `unused` notices; none in mobile
grep -L runCovered (4 sync widgets): nothing
grep -rln runCovered mobile/lib/notes/list/: notes_list_screen.dart, trash_view.dart
grep -rn "not paused" mobile/doc/: nothing
```

## Device step

Debug APK of the branch (x86_64, core cross-built with the toolbox's
`cargo ndk` row, `-t x86_64` only) on `emulator-5554`, `install -r`
over the golden-path account.

**Offline needed more than wifi and data.** The app reaches the stack
through `adb reverse tcp:8080`, which `svc wifi/data` do not cut; the
reverse was removed for the step so the picture stayed un-uploaded, and
put back at the end.

Walked as the plan says: a note with a picture offline; the sync
screen from the indicator listed it under "Pictures waiting to go
out"; `Open note`, typed a line, back, back — the card showed the
typed line in the first frame taken once the list was visible; nothing
flickered on the way. `logcat -d -s flutter:*` carried the three
start-up lines and no exception. The probe note was trashed and deleted
forever before the network came back.

Frames (`screenshots/T071-ca6cc0c6/`, the code tip; the docs commit
after it changes no code): 01-list-online, 02-new-note,
03-list-offline-with-probe, 04-sync-screen, 05-editor-over-sync-screen,
06-back-on-sync-screen, 07-list-on-return, 08-restored-dcb097b.

Restored: the dcb097b APK reinstalled with `install -r`, wifi and data
back on, `adb reverse tcp:8080 tcp:8080` in place, the app on the
golden-path account reading "Everything is synced", no probe note.

Tip of the branch: `4910e699`.
