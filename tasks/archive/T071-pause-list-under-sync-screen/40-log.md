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

## Review round 1 (on 4910e699)

A fresh, read-only reviewer, in its own worktree at `4910e699`.

### Gates, re-run

```yaml
fvm dart format .:    0 changed (221 files)
fvm flutter analyze:  No issues found
fvm flutter test:     +1676, All tests passed
cairn arch check:     the same 10 core `unused` notices; none in mobile
boundaries:           git diff --stat 44dc3fab..4910e699 over core,
                      lib/main.dart, open_notes_view.dart, sync_screen.dart,
                      row_card.dart, copy_review_screen.dart: empty
lines over 80:        none among the added lines
narration:            no "now", "used to", "no longer" among the added lines
```

### SD walked

```text
SD — indicator -> sync screen -> Open note -> back, back
 SyncStatusAction   list._runCovered   _covered      OpenNotesView   Navigator
  tap: navigator = Navigator.of(ctx)          (synchronous, before any await)
  runCovered(push) ─▶│ _covered ─────▶│ covering=1
                     │                 │ pausedDuring ─▶│ pauses=1
                     │                 │                 │ push(Sync) ─▶│ F
  ViewChanged × n ────────────────────────────────────▶│ union; drain
                                                         │ stops: pauses>0
  LabelsChanged ─▶ _heard: covering>0 → owed
  Open note: row_card push(Editor) over Sync — F stays pending:
             Sync cannot pop under the editor; the editor's own
             _closeOnceGone pops up to and including itself only
  back (editor) — F still pending, nothing sent (probed: editor up,
             Sync title offstage, then editor gone, Sync up)
  back (sync) ─────────────────────────────────────────────────▶│ F done
                                                         │ resume: pauses=0
                                                         │ drain: Count+Window
                     │                 │ covering=0; owed → Labels, once
                     │ returned true: no sentence
```

- **Hold banner, copy notice**: the same path through the same tear-off
  (`runCovered: _runCovered` at three places); the `unawaited` on their
  taps drops a future that cannot throw — `pausedDuring` catches.
- **A push that throws**: caught in `pausedDuring`, resume in the
  `finally`, `_runCovered` says the list's sentence. `Navigator.of`
  itself sits outside the run in the surfaces, so a context with no
  navigator would throw from the tap unsaid — unreachable under
  `MaterialApp`, and so it was before.
- **The list disposed while the sync screen is up**: if the pushed
  route is later popped, `resume` → `_drain` stops on `_disposed`,
  `_covered`'s label read is behind `mounted`, `_say` returns on
  `!mounted`. If the route is disposed without a pop, `F` never
  completes and nothing of the State is touched. Safe either way; the
  same as every push the list already made.
- **Two covered pushes overlapping** (a banner tap during the
  indicator's push): `_covering` 2, pauses 2; each finishes on its own
  pop, and the drain and the label read happen once, on the last.
- **A route that replaces itself**: nothing in `lib/` calls
  `pushReplacement`, `removeRoute` or a `popUntil` that could take the
  sync screen from under the editor; the editor claim is what would
  show it, and it holds.
- **`Navigator.of(context)` before the async gap**: there is no gap —
  `_covered` → `pausedDuring` → the route all run synchronously up to
  the push.

### Mutations

| # | Mutation | Caught by |
|---|---|---|
| 1 | `_runCovered` runs the route bare (no `_covered`) | all 7 list claims (`Actual: <8>`, `<6>`, `<10>`, `<3>`, …) |
| 2 | the three hosts hand `_view.pausedDuring` (no `LabelsChanged` deferral) | list: "a LabelsChanged heard under it is read once on return" only |
| 3 | the hold banner pushes without the run | list: the hold-banner claim; `sync_banners_test`: "… up for as long as the host's run lasts" |
| 4 | the indicator's run returns before its route pops | list: the 5 indicator/editor claims (trash included); `sync_status_action_test`: the run claim |
| 5 | the copy notice pushes without the run | list: the copy-review claim; `copy_notice_test`: the run claim |
| 6 | `_runCovered` swallows the failure silently | **nothing** — no test anywhere says "That screen could not be opened"; it was untested for the list's own pushes before too, and a failing `Navigator.push` cannot be driven from a widget test without a fake navigator |
| 7 | the run optional, "just push" default, the trash bar omitting it | list: "the same from the trash's indicator" |
| 7a | the run optional with the default, every host still passing it | nothing, by construction: required-ness is the compiler's; 7 is what it prevents |

Probe (not a mutation): the editor claim, with `NoteEditorScreen` found
after `Open note` and gone after the first back while `Sync` is found —
green, so the claim is not vacuous.

### The fakes

- The list test's `_Account` refuses a `ViewCount`/`ViewWindow` on an
  unopened or closed view (`NoSuchView`) and a `Note` read before
  `OpenNote` (`NoteNotOpen`), as the core does.
- `test/sync/covering_run.dart`: `CoveringRun` shows both halves the
  surface owes (the push inside the run, the run lasting until the
  route is left); `justRun` for hosts with nothing to pause.
- Imports: the list test reaches sync only through `via` files
  (`sync_presence`, `sync_running`, `sync_status_action`) and the
  shared `test/sync/status_fixture.dart`, as `notes_list_pictures_test`
  already does. **`cairn arch check` cannot confirm this**: a
  throwaway `import 'package:keepclone/sync/sync_screen.dart'` in the
  list test left it at the same 10 core notices — it does not read test
  imports (Findings to file).

### Defects

None in code.

### Doc nits

1. `mobile/doc/architecture/sync.md:271-282`: the new `RunCovered`
   paragraph is inserted between the presence paragraph and the one
   that begins "That is also why nothing below the wrap can notice it
   is missing". Its antecedent was the presence read out of the tree;
   it now follows "It is required, so a host cannot forget it", and
   reads as though required-ness were why a missing `SyncRunning` goes
   unnoticed. Move the `RunCovered` paragraph after the "That is also
   why …" one (or before the presence paragraph).
2. The three sync-surface claims are named the wrong way round:
   "the sync screen is up for as long as the host's run lasts"
   (`sync_status_action_test.dart:191`, `sync_banners_test.dart:98`,
   `copy_notice_test.dart:100`) — what they hold is that the run lasts
   as long as the route is up. Optional.

### Verdict

**accept after fixes**: doc nit 1 (move one paragraph in `sync.md`).
Nit 2 at the executor's choice.

### Findings to file

- `cairn arch check` does not read imports under `mobile/test/`: an
  import across a boundary the registry forbids passes clean. Owned test
  paths are declared (`mobile/test/notes/list/**` etc.), so a reader
  expects them checked. Existing crossings it would show:
  `test/notes/editor/note_purged_elsewhere_test.dart` (editor-owned)
  imports `lib/sync/…` and `test/sync/…` though `editor` declares no
  edge to `sync` and the edge runs `sync -> editor`; T071 added
  `covering_run.dart` to that file.
- "That screen could not be opened. Try again." — the list's sentence
  for a failed push — has no test, for the list's own pushes or the
  sync surfaces' (mutation 6).

Accepted by the lead: rebased onto b10bbe62; the RunCovered paragraph moved after the wrap paragraph in sync.md and the three sync-surface claims renamed to "the host's run lasts for as long as the route is up" (review round 1), amended into the doc commit; the tip at accept is the sha `roady task accept` records.
