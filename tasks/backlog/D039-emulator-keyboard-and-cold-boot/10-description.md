# Say what the emulator's keyboard and a cold boot do to device checks

# Abstract

On the emulator, Gboard floats a toolbar and takes no room at the
bottom, so a check of what the open keyboard covers sees a layout no
phone has; getting the docked keyboard takes a setting and typing by
taps, which two tasks each worked out alone. Even docked, the emulator's
Gboard never starts composing a word, so a composing check needs a real
phone, and a cold boot drops the port forward and can leave the home
screen in front of the app. Nothing in the repository tells the next
person running a device check any of this.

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

## Widened, 2026-09-27

`B042`'s execution (its `50-result.md`, Findings, and the device
table: E1-E4 "Not reached on the emulator") met two more things about
the same rig, each of which cost a check its run:

```yaml
no composing region on emulator-5554, even docked:
  Gboard shows its suggestion strip but never opens a composing
    region (mComposingTextStart=-1), with hw.keyboard=no as well
  so a check of anything composing (B042's underline, an input
    method restart) is not reached on this AVD; it needs the phone
  already in the repository: mobile/doc/architecture/editor.md:295-298
    says U009's emulator never opened one, as the editor's by-hand
    gate; nothing on the emulator's page says it, and B042 planned
    E1-E4 there before finding it
a cold boot of emulator-5554:
  drops adb reverse (the stack's port has to be reversed again)
  the launcher can take the foreground from an app started during the
    boot, so a step that launches the app then screenshots sees the
    home screen
```

# Goal

A person or agent about to run a device check on the emulator finds
how to get the keyboard a phone has and how to put it back, which
checks the emulator cannot reach, and what to redo after a cold boot.

# Acceptance Criteria

- The page that describes running the shell on the emulator says: the
  default floats Gboard with no inset; docking needs
  `show_ime_with_hard_keyboard` 1 (or the Gboard setting that writes
  it) and taps; `input text` floats it again; the golden path wants it
  back at 0.
- The same page says the emulator's Gboard opens no composing region,
  so a composing check needs a phone, and links or agrees with
  `editor.md`'s by-hand gate rather than restating it.
- It says a cold boot drops `adb reverse` and can leave the launcher
  in front: the reverse is laid again and the app brought to the
  front before a step reads the screen.
- If the spelling is an `adb shell settings put` line, it has a
  toolbox row or sits inside one, as `doc/toolbox.md`'s rule asks.
- No other row changes.

# Evidence

- `B063`'s `30-plan.md` ("What they show", "Emulator after", Device
  step) and `50-result.md` (steps 1-5 taken with
  `show_ime_with_hard_keyboard` 1), 2026-09-27
- `B042`'s `30-plan.md`, the emulator setup and step E0
- `doc/toolbox.md:911-958` at ff4cfbc8
- `B042`'s `50-result.md`, the device table (E1-E4) and Findings,
  2026-09-27; `mobile/doc/architecture/editor.md:295-298` at 5bd312a6
