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

## Second pass, after the cold boot, 2026-10-13

The lead's call: no `config.ini` edit; finish from what can be seen.
adb answered again. The plan changed on one point: the pass showed
facts that disagree with the first pass's reading and with the
criteria's wording, and the bullets say what was seen.

```yaml
before starting the app: topResumedActivity was the launcher
  (com.google.android.apps.nexuslauncher); reverse list as the lead
  had laid it (tcp:8080); the setting 0; load 1.3
app started with am start -W: LaunchState COLD, then topResumedActivity
  dev.keepclone.keepclone/.MainActivity; same account, the same
  recovery-kit prompt as found
K2, after the cold boot, hw.keyboard=yes, setting 0, Gboard's switch off:
  Gboard came up DOCKED in the note body, full width, the editor's
  bottom bar above it; IME window 2264 high,
  mGivenContentInsets=[0,1367][0,0] -> inset 2264 - 1367 = 897 px
  "Oat" typed by three taps on its keys landed
K4: docked, suggestion strip showing "Oat / Pat / Oatmeal";
  Gboard's cursor info mSelection=3,3 mComposingTextStart=-1 -> no
  composing region
K3: one `input text s` -> "Oats", still docked, same inset;
  one `input keyevent KEYCODE_DEL` -> "Oat", still docked;
  `adb emu event send EV_KEY:KEY_S:1 EV_KEY:KEY_S:0` -> nothing typed,
  still docked (no conclusion)
K5: test note trashed from the editor menu and deleted forever; notes
  and trash empty, no sync badge; setting 0; Gboard's switch off
  (frame); reverse list tcp:8080 tcp:8080; build 1.0.0 installed
  18:00:59; the app on top with the recovery-kit prompt, as found;
  config.ini line 27 hw.keyboard=yes
```

So the first pass's "nothing docks it short of hw.keyboard=no" was
wrong for this AVD: a cold boot docks it, and neither `input text`
nor `input keyevent` floats it. What floated it when it was found is
not known. The selection menu's "Delete" in the notes list was greyed
and did nothing; the editor's menu deleted the note.

Committed `aaf183a2` (hook: three "no findings"). The first commit was
amended once to rewrap one line past 80 characters. The frames are in
`artifacts-aaf183a2/`.
- 2026-10-13 the executor's soft SIGNAL: criterion 1 (from the filing) expected docking to need show_ime_with_hard_keyboard 1 and `input text` to float the keyboard again; the second pass saw a cold boot dock it with the setting at 0 and `input text` leave it docked. The lead's decision: a device-check doc records what was seen; criterion 1 is read as "the row says how a docked keyboard was obtained and what did not dock it, as seen", not as the filing's guess. No maintainer question. The config.ini run stays a step for the maintainer in 50-result.md.
- 2026-10-13 rebased onto main `4a0acbfe` (T096 and D028 landed, other rows of `doc/toolbox.md`): no conflict, tip `8c246837`; the section moved down 14 lines. `cairn arch check`, `cairn adr check`, `roady task check`: no findings; `cairn context doc/toolbox.md` unchanged. Frames now in `artifacts-8c246837/`.
- 2026-10-13 review round 1 at 8c246837: exit back, 4 findings, all text (toolbox.md:1490 "after a long run" is unsupported and tells a story; :1504 the taps rule lost its reason; :1520 "the forward" for what the page calls "the reverse"; 50-result.md:55 still hands criterion 1 to the reviewer after the lead decided it), 0 nits, no RFC; the reviewer probed the emulator itself (docked inset, taps, input text, no composing region) and took the cold boot from the lead's observation.

## Review round 2

Answers to round 1's findings. All in one commit, `d7065f1f`, on main
`e30998e2` (D038 landed in another section): rebased with no conflict,
then folded into one commit with `git reset --soft e30998e2`. The hook
printed "no findings" three times. `cairn arch check`,
`cairn adr check` and `roady task check` print no findings, and
`cairn context doc/toolbox.md` reports what it did before.

1. "The emulator was found that way after a long run." Dropped.
2. The taps rule. It moved into the composing bullet, where it is
   needed. The reason given there: `input text` does not pass through
   the keyboard's keys (U009), and taps are what the composing check
   used.
3. "lay the forward again" is now "lay the reverse again".
4. 50-result.md says criterion 1 is met, as the lead read it
   (40-log.md, 2026-10-13), in the summary and in the table.

Also rewrapped the short line, and added the optional clause: a frame
taken right after tapping a field can miss a keyboard the dump already
reports (`D039-K3-b-toolbar.png` first showed no keyboard while
`mInputShown=true`). Frames are now in `artifacts-d7065f1f/`.
- 2026-10-13 review round 2 at d7065f1f: exit accept, 0 findings, no RFC; the reviewer range-diffed the rebase and read the bullets against its round-1 observations. One nit, store text the reviewer named: the result said "Met" twice in criterion 1; the lead dropped the first.
