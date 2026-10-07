# Plan — D034

Prepared 2026-10-07 at main `484bc7cb`, under the v2.1 lead.

## Open to veto

| # | Default | Why | Alternative |
|---|---------|-----|-------------|
| 1 | The row stays separate and keeps all three claims | The golden path relaunches only a debug build; R8 shrinks only the release build, so the release keystore round trip has no other check | Cut the row to the release library and the content hash, and point at the golden path for the relaunch |
| 2 | Keep the heading text as it is | Its anchor is the row's name; nothing else in the repository links it, and a rename buys nothing | Rename it after the screens |
| 3 | The executor runs the row once on the emulator and writes the screens from what it saw | The criterion asks for what a person sees; reading the code alone guesses the words | Write the screens from the widgets' strings, with no run |
| 4 | The stale-library symptom on screen is written only if the run shows it; the `content hash` logcat line stays the check | Making a stale library on purpose is not this task; the logcat line is what the row has always checked | Build an old library to show the screen |

## Analysis

```yaml
doc/toolbox.md at 484bc7cb, "The shell on the emulator, against the
  packed release library" (974-1019):
  980-983  "The probe mobile/lib/main.dart draws is what asks them -
           the phase on launch, ServerInfo, an account made and
           adopted, and the account opened"
  986-989  relaunch: "the phase has to settle at enrolled, not open"
  1003-1010 the sh block: screencap to /tmp/phase.png, and the comment
           "# then start again: enrolled"
  1012-1019 hot restart: unchanged by this task's claims
mobile/lib/main.dart:
  48-61   loadCoreLibrary before runApp: a stale library throws before
          the first frame (the content hash)
  252-269 the route: no phase -> StartScreen; NoAccount ->
          ConnectScreen; Enrolled -> OpeningScreen, which opens the
          account by itself; Open -> NotesListScreen, after the
          recovery-kit offer once
mobile/lib/auth/connect_screen.dart:279-320: "keepclone", "Connect this
  device to your server to sync your notes.", Server address, Test
  connection
mobile/tool/golden_path_check.py:847-866 step_restart: force-stop,
  start, the note's title, body and label visible again (debug build)
```

## Implementation strategy

Rewrite the row's prose and its `sh` block in place. Its three claims
stay; what changes is what passing looks like:

- first launch: the connect screen (after the start screen, briefly);
- after making an account at `http://10.0.2.2:8080` and adding a note:
  the notes list with that note (and the recovery-kit offer once);
- after `am force-stop` and a launch: the same notes list with the
  note, reached without a tap; the start screen's keystore sentence or
  the connect screen instead means a secret did not come back;
- a stale library: the `content hash` logcat line, as now.

One sentence names the golden path as the same relaunch on a debug
build and says why this one is the release one. The `sh` block's
screenshot name and comment follow the new words.

## Files to modify

- `doc/toolbox.md` — that one row.

## Task checklist

1. Check the assumptions below against the tree.
2. Run the row once on `emulator-5554` as written today, with the
   current library (`cargo ndk` row first in this worktree): first
   launch, an account made, a note added, force-stop, launch. Keep a
   frame of each screen under the task's `artifacts-<sha>/`.
3. Rewrite the row from what step 2 showed.
4. `cairn arch check`; `cairn context doc/toolbox.md`.
5. The result names which way the overlap was settled (criterion 3).

## Boundaries

- **This row only.** Not the release APK row or the debug row
  (`D021` adds that one, after the release row), not "Driving the
  emulator by hand" (`D037` rewrites its offline bullet; `D039` adds
  keyboard and cold-boot facts there), not the golden path row.
- The row's three claims and the hot-restart paragraph stay; only how
  passing looks changes.
- `mobile/` code is not changed; a screen that reads wrong in the run
  is a finding to file.
- **The emulator is shared.** A first launch needs the app's data
  gone, which signs the emulator out of the lead's account. Do it only
  as the lead's brief allows, and leave the emulator as the brief says
  (its APK, its account joined again, network on, `adb reverse` back).
- An account made on the shared stack at `:8080` stays there; use the
  stack the brief names.

## Definition of done

Checks the paths imply:

- the row, run once on the emulator (step 2)
- `cairn arch check`
- `cairn context doc/toolbox.md`

Assumptions about the tree, to check before the first edit:

- "probe", `ServerInfo` and `enrolled, not open` appear in
  `doc/toolbox.md` only inside this row
- no page links the row's anchor
- `OpeningScreen` opens the account on arrival, with no button

## Risks

- The worktree's `jniLibs/` may be stale (`B148`); then step 2 stops
  at launch on the content hash. That is the third claim showing, not
  a broken step: run the `cargo ndk` row and go again, and keep the
  observation if it adds a sentence the row lacks.
- A release build installs over the emulator's debug build with
  `install -r` (both carry the debug key) and keeps its account; the
  first-launch screen needs that account gone.
