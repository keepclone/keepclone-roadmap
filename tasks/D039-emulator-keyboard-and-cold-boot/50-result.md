# Result — D039

## Commit

`d7065f1f` on `doc/D039-emulator-keyboard-and-cold-boot`, one commit on
main `e30998e2`; rebased with no conflict (first cut from `fee46e69`).
Committed under the lead's permission; the hook printed "no findings"
three times.

```text
doc(mobile): say what the emulator's keyboard and a cold boot do to a check

The toolbox said Gboard floats and docks under its own switch. On this
AVD that switch, the system setting and Gboard's menus all left it
floating with no inset; only a cold boot docked it. Nothing said that
the emulator's Gboard never composes, or that a cold boot empties adb
reverse and leaves the launcher in front, so each device check found
these out again.

Closes D039
```

## Summary

`doc/toolbox.md`, "Driving the emulator by hand": the Gboard bullet is
rewritten. Two bullets follow it, one on composing and one on a cold
boot. Every claim comes from the two emulator passes, or from the
lead's own observation after the cold boot (C1).

**Some facts differ from the criteria's wording.** The pass did not
show what the description took from B063:

- Docking does not come from `show_ime_with_hard_keyboard` 1, nor from
  Gboard's switch. Both left the keyboard floating.
- A cold boot docked it, with the setting at 0.
- `input text` did not float it again.

The bullet says what was seen. Criterion 1 is met, as the lead read it
(40-log.md, 2026-10-13).

Steps the lead took over: the status changes, committing the store, and
C1's observation (the lead read the emulator after the executor's cold
boot, when the permission system refused the executor's adb calls). The
`config.ini` edit the lead allowed was refused by Claude Code's
permission system and not done; see "Steps for the maintainer".

## Acceptance Criteria

Base for every "could fail" check:
`git grep -c -E "show_ime_with_hard_keyboard|never composes|empties .adb reverse." e30998e2 -- doc/toolbox.md`
prints nothing (and at `fee46e69`). At `d7065f1f` the same patterns
are at lines 1511, 1526 and 1537.

| # | Criterion | Evidence | Shows |
|---|---|---|---|
| 1 | Floats with no inset; how to dock; taps; `input text` floats it; back to 0 | K1: `mGivenContentInsets=[0,2264][0,0]` on a window 2264 high, so inset 0 (`D039-K1-windows.txt`, `D039-K1-default.png`). K2, first pass: setting 1, Gboard's switch, its menu item, the drag and Resize all left it floating, inset 0 (`D039-K2-windows-floating.txt`, `D039-K2-c-gboard-toggle.png`, `D039-K2-j-switch-on.png`). K2, second pass after the cold boot: docked with the setting at 0, inset 2264 − 1367 = 897 px (`D039-K2-windows-docked-after-cold-boot.txt`, `D039-K3-b-toolbar.png`). Taps typed "Oat" (`D039-K4-oat-docked.png`). K3: one `input text` and one `input keyevent` left it docked (`D039-K3-input-text.png`, `D039-K3-windows.txt`, `D039-K3-keyevent.png`). Gboard's switch and the setting are separate (log, first pass) | Met as the passes saw it. Met, as the lead read it (40-log.md, 2026-10-13): the row says how a docked keyboard was obtained and what did not dock it, as seen. The bullets say: floating gives no inset; nothing in reach docks it; a cold boot docked it; leave the setting at 0; a keyboard check types by taps (the composing bullet). Docking did not come from the setting or the switch, and `input text` did not float it |
| 2 | Opens no composing region, docked or not; needs a phone; links `editor.md` | Docked, with suggestions showing: `mSelection=3,3 mComposingTextStart=-1` (`D039-K4-input_method.txt`). Floating and `hw.keyboard=no`: cited from B042 (row 4), not re-run. The link goes to `editor.md#a-write-keeps-the-keyboards-composition-where-its-characters-stand`, the section holding the gate | Met |
| 3 | A cold boot drops `adb reverse` and can leave the launcher in front; reverse again, app to the front | The lead's observation after the cold boot: `reverse --list` empty, focus on the launcher (40-log.md). Executor: before starting the app, `topResumedActivity` was the launcher. After `am start -W`, `topResumedActivity` was the app (`D039-C1-app-front.png`) | Met. The launcher was in front with no app started during the boot. The bullet says "leaves the launcher in front", not "can take the front" |
| 4 | Every command inside the row | `git diff -U0 e30998e2 d7065f1f -- doc/toolbox.md`: one hunk, `@@ -1506,3 +1506,46 @@`, the section's heading at 1448, all inside "Driving the emulator by hand", each command inline in its bullet | Met |
| 5 | No other row changes; other bullets keep words and order | `git diff --stat e30998e2 d7065f1f`: `doc/toolbox.md`, 46+ 3−, one hunk. The removed lines are only the old Gboard bullet (1506-1508 at `e30998e2`) | Met |

Frames and dumps, all under
`{keepclone}/roadmap/tasks/D039-emulator-keyboard-and-cold-boot/artifacts-d7065f1f`.

First pass, before the cold boot:

- `D039-00-found.png`
- `D039-K1-default.png`, `D039-K1-input_method.txt`, `D039-K1-windows.txt`
- `D039-K2-docked.png` (setting 1, still the toolbar)
- `D039-K2-b-menu.png`, `D039-K2-c-gboard-toggle.png`,
  `D039-K2-e-dragged.png`
- `D039-K2-i-physical.png`, `D039-K2-j-switch-on.png`
- `D039-K2-m-both-body-settled.png`, `D039-K2-o-resize.png`,
  `D039-K2-p-title.png`, `D039-K2-windows-floating.txt`
- `D039-K5-c-gboard-switch-off.png`, `D039-K5-f-trash.png`,
  `D039-K5-i-trash-empty.png`, `D039-K5-j-left.png`

Second pass, after the cold boot:

- `D039-C1-app-front.png`
- `D039-K3-b-toolbar.png` (docked; the name is from the step order)
- `D039-K2-windows-docked-after-cold-boot.txt`
- `D039-K4-oat-docked.png`, `D039-K4-input_method.txt`
- `D039-K3-input-text.png`, `D039-K3-windows.txt`,
  `D039-K3-keyevent.png`, `D039-K3-hardware-key.png`
- `D039-K5-y-gboard-switch.png`, `D039-K5-z-final.png`

Where each step's evidence comes from:

- **The executor's passes:** K1, K2 (both passes), K3, K4 docked, K5.
- **The lead's observation:** C1's empty reverse list and the launcher
  focus.
- **Cited from B042:** composing while floating and with
  `hw.keyboard=no`.

## Changes

- `doc/toolbox.md`, "Driving the emulator by hand":
  - The Gboard bullet now says Gboard floats or docks, what failed to
    dock it, that a cold boot docked it, and how to tell the two states
    apart. It warns that a frame right after a tap can miss the
    keyboard, and says to leave the setting at 0.
  - New bullet: the emulator's Gboard never composes, so a composing
    check needs a phone. A keyboard check types by taps, because
    `input text` does not pass through the keys. It links the gate in
    `editor.md`.
  - New bullet: a cold boot empties `adb reverse` and leaves the
    launcher in front, with the commands to recover; it links the
    locked-user trap in `android-build.md`.

## Tests

- `cairn arch check`: no findings.
- `cairn adr check`: no findings.
- `cairn context doc/toolbox.md`: no slice, record or trap binds the
  page.
- The pre-commit hook at the commit and at the amend: no findings,
  three times each.
- The emulator passes, as above. No product check covers a doc page.

## Documentation

- Updated: `doc/toolbox.md` only.
- Left alone, as the plan says: `editor.md` and `android-build.md`
  (linked), `golden_path_check.py`, and the throttle, offline and
  `input text` bullets.

## Steps for the maintainer

- **The `config.ini` run, if you allow it.** The lead allowed it;
  Claude Code's permission system refused it ("Modify Shared
  Resources"). The lead leaves the choice to you, and whether to keep
  the value afterwards. The run:
  1. `adb -s emulator-5554 emu kill`.
  2. In `~/.android/avd/S23_API_36.avd/config.ini`, line 27,
     `hw.keyboard=yes` → `hw.keyboard=no`.
  3. `~/Android/Sdk/emulator/emulator -avd S23_API_36 -no-snapshot-load`.
  4. Lay `adb -s emulator-5554 reverse tcp:8080 tcp:8080` again.
  5. Check whether Gboard docks and stays docked.
  6. Put `hw.keyboard=yes` back and cold-boot again.

  The bullet says "not tried here" until then.
- **The permission refusal** blocked the executor's adb calls after
  the cold boot until later in the session. Lifting it is yours.

## Follow-up

- What floats Gboard again after a cold boot was not found. Neither
  `input text` nor `input keyevent` did; `adb emu event send` typed
  nothing. One guess, not tested: typing on the host keyboard into the
  emulator window. If a later check finds it, it belongs in the same
  bullet.

## Noticed

- A new note left empty goes to the trash as "Untitled note"; RFC021
  records that this is on purpose.
- The notes list's selection menu shows "Delete" greyed out, and
  tapping it did nothing; the editor's menu deleted the note.
