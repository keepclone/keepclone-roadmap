# Log — D039

- 2026-10-13 prepared from main fee46e69 under a lead; the lead updated the abstract's last sentence to the toolbox bullet 512afc10 added. The executor holds the emulator for one pass; it is handed over by the lead.

## Execution, 2026-10-13 — stopped at K2 (SIGNAL to the lead)

Branch `doc/D039-emulator-keyboard-and-cold-boot` at fee46e69, no
commit. Status left as it was; the lead moves it.

Assumptions, all held:

- `show_ime_with_hard_keyboard`: no hit in `git grep`.
- Docking: only `doc/toolbox.md:1473-1475` says it (`git grep -i
  gboard|physical keyboard|hw.keyboard` under `doc/`, `mobile/doc/`,
  `mobile/tool/`; `auth.md:315,362` mention a docked Gboard, not how).
- Cold boot and `adb reverse`: no page says it.
- `editor.md:140` heading and the gate sentence at 308; `android-build.md:230`
  heading: as the plan says.
- `golden_path_check.py` never names the setting.
- `emulator-5554` is AVD `S23_API_36`, `hw.keyboard=yes` in its
  `config.ini` (read, not edited).

Found state: debug build `1.0.0`, installed 2026-10-13 18:00:59;
signed in, notes list empty, the "Save your recovery kit?" prompt up
(dismissed with "Not now"); `adb reverse --list`: `tcp:8080 tcp:8080`;
`show_ime_with_hard_keyboard` 0; Gboard → Physical keyboard → "Show
on-screen keyboard" off; started as `emulator -avd S23_API_36` with a
window (`frontend/bin/emulator`), not headless. Host load 6 to 14
during the pass.

What the pass showed:

```yaml
K1 (setting 0, note body tapped):
  frame: Gboard's floating toolbar only; the editor's bottom bar stays
    at the screen's bottom
  dumpsys window: IME window frame [0,136][1080,2400] (2264 high),
    mGivenContentInsets=[0,2264][0,0] -> the inset it gives the app is 0;
    touchable region = the toolbar alone
K2 (each tried in turn, none docked):
  setting 1, keyboard closed and the field tapped again: toolbar only
  toolbar menu -> "Show on-screen keyboard" (Alt+K): a full keyboard,
    but floating in the middle of the screen; the IME window still
    gives inset 0 (same mGivenContentInsets; touchable region now the
    floating keyboard plus the toolbar)
  dragging the floating keyboard's handle to the bottom edge: moves
    it, does not dock it (the position did not stick: the next show
    put it back)
  Gboard grid -> Resize: scales it, offers no dock
  Gboard Settings -> Physical keyboard -> "Show on-screen keyboard" on
    (the persistent switch), with the setting 0 and then 1: toolbar
    only; the same menu item again gives the same floating keyboard
  the title field (single line): the same floating keyboard
Gboard's switch and the secure setting are separate:
  the setting at 1 left Gboard's switch reading off; turning the
    switch on left the setting reading 0
```

So on this AVD as it is now, nothing short of `hw.keyboard=no` docks
the keyboard, and B042 is the only run that saw that docking. B063's
docked frame (`step-2-keyboard-open.png`, the connect screen's API key
field, 2026-09-27) does not repeat today in the editor. Either
something changed on the AVD since then or the field type differs.
This pass cannot tell which. The plan's K2 risk says this needs a
`config.ini` edit, which the Boundaries forbid. Stopped before
writing either bullet; K3, K4 and C1 not run (C1 does not depend on
K2, but the brief said to stop here).

Restored (K5): setting 0, Gboard's switch off (frame), both read
back. The two empty notes the pass opened went to the trash on
leaving the editor and raised the sync badge to 3. Both deleted
forever; badge gone, trash empty. `adb reverse --list` unchanged
(no cold boot), same build. Only change left: the recovery-kit
prompt answered "Not now".

The task directory had no `.gitignore` for frames; added one
(`artifacts-*/`), checked with `git check-ignore`.

Frames and dumps, in `<store>/tasks/D039-…/artifacts-fee46e69/`:
`D039-00-found.png`, `D039-K1-default.png`, `D039-K1-input_method.txt`,
`D039-K1-windows.txt`, `D039-K2-docked.png` (setting 1, still the
toolbar), `D039-K2-b-menu.png`, `D039-K2-c-gboard-toggle.png`,
`D039-K2-e-dragged.png`, `D039-K2-i-physical.png`,
`D039-K2-j-switch-on.png`, `D039-K2-m-both-body-settled.png`,
`D039-K2-o-resize.png`, `D039-K2-p-title.png`,
`D039-K2-windows-floating.txt`, `D039-K5-c-gboard-switch-off.png`,
`D039-K5-f-trash.png`, `D039-K5-i-trash-empty.png`, `D039-K5-j-left.png`.

## The lead's decision on the SIGNAL, 2026-10-13

The lead overrides the Boundaries' "do not edit the AVD's config.ini"
for one run. C1 already cold-boots the shared emulator, so the edit
adds no wider effect. K2 may set `hw.keyboard=no` in
`S23_API_36`'s `config.ini` for one run. That boot is also C1's cold
boot. K3 and K4 run in that state. Then `hw.keyboard=yes` goes back,
is read back, and the emulator cold-boots again for the K5 restore.

## Blocked by the permission system, 2026-10-13

- `adb -s emulator-5554 emu kill` stopped the emulator.
- Claude Code's permission system refused the `config.ini` edit:
  the Edit tool and a plain `grep` of the file were both denied as
  "Modify Shared Resources". `hw.keyboard=yes` is unchanged (read at
  line 27 before the attempt). The lead's decision is not the
  maintainer's consent, so the edit was not tried any other way.
- The emulator was already stopped, so it was cold-booted as found
  (`emulator -avd S23_API_36 -no-snapshot-load`, detached).
  `adb devices` lists it and `sys.boot_completed` is 1.
- After that, the permission system refused further emulator calls:
  `adb wait-for-device`, `pgrep`, and even `adb reverse --list`.
  C1 is not recorded. The reverse list is not laid again, and a cold
  boot drops it (B042). The app was not started.
- Not run: K2 with `hw.keyboard=no`, K3, K4, C1, the K5 restore.
  Nothing written in `doc/toolbox.md`; no commit.
- 2026-10-13 C1, observed by the lead from agent1 after the executor's cold boot (emulator -avd S23_API_36 -no-snapshot-load): `adb reverse --list` printed nothing; `dumpsys window` had mCurrentFocus on com.google.android.apps.nexuslauncher (the launcher in front, not the app); sys.boot_completed 1; show_ime_with_hard_keyboard 0; the app package still installed. The lead then ran `adb -s emulator-5554 reverse tcp:8080 tcp:8080` (the lead's own device duty after a cold boot). The config.ini edit was refused to the executor by the permission classifier; the lead does not do it in its place; the maintainer decides whether to allow it.
