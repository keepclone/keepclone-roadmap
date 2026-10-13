# Plan — D039

Prepared 2026-10-13 at main `fee46e69`, under the v2.1 lead. No code
changes: one section of one doc page, written from one emulator pass.

## Open to veto

| # | Default | Why | Alternative |
|---|---------|-----|-------------|
| 1 | Write into `doc/toolbox.md`, "Driving the emulator by hand": the Gboard bullet (1473-1475) rewritten in place, one cold-boot bullet added after it. No `trap:` block | D037 settled this row as the page of by-hand device facts, and `512afc10` already started the keyboard there. A trap must bind code, and no code goes wrong for want of these facts | A heading with a `trap:` block in `mobile/doc/architecture/android-build.md`, bound to `golden_path_check.py` |
| 2 | Docking is spelled as the `adb -s <serial> shell settings put secure show_ime_with_hard_keyboard 1` line, inside the row; Gboard's own toggle is named beside it only if the run shows it writes the same setting | One line, reversible, readable back with `settings get`; the row's rule wants commands inside a row | The Gboard menu path only, as the bullet has it today |
| 3 | "Back to 0" is said as restoring the state the golden path and the other steps run in, not as "the golden path fails at 1" | Nobody has run the golden path at 1, and this pass cannot: `golden_path_check.py` starts with `pm clear` on the shared emulator | Run the golden path at 1 on a stack and emulator of the executor's own, and state what it does |
| 4 | Composing: one sentence and a link to `editor.md`'s section "A write keeps the keyboard's composition where its characters stand"; `editor.md` unchanged. `hw.keyboard=no` is named as not composing either, cited from `B042`, not re-run | `editor.md` already holds the gate and agrees; re-running `hw.keyboard=no` means editing the AVD's `config.ini` and a second cold boot | Re-run with `hw.keyboard=no`; or add B042's run to `editor.md`'s sentence |
| 5 | The cold-boot claim is shown by one cold boot of `emulator-5554` and says "a cold boot", nothing about a restart from a snapshot | That is what B042 saw and what the pass can show once | Also restart from a snapshot and say whether the reverse survives that |
| 6 | If the launcher does not take the front in the pass, the bullet keeps "can", from `B042`, and the result says it was not seen; the remedy (the app on top before a frame) is still shown | A race seen once may not repeat in one pass; the remedy costs a reader one command either way | Drop the claim when the pass does not reproduce it |
| 7 | Typing by taps is said as `input tap` on a key's position read off a frame; no key coordinates written | Key positions move with the layout, the orientation and the font scale | A table of key coordinates for `emulator-5554` |
| 8 | No phone step. Composing on a phone is the claim the bullet sends a reader to the phone for; D039 itself asserts nothing about a phone | Lead practice: a task does not wait at review for a device it does not need | A phone step confirming the S23 composes |

## Analysis

```yaml
doc/toolbox.md at fee46e69, "Driving the emulator by hand" (1415-1475):
  bullets in order: name the device (1423), offline by the radios
    (D037), hold a pull by pausing the server, network throttle
    (1459, D048 rewrites it), input text is unreliable (1463), host
    load and ANRs (1467), Gboard floats (1473-1475)
  1473-1475: "Gboard floats while a hardware keyboard is in use, so a
    'keyboard open' frame shows no inset. Dock it under Gboard ->
    Physical keyboard -> Show on-screen keyboard, and take such frames
    with taps only." (512afc10)
  missing: the setting's name, input text floating it again, putting
    it back, composing, the cold boot
mobile/tool/golden_path_check.py:
  type_text (263): one `input text` per character
  hide_keyboard (282): reads mInputShown, presses back at most twice
  never reads or writes show_ime_with_hard_keyboard
mobile/doc/architecture/editor.md:308-311: "What a real keyboard does
  is the maintainer's by-hand gate: the emulator that U009 ran on never
  opened a composing region at all" - under the section heading at
  140, inside its subsection at 232
mobile/doc/architecture/android-build.md:230: trap "A headless emulator
  boots with the user locked, and hides every app" - am start fails
  until the user is unlocked; the cold-boot bullet links it, never
  restates it
what the runs saw (store, archive):
  U009 30-plan: hw.keyboard=yes and the setting at 0 hide the soft
    keyboard; input text never reaches Gboard's decoder
  U009 50-result: composing [-1, -1] on every value, taps included
  B063 50-result: docked with the setting at 1, steps by taps, set
    back to 0 after
  B042 40-log, 50-result: with the toggle and hw.keyboard=yes, a
    floating keyboard and no suggestion strip; with hw.keyboard=no and
    a cold boot, docked with suggestions, mComposingTextStart=-1; the
    cold boot dropped adb reverse, and the launcher took the front from
    an app started during the boot
cairn context (doc/toolbox.md, mobile/tool/golden_path_check.py,
  mobile/doc/architecture/android-build.md): no slice, no record, no
  trap binds any of them; open tasks on doc/toolbox.md include D048,
  which rewrites the throttle bullet of the same section
```

## Implementation strategy

Two bullets in the row, each claim written from the pass below.

**The keyboard bullet** (replaces 1473-1475, same place):

- By default the AVD has a hardware keyboard, and Gboard shows a
  floating toolbar: the app gets no inset, so a frame of "keyboard
  open" lays out as if it were shut.
- Docked: the setting at 1, the command inside the bullet; Gboard's
  toggle named beside it if the pass shows it writes the same (row 2).
  Every letter is then a tap on a key (row 7): one `input text` floats
  it again, and the bullet says what docks it again, from the pass.
- Afterwards the setting goes back to 0 (row 3).
- Even docked, this Gboard opens no composing region, nor with
  `hw.keyboard=no` (B042): a check of anything composing needs a
  phone. One sentence and the link to `editor.md` (row 4). This may
  be its own bullet if the keyboard bullet gets long; it stays next
  to it.

**The cold-boot bullet** (new, after the keyboard bullet):

- A cold boot drops `adb reverse`: lay it again for the port the
  device joined at, and read it back with `adb reverse --list`.
- The launcher can take the front from an app started during the boot
  (row 6): start the app after the boot has finished and check it is
  the resumed activity before a step reads the screen. A headless
  boot also locks the user; link the `android-build.md` trap.

Every command keeps the row's `adb -s <serial>` form. The spelling of
each is what the pass ran.

Rejected on the way:

- A page of its own under `mobile/doc/`: a second place for by-hand
  device facts, where D037 already settled one.
- A `trap:` block: it has to bind code, and binding
  `golden_path_check.py` shows the keyboard to whoever edits the
  script, not to whoever runs a check by hand.
- Setting `hw.keyboard=no` on the AVD for good: it changes the
  environment the golden path and every other check run in, and
  `B042` shows it does not make Gboard compose.
- A script that docks and undocks the keyboard: a new tool for two
  `settings put` lines, and a new row.

## Files to modify

- `doc/toolbox.md` — "Driving the emulator by hand": the Gboard bullet
  rewritten, the cold-boot bullet added.

## Task checklist

1. Check the assumptions below against the tree; a broken one is a
   line in `40-log.md`.
2. The emulator pass, once, when the lead hands over `emulator-5554`.
   Record the state found first (the account on screen,
   `adb reverse --list`, the setting's value, how the emulator was
   started). Frames in the task's `artifacts-<sha>/`. Each step shows
   one claim:
   - **K1, default:** the setting at 0, a text field tapped. The frame
     and the window's IME inset show the floating toolbar and no
     inset.
   - **K2, docked:** the setting at 1 (and, if cheap, Gboard's toggle
     read back with `settings get`), the field tapped. The frame shows
     the docked keyboard taking the bottom; two letters typed by taps
     land in the field.
   - **K3, input text:** one `input text` letter. The keyboard floats
     again; record what docks it again.
   - **K4, composing:** docked, a word typed by taps in a note's body.
     The input method reports no composing region.
   - **K5, keyboard restored:** the setting back to its found value;
     the test note deleted forever.
   - **C1, cold boot:** one cold boot of the emulator, started the
     way it was found. Afterwards the reverse list is empty; record
     what is in front of an app started as soon as adb answers. Then
     the remedy: boot finished, the reverse laid again, the app
     started and seen as the resumed activity, a frame of the app's
     own screen.
3. Write the two bullets from what the pass showed.
4. Run the checks in the Definition of done.
5. The result: each criterion with the step that showed it; under
   "Noticed", anything the pass saw that the bullets do not say.

## Boundaries

- **`doc/toolbox.md`, "Driving the emulator by hand" only:** the
  Gboard bullet and one new bullet. The other bullets keep their words
  and order: "`adb shell input text` is unreliable" stays a bullet of
  its own, the throttle bullet is D048's, the offline bullet D037's.
- Not the emulator row (D034), not the release or debug APK rows, not
  the golden path row, and not `mobile/tool/golden_path_check.py`:
  its reliance on 0 is described, not changed.
- `mobile/doc/architecture/editor.md` and `android-build.md` are
  linked, not edited.
- **No code change** in `mobile/`, `core/` or `backend/`. A finding in
  the app is filed, not fixed here.
- No version of Gboard, of the emulator image or of any SDK tool is
  written into the doc: the AVD is named by its serial, as the row
  already does.
- **The emulator is machine-wide.** One pass, only when the lead hands
  it over; the cold boot stops it for every session. Do not edit the
  AVD's `config.ini`, do not `pm clear`, do not run
  `golden_path_check.py`. Leave it as found: the same account, the
  same `adb reverse` list, the setting and Gboard's toggle at their
  found values.
- No phone is driven.

## Definition of done

Checks the paths imply, each its own line:

- the emulator pass, K1-K5 and C1, once
- `cairn arch check`
- `cairn adr check`
- `cairn context doc/toolbox.md`
- the pre-commit hook (`roady task check`, `cairn adr check`,
  `cairn arch check`), at the commit

No product check covers a doc page; no Dart, Kotlin or Rust gate is
implied.

Assumptions about the tree, to check before the first edit:

- `show_ime_with_hard_keyboard` appears nowhere in the repository
- the Gboard bullet at `doc/toolbox.md:1473-1475` is the only place
  under `doc/` and `mobile/doc/` that says how to dock the emulator's
  keyboard
- no page under `doc/` or `mobile/doc/` says what a cold boot does to
  `adb reverse`
- `editor.md`'s by-hand gate sentence sits in the section "A write
  keeps the keyboard's composition where its characters stand", and
  `android-build.md` has the heading "A headless emulator boots with
  the user locked, and hides every app"
- `golden_path_check.py` never sets `show_ime_with_hard_keyboard`
- the shared emulator is `emulator-5554`, with `hw.keyboard=yes` as
  `B042` left it

## Risks

- **B042 and B063 disagree** on whether Gboard's toggle docks the
  keyboard with the hardware keyboard on. K2 decides; the bullet says
  what K2 showed, and if only `hw.keyboard=no` docks it, that is a
  finding for the lead before the bullet is written (it would need a
  `config.ini` edit, which the boundaries forbid).
- Gboard's toggle may not write the secure setting; then the bullet
  names the command alone (row 2).
- The launcher race may not repeat (row 6).
- What B042 saw as "the launcher in front" may have been the locked
  user of a headless boot. C1 tells them apart (the user's state
  beside the resumed activity), and the bullet says which.
- A loaded host drops taps and raises ANRs (the row's own bullet):
  read `uptime` beside each frame; run again at a lower load before
  calling a step's outcome the emulator's.
- D048 edits the same section; whichever lands second rebases.
