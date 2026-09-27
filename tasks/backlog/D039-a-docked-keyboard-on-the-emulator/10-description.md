# Say how a device check gets the emulator's keyboard docked: Gboard's on-screen keyboard on, and taps

# Abstract

A keyboard-open check on the emulator shows the layout a phone has only
when Gboard is docked, which needs its on-screen keyboard switched on
and the typing done by taps; nothing in the repository says so, and two
tasks in a row worked it out for themselves.

# Context

Found in `B063`'s preparation, 2026-09-27 (its plan, "What they show":
"The emulator's keyboard: Gboard floats a toolbar and sends no inset
while `adb shell input text` or the emulator's host keyboard is in
use").

```yaml
the rig, emulator-5554 (1080x2400), 2026-09-27:
  default (the AVD has a hardware keyboard):
    Gboard floats a toolbar; the app gets no bottom view inset, so the
    screen lays out as if the keyboard were shut - a check of what a
    keyboard covers or moves sees nothing
  adb shell input text:
    floats the keyboard again even after it was docked
  docked:
    Gboard > Settings > Physical keyboard > "Show on-screen keyboard"
    on - the secure setting show_ime_with_hard_keyboard 1 - and every
    letter a tap on an on-screen key (adb shell input tap x y)
  afterwards:
    B063 set it back to 0 so the golden path's input text keeps working
who needed it:
  B063 (the connect screen's keyboard jump): frames before and after,
    both taken docked
  B042 (the composing underline, ready): its setup asks for the same,
    plus Gboard's suggestion strip, and U009 before it saw no composing
    region at all under input text
where a reader would look, at ff4cfbc8:
  doc/toolbox.md "The shell on the emulator, against the packed release
    library" (911-958): says nothing about the keyboard
  mobile/tool/golden_path_check.py: types with input text and closes
    the keyboard; correct for what it checks, and why it needs 0
```

Related: `D034` rewrites the same toolbox row for what `main.dart`
draws, and `D037` asks the same "where do device-check recipes live"
question for taking a USB phone offline; whichever of the three lands
first settles where the others write.

# Goal

A person or agent about to check a keyboard-open layout on the emulator
finds how to get the keyboard a phone has, and how to put it back.

# Acceptance Criteria

- The page that describes running the shell on the emulator says: the
  default floats Gboard with no inset; docking needs
  `show_ime_with_hard_keyboard` 1 (or the Gboard setting that writes
  it) and taps; `input text` floats it again; the golden path wants it
  back at 0.
- If the spelling is an `adb shell settings put` line, it has a
  toolbox row or sits inside one, as `doc/toolbox.md`'s rule asks.
- No other row changes.

# Evidence

- `B063`'s `30-plan.md` ("What they show", "Emulator after", Device
  step) and `50-result.md` (steps 1-5 taken with
  `show_ime_with_hard_keyboard` 1), 2026-09-27
- `B042`'s `30-plan.md`, the emulator setup and step E0
- `doc/toolbox.md:911-958` at ff4cfbc8
